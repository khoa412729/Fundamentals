"""Offline tests for the Audacity 4.0 handoff. No editor or network required."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import struct
import tempfile
import unittest
import wave

from art_audacity import audacity
from art_media import mix


class AudacityTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project = self.root / 'Study.aup4'
        self.edits = self.root / 'edits.json'
        self.src = self.root / 'mix'
        with wave.open(str(self.root / 'tap.wav'), 'wb') as wav:
            wav.setparams((2, 2, 44100, 0, 'NONE', ''))
            wav.writeframes(struct.pack('<hh', -8192, 16384)*301)
        recipe = self.root / 'test.json'
        recipe.write_text(json.dumps({'cues': [
            {'file': 'tap.wav', 'offset': -.01}, {'file': 'tap.wav', 'offset': .01}]}))
        mix(recipe, self.root, self.src)

    def test_native_stereo_revision(self):
        original = audacity(self.src, self.project)
        self.assertEqual(original['tracks'][1]['offset'], .02)
        before = self.project.read_bytes()
        revised = self.root / 'Revised.aup4'
        self.edits.write_text(json.dumps([
            {'name': 'First', 'pan': -.1, 'gain': .8, 'envelope': [[0, 1], [.004, .1]]},
            {'offset': .25, 'mute': True}]))
        audacity(self.src, revised, self.edits)
        self.assertEqual(before, self.project.read_bytes())
        with closing(sqlite3.connect(revised)) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(), ('ok',))
            self.assertEqual(db.execute('PRAGMA user_version').fetchone(), (0x04000001,))
            dictionary, data = db.execute('SELECT dict,doc FROM project').fetchone()
            self.assertIn(b'controlpoint', dictionary)
            self.assertIn(b'First', data)
            for value in (.25, -.1, .8, .004):
                self.assertIn(struct.pack('<d', value), data)
            blocks = db.execute('SELECT samples,summary256,summary64k FROM sampleblocks ORDER BY blockid').fetchall()
            self.assertEqual(len(blocks), 4)
            for (pcm, fine, broad), v in zip(blocks, [-.25, .5]*2):
                self.assertEqual(pcm, struct.pack('<f', v)*301)
                self.assertEqual(len(fine), 3072)
                self.assertEqual(struct.unpack('<fff', broad), (v, v, abs(v)))
                self.assertEqual(fine[:24], broad*2)
        with self.assertRaises(ValueError):
            audacity(self.src, self.project)

    def test_decline_invalid_envelope_and_incomplete_audio(self):
        self.edits.write_text('[{}, {"envelope":[[0,0.5],[0,0.7]]}]')
        with self.assertRaises(ValueError):
            audacity(self.src, self.project, self.edits)
        self.assertFalse(self.project.exists())
        stem = self.src / 'stems/cue-1.wav'
        stem.write_bytes(stem.read_bytes()[:-4])
        with self.assertRaises(ValueError):
            audacity(self.src, self.project)
        self.assertFalse(self.project.exists())

    def test_no_arbitrary_input_path(self):
        manifest = self.src / 'mix.json'
        mix_data = json.loads(manifest.read_bytes())
        mix_data['cues'][0]['stem'] = '../tap.wav'
        manifest.write_text(json.dumps(mix_data))
        with self.assertRaises(ValueError):
            audacity(self.src, self.project)
        self.assertFalse(self.project.exists())


if __name__ == '__main__':
    unittest.main()
