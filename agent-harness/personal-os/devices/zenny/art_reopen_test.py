"""Read a known B03 project in a second isolated Blender invocation, edit only the enamel."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view

source, expected, directory = sys.argv[-3:]
root = Path(directory)
root.mkdir(exist_ok=False)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reopen(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    return scene


def witness():
    objects = {}
    for obj in bpy.data.collections['Mechanism'].objects:
        objects[obj.name] = [obj.parent.name if obj.parent else None, list(obj.location),
                             list(obj.rotation_euler),list(obj.scale),
                             [list(v.co) for v in obj.data.vertices] if obj.type=='MESH' else [],
                             [m.name for m in obj.material_slots]]
    return hashlib.sha256(json.dumps(objects,sort_keys=True).encode()).hexdigest()


assert digest(source)==expected
scene=reopen(source)
before=witness()
assert bpy.data.objects['Elbow'].parent.name=='Shoulder'
assert bpy.data.objects['Wrist'].parent.name=='Elbow'
mins=[1,1,999]
maxs=[0,0,-999]
previous=None
largest=0
for frame in range(1,81):
    scene.frame_set(frame)
    angles = [bpy.data.objects[j].rotation_euler.y for j in ['Shoulder','Elbow','Wrist']]
    if previous:
        largest=max(largest, max(abs(x-y) for x,y in zip(previous,angles)))
    previous=angles
    for obj in bpy.data.collections['Mechanism'].objects:
        if obj.type!='MESH' or obj.hide_render:
            continue
        for p in obj.bound_box:
            from mathutils import Vector
            pt = world_to_camera_view(scene,scene.camera,obj.matrix_world @ Vector(p))
            for i,k in enumerate(pt):
                mins[i],maxs[i]=min(mins[i],k),max(maxs[i],k)
scene.frame_set(1)
def color():
    return bpy.data.materials['Enamel'].node_tree.nodes.get('Principled BSDF').inputs['Base Color']
old = list(color().default_value)
color().default_value=(.7,.05,.015,1.)
changed=root/'oxide.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(changed))
scene=reopen(changed)
assert before==witness() and list(color().default_value)!=old and digest(source)==expected
scene.render.filepath=str(root/'oxide.png')
bpy.ops.render.render(write_still=True)
(root/'result.json').write_text(json.dumps(dict(geometry=before,source=expected,output=digest(changed),
    minimum=mins,maximum=maxs,maxDegreesPerFrame=math.degrees(largest),
    inFrame=min(mins)>0 and max(maxs[:2])<1)))
