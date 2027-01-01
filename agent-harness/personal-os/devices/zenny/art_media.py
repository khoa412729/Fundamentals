"""Local media handoffs. Use trusted inputs and installed applications."""
import argparse
from contextlib import ExitStack
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import wave


def run(*args):
    return subprocess.run(args, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout


def movie(frames, destination, fps, sound=None):
    # Use a rational frame rate when assembling animation. Keep partial outputs on failure.
    args = ['ffmpeg', '-v', 'error', '-nostdin', '-n', '-framerate', fps, '-start_number', '1',
            '-i', str(frames.resolve() / '%04d.png')]
    if sound:
        args.extend(['-i', str(sound.resolve()), '-af', 'apad', '-shortest', '-c:a', 'aac'])
    run(*args, '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(destination.resolve()))
    info = json.loads(run('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json',
                          str(destination.resolve())))
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    if int(video['nb_read_frames']) != sum(p.stem.isdecimal() for p in frames.glob('*.png')):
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


def _number(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError('Expected a finite number')
    return value


def _cue(row, inputs):
    fields = {'file', 'offset', 'fade_in', 'fade_out', 'automation', 'in', 'out'}
    if not isinstance(row, dict) or row.keys() - fields:
        raise ValueError('Unexpected cue field')
    # File names are local to the selected input folder. Never interpret a filter graph.
    name = row.get('file')
    if (not isinstance(name, str) or not name.lower().endswith('.wav')
            or any(c in name for c in '/\\:') or (inputs / name).resolve().parent != inputs):
        raise ValueError('Expected a WAV filename in the inputs folder')
    with wave.open(str(inputs / name), 'rb') as src:
        channels, width, rate, count = src.getparams()[:4]
        if channels not in (1, 2) or width != 2 or not count or not rate:
            raise ValueError('Use mono or stereo PCM16 WAV')
    start = round(rate * _number(row.get('in', 0)))
    stop = round(rate * _number(row['out'])) if 'out' in row else count
    if not 0 <= start < stop <= count:
        raise ValueError('Trim outside source')
    keys = row.get('automation', [[0, 0, 0]])
    if not isinstance(keys, list) or not keys:
        raise ValueError('Missing automation points')
    points = []
    for key in keys:
        if not isinstance(key, list) or len(key) != 3:
            raise ValueError('Expected [seconds, gain_db, pan]')
        t, db, pan = map(_number, key)
        if t < 0 or (points and t <= points[-1][0]) or not -1 <= pan <= 1:
            raise ValueError('Check point order and pan')
        points.append([t, db, pan])
    fade_in, fade_out = [_number(row.get(k, 0)) for k in ('fade_in', 'fade_out')]
    if min(fade_in, fade_out) < 0:
        raise ValueError('Negative fade length')
    return dict(file=name, source_start=start, frames=stop-start, channels=channels, rate=rate, automation=points,
                offset=_number(row.get('offset', 0)), fade_in=fade_in, fade_out=fade_out)


def _samples(cue, inputs):
    """Yield left and right in signed 16-bit units, retaining floating-point headroom."""
    keys, rate = cue['automation'], cue['rate']
    attack, tail = cue['fade_in'] * rate, cue['fade_out'] * rate
    with wave.open(str(inputs / cue['file']), 'rb') as src:
        src.setpos(cue["source_start"])
        pos = index = 0
        while pos < cue['frames']:
            raw = src.readframes(min(8192, cue["frames"] - pos))
            if not raw:
                raise ValueError('Truncated WAV')
            for samples in struct.iter_unpack('<' + 'h' * cue['channels'], raw):
                t = pos / rate
                while index+1 < len(keys) and t >= keys[index+1][0]:
                    index += 1
                t0, db, pan = keys[index]
                if t > t0 and index+1 < len(keys):
                    t1, db1, pan1 = keys[index+1]
                    weight = (t - t0) / (t1 - t0)
                    db += (db1-db) * weight
                    pan += (pan1-pan) * weight
                gain = 10 ** (db / 20)
                if attack and pos < attack:
                    gain *= math.sin(math.pi * .5 * pos / attack)
                last = cue['frames'] - pos - 1
                if tail and last < tail:
                    gain *= math.sin(math.pi * .5 * last / tail)
                if len(samples) == 1:
                    angle = (pan+1)*math.pi/4
                    yield gain * samples[0] * math.cos(angle), gain * samples[0] * math.sin(angle)
                else:
                    yield gain * samples[0] * min(1, 1-pan), gain * samples[1] * min(1, 1+pan)
                pos += 1


def mix(recipe, inputs, out):
    """Render an editable stereo mix and time-aligned stems for Audacity in two passes."""
    data = json.loads(Path(recipe).read_text(encoding='utf-8-sig'))
    if (not isinstance(data, dict) or data.keys() - {'cues', 'ceiling_db'}
            or not isinstance(data.get('cues'), list) or not data['cues']):
        raise ValueError('Expected a nonempty cue list')
    ceiling = _number(data.get('ceiling_db', -1))
    if ceiling > 0:
        raise ValueError('PCM ceiling cannot exceed 0 dBFS')
    out = Path(out)
    inputs = Path(inputs).resolve()
    cues = [_cue(row, inputs) for row in data['cues']]
    rate = cues[0]['rate']
    if any(c['rate'] != rate for c in cues):
        raise ValueError('Resample inputs to a common rate first')
    origin = min(0, min(c['offset'] for c in cues))
    for i, cue in enumerate(cues):
        cue.update(start=round((cue['offset']-origin) * rate), stem=f'stems/cue-{i}.wav')
    total = max(c['start'] + c['frames'] for c in cues)
    if total * 4 > 0xffffffff - 36:
        raise ValueError('Result exceeds the RIFF size field')
    peaks = [0.] * (len(cues) + 1)
    overs = 0
    files = [c['stem'] for c in cues] + ['mix.wav']
    for render in [False, True]:
        with ExitStack() as stack:
            readers = [_samples(c, inputs) for c in cues]
            for reader in readers:
                stack.callback(reader.close)
            if render:
                # Use one attenuation across stems and sum, including destructive interference.
                limit = 32767 * 10 ** (ceiling / 20)
                gain = min(1., limit / max(peaks)) if max(peaks) else 1.
                out.mkdir()
                (out / 'stems').mkdir()
                writers = [stack.enter_context(wave.open(stack.enter_context((out / f).open('xb')), 'wb'))
                           for f in files]
                for writer in writers:
                    writer.setparams((2, 2, rate, total, 'NONE', 'PCM'))
            for start in range(0, total, 8192):
                n = min(8192, total-start)
                summed = [0.] * (2*n)
                for i, cue in enumerate(cues):
                    block = [0.] * (2*n)
                    for frame in range(max(start, cue['start']),
                                       min(start+n, cue['start'] + cue['frames'])):
                        left, right = next(readers[i])
                        j = 2 * (frame - start)
                        block[j], block[j+1] = left, right
                        summed[j] += left
                        summed[j+1] += right
                    if render:
                        writers[i].writeframesraw(struct.pack(f'<{2*n}h', *(round(v*gain) for v in block)))
                    else:
                        peaks[i] = max(peaks[i], max(map(abs, block)))
                if render:
                    writers[-1].writeframesraw(struct.pack(f'<{2*n}h', *(round(v*gain) for v in summed)))
                else:
                    peaks[-1] = max(peaks[-1], max(map(abs, summed)))
                    overs += sum(abs(v) > 32767 for v in summed)
    report = dict(cues=cues, rate=rate, frames=total, origin=origin, ceiling_db=ceiling,
                  pre_mix_peak=peaks[-1]/32768, pre_mix_overs=overs, gain=gain,
                  sample_peaks={k: round(v * gain)/32768 for k, v in zip(files, peaks)})
    (out / 'mix.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    return report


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
    p = sub.add_parser('mix')
    p.add_argument('recipe', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--inputs', type=Path)
    p = sub.add_parser('audacity')
    p.add_argument('folder', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--edits', type=Path)
    p = sub.add_parser('vector')
    p.add_argument('svg', type=Path)
    p.add_argument('png', type=Path)
    p.add_argument('width', type=int)
    options = parser.parse_args()
    if options.kind == 'tracks':
        write = aligned_tracks if options.aligned else tracks
        print(write(options.folder, options.cue))
    elif options.kind == 'mix':
        print(json.dumps(mix(options.recipe, options.inputs or options.recipe.parent, options.output)))
    elif options.kind == 'audacity':
        from art_audacity import audacity
        print(json.dumps(audacity(options.folder, options.output, options.edits)))
    elif options.kind == 'vector':
        print(vector(options.svg, options.png, options.width))
    else:
        print(json.dumps(movie(options.frames, options.output, options.fps, options.sound)))
