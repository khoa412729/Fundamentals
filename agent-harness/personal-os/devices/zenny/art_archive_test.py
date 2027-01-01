"""Archive and restore are pure stdlib, including in embedded isolated mode."""
import hashlib
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock
import warnings
import zipfile

from art_archive import archive


def pin(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


class Snapshot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.root / 'original.blend'
        self.source.write_bytes(b'unchanged\x00' * 150000)
        self.inputs = {'Cảnh/nhà.blend': self.source}
        self.backup = self.root / 'snapshot'
        self.dest = self.root / 'branch'
        self.dest.mkdir()
        self.backup.mkdir()
        self.package = self.backup / 'project.zip'

    def save(self, paths=None, **kwargs):
        paths = self.inputs if paths is None else paths
        entries = {key: dict(pin(p), license='private', author='Artist') for key, p in paths.items()}
        return archive(dict(operation='archive', project='Cảnh', metadata=kwargs.pop('metadata', dict(frame=12)),
                            inputs=entries, **kwargs), paths, self.backup)

    def load(self, source=None):
        source = source or self.package
        return archive(dict(operation='restore', inputs={'archive': pin(source)}),
                       {'archive': source}, self.dest)

    def test_round_trip(self):
        self.inputs['notes.json'] = self.root / 'metadata'
        self.inputs['notes.json'].write_text('{}')
        saved = self.save()
        restored = self.load()
        self.assertEqual(restored['archiveSha256'], pin(self.package)['sha256'])
        self.assertEqual(saved['inventorySha256'], pin(self.dest/'inventory.json')['sha256'])
        doc = json.loads((self.dest/'inventory.json').read_bytes())
        self.assertNotIn(str(self.root), str(doc))
        self.assertEqual(doc['metadata']['frame'], 12)
        self.assertEqual(restored['files'], 2)
        for name, path in self.inputs.items():
            self.assertEqual((self.dest/'project'/name).read_bytes(), path.read_bytes())
            self.assertEqual(doc['files'][name]['license'], 'private')
        with self.assertRaises(FileExistsError):
            self.load()
        with self.assertRaises(FileExistsError):
            self.save()

    def test_path_rules(self):
        for key in ('../x', '/bad', 'C:/bad', 'a//b', 'trailing /b', 'foo:bar',
                    'a/./b', 'a/../b', 'AUX.txt', 'com¹.png', 'lpt1', 'x\\y', 'a\0.png'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.save({key: self.source})
        for paths in [('x', 'X'), ('a/b', 'a'), ('a', 'a/b'), ('é', 'e\u0301'), ('X/y', 'x/z')]:
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.save({key: self.source for key in paths})
        self.assertFalse(self.package.exists())

    def test_distinct_duplicate_basenames(self):
        self.save({'a/data.json': self.source, 'b/data.json': self.source})
        self.assertEqual(self.load()['files'], 2)

    def test_changed_input(self):
        row = pin(self.source)
        self.source.write_bytes(b'new')
        with self.assertRaises(ValueError):
            archive(dict(operation='archive', inputs={'a': row}), {'a':self.source}, self.backup)
        self.assertEqual(list(self.backup.iterdir()), [])

    def test_repeated_snapshot_and_custom_metadata(self):
        art = {'origin': 'independent', 'versions': [1, 2]}
        first = self.save(metadata=art)
        self.backup = self.root / 'repeat'
        self.backup.mkdir()
        second = self.save(metadata=art)
        self.assertEqual(first, second)
        self.load()
        self.assertEqual(json.loads((self.dest/'inventory.json').read_bytes())['metadata'], art)

    def test_rebound_path(self):
        entry = pin(self.source)
        entry['path'] = str(self.root/'alternate.blend')
        with self.assertRaises(ValueError):
            archive(dict(operation='archive', inputs={'a': entry}), {'a': self.source}, self.backup)
        self.assertEqual(list(self.backup.iterdir()), [])


    def test_wrong_archive_digest(self):
        self.save()
        with self.assertRaises(ValueError):
            archive(dict(operation='restore', inputs={'archive': dict(pin(self.package), sha256='0'*64)}),
                    {'archive':self.package}, self.dest)
        self.assertFalse((self.dest/'project').exists())

    def test_links(self):
        link = self.root/'link'
        try:
            link.symlink_to(self.source)
        except OSError:
            self.skipTest('Symlink creation unavailable')
        with self.assertRaises(ValueError):
            self.save({'ordinary.blend':link})
        self.save()
        (self.dest/'project').symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(FileExistsError):
            self.load()

    def test_hostile_packages(self):
        for case in ['escape','duplicate','extra','missing','digest','size','compressed','link']:
            with self.subTest(case=case):
                package = self.root/(case+'.zip')
                name = '../../escaped' if case=='escape' else 'image'
                row = dict(bytes=4 if case=='size' else 3, sha256=hashlib.sha256(b'abc').hexdigest())
                doc = dict(format='zenny-project-1',project='',metadata={},files={name:row})
                with zipfile.ZipFile(package, 'x') as z:
                    z.writestr('inventory.json',json.dumps(doc))
                    info = zipfile.ZipInfo('project/'+name)
                    if case == 'compressed':
                        info.compress_type = zipfile.ZIP_DEFLATED
                    if case == 'link':
                        info.external_attr = (stat.S_IFLNK | 0o777)<<16
                    if case != 'missing':
                        z.writestr(info, b'xyz' if case=='digest' else b'abc')
                    if case == 'extra':
                        z.writestr('project/bonus', b'')
                    if case == 'duplicate':
                        with warnings.catch_warnings():
                            warnings.simplefilter('ignore', UserWarning)
                            z.writestr('project/image', b'abc')
                with self.assertRaises(ValueError):
                    self.load(package)
                self.assertEqual(list(self.dest.iterdir()), [])
                self.assertFalse((self.root/'escaped').exists())

    def test_space_preflight(self):
        self.save()
        with mock.patch('art_archive.shutil.disk_usage', return_value=mock.Mock(free=0)):
            with self.assertRaises(OSError):
                self.load()
        self.assertFalse((self.dest/'project').exists())


if __name__ == '__main__':
    unittest.main()
