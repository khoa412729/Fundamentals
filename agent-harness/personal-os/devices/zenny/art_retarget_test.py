"""Run with Python, or Blender --background --factory-startup --python-exit-code 1 -P art_retarget_test.py."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import art_retarget as rt


def package(folder, doc, data):
    path = Path(folder)/'motion.glb'
    chunk = json.dumps(dict(asset=dict(version='2.0'), buffers=[dict(byteLength=len(data))], **doc)).encode()
    chunk += b' ' * (-len(chunk)%4)
    blob = struct.pack('<4sIII4s', b'glTF', 2, 28+len(chunk)+len(data), len(chunk), b'JSON')
    blob += chunk + struct.pack('<I4s',len(data),b'BIN\0') + data
    path.write_bytes(blob)
    return path, hashlib.sha256(blob).hexdigest()


def fixture():
    nodes, coords, parents = [], {}, {}
    def add(name, parent, xyz):
        if parent:
            nodes[list(coords).index(parent)].setdefault('children',[]).append(len(nodes))
        coords[name] = xyz
        parents[name] = parent
        delta = [2*(x-y) for x,y in zip(xyz,coords.get(parent,(0,0,0)))]
        nodes.append(dict(name=name,translation=delta))
    add('pelvis',None,(0,0,1))
    add('helper','pelvis',(0,0,1.4))
    add('head','helper',(0,0,1.7))
    for side,sign in [('l',1),('r',-1)]:
        add('upperarm_'+side,'helper',(.2*sign,0,1.5))
        add('lowerarm_'+side,'upperarm_'+side,(.5*sign,0,1.5))
        add('hand_'+side,'lowerarm_'+side,(.8*sign,0,1.5))
        add('thigh_'+side,'pelvis',(.1*sign,0,1))
        add('calf_'+side,'thigh_'+side,(.1*sign,-.08,.55))
        add('foot_'+side,'calf_'+side,(.1*sign,0,.1))
    nodes[0]['name'] = 'mixamorig:Hips'
    nodes[3]['name'] = 'LeftUpperArm'
    doc = dict(nodes=nodes, skins=[dict(joints=list(range(len(nodes))))],
               accessors=[dict(bufferView=0,componentType=5126,count=2,type=t,byteOffset=o)
                          for t,o in [('SCALAR',0),('VEC3',4),('VEC4',16)]],
               bufferViews=[dict(buffer=0,byteLength=64,byteStride=32)],
               animations=[dict(samplers=[dict(input=0,output=j+1) for j in range(2)],
                                channels=[dict(sampler=j,target=dict(node=j,path=t))
                                          for j,t in enumerate(['translation','rotation'])])])
    data = struct.pack('<16f',0,0,0,2,0,0,0,1, 1,.4,0,2,0,0,math.sqrt(.5),math.sqrt(.5))
    return doc, data, coords, parents


class Retarget(unittest.TestCase):
    def test_options(self):
        base = dict(sha256='a'*64)
        rt.retarget_validate(dict(base,path=r'D:\Project\body.glb',contacts=[[1,61,'foot_l']]),60)
        for changes in [dict(path='../x.glb'),dict(sha256=''),dict(contacts=[[1,62,'foot_r']]),
                        dict(contacts=[[1,5,'foot_l'],[5,12,'foot_l']]),dict(clip=True),dict(skin=-1),
                        dict(map={'head':'a','pelvis':'a'}),dict(lock=1),dict(script='')]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                rt.retarget_validate(dict(base,**changes),60)

    def test_glb(self):
        doc, data, _, _ = fixture()
        with tempfile.TemporaryDirectory() as folder:
            path, digest = package(folder,doc,data)
            model, payload = rt._motion_payload(path,digest)
            self.assertEqual(bytes(payload),data)
            self.assertEqual(rt.preflight_motion(path,dict(sha256=digest)),dict(mapped=14,seconds=1.))
            self.assertEqual(model['nodes'],doc['nodes'])
            path.write_bytes(path.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'source changed'):
                rt._motion_payload(path,digest)
            with self.assertRaisesRegex(ValueError,'header'):
                rt._motion_payload(path,hashlib.sha256(path.read_bytes()).hexdigest())
            for uri in ('https://example.invalid/image.png','../tree','data:image/jpeg;base64,AAA'):
                with self.assertRaisesRegex(ValueError,'pack all'):
                    rt._motion_payload(*package(folder,dict(doc,images=[dict(uri=uri)]),data))

    def test_sampling(self):
        doc, data, _, _ = fixture()
        tracks, duration = rt._motion_tracks(doc,data,0,{0,1})
        self.assertEqual(duration,1)
        self.assertAlmostEqual(rt._motion_sample(tracks[0,'translation'],.5,False)[0],.2)
        t = ([0,1],[(1,),(2,)],'STEP')
        self.assertEqual(rt._motion_sample(t,.99,False),(1,))
        self.assertEqual(rt._motion_sample(t,1,False),(2,))
        curve = ([0,2],[(0,),(0,),(2,),(0,),(2,),(0,)],'CUBICSPLINE')
        self.assertEqual(rt._motion_sample(curve,1,False),(1.5,))
        for bad in (data[:-1],struct.pack('<f',float('nan'))+data[4:],data[:32]+data[:32]):
            with self.assertRaises(ValueError):
                rt._motion_tracks(doc,bad,0,{0,1})

    def test_aliases_and_hierarchy(self):
        doc, _, coords, parents = fixture()
        mapping = rt._motion_mapping(doc,{})
        self.assertEqual(mapping['upperarm_l'],3)
        bones = {}
        for name in coords:
            bones[name] = SimpleNamespace(parent=bones.get(parents[name]),name=name)
        rig = SimpleNamespace(data=SimpleNamespace(bones=bones))
        hierarchy, above = rt._motion_hierarchy(doc['nodes'],mapping,rig)
        self.assertEqual(above['upperarm_l'],'pelvis')
        self.assertEqual(hierarchy[3],1)
        doc['nodes'][1]['children'].append(0)
        with self.assertRaisesRegex(ValueError,'cycle'):
            rt._motion_hierarchy(doc['nodes'],mapping,rig)
        doc['nodes'][1]['name']='LeftUpperArm'
        with self.assertRaisesRegex(ValueError,'ambiguous'):
            rt._motion_mapping(doc,{})
        doc['nodes'][3]['name']='Custom'
        self.assertEqual(rt._motion_mapping(doc,dict(map={'upperarm_l':'Custom'})),mapping)

    @unittest.skipUnless('bpy' in sys.modules or importlib.util.find_spec('bpy'),'needs Blender')
    def test_pose(self):
        import bpy
        from mathutils import Vector
        doc, data, coords, parents = fixture()
        scene = bpy.context.scene
        scene.frame_end = 4
        arm = bpy.data.armatures.new('Test')
        rig = bpy.data.objects.new('Test',arm)
        scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        for i,(name,xyz) in enumerate(coords.items()):
            if name=='helper':
                continue
            bone = arm.edit_bones.new(name)
            bone.head = xyz
            bone.tail = Vector(xyz)+Vector((0,.1,0))
            bone.roll = i*.17
            if parents[name]:
                bone.parent = arm.edit_bones['pelvis' if parents[name]=='helper' else parents[name]]
        bpy.ops.object.mode_set(mode='OBJECT')
        with tempfile.TemporaryDirectory() as folder:
            path, digest = package(folder,doc,data)
            report = rt.retarget_body(rig,dict(sha256=digest),path)
            self.assertAlmostEqual(report['scale'],.5,places=5)
            scene.frame_set(5)
            hand = rig.pose.bones['hand_l'].head
            self.assertLess((hand-Vector((.4,.6,1.5))).length,1e-5)
            report = rt.retarget_body(rig,dict(sha256=digest,contacts=[[1,5,'foot_l']]),path)
            self.assertGreater(report['contacts'][0]['rawDriftMetres'],.19)
            self.assertLess(report['contacts'][0]['driftMetres'],1e-5)
        bpy.data.objects.remove(rig,do_unlink=True)


if __name__=='__main__':
    if not unittest.main(argv=[__file__],exit=False).result.wasSuccessful():
        raise RuntimeError('Retarget test failure')
