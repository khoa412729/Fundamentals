# Embedded after art_plan.py, stdin only, isolated interpreter. Independent dry and wet brush models.
import hashlib
import json
import math
import random
import os
import struct
import sys
import time
import zlib
from pathlib import Path
from array import array
from zipfile import ZipFile, ZipInfo
from xml.etree import ElementTree as ET


def hash_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def progress_raster(w,h,canvas,sheet=None):
    # Keep checkpoints at review resolution regardless of the final size.
    factor = max(1, math.ceil(max(w,h)/720))
    if factor == 1:
        return raster(w,h,sheet.composite(canvas.copy()) if sheet else canvas,3)
    pixels = bytearray()
    for y in range(0,h,factor):
        for i in range(y*w,(y+1)*w,factor):
            if sheet is not None and sheet.rgba[4*i+3]:
                a = sheet.rgba[4*i+3]
                pixels.extend((sheet.rgba[4*i+k]*a+canvas[3*i+k]*(255-a)+127)//255
                              for k in range(3))
            else:
                pixels.extend(canvas[3*i:3*i+3])
    return raster(math.ceil(w/factor),math.ceil(h/factor),pixels,3)


def simulate(root):
    start = time.monotonic()
    next_poll = start
    next_report = start + 1.

    def progress(state):
        nonlocal next_report
        now = time.monotonic()
        report.update(status=state,elapsedMs=int(1000*(now-start)))
        record('progress.json',report)
        next_report = now + 1.

    def control():
        nonlocal next_poll
        now = time.monotonic()
        if now < next_poll:
            return
        next_poll = now + .05
        if (root/'pause').exists():
            progress('PAUSED')
            while (root/'pause').exists() and not (root/'cancel').exists():
                time.sleep(.1)
            if not (root/'cancel').exists():
                progress('RUNNING')
        elif now >= next_report:
            progress('RUNNING')
        if (root/'cancel').exists():
            raise InterruptedError()

    def record(name,data):
        temp = root/'state.part'
        with temp.open('x') as f:
            json.dump(data,f)
        os.replace(temp,root/name)

    report = dict(strokes=0,job=root.name,backend=PHYSICAL,phase='preflight')
    try:
        return paint_plan(root, start, control, record, report)
    except InterruptedError:
        record('done.json', dict(status='CANCELLED',strokes=report['strokes']))


def paint_plan(root, start, control, record, report):
    raw = (root/'plan.json').read_bytes()
    p, strokes = stream_paint(raw,control)
    require(p['backend'] == PHYSICAL, 'method')
    w,h = p['canvas']
    seed = random.Random(p['seed'])
    texture = seed.randbytes(w*h)
    report.update(version=1, backend=PHYSICAL,method='local-dry-bristle',job=root.name,
                  plan=hashlib.sha256(raw).hexdigest(), canvas=p['canvas'],total=len(strokes),
                  downgrades=['dry passes','no wet diffusion'])
    report.update(status='RUNNING',phase='painting')
    if 'wet' in p:
        return wet_paint(root, p, strokes, report, record, start, texture, control)
    record('progress.json', report)
    canvas = bytearray([240,231,209])*(w*h)
    pigment = bytearray(w*h)
    mask = selection_bytes(p['selection'],w,h) if 'selection' in p else None
    with OutputLayers(root,w,h,canvas) as project, (root/'journal.jsonl').open('x') as log:
        max_hairs = 0
        layer = None
        for n,s in enumerate(strokes,1):
            if layer != s['layer']:
                if layer is not None:
                    project.dry(layer,base,canvas,coverage)
                layer,base,coverage = s['layer'],canvas.copy(),bytearray(w*h)
            control()
            rgb = bytes.fromhex(s['color'])
            width=s['width']
            hair_count = max(1,int(width*1.45))
            if hair_count > max_hairs:
                check_memory((256 if s.get('drag') else 160)*(hair_count+1))
                max_hairs = hair_count
            # Each bristle retains its charge, spacing and picked-up pigment along the mark.
            split = s.get('split',0)
            drag = s.get('drag',0)
            grain = s.get('grain',.45)
            hairs = []
            for i in range(int(width*1.45)+1):
                offset = i/hair_count-.5
                load = seed.uniform(.55,1)*s.get('load',1)
                if split:
                    load *= 1-split*(.5+.5*math.cos(offset*width*1.8))
                hairs.append((offset,load,list(rgb) if drag else rgb))
            distance=0
            for a,b in zip(s['path'],s['path'][1:]):
                dx,dy=b[0]-a[0],b[1]-a[1]
                length=max(.001,math.hypot(dx,dy))
                steps=math.ceil(length)
                for step in range(steps+1):
                    control()
                    t=step/steps
                    force=a[2]+(b[2]-a[2])*t
                    flow=(a[3]+(b[3]-a[3])*t)/(1+(distance+step)/(180+12*width))
                    for offset,load,color in hairs:
                        r=offset*width*force/length
                        x=round(a[0]+dx*t-dy*r)
                        y=round(a[1]+dy*t+dx*r)
                        if not (0<=x<w and 0<=y<h):
                            continue
                        i=x+y*w
                        if mask and not mask[i]:
                            continue
                        alpha=flow*load*(1-grain+grain*texture[i]/255)*force
                        coverage[i]+=round((255-coverage[i])*alpha)
                        pigment[i]=min(255,pigment[i]+int(alpha*100))
                        for channel,value in enumerate(color):
                            k=3*i+channel
                            if drag:
                                color[channel] += drag*(canvas[k]-value)/max(1,width)
                            canvas[k]+=round((value-canvas[k])*alpha)
                distance+=length
            report['strokes'] = n
            log.write(json.dumps(s)+'\n')
            if n%p['batch']==0 or n==len(strokes):
                log.flush()
                file='step-%04d.png'%n
                preview = progress_raster(w,h,canvas)
                with (root/file).open('xb') as f:
                    f.write(preview)
                report.update(strokes=n,checkpoint=n,preview=file,sha256=hashlib.sha256(preview).hexdigest(),status='RUNNING',
                              elapsedMs=int(1000*(time.monotonic()-start)))
                record('progress.json',report)
        require(max(pigment)>0,'no paint')
        project.dry(layer,base,canvas,coverage)
        if mask:
            require(all(allowed or canvas[3*i:3*i+3] == b'\xf0\xe7\xd1'
                        for i,allowed in enumerate(mask)), 'projection changed outside selection')
            report['outsideSelectionChanged'] = 0
        final = raster(w,h,canvas,3)
        project.finish(canvas,final)
    if (root/'cancel').exists():
        record('done.json',dict(status='CANCELLED',strokes=n))
        return
    project.publish(report)
    report.pop('phase',None)
    with (root/'final.png').open('xb') as f:
        f.write(final)
    report.update(png=hashlib.sha256(final).hexdigest(), journal=hash_file(root/'journal.jsonl'),
                  status='EXPORTED', coverage=round(1-pigment.count(0)/len(pigment),4))
    report.update(elapsedMs=int(1000*(time.monotonic()-start)))
    record('done.json',report)


# Wet mode runs in the same isolated standard-library interpreter as dry mode.
# It uses straight RGBA for export and exchanges premultiplied colour at wet edges.


def raster(width, height, pixels, channels):
    def chunk(tag, data):
        return struct.pack('>I', len(data))+tag+data+struct.pack('>I', zlib.crc32(tag+data))
    stride = width * channels
    encoder = zlib.compressobj()
    rows = bytearray()
    for i in range(0, len(pixels), stride):
        rows.extend(encoder.compress(b'\0'+pixels[i:i+stride]))
    rows.extend(encoder.flush())
    header = struct.pack('>IIBBBBB', width, height, 8, 6 if channels == 4 else 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', header)+chunk(b'IDAT', bytes(rows))+chunk(b'IEND', b'')


class OutputLayers:
    def __init__(self,root,w,h,paper):
        self.root,self.w,self.h,self.paper = root,w,h,paper
        self.page = ET.Element('image', w=str(w), h=str(h), version='0.0.3')
        self.stack = ET.SubElement(self.page,'stack')

    def __enter__(self):
        self.archive = ZipFile(self.root/'paint.part','x')
        try:
            self.archive.writestr(ZipInfo('mimetype'),b'image/openraster')
            self.store('Paper',raster(self.w,self.h,self.paper,3))
            return self
        except Exception:
            self.archive.close()
            raise

    def __exit__(self,*args):
        self.archive.close()

    def store(self,name,png):
        src = 'data/%d.png' % len(self.stack)
        self.stack.insert(0,ET.Element('layer',name=name,src=src,x='0',y='0',
                                      attrib={'composite-op':'svg:src-over'}))
        self.archive.writestr(ZipInfo(src),png)

    def dry(self,name,base,canvas,coverage):
        # Preserve historical dry pixels, including rounding after each hair.
        # Solve the straight-alpha source colour for this pass over its base.
        pixels = bytearray(4*self.w*self.h)
        for i,a in enumerate(coverage):
            if not a:
                continue
            k = i*3
            # Accumulated rounding can leave a channel outside the gamut.
            # Increase coverage just enough for a representable source colour.
            for j in range(k,k+3):
                delta = canvas[j]-base[j]
                if delta:
                    span = 255-base[j] if delta>0 else base[j]
                    a = max(a,(abs(delta)*255+span-1)//span)
            for c in range(3):
                b = base[k+c]
                pixels[4*i+c] = b+round((canvas[k+c]-b)*255/a)
            pixels[4*i+3] = a
        self.store(name,raster(self.w,self.h,pixels,4))

    def finish(self,canvas,preview):
        w,h = self.w,self.h
        factor = max(1, math.ceil(max(w,h)/256))
        thumb = b''.join(canvas[3*i:3*i+3] for y in range(0,h,factor)
                         for i in range(y*w,(y+1)*w,factor))
        self.archive.writestr(ZipInfo('Thumbnails/thumbnail.png'),
                              raster(math.ceil(w/factor),math.ceil(h/factor),thumb,3))
        self.archive.writestr(ZipInfo('mergedimage.png'),preview)
        self.archive.writestr(ZipInfo('stack.xml'),ET.tostring(self.page,encoding='utf-8'))

    def publish(self,report):
        ora = self.root/'editable.ora'
        require(not ora.exists(), 'occupied')
        (self.root/'paint.part').rename(ora)
        report.update(layers=[item.get('name') for item in self.stack],
                      ora=hash_file(ora))


def stamps(points, diameter, tilt):
    """Arc-length stepping, including pressure and flow at each contact."""
    yield points[0], 0
    travelled = 0
    distance = max(.5, diameter * points[0][2] * (.21 - .15*tilt))
    for a,b in zip(points, points[1:]):
        length = math.hypot(b[0]-a[0], b[1]-a[1])
        while distance <= length:
            t = distance / length
            sample = [u + t*(v-u) for u,v in zip(a,b)]
            yield sample, travelled + distance
            distance += max(.5, diameter * sample[2] * (.21 - .15*tilt))
        distance -= length
        travelled += length


class Wash:
    """Wet pigment on one sheet. A new pass seals the previous one."""
    def __init__(self, plan, texture, mask):
        self.w, self.h = plan['canvas']
        self.mask = mask
        self.texture = texture
        medium = plan['wet']
        self.drying = medium.get('drying', .09)
        self.grain = medium.get('grain', .42)
        self.diffusion = medium.get('diffusion', .65)
        self.rgba = bytearray(4*self.w*self.h)
        self.water = bytearray(self.w*self.h)
        self.age = array('Q', [0]) * (self.w*self.h)
        self.bounds = {}

    def moisture(self, i, n):
        return self.water[i] / 255 * (1-self.drying)**(n-self.age[i])

    def touch(self, y, left, right):
        x0,x1 = self.bounds.get(y, (self.w,0))
        self.bounds[y] = min(left,x0), max(right,x1)

    def deposit(self, s, n, control):
        # Sample all dabs before the first deposit so fresh paint never feeds
        # back as its own pigment source. Store taps compactly, even on long paths.
        w,h = self.w,self.h
        layer = self.rgba
        tilt = s.get('tilt', 0)
        angle = math.radians(s.get('rotation', 0))
        c,d = math.cos(angle), math.sin(angle)
        width = s['width']
        water = s.get('water', .7)
        pickup = s.get('pickup', .38)
        load = s.get('load', 1)
        charge = load
        colour = list(bytes.fromhex(s['color']))
        dirty = {}
        taps = array('f')
        for (cx,cy,pressure,_),_ in stamps(s['path'], width, tilt):
            control()
            radius = max(.55, pressure*width/2)
            # A few taps across the nib give broad strokes a larger pickup area.
            mass, sample = 0., [0.,0.,0.]
            for offset in (-.65, 0, .65):
                x,y = round(cx+c*radius*offset), round(cy+d*radius*offset)
                if not (0 <= x < w and 0 <= y < h):
                    continue
                i = y*w+x
                if not self.water[i]:
                    continue
                weight = self.moisture(i,n) * layer[4*i+3]/255
                mass += weight
                for k in range(3):
                    sample[k] += weight * layer[4*i+k]
            taps.extend((mass,*sample))
        dabs = stamps(s['path'], width, tilt)
        for dab, ((cx,cy,pressure,flow),distance) in enumerate(dabs):
            control()
            radius = max(.55, pressure*width/2)
            minor = max(.55, radius*(1-.83*tilt))
            mass = taps[4*dab]
            if mass:
                take = pickup*mass/3
                for k in range(3):
                    # Three-channel density approximation, no spectral lookup tables.
                    colour[k] = (colour[k]+1)**(1-take)*(taps[4*dab+1+k]/mass+1)**take-1
                charge += (1-charge)*take
            amount = flow*charge*pressure / (1+distance/(width*(5+14*water)))
            charge *= 1 - .025*(1-load)
            left = max(0, math.floor(cx-radius))
            right = min(w, math.ceil(cx+radius)+1)
            if right <= left:
                continue
            for y in range(max(0, math.floor(cy-radius)), min(h, math.ceil(cy+radius)+1)):
                for x in range(left, right):
                    i = y*w+x
                    if self.mask and not self.mask[i]:
                        continue
                    u = ((x-cx)*c+(y-cy)*d)/radius
                    v = ((y-cy)*c-(x-cx)*d)/minor
                    falloff = min(1, (1-u*u-v*v)*(4-2.5*water))
                    if falloff <= 0:
                        continue
                    tooth = 1 - self.grain*self.texture[i]/255
                    a = amount*falloff*tooth
                    if a < .5/255:
                        continue
                    at = i*4
                    retained = layer[at+3]/255*(1-a)
                    opacity = a+retained
                    for k in range(3):
                        layer[at+k] = round((retained*layer[at+k]+a*colour[k])/opacity)
                    layer[at+3] = round(255*opacity)
                    self.water[i] = round(255*max(self.moisture(i,n), water*tooth*falloff))
                    self.age[i] = n
                    x0,x1 = dirty.get(y, (w,0))
                    dirty[y] = min(x0,x),max(x1,x+1)
        for y,(left,right) in dirty.items():
            self.touch(y,left,right)
        if self.diffusion and dirty:
            self.spread(dirty,n,control)

    def spread(self, dirty, n, control):
        # One local diffusion step across each edge incident on deposited paint.
        # Alternate direction by stroke. Exchange equal fractions in both directions.
        rgba,w = self.rgba,self.w
        for y in sorted(dirty, reverse=bool(n%2)):
            control()
            left,right = dirty[y]
            for x in range(left,right):
                i = y*w+x
                if self.age[i] != n or not self.water[i]:
                    continue
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    xx,yy = x+dx,y+dy
                    if not (0 <= xx < w and 0 <= yy < self.h):
                        continue
                    j = yy*w+xx
                    if self.mask and not self.mask[j]:
                        continue
                    if j < i and self.age[j] == n:
                        continue
                    fraction = self.diffusion*self.water[i]/(255*5)
                    p,q = 4*i,4*j
                    a,b = rgba[p+3],rgba[q+3]
                    if not a and not b:
                        continue
                    # Bound water transport to this stroke. Neighbouring dry paint
                    # resists mixing, whereas bare paper absorbs the fringe.
                    if b:
                        fraction *= self.moisture(j,n)
                    if not fraction:
                        continue
                    outward = a*fraction
                    inward = b*fraction
                    aa,bb = a-outward+inward, b-inward+outward
                    for k in range(3):
                        ca,cb = rgba[p+k],rgba[q+k]
                        rgba[p+k] = round((ca*(a-outward)+cb*inward)/aa)
                        rgba[q+k] = round((cb*(b-inward)+ca*outward)/bb)
                    rgba[p+3],rgba[q+3] = round(aa),round(bb)
                    self.touch(yy,xx,xx+1)

    def composite(self, canvas):
        for y,(left,right) in self.bounds.items():
            for i in range(y*self.w+left,y*self.w+right):
                a = self.rgba[4*i+3]
                if a:
                    for k in range(3):
                        canvas[3*i+k] = (self.rgba[4*i+k]*a+canvas[3*i+k]*(255-a)+127)//255
        return canvas


def wet_paint(root, plan, strokes, report, record, start, texture, control):
    w,h = plan['canvas']
    paper = bytes.fromhex(plan['wet'].get('paper', 'f3e8d4'))
    canvas = bytearray(paper)*(w*h)
    mask = selection_bytes(plan['selection'],w,h) if 'selection' in plan else None
    report.update(method='local-wet-pigment', downgrades=['RGB density approximation','flat paper'])
    if 'brushes' in plan:
        report['downgrades'].append('MyPaint v3 subset: radius and opacity pressure curves, static '
                                    'ellipse, hardness and smudge. Zenny spacing, pigment and paper.')
    record('progress.json',report)
    n = 0
    try:
        with OutputLayers(root,w,h,canvas) as project, (root/'journal.jsonl').open('x') as log:
            def seal():
                if sheet.bounds:
                    project.store(layer, raster(w,h,sheet.rgba,4))
                    sheet.composite(canvas)
            layer = None
            for stroke in strokes:
                control()
                if layer != stroke['layer']:
                    if layer is not None:
                        seal()
                    layer = stroke['layer']
                    sheet = Wash(plan, texture, mask)
                sheet.deposit(stroke,n+1,control)
                n += 1
                report['strokes'] = n
                log.write(json.dumps(stroke)+'\n')
                if n%plan['batch']==0 or n==len(strokes):
                    log.flush()
                    file='step-%04d.png'%n
                    preview = progress_raster(w,h,canvas,sheet)
                    with (root/file).open('xb') as f:
                        f.write(preview)
                    report.update(strokes=n,checkpoint=n,preview=file,status='RUNNING',
                                  sha256=hashlib.sha256(preview).hexdigest(),
                                  elapsedMs=int(1000*(time.monotonic()-start)))
                    record('progress.json',report)
            seal()
            if (root/'cancel').exists():
                raise InterruptedError()
            control()
            require(len(project.stack)>1, 'no wet paint')
            if mask:
                require(all(ok or canvas[i*3:i*3+3] == paper for i,ok in enumerate(mask)),
                        'projection changed outside selection')
                report['outsideSelectionChanged'] = 0
            preview = raster(w,h,canvas,3)
            project.finish(canvas,preview)
    except InterruptedError:
        record('done.json',dict(status='CANCELLED',strokes=n))
        return
    with (root/'final.png').open('xb') as f:
        f.write(preview)
    project.publish(report)
    report.pop('phase',None)
    report.update(status='EXPORTED',png=hashlib.sha256(preview).hexdigest(),
                  journal=hash_file(root/'journal.jsonl'))
    report.update(elapsedMs=int(1000*(time.monotonic()-start)))
    record('done.json',report)


if __name__=='__main__':
    simulate(Path(sys.argv[-1]))
