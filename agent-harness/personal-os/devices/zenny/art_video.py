"""Encode an approved Blender image sequence using the bundled Blender video sequencer."""
from pathlib import Path
import sys
import bpy
import json
import hashlib

root=Path(sys.argv[-1])
report=json.loads((root/'done.json').read_text())
plan=json.loads((root/'plan.json').read_text())
assert report['backend']=='BLENDER_NATIVE' and report['status']=='EXPORTED' and report['frame']==80
assert hashlib.sha256((root/'plan.json').read_bytes()).hexdigest()==report['plan']
paths=[root/'frames'/('%04d.png'%i) for i in range(1,81)]
assert all(f.is_file() and not f.is_symlink() for f in paths)
assert [hashlib.sha256(f.read_bytes()).hexdigest() for f in paths]==report['frames']
assert not (root/'motion.mp4').exists()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.frame_start,s.frame_end=1,80
s.render.fps=max(1,round(80/plan['seconds']))
s.render.fps_base=s.render.fps*plan['seconds']/80
s.render.resolution_x=plan['width']
s.render.resolution_y=round(plan['width']*.75)
s.render.resolution_percentage=100
s.view_settings.view_transform='Standard'
ed=s.sequence_editor_create()
strips=ed.strips if hasattr(ed,'strips') else ed.sequences
strip=strips.new_image('Motion',str(paths[0]),1,1)
for path in paths[1:]:
    strip.elements.append(path.name)
strip.frame_final_duration=80
s.render.filepath=str(root/'motion.mp4')
if hasattr(s.render.image_settings,'media_type'):
    s.render.image_settings.media_type='VIDEO'
elif hasattr(s.render,'media_type'):
    s.render.media_type='VIDEO'
else:
    s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4'
s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
bpy.ops.render.render(animation=True)
assert (root/'motion.mp4').is_file()
