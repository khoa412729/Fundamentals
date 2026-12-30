"""Optional Windows 1080p readback and CPU measurement. Requires Pillow."""
import ctypes
from ctypes import wintypes
from PIL import ImageDraw
def cpu(proc):
 values=[ctypes.c_uint64() for _ in range(4)]
 assert ctypes.windll.kernel32.GetProcessTimes(wintypes.HANDLE(int(proc._handle)),*[ctypes.byref(x) for x in values])
 return sum(x.value for x in values[2:])/10000
import subprocess as sp,sys,json,time,statistics,base64,io
from PIL import Image
from contextlib import ExitStack
with ExitStack() as stack:
 def start(*a):
  p=sp.Popen(a,stdin=sp.PIPE,stdout=sp.PIPE)
  stack.callback(p.wait)
  stack.callback(p.kill)
  return p
 f=start(sys.argv[2],"hd")
 mode=sys.argv[3]
 p=start(sys.argv[1],"watch",str(int(f.stdout.readline())),str(f.pid),"16",mode)
 total=0
 times=[]
 seq=0
 canvas=None
 for i in range(13):
  if i:
   t=time.perf_counter()
   f.stdin.write(("%d\n"%i).encode());f.stdin.flush()
   assert int(f.stdout.readline())==i
  line=p.stdout.readline()
  if i:times.append(round((time.perf_counter()-t)*1000,2))
  r=json.loads(line)
  assert r['type']=='frame' and (r['width'],r['height'])==(1920,1080),list(r)
  if not i:time.sleep(.5)
  else:total+=len(line)
  if r.get('png'):
   canvas=Image.open(io.BytesIO(base64.b64decode(r['png']))).convert('RGB')
  else:
   assert r['baseSeq']==seq
   for tile in r['tiles']:
    canvas.paste(Image.open(io.BytesIO(base64.b64decode(tile['png']))),(tile['x'],tile['y']))
  seq=r['seq']
  for x in (50,1901):
   rgb=(i,80,100) if x==(50 if i%2 else 1901) else (0,0,128)
   assert canvas.getpixel((x+18,1079))==rgb,(i,x,canvas.getpixel((x+18,1079)))
  expected=Image.new('RGB',canvas.size,(0,0,128))
  x=50 if i%2 else 1901
  ImageDraw.Draw(expected).rectangle((x,1061,x+18,1079),fill=(i,80,100))
  assert canvas.tobytes()==expected.tobytes()
 p.stdin.close()
 summary=json.loads(p.stdout.readline())
 assert p.wait()==0
 print(mode,times,statistics.median(times),total,round(cpu(p)),summary)
