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

    def produce(self, adapter=None, **params):
        inputs = {k: dict(path=str(p), sha256=pin(p)) for k,p in self.paths.items()}
        recipe = dict(operation='compare', inputs=inputs)
        recipe.update(params)
        self.index += 1
        self.out = self.root/str(self.index)
        self.out.mkdir()
        result = compare(recipe, self.paths, self.out, flip=adapter)
        manifest = self.out/'observations.json'
        self.assertEqual(pin(manifest), result['observationsSha256'])
        doc = json.loads(manifest.read_text(encoding='utf8'))
        board = self.out/result['main']
        self.assertEqual(pin(board), doc['boardSha256'])
        with Image.open(board) as display:
            display.load()
            self.assertEqual(display.format, 'PNG')
        return result, doc

    def test_critique_and_recheck(self):
        for role,active in [('view1',True),('view2',False)]:
            with Image.open(self.paths[role]) as im:
                im.paste('#008080',(60,0,120,240))
                if active:
                    im.paste('white',(300,0,360,240))
                im.save(self.paths[role])
        regions = dict(hero=[0,0,.5,1],quiet=[.5,0,1,1],lit=[.64,.2,.7,.7],dark=[.8,.2,.9,.7])
        spec = dict(subject='hero',quiet=['quiet'],widths=[60],
                    pairs=[['lit','dark']],proofs=['gray','protan','deutan'],
                    swatches=dict(black='000000',ink='008080',paper='ffffff'),cropAspect=.5)
        data,doc=self.produce(regions=regions,critique=spec,changes=True)
        a,b=doc['rows']
        self.assertEqual(len(a['critique']['samples']),8)
        self.assertEqual(a['critique']['samples'][0]['contrasts'][0]['ratio'],21)
        self.assertEqual(a['cropStudy']['subjectFraction'],.5)
        self.assertEqual(a['roleColors']['ink']['fraction'],.125)
        self.assertTrue(any(q['issue']=='competing-edges' for q in
                            data['critique']['view2']['noLongerTriggered']))
        self.assertEqual(b['regions']['hero']['directionBitChanges']['baseline'],0)
        self.assertGreater(b['regions']['quiet']['directionBitChanges']['baseline'],0)
        data,doc=self.produce(regions=regions,critique=spec,blind=True)
        self.assertNotIn('critique',data)
        self.assertIn('critique',doc['rows'][0])

    def test_gray_does_not_lose_luminance_to_quantization(self):
        with Image.open(self.paths['view1']) as im:
            im.paste('red',(0,0,240,240))
            im.save(self.paths['view1'])
        _,doc=self.produce(regions=dict(red=[.1,0,.4,1],dark=[.6,0,.9,1]),
                           critique=dict(subject='red',pairs=[['red','dark']],proofs=['gray']))
        result=doc['rows'][0]['critique']
        original,gray=result['samples']
        self.assertEqual(original['contrasts'],gray['contrasts'])
        self.assertEqual(result['questions'],[])

    def test_critique_bounds(self):
        for wrong in (dict(subject='missing'),dict(quiet=['hero']),dict(proofs=['unsupported']),
                      dict(pairs=[['hero','hero']]),dict(cropAspect=0),dict(widths=[True]),
                      dict(widths=[321]),dict(swatches={'a':'    72'})):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                self.produce(regions={'hero':[0,.25,1,.75]},critique={'subject':'hero',**wrong})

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

    def test_texture_and_reference(self):
        stripes = np.tile(np.array([0,255]*4,np.uint8), (8,1))
        Image.fromarray(stripes).save(self.paths['view1'])
        Image.fromarray(stripes.T).save(self.paths['view2'])
        self.paths['style'] = self.root/'ref.png'
        Image.new('RGB',(8,8),'white').save(self.paths['style'])
        _, doc = self.produce(reference='style', order=['style','view1','view2'],
                              regions={'cloth':[0,0,1,1]},changes=True)
        ref, a, b = doc['rows']
        self.assertNotIn('changes',ref)
        self.assertEqual(a['texture'],dict(horizontal=225,vertical=0))
        cloth = b['regions']['cloth']
        self.assertEqual(cloth['texture'],dict(horizontal=0,vertical=225))
        self.assertEqual(cloth['minusBaseline']['texture'],dict(horizontal=-225,vertical=225))
        self.assertEqual(cloth['minusReference']['texture'],dict(horizontal=0,vertical=225))
        self.assertEqual(cloth['changedPixels'],32)
        self.assertEqual(cloth['peak'],100)

    def test_local_changes_and_protection(self):
        for i,path in enumerate(self.paths.values()):
            patch = Image.new('RGB',(100,100),'black')
            if i:
                patch.putpixel((13,70),(255,255,255))
            patch.save(path)
        result, doc = self.produce(regions={'ink':[.13,.7,.14,.71],'paper':[.14,.70,.9,.9]},
                                   changes=True, protected=[10,20,15,40])
        self.assertEqual(result['protectedChanged'], {'view2':0})
        b = doc['rows'][1]
        self.assertEqual(b['changes'],dict(pixels=1,boundsPx=[13,70,14,71],peakXY=[13,70],
                                           peak=100,metric='Lab76'))
        ink = b['regions']['ink']
        self.assertEqual(ink['boxPx'],[13,70,14,71])
        self.assertEqual(ink['changedPixels'],1)
        self.assertEqual(ink['peakXY'],[13,70])
        self.assertEqual(ink['meanDifference'],100)
        self.assertEqual(ink['minusBaseline']['texture'],dict(horizontal=None,vertical=None))
        self.assertEqual(b['regions']['paper']['changedPixels'],0)

    def test_invisible_change_survives_source_check(self):
        for i,path in enumerate(self.paths.values()):
            Image.new('RGBA',(8,8),(i,0,0,0)).save(path)
        result, doc = self.produce(changes=True, protected=[0,0,8,8])
        self.assertEqual(result['protectedChanged'],{'view2':64})
        self.assertEqual(doc['rows'][1]['changes'],dict(pixels=0,boundsPx=None,peakXY=None,
                                                         peak=0,metric='Lab76'))

    def test_blind_hides_region_names_and_comparison_direction(self):
        _,a = self.produce(blind=True,changes=True,regions={'revealing name':[0,0,1,1]})
        _,b = self.produce(blind=True,regions={'private':[0,0,1,1]},order=['view2','view1'])
        self.assertEqual(a['boardSha256'], b['boardSha256'])
        self.assertIn('changes', a['rows'][1])
        self.assertNotIn('changes', b['rows'][1])

    def test_error_map_adapter(self):
        Image.new('RGB',(480,240),'red').save(self.paths['view2'])
        def adapter(a,b):
            self.assertEqual(a.shape,(16,32,3))
            self.assertEqual(a.dtype,np.uint8)
            self.assertEqual(a.max(),0)
            self.assertEqual(b[0,0].tolist(),[255,0,0])
            error = np.zeros((16,32),np.float32)
            error[7,13] = .875
            return error
        with self.assertRaises(ValueError):
            self.produce(flipPpd=60)
        _, doc = self.produce(adapter=adapter,width=32,flipPpd=60,regions={'sample':[.25,0,.5,.5]})
        sample = doc['rows'][1]['regions']['sample']
        self.assertEqual(sample['peakXY'], [13,7])
        self.assertEqual(sample['meanDifference'], .875/64)
        self.assertEqual(doc['rows'][1]['changes'],dict(pixels=512,boundsPx=[0,0,32,16],
                                                         peakXY=[13,7],peak=.875,metric='FLIP',flipPpd=60))
        for bad in (np.zeros((1,1)),np.full((16,32),np.nan),np.full((16,32),1.1)):
            with self.assertRaises(ValueError):
                self.produce(adapter=lambda a,b:bad,width=32)
            self.assertFalse(list(self.out.iterdir()))

    def test_change_geometry_and_invalid_regions(self):
        Image.new('RGB',(480,280),'white').save(self.paths['view2'])
        for patch in (dict(changes='yes'),dict(changes=True),dict(regions=[]),dict(regions={' ':[]}),
                      dict(regions={'wing':[.5,0,.5,1]}),dict(reference='view1',changes=True)):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                self.produce(**patch)
        _, doc = self.produce(regions={str(i):[0,0,.5,.5] for i in range(7)})
        self.assertEqual(doc['rows'][1]['regions']['6']['boxPx'],[0,0,160,94])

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
