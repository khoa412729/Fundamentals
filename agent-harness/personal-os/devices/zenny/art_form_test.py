"""Plain Python checks the plan vocabulary. Run under Blender for geometry and posing."""
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import art_blender as art


def study(name):
    return art.parse((HERE/'studies'/(name+'.json')).read_bytes())


class Plans(unittest.TestCase):
    def test_studies(self):
        for name in ('gantry','pilot','quay','alloy','arm','sentinel'):
            self.assertEqual(study(name)['assembly'],name)
        self.assertTrue(study('gantry_game')['design']['cage'])

    def test_malformed_design(self):
        for name,design in [('pilot',{'reach':[1,2,float('nan')]}),
                            ('gantry',{'poses':[[5,1,2,3],[4,1,2,3]]}),
                            ('gantry',{'ribs':True}),('pilot',{'direction':[0,0,0]}),
                            ('alloy',{'profile':[[1,1],[1,2]]}),('quay',{'cage':1}),
                            ('pilot',{'script':'text'}),('arm',{'reach':[0,1,2]})]:
            with self.subTest(name=name,design=design),self.assertRaises(ValueError):
                art.parse(json.dumps(dict(study(name),design=design)))

    def test_no_arbitrary_render_presets(self):
        p=dict(study('gantry'),seconds=7,samples=100,width=2560,lengths=[3.25,4.1])
        self.assertEqual(art.parse(json.dumps(p)),p)


@unittest.skipUnless('bpy' in sys.modules,'needs Blender')
class Forms(unittest.TestCase):
    def test_topology(self):
        for name in ('arm','sentinel','quay','alloy'):
            with self.subTest(name=name):
                art.build(study(name))
                self.assertEqual(art.inspect()['issues'],[])

    def test_skin_and_ik(self):
        art.build(study('pilot'))
        body=art.bpy.data.objects['Flight suit']
        self.assertTrue(all(abs(sum(w.weight for w in v.groups)-1)<.0001
                            for v in body.data.vertices))
        self.assertTrue(any(len(v.groups)>1 for v in body.data.vertices))
        rig=body.parent
        target=art.bpy.data.objects['Wrist target']
        arm=rig.pose.bones['forearm.L']
        for frame in (1,23,48,81):
            art.bpy.context.scene.frame_set(frame)
            self.assertLess((rig.matrix_world @ arm.tail-target.matrix_world.translation).length,.002)

    def test_pin_travel_and_loop(self):
        p=study('gantry')
        art.build(p)
        objects=art.bpy.data.objects
        tip=objects['Pendant']
        hoist=objects['Hoist']
        rams=[o for o in objects if o.name.startswith('Piston')]
        self.assertEqual(len(rams),2)
        start=tip.matrix_world.copy()
        max_travel=0
        for frame in range(1,82):
            art.bpy.context.scene.frame_set(frame)
            max_travel=max(max_travel,(start.translation-tip.matrix_world.translation).length)
            for ram in rams:
                expected=art.Vector((.16,ram.parent.location.y,p['lengths'][0]*.54))
                self.assertLess((ram.matrix_world @ art.Vector((0,0,1)) -
                                hoist.matrix_world @ expected).length,1e-5)
        self.assertGreater(max_travel,1)
        self.assertLess((start.translation-tip.matrix_world.translation).length,1e-5)
        self.assertLess(start.to_quaternion().rotation_difference(tip.matrix_world.to_quaternion()).angle,.001)


if __name__=='__main__':
    result=unittest.main(argv=[sys.argv[0]],exit=False)
    if not result.result.wasSuccessful():
        raise RuntimeError('Art Studio form checks failed')
