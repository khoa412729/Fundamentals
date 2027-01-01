# Embedded after art_plan.py, stdin only, isolated interpreter. Independent dry bristle model.
import hashlib
import os
import struct
import sys
import time
import zlib
from pathlib import Path


def simulate(root):
    raw = (root/'plan.json').read_bytes()
    p, strokes = expand(raw)
    require(p['backend'] == PHYSICAL, 'method')
    w,h = p['canvas']
    seed = random.Random(p['seed'])
    canvas = bytearray([240,231,209])*(w*h)
    texture = seed.randbytes(w*h)
    pigment = bytearray(w*h)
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
    with (root/'journal.jsonl').open('x') as log:
        for n,s in enumerate(strokes,1):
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
    report.update(png=save('final.png'), journal=hashlib.sha256((root/'journal.jsonl').read_bytes()).hexdigest(),
                  status='EXPORTED', coverage=round(1-pigment.count(0)/len(pigment),4))
    record('done.json',report)


if __name__=='__main__':
    simulate(Path(sys.argv[-1]))
