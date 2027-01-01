"""Verify Vietnamese shaping, bearing correction and role sharing in the local renderer."""
from pathlib import Path
import shutil
import tempfile
import unicodedata
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from art_vector import vector_set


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
                    (self.first,'text',' '), (self.first,'style','missing'), (self.second,'align','?')]:
                with self.subTest(key=key), patch.dict(target, {key:value}), self.assertRaises(ValueError):
                    self.compose()
            run.assert_not_called()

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
