"""Verify Vietnamese shaping, bearing correction and role sharing in the local renderer."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from art_vector import _type_balance, _type_words, vector_set


class BreakTests(unittest.TestCase):
    def test_balanced_lines_use_paragraph_context(self):
        # Greedy would pack the first three words into a single line.
        metrics = {word: (1, 2, 3) for word in 'abcd'}
        self.assertEqual(_type_balance(list('abcd'), metrics, 8), ['a b', 'c d'])

    def test_nonbreaking_space_quotes_and_joined_glyphs(self):
        self.assertEqual(_type_words('Đêm\u00a008 “ Nhịp chuông ”\t🧑‍🎨', ['Nhịp chuông']),
                         ['Đêm\u00a008', '“ Nhịp chuông ”', '🧑‍🎨'])

    def test_keep_normalizes_and_handles_overlaps(self):
        keep = [unicodedata.normalize('NFD', 'Nhịp chuông'), 'chuông ở']
        self.assertEqual(_type_words('Nhịp chuông ở bến. Nhịp  chuông!', keep),
                         ['Nhịp chuông ở', 'bến.', 'Nhịp chuông!'])
        self.assertEqual(_type_words('Cha bàn', ['a b']), ['Cha', 'bàn'])


class TypeTests(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Optional Pillow')
        self.image = Image
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        self.src = self.out/'source.svg'
        self.src.write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="240">
            <defs><linearGradient id="legend"><stop offset="0" stop-color="#ff0000"/></linearGradient></defs>
            <rect width="5" height="5" fill="#0000ff"/></svg>''', encoding='utf8')
        self.style = dict(family='DejaVu Sans', size=90, fill='#ff0000', tracking=.015,
                          wordSpacing=.08, leading=1.25, italic=True)
        self.first = dict(id='name', style='display', box=[20, 10, 360, 130], align='center',
                          text=unicodedata.normalize('NFD', 'Nhịp chuông\nBến cảng'))
        self.second = dict(id='mark', style='display', box=[20, 140, 360, 90], text='Ở',
                           align='right', vertical='bottom', nudge=[-4, -8])
        self.recipe = dict(widths=[400], grounds=['ffffff'],
                           palette={'#FF0000':'#0000ff', '#0000ff':'#ff0000'},
                           typography=dict(styles=dict(display=self.style), blocks=[self.first,self.second]))

    def compose(self):
        return vector_set('inkscape', self.recipe, dict(svg=self.src), self.out)

    def test_invalid_type_never_reaches_renderer(self):
        with patch('art_vector.subprocess.run') as run:
            for target, key, value in [(self.first,'id','legend'), (self.second,'id','name'),
                    (self.style,'family','url(https://x)'), (self.style,'fill','url(#legend)'),
                    (self.style,'size',0), (self.style,'tracking',float('nan')), (self.first,'box',[0,0,-3,1]),
                    (self.first,'wrap',True), (self.first,'keep','Nhịp chuông'), (self.first,'keep',[{}]),
                    (self.first,'keep',['   ']), (self.first,'keep',['ngắt\ndòng']),
                    (self.first,'text',' '), (self.first,'style','missing'), (self.second,'align','?')]:
                with self.subTest(key=key), patch.dict(target, {key:value}), self.assertRaises(ValueError):
                    self.compose()
            run.assert_not_called()

    @unittest.skipUnless(shutil.which('inkscape'), 'Local Inkscape')
    def test_balanced_editable_paragraphs_and_role_fit(self):
        self.first.update(text=unicodedata.normalize('NFD', 'Nhịp chuông ở bến đêm.\nMây'),
                          keep=['Nhịp chuông', 'bến đêm.'], wrap='balanced', box=[0,0,112,135])
        self.style.update(size=40, italic=False)
        with patch('art_vector.subprocess.run', wraps=subprocess.run) as run:
            first, other = self.compose()['typography']
            # One extra query for all unique words and pairs, regardless of line count.
            self.assertEqual(sum('--query-all' in call.args[0] for call in run.call_args_list), 3)
        self.assertEqual(first['size'], other['size'])
        self.assertLess(first['size'], 40)
        self.assertEqual(first['lines'][0], 'Nhịp chuông')
        self.assertEqual(first['lines'][-1], 'Mây')
        self.assertTrue(any('bến đêm.' in row for row in first['lines']))
        self.assertEqual(' '.join(first['lines']), 'Nhịp chuông ở bến đêm. Mây')
        self.assertEqual(len(first['lineWidths']), len(first['lines']))
        self.assertLessEqual(max(first['lineWidths']), 112.001)
        self.assertNotIn('lines', other)
        root = ET.parse(self.out/'editable.svg')
        lines = root.find(".//{*}g[@id='name']")
        self.assertEqual([t.text for t in lines], first['lines'])
        with self.image.open(self.out/'400.png') as image:
            self.assertIsNotNone(image.crop((10,0,112,135)).getbbox())

    @unittest.skipUnless(shutil.which('inkscape'), 'Local Inkscape')
    def test_shared_baseline(self):
        self.first.update(text='Ổ', baseline=140, box=[0,0,150,140])
        self.second.update(text='x', baseline=140, box=[200,0,150,140], nudge=[0,0])
        for report in self.compose()['typography']:
            self.assertAlmostEqual(report['baseline'], 140)
        root = ET.parse(self.out/'editable.svg')
        for name in ['name', 'mark']:
            group = root.find(".//{*}g[@id='" + name + "']")
            offset = float(group.get('transform').split(' ')[1].rstrip(')'))
            self.assertAlmostEqual(offset+float(group[0].get('y')), 140)

    @unittest.skipUnless(shutil.which('inkscape'), 'Local Inkscape')
    def test_real_text_bounds_and_palette(self):
        original = self.src.read_bytes()
        result = self.compose()
        first, second = result['typography']
        self.assertEqual(original, self.src.read_bytes())
        self.assertLess(first['size'], 90)
        self.assertEqual(first['size'], second['size'])
        self.assertGreater(first['lineGaps'][0], 0)
        svg = ET.parse(self.out/'editable.svg')
        labels = svg.findall('.//{*}text')
        self.assertEqual([t.text for t in labels], ['Nhịp chuông', 'Bến cảng', 'Ở'])
        self.assertEqual(labels[0].get('fill'), '#0000ff')
        self.assertEqual(svg.find('.//{*}rect').get('fill'), '#ff0000')
        self.assertEqual(svg.find('.//{*}stop').get('stop-color'), '#0000ff')
        with self.image.open(self.out/'400.png') as image:
            alpha = image.convert('RGBA').getchannel('A')
            left, top, right, bottom = alpha.crop((0, 6, 400, 140)).getbbox()
            self.assertAlmostEqual((left+right)/2, 200, delta=2)
            self.assertAlmostEqual(top+6, 10, delta=2)
            self.assertGreaterEqual(left, 18)
            left, top, right, bottom = alpha.crop((0, 140, 400, 240)).getbbox()
            self.assertAlmostEqual(right, 376, delta=2)
            self.assertAlmostEqual(bottom+140, 222, delta=2)


if __name__ == '__main__':
    unittest.main()
