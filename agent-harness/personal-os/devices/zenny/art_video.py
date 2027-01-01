"""Encode a verified Blender image sequence. Preserve the source and all previous deliveries.

Python: art_video.py JOB OUTPUT.mp4 FFMPEG FFPROBE [SOUND.wav]
Blender: -b --factory-startup --disable-autoexec -P art_video.py -- JOB
"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(path):
    require(path.is_file() and not path.is_symlink(), 'Expected a regular file')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def sequence(root):
    require(not root.is_symlink() and not (root/'frames').is_symlink(), 'Expected local directories')
    report=json.loads((root/'done.json').read_bytes())
    plan=json.loads((root/'plan.json').read_bytes())
    require(report['backend']==plan['backend']=='BLENDER_NATIVE' and report['status']=='EXPORTED'
            and digest(root/'plan.json')==report['plan'], 'Check job and intent')
    seconds=plan['seconds']
    require(seconds>0, 'No animation')
    count=round(seconds*plan['fps']) if 'fps' in plan else 80
    fps=Fraction(str(plan['fps'])) if 'fps' in plan else count/Fraction(str(seconds))
    require(count>0 and fps>0 and report.get('frame')==count and len(report.get('frames',[]))==count,
            'Frame hashes required, retain legacy evidence separately')
    for i,expected in enumerate(report['frames'],1):
        path=root/'frames'/('%04d.png'%i)
        require(digest(path)==expected, 'Frame changed: '+path.name)
    return plan,count,fps.limit_denominator(1_000_000)


def deliver(root,out,ffmpeg,ffprobe,sound=None):
    plan,count,fps=sequence(root)
    require(out.suffix.lower()=='.mp4' and not out.exists() and not out.is_symlink(), 'Use a fresh MP4 path')
    args=[str(ffmpeg.resolve(strict=True)), '-nostdin','-v','error','-n','-framerate',str(fps),
          '-start_number','1','-i',str(root.resolve()/'frames'/'%04d.png')]
    source=None
    if sound:
        require(sound.suffix.lower()=='.wav','Expected WAV')
        source=digest(sound)
        args.extend(['-f','wav','-i',str(sound.resolve()),'-map','0:v:0','-map','1:a:0','-af','apad','-c:a','aac'])
    duration=float(count/fps)
    args.extend(['-t',str(duration),'-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264',
                 '-pix_fmt','yuv420p','-movflags','+faststart',str(out.resolve())])
    subprocess.run(args,check=True,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
    audit=subprocess.run([str(ffprobe.resolve(strict=True)),'-v','error','-count_frames','-show_streams',
                          '-of','json',str(out.resolve())],check=True,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
    streams=json.loads(audit.stdout)['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    width=plan['width']
    height=plan.get('height',round(width*.75))
    require(int(video['nb_read_frames'])==count and video['codec_name']=='h264'
            and video['width']==width+width%2 and video['height']==height+height%2
            and abs(float(video['duration'])-duration)<=.5/float(fps), 'Check video timing and dimensions')
    if sound:
        audio=next(s for s in streams if s['codec_type']=='audio')
        require(audio['codec_name']=='aac' and abs(float(audio['duration'])-duration)
                <=1024/int(audio['sample_rate'])+.001 and digest(sound)==source,'Check audio synchronization')
    return dict(output=str(out),sha256=digest(out),frames=count,fps=video['avg_frame_rate'],
                seconds=float(video['duration']),audio=bool(sound),audioSha256=source)


def sequencer(root):
    import bpy
    plan,count,fps=sequence(root)
    output=root/'motion.mp4'
    require(not output.exists() and not output.is_symlink(),'Existing delivery')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.frame_start,s.frame_end=1,count
    s.render.fps=max(1,round(fps))
    s.render.fps_base=s.render.fps/float(fps)
    s.render.resolution_x=plan['width']
    s.render.resolution_y=plan.get('height',round(plan['width']*.75))
    s.render.resolution_percentage=100
    s.view_settings.view_transform='Standard'
    ed=s.sequence_editor_create()
    strips=ed.strips if hasattr(ed,'strips') else ed.sequences
    strip=strips.new_image('Motion',str(root/'frames'/'0001.png'),1,1)
    for i in range(2,count+1):
        strip.elements.append('%04d.png'%i)
    strip.frame_final_duration=count
    s.render.filepath=str(output)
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
    require(output.is_file(),'Blender encode failed')


if __name__=='__main__':
    if 'bpy' in sys.modules:
        sequencer(Path(sys.argv[-1]))
    else:
        print(json.dumps(deliver(*map(Path,sys.argv[1:]))))
