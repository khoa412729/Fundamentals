"""Plain Python checks the plan vocabulary. Run under Blender for geometry and posing."""
import json
import math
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
        self.assertEqual(study('courier')['assembly'],'pilot')
        self.assertEqual(study('damper')['assembly'],'gantry')

    def test_malformed_design(self):
        for name,design in [('pilot',{'reach':[1,2,float('nan')]}),
                            ('gantry',{'poses':[[5,1,2,3],[4,1,2,3]]}),
                            ('pilot',{'acting':[[1,0,0,0,1.1,0,0,1]]}),
                            ('pilot',{'gesture':[[1,0,0,1,-.1,0,0]]}),
                            ('pilot',{'wrist':[[1,2,3,4],[1,4,5,6]]}),
                            ('pilot',{'uniform':'script'}),('pilot',{'stance':0}),
                            ('pilot',{'hair':[]}),('pilot',{'compute':'unknown'}),
                            ('gantry',{'pendulum':[1,0]}),('gantry',{'pendulum':[-1,.4]}),
                            ('gantry',{'ribs':True}),('pilot',{'direction':[0,0,0]}),
                            ('alloy',{'profile':[[1,1],[1,2]]}),('quay',{'cage':1}),
                            ('pilot',{'script':'text'}),('arm',{'reach':[0,1,2]})]:
            with self.subTest(name=name,design=design),self.assertRaises(ValueError):
                art.parse(json.dumps(dict(study(name),design=design)))

    def test_pendulum(self):
        # Constant position induces no swing. A sinusoid has an analytic gain.
        self.assertLess(max(map(abs,art.load_swing([3.]*80,5,.8,.3))),1e-10)
        dt=5/80
        w=math.tau/5
        x=[math.cos(w*i*dt) for i in range(80)]
        response=art.load_swing(x,5,.8,.3)
        gain=-w*w/(9.81-.8*w*w+.6j*w*math.sqrt(.8*9.81))
        self.assertAlmostEqual(response[0],gain.real)
        self.assertAlmostEqual(response[20],-gain.imag)
        self.assertNotAlmostEqual(response[0],art.load_swing(x,4,.8,.3)[0])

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

    def test_courier_performance(self):
        p=study('courier')
        art.build(p)
        body=art.bpy.data.objects['Flight suit']
        self.assertFalse(art.inspect()['issues'])
        self.assertTrue(all(abs(sum(w.weight for w in v.groups)-1)<.0001 for v in body.data.vertices))
        rig=body.parent
        arm=rig.pose.bones['forearm.L']
        target=art.bpy.data.objects['Wrist target']
        scene=art.bpy.context.scene
        for frame,x,y,z,blend,*_ in p['design']['gesture']:
            scene.frame_set(frame)
            self.assertAlmostEqual(arm.constraints[0].influence,blend)
            if blend==1:
                self.assertLess((rig.matrix_world @ arm.tail-target.matrix_world.translation).length,.002)
            else:
                self.assertGreater((rig.matrix_world @ arm.tail-target.matrix_world.translation).length,.01)
        for frame,*xyz in p['design']['wrist']:
            scene.frame_set(frame)
            for angle,value in zip(rig.pose.bones['hand.L'].rotation_euler,xyz):
                self.assertAlmostEqual(angle,math.radians(value),places=5)
        for frame,_,_,_,smile,blink,brow,grip in p['design']['acting']:
            scene.frame_set(frame)
            keys=body.data.shape_keys.key_blocks
            for name,value in [('Smile',smile),('Blink',blink),('Brow raise',brow)]:
                self.assertAlmostEqual(keys[name].value,value,places=5)
                self.assertTrue(any((a.co-b.co).length>.0005 for a,b in zip(keys[name].data,keys[0].data)))
            self.assertAlmostEqual(rig.pose.bones['digit0.L'].rotation_euler.z,grip*1.24,places=5)
        # Explicit device request does not silently change to another GPU family.
        info=art.setup_render(dict(p,design={'compute':'oneapi'}),scene)
        if info['mode']=='oneapi':
            self.assertTrue(info['devices'])
        else:
            self.assertEqual(info,{'mode':'cpu','fallback':'oneAPI unavailable'})
            with self.assertRaisesRegex(ValueError,'no oneAPI device'):
                art.setup_render(dict(p,engine='oneapi'),scene)
        self.assertEqual(art.setup_render(p,scene)['mode'],'cpu')

    def test_pendulum_bake(self):
        art.build(study('damper'))
        pendant=art.bpy.data.objects['Pendant']
        values=[]
        for frame in range(1,82):
            art.bpy.context.scene.frame_set(frame)
            values.append(pendant.matrix_world.to_euler().y)
        self.assertAlmostEqual(values[0],values[-1],places=5)
        self.assertGreater(max(values)-min(values),.02)
        self.assertTrue(all(math.isfinite(x) for x in values))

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
