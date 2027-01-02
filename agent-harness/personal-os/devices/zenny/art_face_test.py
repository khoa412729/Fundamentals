"""Check face plans, HM08 edge flow and accessory motion in offline Blender."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import art_blender as art
from art_gesture_test import plan


class Face(unittest.TestCase):
    def test_tracks(self):
        self.assertTrue({'MouthClosed','MouthOpen','MouthWide','MouthRound','MouthPucker',
                         'LipBite','TongueUp','Blink','BlinkLeft','BlinkRight','LookLeft',
                         'LookRight','LookUp','LookDown'}<=art.FACE_TRACKS)
        for name in art.FACE_TRACKS:
            plan('game_engine',expressions={name:[[1,0],[2,1]]})
            for value in (-.1,1.01,True):
                with self.assertRaises(ValueError):
                    plan('game_engine',expressions={name:[[1,value]]})

    def test_speech(self):
        cues={'mouthCues':[{'start':0,'end':.2,'value':'A'}]}
        generated={'MouthClosed':[[1,1],[4,0]]}
        eyes={'Blink':[[1,0],[9,1]]}
        with patch.object(art,'speech_expressions',create=True,return_value=generated) as convert:
            p=plan('game_engine',speech=cues,expressions=eyes)
            convert.assert_called_once_with(cues,16,80)
            self.assertEqual(p['design']['expressions'],{**generated,**eyes})
            self.assertEqual(art.parse(json.dumps(p)),p)
            with self.assertRaisesRegex(ValueError,'both control MouthClosed'):
                plan('game_engine',speech=cues,expressions=generated)
            with self.assertRaisesRegex(ValueError,'both control JawOpen'):
                plan('game_engine',speech=cues,expressions={'JawOpen':[[1,1]]})
            with self.assertRaisesRegex(ValueError,'game speech'):
                plan(speech=cues)

    @unittest.skipUnless('bpy' in sys.modules,'requires offline Blender and MPFB')
    def test_landmarks(self):
        settings=art.bpy.context.preferences.edit
        before=settings.keyframe_new_interpolation_type
        tracks={name:[[1,0],[3,1],[5,0]] for name in sorted(art.FACE_TRACKS)}
        art.build(plan('game_engine',expressions=tracks,figure={}))
        self.assertEqual(settings.keyframe_new_interpolation_type,before)
        objects=art.bpy.context.scene.objects
        body=next(o for o in objects if o.get('studio_body'))
        loops=art.lip_loops(body.data)
        self.assertEqual(len(loops),11*38)
        upper=next(i for i,(depth,arc) in loops.items() if depth==5 and arc<-.999)
        def delta(obj,name,i=0):
            keys=obj.data.shape_keys
            return keys.key_blocks[name].data[i].co-keys.reference_key.data[i].co
        self.assertGreater(delta(body,'MouthOpen',upper).z-delta(body,'MouthOpen',493).z,.014)
        self.assertLess(delta(body,'MouthClosed',upper).z-delta(body,'MouthClosed',493).z,0)
        self.assertLess(delta(body,'MouthPucker',493).y,-.007)
        self.assertGreater(delta(objects['Tongue'],'TongueUp').z,.006)
        self.assertLess(delta(objects['Lower tooth'],'MouthOpen').z,-.012)
        self.assertGreater(delta(objects['Iris'],'LookLeft').x,.004)
        self.assertLess(delta(objects['Iris'],'LookRight').x,-.004)
        for obj in objects:
            if obj.name.startswith('Iris'):
                keys=obj.data.shape_keys.key_blocks
                self.assertNotEqual('BlinkLeft' in keys,'BlinkRight' in keys)
        self.assertEqual(art.inspect()['issues'],[])


if __name__=='__main__':
    if not unittest.main(argv=[sys.argv[0]],exit=False).result.wasSuccessful():
        raise RuntimeError('Face tests failed')
