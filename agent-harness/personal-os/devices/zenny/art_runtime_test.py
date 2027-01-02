"""Run via Blender -b --factory-startup --disable-autoexec --offline-mode -P ... -- DIRECTORY."""
import bpy
import json
import sys
import time
from pathlib import Path

root = Path(sys.argv[-1])
root.mkdir(exist_ok=False)
project = root / 'probe.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.34)
obj = bpy.context.object
obj.name = 'Joint'
obj['revision'] = 1
vertices = len(obj.data.vertices)
bpy.ops.wm.save_as_mainfile(filepath=str(project))
bpy.ops.wm.read_factory_settings(use_empty=True)
assert not bpy.data.objects
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
assert bpy.data.objects['Joint']['revision'] == 1 and len(bpy.data.objects['Joint'].data.vertices) == vertices
report = dict(version=bpy.app.version_string, vertices=vertices, reopened=True, engines={})


def record():
    (root/'hardware.json').write_text(json.dumps(report))


record()
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'ONEAPI'
    prefs.refresh_devices()
    report['devices'] = [(d.type,d.name) for d in prefs.devices]
except Exception as exc:
    report['oneapi'] = type(exc).__name__
record()
scene = bpy.context.scene
bpy.ops.object.camera_add(location=(0,0,5))
scene.camera = bpy.context.object
bpy.ops.object.light_add(type='AREA',location=(-2,1,4))
bpy.context.object.data.energy = 450
scene.render.resolution_x, scene.render.resolution_y = 960,540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.cycles.samples = 4
import _cycles
scene.cycles.use_denoising = getattr(_cycles,'with_openimagedenoise',True)
report['denoising'] = scene.cycles.use_denoising
for name in ['CYCLES','BLENDER_EEVEE_NEXT' if bpy.app.version < (5,0,0) else 'BLENDER_EEVEE']:
    start = time.monotonic()
    try:
        scene.render.engine = name
        scene.render.filepath = str(root/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        report['engines'][name] = round(time.monotonic()-start,3)
    except Exception as exc:
        report['engines'][name] = str(exc)[:150]
    record()
