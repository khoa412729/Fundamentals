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


def simulate(root):
    raw = (root/'plan.json').read_bytes()
    p, strokes = expand(raw)
    require(p['backend'] == PHYSICAL, 'method')
    w,h = p['canvas']
    seed = random.Random(p['seed'])
    texture = seed.randbytes(w*h)
    start = time.monotonic()

    def record(name,data):
        temp = root/'state.part'
        with temp.open('x') as f:
            json.dump(data,f)
        os.replace(temp,root/name)

    def save(name):
        def chunk(tag,data):
            return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
        data = b''.join(b'\0'+canvas[i:i+3*w] for i in range(0,len(canvas),3*w))
        png = (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))
               +chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b''))
        with (root/name).open('xb') as f:
            f.write(png)
        return hashlib.sha256(png).hexdigest()

    report = dict(version=1, backend=PHYSICAL,method='local-dry-bristle',job=root.name,
                  plan=hashlib.sha256(raw).hexdigest(), canvas=p['canvas'],total=len(strokes),
                  downgrades=['flat paint surface','no wet diffusion'])
    if 'wet' in p:
        return wet_paint(root, p, strokes, report, record, start, texture)
    canvas = bytearray([240,231,209])*(w*h)
    pigment = bytearray(w*h)
    with OutputLayers(root,w,h,canvas) as project, (root/'journal.jsonl').open('x') as log:
        layer = None
        for n,s in enumerate(strokes,1):
            if layer != s['layer']:
                if layer is not None:
                    project.dry(layer,base,canvas,coverage)
                layer,base,coverage = s['layer'],canvas.copy(),bytearray(w*h)
            while (root/'pause').exists() and not (root/'cancel').exists():
                time.sleep(.1)
            if (root/'cancel').exists():
                record('done.json',dict(status='CANCELLED',strokes=n-1))
                return
            rgb = bytes.fromhex(s['color'])
            width=s['width']
            hairs=[(i/max(1,int(width*1.45))-.5,seed.uniform(.55,1)) for i in range(int(width*1.45)+1)]
            distance=0
            for a,b in zip(s['path'],s['path'][1:]):
                dx,dy=b[0]-a[0],b[1]-a[1]
                length=max(.001,math.hypot(dx,dy))
                steps=math.ceil(length)
                for step in range(steps+1):
                    t=step/steps
                    force=a[2]+(b[2]-a[2])*t
                    flow=(a[3]+(b[3]-a[3])*t)/(1+(distance+step)/(180+12*width))
                    for offset,load in hairs:
                        r=offset*width*force/length
                        x=round(a[0]+dx*t-dy*r)
                        y=round(a[1]+dy*t+dx*r)
                        if not (0<=x<w and 0<=y<h):
                            continue
                        i=x+y*w
                        alpha=flow*load*(.55+.45*texture[i]/255)*force
                        coverage[i]+=round((255-coverage[i])*alpha)
                        pigment[i]=min(255,pigment[i]+int(alpha*100))
                        for channel,value in enumerate(rgb):
                            k=3*i+channel
                            canvas[k]+=round((value-canvas[k])*alpha)
                distance+=length
            log.write(json.dumps(s)+'\n')
            if n%p['batch']==0 or n==len(strokes):
                log.flush()
                file='step-%04d.png'%n
                report.update(strokes=n,checkpoint=n,preview=file,sha256=save(file),status='RUNNING',
                              elapsedMs=int(1000*(time.monotonic()-start)))
                record('progress.json',report)
        require(max(pigment)>0,'no paint')
        project.dry(layer,base,canvas,coverage)
        project.finish(canvas,(root/file).read_bytes())
    if (root/'cancel').exists():
        record('done.json',dict(status='CANCELLED',strokes=n))
        return
    project.publish(report)
    report.update(png=save('final.png'), journal=hashlib.sha256((root/'journal.jsonl').read_bytes()).hexdigest(),
                  status='EXPORTED', coverage=round(1-pigment.count(0)/len(pigment),4))
    record('done.json',report)


# Wet mode runs in the same isolated standard-library interpreter as dry mode.
# It uses straight RGBA for export and exchanges premultiplied colour at wet edges.


def raster(width, height, pixels, channels):
    def chunk(tag, data):
        return struct.pack('>I', len(data))+tag+data+struct.pack('>I', zlib.crc32(tag+data))
    stride = width * channels
    rows = b''.join(b'\0'+pixels[i:i+stride] for i in range(0, len(pixels), stride))
    header = struct.pack('>IIBBBBB', width, height, 8, 6 if channels == 4 else 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', header)+chunk(b'IDAT', zlib.compress(rows))+chunk(b'IEND', b'')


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
                      ora=hashlib.sha256(ora.read_bytes()).hexdigest())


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
        self.age = array('H', [0]) * (self.w*self.h)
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


def wet_paint(root, plan, strokes, report, record, start, texture):
    w,h = plan['canvas']
    paper = bytes.fromhex(plan['wet'].get('paper', 'f3e8d4'))
    canvas = bytearray(paper)*(w*h)
    mask = selection_bytes(plan['selection'],w,h) if 'selection' in plan else None
    report.update(method='local-wet-pigment', downgrades=['RGB density approximation','flat paper'])
    next_poll = start
    def control():
        nonlocal next_poll
        now = time.monotonic()
        if now < next_poll:
            return
        next_poll = now + .05
        while (root/'pause').exists() and not (root/'cancel').exists():
            time.sleep(.1)
        if (root/'cancel').exists():
            raise InterruptedError()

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
                log.write(json.dumps(stroke)+'\n')
                if n%plan['batch']==0 or n==len(strokes):
                    log.flush()
                    file='step-%04d.png'%n
                    preview = raster(w,h,sheet.composite(canvas.copy()),3)
                    with (root/file).open('xb') as f:
                        f.write(preview)
                    report.update(strokes=n,checkpoint=n,preview=file,status='RUNNING',
                                  sha256=hashlib.sha256(preview).hexdigest(),
                                  elapsedMs=int(1000*(time.monotonic()-start)))
                    record('progress.json',report)
            seal()
            next_poll = start
            control()
            require(len(project.stack)>1, 'no wet paint')
            if mask:
                require(all(ok or canvas[i*3:i*3+3] == paper for i,ok in enumerate(mask)),
                        'projection changed outside selection')
                report['outsideSelectionChanged'] = 0
            project.finish(canvas,preview)
    except InterruptedError:
        record('done.json',dict(status='CANCELLED',strokes=n))
        return
    with (root/'final.png').open('xb') as f:
        f.write(preview)
    project.publish(report)
    report.update(status='EXPORTED',png=hashlib.sha256(preview).hexdigest(),
                  journal=hashlib.sha256((root/'journal.jsonl').read_bytes()).hexdigest())
    record('done.json',report)


if __name__=='__main__':
    simulate(Path(sys.argv[-1]))
