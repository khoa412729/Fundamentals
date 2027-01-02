"""Pose plan checks. Also run in offline Blender with a reviewed MPFB install."""
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import art_blender as art


def plan(rig='rigify.human',**design):
    return art.parse(json.dumps(dict(version=1,backend='BLENDER_NATIVE',assembly='character',
        lengths=[1,1],finish='jade',views=['hero'],width=400,engine='cycles',samples=2,
        seconds=0,exports=[],design=dict(rig=rig,**design))))


class Plans(unittest.TestCase):
    def test_expression_schema(self):
        plan('game_engine',expressions={'Smile':[[1,0],[20,.8],[81,0]]})
        for expressions in ({'Basis':[[1,1]]},{'Smile':[]},{'JawOpen':[[1,1.2]]},
                            {'Smile':[[1,True]]},{'BrowRaise':[[1,0],[1,1]]},{'Smile':[[82,0]]}):
            with self.subTest(expressions=expressions),self.assertRaises(ValueError):
                plan('game_engine',expressions=expressions)
        with self.assertRaises(ValueError):
            plan(expressions={'Smile':[[1,1]]})

    @unittest.skipUnless('bpy' in sys.modules,'requires offline Blender and MPFB')
    def test_game_export(self):
        import tempfile
        tracks={'Smile':[[1,0],[7,1],[11,0]],'BrowRaise':[[1,.3],[9,.8]]}
        p=plan('game_engine',expressions=tracks,figure={})
        root=art.build(p)
        scene=art.bpy.context.scene
        for o in art.bpy.data.collections['Mechanism'].objects:
            o.select_set(True)
        master=next(o for o in scene.objects if o.get('studio_body'))
        keys=list(master.data.shape_keys.key_blocks.keys())
        vertices=len(master.data.vertices)
        options=dict(export_animation_mode='SCENE',export_anim_scene_split_object=False,
                     export_anim_slide_to_zero=True)
        report={'actor':{}}
        scene.frame_end=12
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'actor.glb'
            art.export_expressions(scene,path,options,report,tracks)
            info=report['actor']['gameMorphs']
            self.assertTrue(info['animated'])
            self.assertEqual(info['targets'],sorted(tracks))
            self.assertLess(info['bodyVertices'],vertices)
            self.assertEqual(list(master.data.shape_keys.key_blocks.keys()),keys)
            self.assertTrue(master.select_get())
            self.assertNotIn('GameBody',scene.objects)
            data=art.glb_document(path)
            parents=art.game_topology(master.parent)
            self.assertEqual(info['joints'],len(parents))
            parents['head']='pelvis'
            with self.assertRaisesRegex(ValueError,'joint hierarchy'):
                art.check_game_glb(data,tracks,parents,info['bodyVertices'])

    def test_optional(self):
        self.assertEqual(plan()['design'],{'rig':'rigify.human'})
        plan('game_engine',figure={'hem':.73,'wind':.41,'gaze':[14,-3],'skin':'7C4332'})
        plan(figure={},targets={'torso':[[1,.08,0,.84]]},curl={'R':[[1,10,11,12,13,14]]})

    def test_incompatible(self):
        for invalid in [
            dict(figure={'texture':'file'}),dict(figure={'coat':42}),dict(figure={'brow':False}),
            dict(figure={'hem':.89}),dict(figure={'gaze':[1]}),dict(figure={'wind':float('inf')}),
            dict(point={'L':[[1,0,0,0,10]]}),dict(curl={'L':[[1,0,0,0,0]]}),
            dict(point={'R':[[1,1,0,0,0]]},bones={'hand_ik.R':[[1,0,0,0]]}),
            dict(curl={'L':[[1,0,0,0,0,0]]},bones={'f_index.02.L':[[1,0,0,0]]}),
            dict(targets={'head':[[1,0,0,0]]}),dict(targets={'torso':[[1,1,0,0],[1,1,0,1]]}),
            dict(targets={'torso':[[1,0,0,0]]},offsets={'torso':[[1,0,0,0]]}),
            dict(rig='game_engine',targets={'hand_ik.R':[[1,0,0,0]]})]:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                plan(**invalid)

    @unittest.skipUnless('bpy' in sys.modules,'requires offline Blender and MPFB')
    def test_pose(self):
        root=art.build(plan(figure={'wind':-.45,'hem':.71},
            targets={'hand_ik.L':[[1,.38,-.23,1.35],[18,.36,-.26,1.39]],'foot_ik.R':[[1,-.15,0,.069]]},
            point={'L':[[1,1,0,1,35]]},curl={'R':[[1,15,25,30,45,63]]}))
        self.assertEqual(art.inspect()['issues'],[])
        seam=art.bpy.data.objects['Placket'].data.vertices
        self.assertTrue(all(abs(v.co.x+.024)<.005 for v in seam))
        readings=json.loads(root['actor'])['ik']
        self.assertEqual([r['frame'] for r in readings],[1,18])
        for row in readings:
            self.assertLess(max(row['errorMetres'].values()),.001)
            self.assertEqual(len(row['lengthRatio']),8)
        rig=next(o for o in root.children if o.type=='ARMATURE')
        hand=rig.pose.bones['DEF-hand.L']
        self.assertGreater((hand.tail-hand.head).normalized().dot(art.Vector((1,0,1)).normalized()),.999)
        self.assertGreater(rig.pose.bones['f_pinky.02.R'].rotation_euler.x,.4)


if __name__=='__main__':
    if not unittest.main(argv=[sys.argv[0]],exit=False).result.wasSuccessful():
        raise RuntimeError('Gesture tests failed')
