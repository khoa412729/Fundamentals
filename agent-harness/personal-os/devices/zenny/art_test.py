"""Pure plan tests plus CLI integration when given an EXE. Never control unrelated applications."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import art_plan

base = Path(__file__).resolve().parent
subprocess.run([sys.executable, "-B", base / "art_project_test.py"], check=True)
sample = json.loads((base/'studies/bristle.json').read_bytes())


def rejects(payload):
    try:
        art_plan.expand(payload)
    except (ValueError,KeyError,TypeError):
        return
    raise AssertionError('accepted malformed plan')


for name in ['01','02','03','04','05','06','07','08','bristle','brush','composite','krita_native','physical_paint']:
    raw=(base/'studies'/(name+'.json')).read_bytes()
    p,one=art_plan.expand(raw)
    assert one==art_plan.expand(raw)[1]
    if name=='03':
        assert len(one)==2990
    if name=='bristle':
        p['seed']+=1
        assert one!=art_plan.expand(json.dumps(p))[1]
for patch in [dict(seed=True),dict(space='screen'),dict(backend='MS_PAINT_NATIVE'),dict(batch=0),
              dict(canvas=[0,2]),dict(version=2),dict(ops=[]),dict(file='foo'),dict(ops=[{}])]:
    rejects(json.dumps({**sample,**patch}))
for patch in [dict(count=0),dict(op='exec'),dict(width=float('nan')),dict(box=[.6,.6,.7,.7]),
              dict(colors=['#123']),dict(layer='../'),dict(count=True),dict(path=[])]:
    p=copy.deepcopy(sample)
    p['ops'][0].update(patch)
    rejects(json.dumps(p))
rejects(json.dumps(sample).replace('"seed":','"seed":1,"seed":'))
rejects(b' '*262145)
p=copy.deepcopy(sample)
p['ops']=[dict(op='treeline',width=3,count=200,colors=['125b66'],layer='Forest')]
assert len(art_plan.expand(json.dumps(p))[1])==1800
assert art_plan.expand(json.dumps({**p,'through':100}))[1]==art_plan.expand(json.dumps(p))[1][:100]
rejects(json.dumps({**p,'through':1801}))
assert len(art_plan.expand(json.dumps({**p,'batch':1}))[1])==1800
# Former pilot envelopes crossed together: bytes, dimensions, operations,
# checkpoints, layers, logical strokes, path samples and points per path.
dense = dict(sample,canvas=[3840,2160],batch=20,ops=[
    dict(op='marks',layer='Pass '+str(i),colors=['369895'],width=349,
         paths=[[[0,0],[1,1]]]*19+[[[j/100,.4] for j in range(101)]])
    for i in range(300)])
encoded = json.dumps(dense)
assert len(encoded)>262144
_, stream = art_plan.stream_paint(encoded)
assert len(stream)==6000 and sum(len(mark['path']) for mark in stream)==41700
assert len(art_plan.expand(json.dumps(dict(sample,batch=5001,ops=[
    dict(sample['ops'][0],count=5001)])))[1]) == 5001
rejects(json.dumps(dict(sample,canvas=[2**31,1])))
out=[]
with tempfile.TemporaryDirectory() as tmp:
    for i in range(2):
        d=Path(tmp)/str(i)
        d.mkdir()
        (d/'plan.json').write_text(json.dumps(sample))
        code=(base/'art_plan.py').read_bytes()+b'\n'+(base/'art_physical.py').read_bytes()
        command=[sys.executable,'-I','-B','-S','-',str(d)]
        subprocess.run(command,input=code,check=True,timeout=20)
        out.append((d/'final.png').read_bytes())
        receipt=json.loads((d/'done.json').read_bytes())
        assert receipt['png']==hashlib.sha256(out[-1]).hexdigest() and receipt['strokes']==202
        assert subprocess.run(command,input=code,capture_output=True,timeout=20).returncode
    assert out[0]==out[1]
    if len(sys.argv)>1:
        exe=Path(sys.argv[1]).resolve()
        def cli(*args,fail=False):
            cmd=subprocess.run([exe,'art',*args],capture_output=True,timeout=15)
            assert bool(cmd.returncode)==fail,(args,cmd.stdout)
            return json.loads(cmd.stdout)
        assert not cli('doctor')['fallback']
        cli('paint-probe','0','0','0','0',fail=True)
        cli('status','../',fail=True)
        path=Path(tmp).resolve()/'sample.json'
        path.write_text(json.dumps(sample))
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        cli('plan',path,'0'*64,fail=True)
        wrong=path.with_suffix('.exe')
        wrong.write_bytes(path.read_bytes())
        cli('plan',wrong,digest,fail=True)
        job=cli('plan',path,digest)['job']
        assert cli('status',job)['status']=='PLANNED'
        cli('resume',job,fail=True)
        cli('export',job,fail=True)
        if cli('doctor')['PHYSICAL_PAINT']=='PIN_MATCH':
            assert cli('run',job)['status']=='EXPORTED'
            cli('run',job,fail=True)
            cli('replay',job,'203',fail=True)
            replay=cli('replay',job,'102')['job']
            assert replay!=job and cli('run',replay)['strokes']==102
            assert cli('detail',job,'1','2','12','16')['Width']==12
            cli('detail',job,'0','0','10000','2',fail=True)
            assert cli('compare',job,job,'0','0','1','1')['outside']==0
            assert cli('compare',job,replay,'0','0','480','300')['inside']>0
            assert cli('export',job)['png']==receipt['png']
        else:
            cli('run',job,fail=True)
print('PASS art schema, limits, seeds, reproducibility, private outputs and CLI when supplied')


if len(sys.argv)==2 and sys.platform=='win32':
    subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',base/'art_child_test.ps1',
                    str(Path(sys.argv[1]).resolve())],check=True)
