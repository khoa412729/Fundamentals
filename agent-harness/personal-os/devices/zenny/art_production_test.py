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
        if "art_direction" in modules:
            import cv2
            code+=f"sys.path.append({str(Path(cv2.__file__).parent.parent)!r})\n"
        for name in modules+['art_production']:
            code+=(HERE/(name+'.py')).read_text(encoding='utf8')+'\n'
        code+=f"print(json.dumps(produce(json.loads(base64.b64decode('{encoded}')))))"
        run=subprocess.run([sys.executable,'-I','-B','-S','-X','utf8','-'],input=code.encode(),capture_output=True)
        self.assertEqual(bool(run.returncode),fail,run.stderr)
        return run.stderr if fail else json.loads(run.stdout)

    def test_route_preflight(self):
        settings=dict(relays=[[600,700]],mines=[])
        self.assertIn(b'out of reach',self.embedded(['art_play'],dict(operation='check_route',settings=settings),fail=True))
        self.assertFalse(list(self.out.iterdir()))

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
