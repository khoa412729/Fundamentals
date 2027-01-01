"""Exercise with python -B -m unittest art_compare_test."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np
from PIL import Image

from art_compare import compare


def pin(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Comparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paths = {name: self.root/(name+'.png') for name in ('view1', 'view2')}
        for path in self.paths.values():
            Image.new('RGB', (480, 240), 'black').save(path)
        self.index = 0

    def produce(self, **params):
        inputs = {k: dict(path=str(p), sha256=pin(p)) for k,p in self.paths.items()}
        recipe = dict(operation='compare', inputs=inputs)
        recipe.update(params)
        self.index += 1
        self.out = self.root/str(self.index)
        self.out.mkdir()
        result = compare(recipe, self.paths, self.out)
        manifest = self.out/'observations.json'
        self.assertEqual(pin(manifest), result['observationsSha256'])
        doc = json.loads(manifest.read_text(encoding='utf8'))
        board = self.out/result['main']
        self.assertEqual(pin(board), doc['boardSha256'])
        with Image.open(board) as display:
            display.load()
            self.assertEqual(display.format, 'PNG')
        return result, doc

    def test_defaults_and_flat(self):
        result, doc = self.produce(focus=[0,0,.5,.5])
        self.assertEqual(result['baseline'], 'view1')
        row = doc['rows'][0]
        self.assertEqual(row['display'], [320,160])
        self.assertEqual(row['darkMidLight'], [1,0,0])
        self.assertEqual(row['palette'], [dict(rgb='000000', fraction=1)])
        self.assertIsNone(row['focus']['edgeShare'])
        self.assertIsNone(row['shape']['centerXY'])

    def test_width_and_aspect(self):
        Image.new('RGB', (64,96), 'white').save(self.paths['view2'])
        result, doc = self.produce(order=['view2','view1'])
        self.assertEqual(result['baseline'], 'view2')
        self.assertEqual([r['display'] for r in doc['rows']], [[64,96],[64,32]])

    def test_protected_hidden_rgb_and_sub_byte_changes(self):
        pixels = np.zeros((12,20,4), np.uint16)
        for i,path in enumerate(self.paths.values()):
            pixels[4,2,1] = i
            pixels[4,3,3] = i
            pixels[5,2,0] = i
            self.assertTrue(cv2.imwrite(str(path), pixels))
        result, doc = self.produce(width=2, protected=[0,0,4,5])
        self.assertEqual(result['protectedChanged'], {'view2':2})
        a,b = doc['rows']
        self.assertEqual(a['palette'], b['palette'])
        self.assertNotEqual(a['protectedSha256'], b['protectedSha256'])
        self.assertEqual(b['changedBoundsPx'], [2,4,4,5])

    def test_depth_equivalence(self):
        Image.new('L', (10,8), 17).save(self.paths['view1'])
        self.assertTrue(cv2.imwrite(str(self.paths['view2']), np.full((8,10), 17*257, np.uint16)))
        result, doc = self.produce(protected=[0,0,10,8])
        self.assertEqual(result['protectedChanged'], {'view2':0})
        self.assertEqual(doc['rows'][0]['protectedSha256'], doc['rows'][1]['protectedSha256'])

    def test_reference_direction(self):
        Image.new('L', (1,1), 255).save(self.paths['view1'])
        result, doc = self.produce(reference='view1', protected=[6,7,80,20])
        self.assertEqual(result['baseline'], 'view2')
        self.assertEqual(result['protectedChanged'], {})
        ref, work = doc['rows']
        self.assertNotIn('protectedPx', ref)
        self.assertEqual(work['minusReference']['meanLab'][0], -100)
        self.assertEqual(work['minusReference']['valueFractions'], [1,0,-1])

    def test_focus_and_ground(self):
        im = Image.new('RGBA', (40,20), (255,0,0,0))
        im.paste('black',(0,0,20,20))
        im.save(self.paths['view1'])
        result, doc = self.produce(focus=[.45,0,.55,1], ground='FFFFFF')
        row = doc['rows'][0]
        self.assertEqual(row['shape'], dict(mode='alpha', fraction=.5, centerXY=[.25,.5]))
        self.assertEqual(row['darkMidLight'], [.5,0,.5])
        self.assertEqual(row['focusPx'], [18,0,22,20])
        self.assertAlmostEqual(row['focus']['edgeShare'], 1)
        self.assertAlmostEqual(row['focus']['fraction'], .1)

    def test_blind_board_hides_metadata(self):
        result, a = self.produce(blind=True, reference='view1', intent='A secret', protected=[0,0,1,1])
        self.assertEqual(set(result), {'main','observationsSha256','rows'})
        self.assertEqual(a['answerKey'], {'A':'view1','B':'view2'})
        self.paths = dict(alpha=self.paths['view1'], beta=self.paths['view2'])
        _, b = self.produce(blind=True, order=['beta','alpha'])
        self.assertEqual(b['answerKey'], {'A':'beta','B':'alpha'})
        self.assertEqual(a['boardSha256'], b['boardSha256'])

    def test_changed_pin_cleans_partial_board(self):
        with self.assertRaises(ValueError):
            self.produce(inputs={'view1':dict(sha256=pin(self.paths['view1'])), 'view2':dict(sha256='0'*64)})
        self.assertEqual(list(self.out.iterdir()), [])

    def test_reject_warped_protected(self):
        Image.new('RGB', (480,241)).save(self.paths['view2'])
        with self.assertRaises(ValueError):
            self.produce(protected=[0,0,10,10])

    def test_reject_invalid(self):
        for params in [dict(width=481),dict(width=True),dict(blind=1),dict(ground=None),
                       dict(ground='#abc'),dict(reference='absent'),dict(order=['view1','view1']),
                       dict(focus=[0,0,1.1,1]),dict(protected=[0,0,.5,1]),dict(protected=[0,0,2,0])]:
            with self.subTest(params=params), self.assertRaises(ValueError):
                self.produce(**params)
        self.paths['view2'].write_bytes(b'not PNG')
        with self.assertRaises(ValueError):
            self.produce()

    def test_existing_evidence_survives(self):
        _, a = self.produce()
        with self.assertRaises(FileExistsError):
            compare({}, self.paths, self.out)
        self.assertEqual(a['boardSha256'], pin(self.out/'board.png'))


if __name__ == '__main__':
    unittest.main()
