"""Local media handoffs. Use trusted inputs and installed applications."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import wave


def run(*args):
    return subprocess.run(args, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout


def movie(frames, destination, fps, sound=None):
    # Use a rational frame rate for the 80-frame studies. Keep partial outputs on failure.
    args = ['ffmpeg', '-v', 'error', '-nostdin', '-n', '-framerate', fps, '-start_number', '1',
            '-i', str(frames.resolve() / '%04d.png')]
    if sound:
        args.extend(['-i', str(sound.resolve()), '-af', 'apad', '-shortest', '-c:a', 'aac'])
    run(*args, '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(destination.resolve()))
    info = json.loads(run('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json',
                          str(destination.resolve())))
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    if int(video['nb_read_frames']) != len(list(frames.glob('[0-9][0-9][0-9][0-9].png'))):
        raise ValueError("Check frame gaps")
    if sound and not any(s['codec_type'] == 'audio' for s in info['streams']):
        raise ValueError("Missing audio stream")
    return {k: video[k] for k in ('width', 'height', 'avg_frame_rate', 'nb_read_frames')}


def aligned_tracks(folder, cues):
    """Write each cue at its offset for editors without LOF import."""
    entries = [(float(offset), path) for offset, path in cues]
    if not entries or not all(math.isfinite(t) for t, _ in entries):
        raise ValueError("Expected finite track offset")
    origin = min(0., min(t for t, _ in entries))
    folder.mkdir()
    for n, (seconds, path) in enumerate(entries):
        with wave.open(str(path), 'rb') as clip:
            size = clip.getsampwidth() * clip.getnchannels()
            remaining = clip.getnframes()
            lead = round((seconds - origin) * clip.getframerate())
            if not remaining or (lead + remaining) * size > 0xffffffff - 36:
                raise ValueError("Expected nonempty PCM that fits a RIFF WAV")
            silence = (b'\x80' if clip.getsampwidth() == 1 else b'\x00') * size
            with (folder / f'cue-{n}.wav').open('xb') as dest, wave.open(dest, 'wb') as out:
                out.setparams(clip.getparams())
                out.setnframes(lead + remaining)
                while lead:
                    count = min(lead, 65536)
                    out.writeframesraw(silence * count)
                    lead -= count
                while remaining:
                    data = clip.readframes(min(remaining, 65536))
                    if not data or len(data) % size:
                        raise ValueError("Incomplete PCM frames")
                    out.writeframesraw(data)
                    remaining -= len(data) // size
    return str(folder)


def tracks(folder, cues):
    folder.mkdir()
    with (folder / 'tracks.lof').open('x', encoding='ascii') as script:
        for n, (offset, path) in enumerate(cues):
            seconds = float(offset)
            if not math.isfinite(seconds):
                raise ValueError("Expected finite track offset")
            with wave.open(path, 'rb') as clip:
                if not clip.getnframes():
                    raise ValueError("Empty WAV")
            name = f'cue-{n}.wav'
            shutil.copyfile(path, folder / name)
            script.write(f'file "{name}" offset {seconds:.9f}\n')
    return str(folder / 'tracks.lof')


def vector(source, destination, width):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    data = run('inkscape', str(source.resolve()), '--export-type=png', '--export-filename=-',
               '--export-width=' + str(width))
    if not data.startswith(b'\x89PNG\r\n\x1a\n') or int.from_bytes(data[16:20], 'big') != width:
        raise ValueError("Unexpected Inkscape output")
    with destination.open('xb') as f:
        f.write(data)
    return str(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='kind', required=True)
    p = sub.add_parser('movie')
    p.add_argument('frames', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('fps')
    p.add_argument('--sound', type=Path)
    p = sub.add_parser('tracks')
    p.add_argument('folder', type=Path)
    p.add_argument('--aligned', action='store_true', help='Separate WAVs with leading silence instead of LOF')
    p.add_argument('--cue', nargs=2, action='append', required=True, metavar=('SECONDS', 'WAV'))
    p = sub.add_parser('vector')
    p.add_argument('svg', type=Path)
    p.add_argument('png', type=Path)
    p.add_argument('width', type=int)
    options = parser.parse_args()
    if options.kind == 'tracks':
        write = aligned_tracks if options.aligned else tracks
        print(write(options.folder, options.cue))
    elif options.kind == 'vector':
        print(vector(options.svg, options.png, options.width))
    else:
        print(json.dumps(movie(options.frames, options.output, options.fps, options.sound)))
