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

    def test_harbor_replay_refuses_replaced_templates(self):
        import art_preview
        game = self.produce("harbor")
        self.assertIn("harbor.gd", game["files"])
        self.assertEqual(game["previewKind"], "level-layout")
        path = self.root / "project" / "harbor.gd"
        path.write_bytes(path.read_bytes() + b"\n# edited")
        with patch.object(art_preview.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "dependency changed"):
                art_preview.preview(sys.executable, self.root, self.root / "edited")
            game["files"]["harbor.gd"] = hashlib.sha256(path.read_bytes()).hexdigest()
            (self.root / "done.json").write_text(json.dumps(game))
            with self.assertRaisesRegex(ValueError, "Reconcile template"):
                art_preview.preview(sys.executable, self.root, self.root / "forged")
            run.assert_not_called()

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

    def test_kenney_anonymous_zip(self):
        page = shelf.CC0 + """<a id='donate-text' data-download-id='1234'
              data-download-url="https://kenney.nl/download-link">Continue without donating...</a>"""
        data = io.BytesIO()
        with shelf.ZipFile(data, 'w') as archive:
            archive.writestr('license.txt', 'Example')
        payload = data.getvalue()
        args = (self.root, 'kenney', 'test', 'test.zip')
        with patch.object(shelf, 'page_text', return_value=page), patch.object(shelf, 'build_opener') as session:
            download = io.BytesIO(payload)
            download.headers = {'Content-Length': str(len(payload)), 'Content-Disposition': 'attachment; filename=test.zip'}
            session.return_value.open.side_effect = [io.BytesIO(page.encode()),
                io.BytesIO(b'{"url":"https://kenney.nl/download/abcd/ef01?opaque=1"}'), download]
            folder, record = shelf.cache(*args)
            self.assertEqual(shelf.cache(*args)[1], record)
            self.assertEqual(session.return_value.open.call_count, 3)
            self.assertNotIn('/download/', (folder/'credit.json').read_text())
            self.assertEqual(record['files'][0]['sha256'], hashlib.sha256(payload).hexdigest())
            session.return_value.open.side_effect = [io.BytesIO(page.encode()),
                io.BytesIO(b'{"url":"https://example.com/file.zip"}')]
            with self.assertRaises(ValueError):
                shelf.kenney_download('https://kenney.nl/assets/test')
        with patch.object(shelf, 'page_text', return_value=page.replace(shelf.CC0, '')):
            self.assertNotIn('variant', next(shelf.variants('kenney', 'test')))

    def test_quaternius_folder_and_web_response(self):
        page = shelf.CC0 + """<button onclick="window.open('https://drive.google.com/drive/folders/Root?usp=sharing','_blank');">"""
        def row(key, label, name):
            return (f'<tr data-selectable data-id="{key}"><div aria-label="{label}">'
                    f'<strong>{name}</strong></div><div aria-label="Download"></div></tr>')
        root = row('one', 'FBX Shared folder', 'FBX')
        pack = row('two', 'Fish Binary', 'Fish.fbx')
        with patch.object(shelf, 'page_text', side_effect=[page, root]):
            key = next(shelf.variants('quaternius', 'fish'))['id']
        self.assertEqual(key, 'fish--fbx')
        with patch.object(shelf, 'page_text', side_effect=[page, root]):
            with self.assertRaises(ValueError):
                list(shelf.variants('quaternius', 'fish--other'))
        with patch.object(shelf, 'page_text', side_effect=[page, root, pack]):
            result = next(shelf.variants('quaternius', key))
            self.assertEqual(result['variant'], 'Fish.fbx')
            self.assertIn('id=two&', result['files'][0]['url'])
        blocked = io.BytesIO(b'<!DOCTYPE html><title>Quota exceeded</title>')
        blocked.headers = {'Content-Type':'text/html'}
        cache = self.root/'shelf'
        with patch.object(shelf, 'page_text', side_effect=[page, root, pack]), patch.object(
                shelf, 'fetch', return_value=blocked):
            with self.assertRaises(ValueError):
                shelf.cache(cache, 'quaternius', key, 'Fish.fbx')
        self.assertFalse(list(cache.iterdir()))

    def test_pinned_pack_keeps_notice(self):
        archive = dict(tree=[dict(path='quaternius/street-pack/'+fn, size=8, sha='sample')
                             for fn in ['FBX/Sign.fbx','License.txt','Other.blend']])
        with patch.object(shelf, 'page_text', return_value=shelf.CC0), patch.object(
                shelf, 'query', return_value=archive):
            variant, = shelf.variants('quaternius', 'modularstreets--mirror')
            self.assertEqual(variant['revision'], shelf.PACK_REV)
            self.assertEqual([f['name'] for f in variant['files']], ['Sign.fbx', 'License.txt'])
        with patch.object(shelf, 'page_text', return_value='Check license'):
            self.assertNotIn('files', next(shelf.variants('quaternius', 'modularstreets--mirror')))

    def test_brush_original_attachments_only(self):
        post = dict(username='Artist', cooked="""
          <a href="https://drive.google.com/file/d/Preset/view?usp=sharing">Pen.kpp</a>
          <a href="https://krita-artists.org/uploads/default/1/kit.bundle">Kit.bundle</a>
          <a href="https://evil.example.com/uploads/default/1/kit.bundle">Other.bundle</a>
          <a href="https://krita-artists.org/uploads/default/1/setup.exe">Unsafe.zip</a>""")
        topic = dict(id=42, category_id=32, title='Pen', post_stream={'posts':[post,post]})
        with patch.object(shelf, 'query', return_value=topic):
            choices = list(shelf.variants('krita', '42'))
            self.assertEqual([v['variant'] for v in choices], ['Pen.kpp','Kit.bundle'])
            self.assertEqual(choices[0]['author'], 'Artist')
            self.assertIn('No redistribution rights', choices[0]['license'])
            topic['category_id'] = 1
            with self.assertRaises(ValueError):
                list(shelf.variants('krita', '42'))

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
