"""Build a new, self-contained Audacity 4.0 project from an art_media mix."""
from array import array
from contextlib import closing
import json
import math
import os
from pathlib import Path
import sqlite3
from struct import pack
import sys
import tempfile
import wave


# Audacity 4.0.2 ProjectFormatVersion.cpp, ProjectFileIO.cpp. These are
# on-disk format constants. No code, presets or projects copied from Audacity.
FLOAT = 0x4000f
BLOCK = 262144


class Document:
    """Encode the subset of Audacity binary XML needed for wave tracks."""
    def __init__(self):
        self.names = {}
        self.dictionary = bytearray((0, 1))  # 1-byte UTF-8
        self.data = bytearray()

    def token(self, kind, name):
        if name not in self.names:
            index = len(self.names)
            self.names[name] = index
            self.dictionary.extend(pack('<BHH', 15, index, len(name)) + name.encode('ascii'))
        self.data.extend(pack('<BH', kind, self.names[name]))

    def start(self, tag, **attrs):
        self.token(1, tag)
        for key, value in attrs.items():
            if isinstance(value, str):
                self.token(3, key)
                raw = value.encode('utf8')
                self.data.extend(pack('<i', len(raw)) + raw)
            elif isinstance(value, bool):
                self.token(5, key)
                self.data.append(value)
            elif isinstance(value, float):
                self.token(10, key)
                self.data.extend(pack('<di', value, 12))
            elif key in ('start', 'length', 'numsamples', 'blockid'):
                self.token(7, key)
                self.data.extend(pack('<q', value))
            elif key in ('maxsamples', 'effectivesampleformat', 'numpoints') or (
                    key == 'sampleformat' and tag == 'sequence'):
                self.token(8, key)
                self.data.extend(pack('<I', value))
            elif key in ('groupId', 'sampleformat'):
                self.token(6, key)
                self.data.extend(pack('<i', value))
            else:
                self.token(4, key)
                self.data.extend(pack('<i', value))

    def end(self, tag):
        self.token(2, tag)

    def leaf(self, tag, **attrs):
        self.start(tag, **attrs)
        self.end(tag)


def stats(audio):
    return min(audio), max(audio), math.sqrt(sum(x*x for x in audio) / len(audio))


def summaries(audio, stride):
    return b''.join(pack('<fff', *stats(audio[i:i+stride])) for i in range(0, len(audio), stride))


def block(db, pcm):
    audio = array('f', (n/32768 for n in pcm))
    coarse = summaries(audio, 65536)
    fine = summaries(audio, 256)
    # The final 64K group still has 256 min/max/rms slots.
    spare = (256 * len(coarse) - len(fine)) // 12
    fine += pack('<IIf', 0x7f7fffff, 0xff7fffff, 0.) * spare
    low, high, rms = stats(audio)
    if sys.byteorder != 'little':
        audio.byteswap()
    return db.execute('INSERT INTO sampleblocks VALUES(NULL,?,?,?,?,?,?,?)',
                      (FLOAT, low, high, rms, fine, coarse, audio)).lastrowid


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('Expected a finite number')
    return float(value)


def settings(cue, rate, edit):
    if not isinstance(edit, dict) or edit.keys() - {'name', 'offset', 'gain', 'pan', 'mute', 'envelope'}:
        raise ValueError('Unknown track setting')
    name = edit.get('name', cue['file'])
    offset = number(edit.get('offset', cue['start']/rate))
    gain, pan = number(edit.get('gain', 1)), number(edit.get('pan', 0))
    mute, points = edit.get('mute', False), edit.get('envelope', [])
    if (not isinstance(name, str) or not name.isprintable() or not name.strip()
            or offset < 0 or gain < 0 or abs(pan) > 1 or type(mute) != bool or not isinstance(points, list)):
        raise ValueError('Invalid track settings')
    envelope = []
    for pair in points:
        t, val = map(number, pair)
        if not 0 <= t <= cue['frames']/rate or (envelope and t <= envelope[-1][0]) or not 1e-7 <= val <= 4:
            raise ValueError('Invalid control point')
        envelope.append((t, val))
    return name, offset, gain, pan, mute, envelope


def track(db, doc, path, cue, mix, edit):
    rate, start, count = mix['rate'], cue['start'], cue['frames']
    if (type(start) != int or type(count) != int or start < 0 or count <= 0
            or start+count > mix['frames'] or rate != cue['rate']):
        raise ValueError('Invalid cue extent')
    name, offset, gain, pan, mute, envelope = settings(cue, rate, edit)
    with wave.open(str(path), 'rb') as wav:
        if wav.getparams()[:4] != (2, 2, rate, mix['frames']):
            raise ValueError('Expected an aligned stereo PCM16 stem')
        for channel in (0, 1):
            doc.start('wavetrack', name=name, isSelected=False, channel=channel,
                      linked=3 if channel == 0 else 0, mute=mute, solo=False,
                      rate=float(rate), gain=gain, pan=pan, sampleformat=FLOAT)
            if not channel:
                doc.leaf('effects', active=True)
            doc.start('waveclip', name=name, offset=offset, trimLeft=0., trimRight=0.,
                      groupId=-1, clipStretchRatio=1., clipStretchToMatchTempo=False)
            doc.start('sequence', maxsamples=BLOCK, sampleformat=FLOAT,
                      effectivesampleformat=FLOAT, numsamples=count)
            wav.setpos(start)
            for i in range(0, count, BLOCK):
                n = min(BLOCK, count-i)
                pcm = array('h', wav.readframes(n))
                if len(pcm) != 2*n:
                    raise ValueError('Incomplete WAV')
                if sys.byteorder != 'little':
                    pcm.byteswap()
                doc.leaf('waveblock', start=i, length=n, blockid=block(db, pcm[channel::2]))
            doc.end('sequence')
            doc.start('envelope', numpoints=len(envelope))
            for t, value in envelope:
                doc.leaf('controlpoint', t=t, val=value)
            doc.end('envelope')
            doc.end('waveclip')
            doc.end('wavetrack')
    return dict(name=name, offset=offset, frames=count, gain=gain, pan=pan, mute=mute,
                envelope=envelope)


def audacity(folder, output, edits=None):
    folder, output = Path(folder).resolve(), Path(output)
    if output.suffix.lower() != '.aup4' or output.exists() or output.is_symlink():
        raise ValueError('Choose a new .aup4 file')
    manifest = folder / 'mix.json'
    if manifest.resolve() != manifest:
        raise ValueError('Expected a local mix manifest')
    mix = json.loads(manifest.read_bytes())
    cues, rate = mix['cues'], mix['rate']
    if (not isinstance(cues, list) or not cues or type(rate) != int or rate <= 0
            or type(mix['frames']) != int or mix['frames'] <= 0):
        raise ValueError('Expected a rendered mix')
    changes = [{} for _ in cues] if edits is None else json.loads(Path(edits).read_bytes())
    if not isinstance(changes, list) or len(changes) != len(cues):
        raise ValueError('Specify one settings object per cue')
    doc = Document()
    doc.start('project', xmlns='http://audacity.sourceforge.net/xml/', version='2.0.0',
              audacityversion='4.0.2', rate=float(rate), time_signature_tempo=120.,
              time_signature_upper=4, time_signature_lower=4)
    doc.leaf('tags')
    tracks = []
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tmp = Path(temp)/'project.aup4'
        with closing(sqlite3.connect(tmp)) as db:
            db.executescript("""
                PRAGMA application_id=1096107097;
                PRAGMA user_version=67108865;
                CREATE TABLE project(id INTEGER PRIMARY KEY,dict BLOB,doc BLOB);
                CREATE TABLE autosave(id INTEGER PRIMARY KEY,dict BLOB,doc BLOB);
                CREATE TABLE project_history(generation INTEGER PRIMARY KEY AUTOINCREMENT,
                    saved_at INTEGER,dict BLOB,doc BLOB);
                CREATE TABLE sampleblocks(blockid INTEGER PRIMARY KEY AUTOINCREMENT,
                    sampleformat INTEGER,summin REAL,summax REAL,sumrms REAL,
                    summary256 BLOB,summary64k BLOB,samples BLOB);
            """)
            for i, cue in enumerate(cues):
                rel = f'stems/cue-{i}.wav'
                path = folder/rel
                if cue['stem'] != rel or path.resolve() != path:
                    raise ValueError('Expected a local stem from the selected mix')
                tracks.append(track(db, doc, path, cue, mix, changes[i]))
            doc.leaf('effects', active=True)
            doc.end('project')
            db.execute('INSERT INTO project VALUES(1,?,?)', (doc.dictionary, doc.data))
            db.commit()
            if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise ValueError('Project database integrity failed')
        os.link(tmp, output)
    return dict(file=str(output), rate=rate, tracks=tracks)
