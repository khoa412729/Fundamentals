"""Test production adapters under their actual concatenation convention."""
import base64
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

HERE=Path(__file__).resolve().parent


class Production(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out=Path(temp.name)

    def embedded(self, modules, recipe, paths=None, fail=False):
        data=dict(recipe=recipe, inputs=paths or {}, folder=str(self.out), tools={})
        encoded=base64.b64encode(json.dumps(data).encode()).decode()
        code="__name__='studio'\nimport sys,sysconfig,base64,json\nsys.path.append(sysconfig.get_path('platlib'))\n"
        if "art_direction" in modules or "art_compare" in modules:
            import cv2
            code+=f"sys.path.append({str(Path(cv2.__file__).parent.parent)!r})\n"
        for name in modules+['art_production']:
            code+=(HERE/(name+'.py')).read_text(encoding='utf8')+'\n'
        code+=f"print(json.dumps(produce(json.loads(base64.b64decode('{encoded}')))))"
        run=subprocess.run([sys.executable,'-I','-B','-S','-X','utf8','-'],input=code.encode(),capture_output=True)
        self.assertEqual(bool(run.returncode),fail,run.stderr)
        return run.stderr if fail else json.loads(run.stdout)

    def test_actor_preflight(self):
        modules=['art_retarget','art_speech','art_blender']
        source=self.out/'actor.json'
        motion=dict(sha256='a'*64,contacts=[[1,73,'foot_r']])
        design=dict(rig='game_engine',retarget=motion,speech=dict(cues=[dict(start=.01,end=.16,ipa='m')]))
        plan=dict(version=1,backend='BLENDER_NATIVE',assembly='character',lengths=[1,1],
                  finish='jade',views=['hero'],width=320,engine='cycles',samples=2,
                  seconds=3,fps=24,exports=['glb'],design=design)
        def check(fail=False):
            source.write_text(json.dumps(plan),encoding='utf8')
            return self.embedded(modules,dict(operation='check_actor'),dict(plan=str(source)),fail)
        self.assertEqual(check(),dict(valid=True))
        motion['contacts'][0][1]=74
        self.assertIn(b'Retarget:',check(True))
        motion.pop('contacts')
        design['bones']={'head':[[1,0,0,0]]}
        self.assertIn(b'retarget supplies',check(True))
        design.pop('bones')
        design['expressions']={'MouthClosed':[[1,1]]}
        self.assertIn(b'both control',check(True))

    def test_route_preflight(self):
        settings=dict(relays=[[600,700]],mines=[])
        self.assertIn(b'out of reach',self.embedded(['art_play'],dict(operation='check_route',settings=settings),fail=True))
        self.assertFalse(list(self.out.iterdir()))

    def test_style_transfer(self):
        from art_production import vector_style
        library=self.out/'series.json'
        library.write_text(json.dumps(dict(operation="cut", booleans=['ignored'],
            inputs=dict(svg="not selected"),palette={"#FFFFFF":"#0C1012"},
            typography=dict(styles=dict(title=dict(size=24),foot=dict(size=14)),blocks=["old"]))))
        brief=dict(operation="vector",typography=dict(styles=dict(title=dict(size=32)),blocks=["new"]))
        actual=vector_style(brief,library)
        self.assertEqual(actual,dict(operation="vector",palette={"#FFFFFF":"#0C1012"},
                typography=dict(styles=dict(title=dict(size=32),foot=dict(size=14)),blocks=["new"])))
        self.assertNotIn('foot',brief['typography']['styles'])

    def test_archive_restore(self):
        src=self.out/'study.ora'
        src.write_bytes(b'project')
        pin=lambda p:dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        key='drafts/study.ora'
        saved=self.embedded(['art_archive'],dict(operation='archive',inputs={key:pin(src)}),{key:str(src)})
        package=self.out/saved['main']
        self.out=self.out/'another'
        self.out.mkdir()
        loaded=self.embedded(['art_archive'],dict(operation='restore',inputs=dict(archive=pin(package))),
                            dict(archive=str(package)))
        self.assertEqual(saved['archiveSha256'],loaded['archiveSha256'])
        self.assertEqual(src.read_bytes(),(self.out/'project'/key).read_bytes())

    def test_graph(self):
        result=self.embedded(['art_material'],dict(operation='material',mode='create',color='007885'))
        self.assertTrue((self.out/result['main']).is_file())
        self.assertFalse(result['rendered'])

    def test_tracks(self):
        source=self.out/'local.wav'
        with wave.open(str(source),'wb') as wav:
            wav.setparams((1,2,8000,0,'NONE',''))
            wav.writeframes(struct.pack('<hhhh',200,600,700,900)*2000)
        before=hashlib.sha256(source.read_bytes()).digest()
        cue={'file':'input.wav','in':.15,'out':.25,'offset':.2}
        result=self.embedded(['art_media','art_audacity'],dict(operation='mix',mix=dict(cues=[cue]*3)),
                             {'input.wav':str(source)})
        self.assertEqual([row['frames'] for row in result['tracks']],[800]*3)
        self.assertEqual(before,hashlib.sha256(source.read_bytes()).digest())

    def test_compare(self):
        try:
            import cv2
            from PIL import Image
        except ImportError:
            self.skipTest('OpenCV or Pillow unavailable')
        paths={}
        for key in ('view1','view2'):
            source=self.out/(key+'.png')
            Image.new('RGB',(60,48),'teal').save(source)
            paths[key]=str(source)
        result=self.embedded(['art_compare'],dict(operation='compare',protected=[2,3,24,27]),paths)
        self.assertEqual(result['protectedChanged'],{'view2':0})
        self.assertEqual(result['observationsSha256'],
            hashlib.sha256((self.out/'observations.json').read_bytes()).hexdigest())
        with Image.open(self.out/result['main']) as proof:
            proof.verify()

    def test_critique(self):
        try:
            import cv2
            from PIL import Image
        except ImportError:
            self.skipTest('OpenCV or Pillow unavailable')
        source=self.out/'one.png'
        Image.new('RGB',(100,100),'black').save(source)
        rec=dict(operation='compare',regions={'hero':[0,0,.5,1]},critique=dict(subject='hero',proofs=['deutan']))
        report=self.embedded(['art_critique','art_compare','art_flip'],rec,{'one':str(source)})
        self.assertEqual(report['critique']['one']['subject'],'hero')

    def test_flip(self):
        try:
            import cv2
            from PIL import Image
            import numpy as np
        except ImportError:
            self.skipTest('OpenCV or Pillow unavailable')
        from art_flip import flip_map
        a=np.zeros((48,64,3),np.uint8)
        a[9:31,15:45,1]=255
        b=np.roll(a,3,axis=1)
        # Means from NVlabs FLIP.h CPU LDR 6540b71 with linear RGB input.
        for ppd,mean in [(30,.0994551),(60,.151495),(90,.194523)]:
            measure=flip_map(ppd)
            self.assertAlmostEqual(float(measure(a,b).mean()),mean,places=5)
            self.assertFalse(measure(a,a).any())
        for value in (0,-1,True,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                flip_map(value)
        paths={}
        for key,data in (('a',a),('b',b)):
            paths[key]=str(self.out/(key+'.png'))
            Image.fromarray(data).save(paths[key])
        self.embedded(['art_compare','art_flip'],dict(operation='compare',flipPpd=60,
                      regions={'field':[0,0,1,1]}),paths)
        row=json.loads((self.out/'observations.json').read_text())['rows'][1]
        self.assertEqual(row['changes']['metric'],'FLIP')
        self.assertEqual(row['changes']['pixels'],132)
        self.assertAlmostEqual(row['regions']['field']['meanDifference'],.151495,places=4)

    def test_proofs(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest('OpenCV unavailable')
        paths={}
        for n in range(2):
            frame=np.zeros((64,96,3),np.uint8)
            cv2.circle(frame,(38+n*3,30),12,(250,180,70),-1)
            path=self.out/f'{n}.png'
            path.write_bytes(cv2.imencode('.png',frame)[1].tobytes())
            paths[str(n)]=str(path)
        result=self.embedded(['art_direction'],dict(operation='proofs',width=96,order=['0','1'],motion=True),paths)
        motion=result['measurements'][1]['flowFromPrevious']
        self.assertGreater(motion['magnitudePx'][1],1)
        self.assertEqual(len(motion['medianXY']),9)


if __name__=='__main__':
    unittest.main()
