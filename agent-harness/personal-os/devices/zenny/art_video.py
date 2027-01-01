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



def _seconds(value, name):
    import math
    require(type(value) in (int,float) and math.isfinite(value) and value>=0, 'Check '+name)
    return Fraction(str(value))


def _timeline(recipe,paths):
    fps=_seconds(recipe['fps'],'fps')
    require(fps>0,'Expected positive fps')
    fps=fps.limit_denominator(1_000_000)
    require(fps>0,'FPS not representable')
    size=(recipe['width'],recipe['height'])
    require(all(type(v) is int and v>0 and v%2==0 for v in size),'Use positive even H.264 dimensions')
    shots=recipe['shots']
    require(isinstance(shots,list) and shots,'Expected shots')
    end=0
    rows=[]
    for i,shot in enumerate(shots):
        require(isinstance(shot,dict) and set(shot)<={'input','duration','in','fade','crop','panTo','mirror'},
                'Check shot fields')
        require(type(shot.get('mirror',False)) is bool,'Expected boolean mirror')
        key=shot.get('input')
        require(isinstance(key,str) and key in paths and key!='sound','Missing shot input')
        source=paths[key]
        suffix=source.suffix.lower()
        require(suffix in ('.png','.mp4','.mov'), 'Use PNG, MP4 or MOV')
        start=_seconds(shot.get('in',0),'in')
        require(not start or suffix!='.png','A still starts at zero')
        frames=round(_seconds(shot['duration'],'duration')*fps)
        fade=round(_seconds(shot.get('fade',0),'fade')*fps)
        require(frames>0 and (not shot.get('fade') or fade>0),'Duration or fade shorter than one frame')
        require(fade<=frames and fade<=(rows[-1]['frames']-rows[-1]['fadeFrames'] if i else 0),
                'Dissolve exceeds adjacent material or overlaps another dissolve')
        crop=shot.get('crop',[0,0,1,1])
        require(type(crop) is list and len(crop)==4,'Expected crop [x,y,width,height]')
        pan=shot.get('panTo',crop[:2])
        require(type(pan) is list and len(pan)==2,'Expected panTo [x,y]')
        x,y,w,h,tx,ty=(_seconds(n,'crop') for n in crop+pan)
        require(w*h>0 and max(x,tx)+w<=1 and max(y,ty)+h<=1, 'Shot framing outside source')
        rows.append(dict(input=key, inSeconds=float(start), startFrame=end-fade, frames=frames,
                         fadeFrames=fade,crop=crop,panTo=pan,mirror=shot.get('mirror',False)))
        end+=frames-fade
    require(set(paths)-{'sound'}=={row['input'] for row in rows},'Unexpected input')
    delay=round(_seconds(recipe.get('audioOffset',0),'audioOffset')*48000)
    if 'sound' in paths:
        require(paths['sound'].suffix.lower()=='.wav' and delay<round(end*48000/fps),
                'Use WAV within timeline')
    else:
        require(not delay,'Missing WAV')
    return fps,size,rows,end,delay


def _shot_args(source,row,fps,size):
    # Force a local file demuxer. Do not let FFmpeg auto-detect playlists or image sequences.
    args=['-protocol_whitelist','file']
    if source.suffix.lower()=='.png':
        args+=['-framerate',str(fps),'-f','png_pipe']
        filters=['tpad=stop_mode=clone:stop='+str(row['frames'])]
    else:
        args+=['-ss','%.9f'%row['inSeconds'],'-f','mov','-enable_drefs','0']
        filters=['fps='+str(fps)]
    x,y,w,h=row['crop']
    tx,ty=row['panTo']
    span=max(1,row['frames']-1)
    # Only numeric, prevalidated normalized coordinates enter a filter.
    width,height=size
    filters+=[f'crop=iw*{w}:ih*{h}:iw*({x}+({tx}-{x})*n/{span}):ih*({y}+({ty}-{y})*n/{span}):exact=1',
              'scale=iw*sar:ih','setsar=1',
              f'scale={width}:{height}:force_original_aspect_ratio=decrease',
              f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2','setsar=1']
    if row['mirror']:
        filters.append('hflip')
    return args+['-i',str(source.resolve(strict=True)),'-map','0:v:0','-vf',','.join(filters),
                 '-frames:v',str(row['frames']),'-pix_fmt','rgb24','-f','rawvideo','pipe:1']


def _feed_shots(command,log,stream,paths,rows,fps,size):
    """Hold one reader, or the outgoing and incoming pair during a dissolve."""
    readers=[]
    frame_bytes=size[0]*size[1]*3

    def take(reader):
        frame=reader.stdout.read(frame_bytes)
        require(len(frame)==frame_bytes,'Short or unreadable shot. Check cut.log and trim range.')
        return frame

    def retire():
        reader=readers.pop(0)
        reader.stdout.close()
        require(reader.wait()==0,'Shot decode failed. Check cut.log.')

    try:
        for index,row in enumerate(rows):
            args=_shot_args(paths[row['input']],row,fps,size)
            readers.append(subprocess.Popen(command+args,stdin=subprocess.DEVNULL,
                                            stdout=subprocess.PIPE,stderr=log))
            fade=row['fadeFrames']
            if fade:
                from PIL import Image
                for j in range(fade):
                    a=Image.frombytes('RGB',size,take(readers[0]))
                    b=Image.frombytes('RGB',size,take(readers[1]))
                    stream.write(Image.blend(a,b,(j+1)/(fade+1)).tobytes())
                retire()
            # Leave the tail in the decoder pipe until the incoming shot opens.
            outgoing=rows[index+1]["fadeFrames"] if index+1<len(rows) else 0
            for _ in range(row['frames']-fade-outgoing):
                stream.write(take(readers[0]))
            if not outgoing:
                retire()
    finally:
        for reader in readers:
            reader.stdout.close()
            if reader.poll() is None:
                reader.terminate()
            reader.wait()


def cut(ffmpeg,ffprobe,recipe,paths,out):
    """Edit pinned local clips at a common frame rate. Video and sound stay independent."""
    fps,size,rows,count,delay=_timeline(recipe,paths)
    output=out/'motion.mp4'
    require(not output.exists() and not output.is_symlink(),'Existing delivery')
    sources={k:digest(p) for k,p in paths.items()}
    command=[str(Path(ffmpeg).resolve(strict=True)),'-nostdin','-v','error','-xerror','-n']
    args=['-f','rawvideo','-pixel_format','rgb24','-video_size','%dx%d'%size,
          '-framerate',str(fps),'-i','pipe:0']
    if 'sound' in paths:
        import wave
        with wave.open(str(paths['sound']),'rb') as wav:
            require(wav.getnframes()>0 and wav.readframes(1),'Expected nonempty PCM WAV')
        samples=round(count*48000/fps)
        args+=['-f','wav','-protocol_whitelist','file','-i',str(paths['sound'].resolve()),
               '-map','0:v:0','-map','1:a:0','-af',f'aresample=48000,adelay={delay}S:all=1,'
               f'apad=whole_len={samples},atrim=end_sample={samples}','-c:a','aac']
    args+=['-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(output.resolve())]
    with (out/'cut.log').open('xb') as log:
        with subprocess.Popen(command+args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log) as encoder:
            try:
                _feed_shots(command,log,encoder.stdin,paths,rows,fps,size)
                encoder.stdin.close()
            except Exception:
                if encoder.poll() is None:
                    encoder.terminate()
                raise
            require(encoder.wait()==0,'Encoding failed. Check cut.log.')
    result=subprocess.run([str(Path(ffprobe).resolve(strict=True)),'-v','error','-count_frames',
                           '-show_streams','-of','json',str(output.resolve())],
                          check=True,stdin=subprocess.DEVNULL,capture_output=True)
    require(not result.stderr,'Decoder reported an error')
    streams=json.loads(result.stdout)['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    seconds=float(count/fps)
    require(video['codec_name']=='h264' and (video['width'],video['height'])==size and
            int(video['nb_read_frames'])==count and abs(float(video['duration'])-seconds)<.5/float(fps)
            and abs(float(Fraction(video['avg_frame_rate'])/fps)-1)<1e-5,'Check picture delivery')
    audio=[s for s in streams if s['codec_type']=='audio']
    require(len(audio)==int('sound' in paths),'Check audio streams')
    if audio:
        a=audio[0]
        require(a['codec_name']=='aac' and int(a['nb_read_frames'])>0 and int(a['sample_rate'])==48000
                and abs(float(a['duration'])-seconds)<=1024/48000+.001,'Check soundtrack timing')
    require(all(digest(paths[k])==v for k,v in sources.items()),'Input changed during edit')
    return dict(main=output.name,video=dict(sha256=digest(output),frames=count,fps=video['avg_frame_rate'],
                seconds=float(video['duration']),audio=bool(audio),audioDelaySamples=delay,
                shots=rows,sources=sources))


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
