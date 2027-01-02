"""Counterexamples for a stated visual brief. No aesthetic rank or owner defaults."""
import math
import cv2
import numpy as np

# Machado et al. 2009, severity 1.0, linear sRGB. Source and notice:
# DaltonLens-Python 3cba5e6, daltonlens/simulate.py, DaltonLens-LICENSE.txt.
_VIEWS = {
    'protan': [[.152286,1.052583,-.204868],[.114503,.786281,.099216],[-.003882,-.048116,1.051998]],
    'deutan': [[.367322,.860646,-.227968],[.280085,.672501,.047413],[-.011820,.042940,.968881]],
    'gray': [[.2126,.7152,.0722]]*3
}


def critique_spec(recipe):
    spec = recipe['critique']
    regions = recipe.get('regions',{})
    if type(spec) is not dict or not set(spec)<={'subject','quiet','pairs','proofs','widths','cropAspect','swatches'}:
        raise ValueError('Choose subject, quiet, pairs, proofs, widths, cropAspect or swatches')
    for field in ('quiet','pairs','proofs','widths'):
        if not isinstance(spec.get(field,[]),list):
            raise ValueError('Use a list for '+field)
    subject = spec.get('subject')
    def named(key):
        return isinstance(key,str) and key in regions
    if not named(subject) or any(not named(k) or k==subject for k in spec.get('quiet',[])):
        raise ValueError('Name the intended subject and distinct quiet regions')
    for pair in spec.get('pairs',[]):
        if not isinstance(pair,list) or len(pair)!=2 or not all(map(named,pair)) or pair[0]==pair[1]:
            raise ValueError('Choose pairs of distinct named swatches')
    if any(type(w) is not int or not 0<w<=recipe['width'] for w in spec.get('widths',[])):
        raise ValueError('Inspect positive widths up to delivery size')
    views=spec.get('proofs',[])
    if any(not isinstance(k,str) or k not in _VIEWS for k in views) or len(set(views))!=len(views):
        raise ValueError('Use distinct gray, deutan or protan proofs')
    aspect = spec.get('cropAspect',1)
    if type(aspect) not in (int,float) or not math.isfinite(aspect) or aspect<=0:
        raise ValueError('Choose a positive crop width divided by height')
    swatches=spec.get('swatches',{})
    if not isinstance(swatches,dict):
        raise ValueError('Specify named RGB swatches')
    for key,value in swatches.items():
        if not isinstance(key,str) or not key.strip() or not isinstance(value,str) or len(value)!=6 or len(bytes.fromhex(value))!=3:
            raise ValueError('Use six RGB hex digits for each named swatch')
    return spec


def _linear(rgb):
    v=rgb.astype(np.float32)/255
    return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)


def _proof(rgb,kind):
    if kind=='original':
        return rgb
    linear=cv2.transform(_linear(rgb),np.array(_VIEWS[kind],np.float32)).clip(0,1)
    return np.rint(255*np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)).astype(np.uint8)


def _fingerprint(light):
    # Two independent directional difference hashes over the named region.
    small=cv2.resize(light,(9,9),interpolation=cv2.INTER_AREA)
    return np.packbits(np.stack((np.diff(small,axis=1)[:8],np.diff(small,axis=0)[:,:8]))>0).tobytes().hex()


def _role_colors(lab,swatches):
    # Accumulate support per declared role without allocating a pixel x palette tensor.
    colors=np.array([[list(bytes.fromhex(v)) for v in swatches.values()]],np.float32)/255
    nearest=np.full(lab.shape[:2],np.inf,np.float32)
    roles=np.zeros(lab.shape[:2],np.int32)
    for i,color in enumerate(cv2.cvtColor(colors,cv2.COLOR_RGB2Lab)[0]):
        distance=np.linalg.norm(lab-color,axis=2)
        roles[distance<nearest]=i
        np.minimum(nearest,distance,out=nearest)
    return {name:dict(fraction=round(float((roles==i).mean()),6),
                      meanLabDistance=round(float(nearest[roles==i].mean()),3) if np.any(roles==i) else None)
            for i,name in enumerate(swatches)}


def _crop(field,subject,aspect):
    """Move the largest inscribed viewport. First retain the most subject,
    then prefer the least detail cut by its boundary, breaking ties near center."""
    h,w=field.shape
    vertical=w/h<aspect
    length=h if vertical else w
    span=max(1,round(w/aspect if vertical else h*aspect))
    l,t,r,b=subject
    lo,hi=(t,b) if vertical else (l,r)
    energy=field.sum(axis=1 if vertical else 0)
    def key(i):
        kept=max(0,min(i+span,hi)-max(i,lo))
        cut=(float(energy[i]) if i else 0)+(float(energy[i+span-1]) if i+span<length else 0)
        return (-kept,cut,abs(2*i+span-length))
    start=min(range(length-span+1),key=key)
    box=[0,start,w,start+span] if vertical else [start,0,start+span,h]
    return dict(boxPx=box,subjectFraction=-key(start)[0]/(hi-lo))


def inspect_read(spec,row,thumb,rectangle):
    """Observe each delivered size independently. Return measurements and visual probes."""
    subject=spec['subject']
    w,h=row['display']
    regions=row['regions']
    findings=[]
    probes=[]
    samples=[]
    def flag(issue,where,width,view,question,trial):
        findings.append(dict(issue=issue,region=where,width=width,view=view,
                             question=question,trial=trial,preserve=subject))
    for width in sorted({w,*spec.get('widths',[])},reverse=True):
        height=max(1,round(width*h/w))
        rgb=thumb if width==w else cv2.resize(thumb,(width,height),interpolation=cv2.INTER_AREA)
        boxes={k:rectangle(k,width,height) for k in regions}
        original={}
        for view in ['original',*spec.get('proofs',[])]:
            proof=_proof(rgb,view)
            lab=cv2.cvtColor(proof.astype(np.float32)/255,cv2.COLOR_RGB2Lab)
            # Blur before differentiating so a single hot pixel has less influence.
            blurred=cv2.GaussianBlur(lab,(0,0),max(1.,min(height,width)/80))
            gx,gy=(cv2.Sobel(blurred,cv2.CV_32F,dx,dy,scale=.25,borderType=cv2.BORDER_REPLICATE)
                   for dx,dy in ((1,0),(0,1)))
            detail=np.sqrt((gx*gx+gy*gy).sum(axis=2))
            # Gray preserves linear Y exactly. The display copy is quantized.
            y=_linear(rgb if view=='gray' else proof)@np.array([.2126,.7152,.0722],np.float32)
            values={}
            for name,(l,t,r,b) in boxes.items():
                patch=detail[t:b,l:r]
                values[name]=dict(meanEdge=round(float(patch.mean()),5),
                                  medianY=round(float(np.median(y[t:b,l:r])),6))
                if width==w and view=='original':
                    regions[name]['directionHash']=_fingerprint(lab[t:b,l:r,0])
            s=dict(width=width,view=view,regions=values,contrasts=[])
            samples.append(s)
            for key in spec.get('quiet',[]):
                if values[key]['meanEdge']>values[subject]['meanEdge']:
                    flag('competing-edges',key,width,view,'Does the quiet area attract the first glance?',
                         'Soften one background boundary. Compare both readings before committing.')
            for a,b in spec.get('pairs',[]):
                low,high=sorted((values[a]['medianY'],values[b]['medianY']))
                ratio=round((high+.05)/(low+.05),4)
                s['contrasts'].append(dict(pair=[a,b],ratio=ratio))
                if view=='original':
                    original[a,b]=ratio
                elif ratio<original[a,b]:
                    flag('contrast-loss',[a,b],width,view,'Can the two signals still be told apart?',
                         'Separate their values or add a distinct contour, then recheck the small proof.')
            if width==w and view=='original':
                if spec.get('swatches'):
                    row['roleColors']=_role_colors(lab,spec['swatches'])
                if 'cropAspect' in spec:
                    row['cropStudy']=_crop(detail,boxes[subject],spec['cropAspect'])
                    if row['cropStudy']['subjectFraction']<1:
                        flag('crop-loss',subject,width,view,'Which part of the subject can leave the frame?',
                             'Reblock or extend the canvas before cropping.')
            elif width==w:
                probes.append(proof)
    if row.get('protectedChanged'):
        flag('protected-change','protectedPx',row['source'][0],'source','Was this change authorized?',
             'Restore the protected pixels from the source and inspect the mask edge.')
    row['critique']=dict(subject=subject,samples=samples,questions=findings)
    return probes


def critique_delta(row,baseline,reference):
    def keys(r):
        return {(v['issue'],tuple(v['region']) if isinstance(v['region'],list) else v['region'],
                 v['width'],v['view']):v for v in r['critique']['questions']}
    if row['role']=='alternative':
        old,new=keys(baseline),keys(row)
        row['critique']['newQuestions']=[new[k] for k in new if k not in old]
        row['critique']['noLongerTriggered']=[old[k] for k in old if k not in new]
    for name,reg in row['regions'].items():
        for target,label in ((baseline,'baseline'),(reference,'reference')):
            if target is not None and target is not row:
                bits=int(reg['directionHash'],16)^int(target['regions'][name]['directionHash'],16)
                reg.setdefault('directionBitChanges',{})[label]=bits.bit_count()
