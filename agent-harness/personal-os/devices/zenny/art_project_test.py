"""Offline packaging, cancellation, media, palette and cache checks."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave
from unittest.mock import patch

import art_assets as shelf
from art_media import aligned_tracks, tracks

HERE = Path(__file__).resolve().parent


class ProjectTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(HERE / 'play_study', self.root / 'play_study')

    def produce(self, name):
        root = self.root
        shutil.copyfile(HERE / 'studies' / (name + '.json'), root / 'plan.json')
        code = "__name__='studio'\nimport sys,os\n__file__=os.path.join(sys.argv[-1],'art_play.py')\n"
        module = 'art_direction.py' if name == 'values' else 'art_play.py'
        code += (HERE / module).read_text('utf8') + '\n' + (HERE / 'art_project.py').read_text('utf8')
        flags = ['-I', '-S'] if name != 'values' else []
        subprocess.run([sys.executable, *flags, '-B', '-X', 'utf8', '-', root],
                       input=code.encode(), check=True)
        receipt = json.loads((root / 'done.json').read_bytes())
        for key, sha in receipt.get('files', {}).items():
            self.assertEqual(sha, hashlib.sha256((root / 'project' / key).read_bytes()).hexdigest())
        return receipt

    def test_game(self):
        game = self.produce('flight')
        self.assertEqual(game['previewKind'], 'level-layout')
        self.assertIn('project.godot', game['files'])
        sound = str(self.root / 'project' / 'impact.wav')
        lof = tracks(self.root / 'sounds', [('0.2', sound)])
        self.assertEqual(Path(lof).read_text(), 'file "cue-0.wav" offset 0.200000000\n')

    def test_aligned_cues(self):
        for width, silence in [(1, bytes([128])), (2, bytes(2))]:
            path = self.root / f'input-{width}.wav'
            samples = bytes(range(16))
            with wave.open(str(path), 'wb') as f:
                f.setparams((2, width, 8000, 0, 'NONE', 'PCM'))
                f.writeframes(samples)
            folder = self.root / str(width)
            aligned_tracks(folder, [(-.25, path), (.25, path)])
            for index, delay in enumerate([0, 4000]):
                with wave.open(str(folder / f'cue-{index}.wav'), 'rb') as f:
                    self.assertEqual(f.getframerate(), 8000)
                    self.assertEqual(f.readframes(f.getnframes()), silence * (2 * delay) + samples)
            with self.assertRaises(FileExistsError):
                aligned_tracks(folder, [(0, path)])
            with self.assertRaises(ValueError):
                aligned_tracks(self.root / 'invalid', [('nan', path)])

    def test_cancel(self):
        (self.root / 'cancel').touch()
        self.assertEqual(self.produce('flight')['status'], 'CANCELLED')
        self.assertFalse((self.root / 'project').exists())

    def test_direction(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("Optional numeric libraries")
        img = np.zeros((80, 160, 3), dtype=np.uint8)
        img[:, 120:] = 255
        (self.root / 'render.png').write_bytes(cv2.imencode('.png', img)[1].tobytes())
        obs = self.produce('values')['observation']
        self.assertEqual([g['area'] for g in obs['darkMidLight']], [.75, 0, .25])
        self.assertLess(abs(obs['peakNeighborhood'][0]-120), 3)

    def test_provider_records(self):
        page = """<a href="/packs/courier.html"><img></a><div class="PackText">Night Delivery</div>"""
        with patch.object(shelf, 'page_text', return_value=page):
            self.assertEqual(shelf.find('quaternius', 'night')['items'][0]['id'], 'courier')
            with self.assertRaises(ValueError):
                shelf.cache(self.root, 'quaternius', 'courier', 'free')
        page = """field-name-author-submitter <a href="/users/a">Creator</a>
            <div class='license-name'>CC0</div>field-name-field-art-preview
            field-name-field-art-files <a href="https://opengameart.org/sites/default/files/a.png"
            type="image/png; length=4" data-fid="87" download="tile.png">tile</a>""".replace(
                'a.png"\n            type', 'a.png" type')
        with patch.object(shelf, 'page_text', return_value=page), patch.object(
                shelf, 'fetch', side_effect=lambda url: io.BytesIO(b'tile')):
            folder, receipt = shelf.cache(self.root, 'opengameart', 'pack', '87')
        self.assertEqual(receipt['author'], 'Creator')
        self.assertEqual(receipt['license'], ['CC0'])
        self.assertEqual(len(shelf.cached(self.root, 'opengameart', 'creator')['results']), 1)
        (folder/'tile.png').write_bytes(b'lost')
        lookup = shelf.cached(self.root, 'opengameart', 'creator')
        self.assertEqual(len(lookup['skipped']), 1)
        self.assertFalse(lookup['results'])

    def test_art_revision(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("Optional numeric libraries")
        from art_direction import revise, analyze
        image = np.full((90, 160, 4), (60, 100, 140, 255), np.uint8)
        image[38:47, 81:86, 3] = 0
        path = self.root / 'render.png'
        path.write_bytes(cv2.imencode('.png', image)[1].tobytes())
        options = dict(width=120, focus=[.2, .2, .8, .8],
                       revision=dict(lightness=15, feather=5, polygon=[[.2,.2],[.8,.2],[.8,.8],[.45,.8]], preserve=[[.25,.25,.4,.4]]))
        obs, png = revise(self.root, options)
        after = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
        self.assertGreater(obs['changed'], 0)
        self.assertEqual(obs['outsideChanged'], 0)
        self.assertTrue(np.array_equal(image[:, :, 3], after[:, :, 3]))
        self.assertTrue(np.array_equal(image[25:34,41:59], after[25:34,41:59]))
        self.assertTrue(np.array_equal(image[38:47,81:86], after[38:47,81:86]))
        mask = cv2.imread(str(self.root/'mask.png'), cv2.IMREAD_GRAYSCALE)
        self.assertFalse((self.root/'final.png').exists())  # published only by the worker
        self.assertTrue(np.array_equal(image[mask==0], after[mask==0]))
        self.assertEqual(mask[66, 40], 0)
        self.assertTrue((self.root / 'review.png').is_file())
        self.assertGreater(obs['after']['attention']['separationL'], obs['before']['attention']['separationL'])
        with self.assertRaises(ValueError):
            analyze(path, width=120, focus=[.4,.7,.2,.8])

    def test_cache(self):
        for name in ['../bad', './name', 'C:/etc', '/etc', 'NUL.txt', 'a\\..\\b']:
            with self.assertRaises(ValueError):
                shelf.relative(name)
        for url in ['https://example.com', 'http://dl.polyhaven.org', 'https://ambientcg.com@elsewhere/']:
            with self.assertRaises(ValueError):
                shelf.check_url(url)
        url = 'https://dl.polyhaven.org/model.gltf'
        part = dict(url=url, size=4, md5='8d777f385d3dfec8815d20f7496026dc')
        metadata = {'gltf': {'1k': {'gltf': dict(part, include={'textures/map.jpg': part})}}}
        args = (self.root / 'cache', 'poly', 'demo', 'gltf/1k/gltf')
        with patch.object(shelf, 'query', return_value=metadata), patch.object(
                shelf, 'fetch', side_effect=lambda url: io.BytesIO(b'data')):
            folder, record = shelf.cache(*args)
        self.assertEqual(shelf.cache(*args), (folder, record))
        self.assertEqual(record['license'], 'CC0-1.0')
        shelf.use(folder, self.root / 'set', False)
        self.assertEqual((self.root / 'set/textures/map.jpg').read_bytes(), b'data')
        (folder / 'model.gltf').write_bytes(b'fake')
        with self.assertRaises(ValueError):
            shelf.cache(*args)


if __name__ == '__main__':
    unittest.main()
