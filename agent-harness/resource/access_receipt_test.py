import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import access_receipt as access


def folder(*parents, role='writer'):
    return dict(kind='folder', shared=True, parents=list(parents), can_share=True,
                roles=[dict(type='anyone', role=role, discover=False)])


class Review(unittest.TestCase):
    def test_ancestor_not_assumed_to_be_grant_source(self):
        data = dict(scope='one', complete=True, items={
            'a': folder(), 'b': folder('a'), 'c': folder('b', role='reader'),
            'd': folder('e'), 'e': folder('d'), 'f': folder('absent')})
        out = access.sharing(data)
        self.assertEqual(out['totals']['folder']['anyone/writer'], 5)
        self.assertEqual(out['review']['b'], dict(matching_ancestors=['a'],
                                                   incomplete_path=False, inherited='unverified'))
        for key in 'def':
            self.assertTrue(out['review'][key]['incomplete_path'])
        self.assertNotIn('c', out['review'])

    def test_drift_and_partial_pages(self):
        before = dict(scope='one', complete=True, items={
            'doc': folder(role='reader'), 'old': folder(), 'lost': folder()})
        prior = dict(kind='sharing', **access.sharing(before))
        after = dict(scope='one', complete=False, items={
            'doc': folder(), 'old': dict(folder(), can_share=False, roles=None),
            'new': dict(folder(), shared=False, roles=None)})
        out = access.sharing(after, prior)
        self.assertFalse(out['complete'])
        self.assertEqual(out['delta']['new_writer_signal'], ['doc'])
        self.assertEqual(out['delta']['not_observed'], ['lost'])
        self.assertEqual(out['items']['old']['status'], 'unknown')
        self.assertEqual(out['items']['new']['status'], 'reported_unshared')
        with self.assertRaises(ValueError):
            access.sharing(dict(after, scope='two'), prior)
        after['items']['old']['title'] = 'do not persist'
        with self.assertRaises(ValueError):
            access.sharing(after)

    def test_combined_loss_and_cycles(self):
        data = dict(available=['phone', 'pc'], unverified=['kit'],
                    routes={'mail': [['phone', 'pc'], ['kit'], ['sync']], 'sync': [['mail']],
                            'restore': [['pc', 'sync']], 'x': [['y']], 'y': [['x']]},
                    losses={'base': [], 'no_phone': ['phone'], 'both': ['phone', 'pc']})
        results = access.recovery(data)['scenarios']
        self.assertEqual(results['base']['restore'], 'reachable_in_model')
        self.assertEqual(results['no_phone']['restore'], 'needs_evidence')
        self.assertEqual(results['both']['restore'], 'no_recorded_path')
        self.assertEqual(results['base']['x'], 'no_recorded_path')
        for bad in [[[]], [['typo']]]:
            data['routes']['mail'] = bad
            with self.assertRaises(ValueError):
                access.recovery(data)

    def test_cli_pins_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'private-source'
            dest = Path(tmp) / 'review'
            src.write_text(json.dumps(dict(scope='local', complete=True, items={'a': folder()})))
            sha = hashlib.sha256(src.read_bytes()).hexdigest()
            command = [sys.executable, '-B', access.__file__, 'sharing', src, sha, '--receipt', dest]
            subprocess.run(command, check=True, capture_output=True)
            good = dest.read_bytes()
            self.assertIn('a', json.loads(good)['review'])
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(dest.read_bytes(), good)
            src.write_text('{}')
            command[-1] = Path(tmp) / 'other'
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertFalse(command[-1].exists())
            with self.assertRaises(ValueError):
                json.loads('{"k":1,"k":2}', object_pairs_hook=access.unique)


if __name__ == '__main__':
    unittest.main()
