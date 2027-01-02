"""Validate editable shape composition with a real local Inkscape where available."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from art_vector import vector_set


class PressureTest(unittest.TestCase):
    def test_opt_in_and_taper(self):
        from art_vector import ink_outline
        pen = dict(points=[[0,0],[20,0],[25,0],[50,0]], pressure=[.5,.9,.1,.6],
                   width=20, taper=[10,10], fit=0)
        original = ink_outline(pen)
        self.assertEqual(original, ink_outline(dict(pen,pressureDamping=0)))
        damped = ink_outline(dict(pen,pressureDamping=7))
        self.assertNotEqual(original, damped)
        self.assertTrue(damped.startswith('M0,0 '))
        self.assertIn('50,0', damped)
        self.assertEqual(pen['pressure'], [.5,.9,.1,.6])
        for invalid in (-1,True,'10',float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                ink_outline(dict(pen,pressureDamping=invalid))

    def test_lift_is_a_boundary(self):
        from art_vector import _ink_damp
        samples = [((i,0),p) for i,p in enumerate([.2,.9,.3,0,.8,.4,.6])]
        smooth = _ink_damp(samples,2)
        self.assertEqual(smooth[:4], _ink_damp(samples[:4],2))
        self.assertEqual(smooth[3:], _ink_damp(samples[3:],2))
        for i in (0,3,-1):
            self.assertEqual(samples[i], smooth[i])
        self.assertLess(smooth[1][1], samples[1][1])
        self.assertGreater(smooth[5][1], samples[5][1])
        self.assertEqual([p for p,_ in smooth],[p for p,_ in samples])
        self.assertEqual(smooth, _ink_damp(samples[::-1],2)[::-1])

    def test_subdivision_and_uneven_spacing(self):
        from art_vector import _ink_damp
        ramp = [((s,0),.2+s*.03) for s in [0,1,8,15,19]]
        for (_,a),(_,b) in zip(ramp, _ink_damp(ramp,4)):
            self.assertAlmostEqual(a,b)
        stroke = [((0,0),.2),((4,3),.8),((10,3),.5)]
        split = [stroke[0],((2,1.5),.5),*stroke[1:]]
        self.assertAlmostEqual(_ink_damp(stroke,2)[1][1],_ink_damp(split,2)[2][1])


class VectorTest(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Optional Pillow")
        self.image = Image
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.input = self.root / 'circles.svg'
        self.input.write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="160" height="100">
            <defs><circle id="reference" r="9"/></defs>
            <g id="group">
              <circle id="body" cx="50" cy="50" r="40" fill="#003377"/>
              <circle id="lens" cx="90" cy="50" r="40" fill="#884400"/>
              <rect id="bar" x="62" y="15" width="12" height="70" fill="#003399"/>
            </g>
        </svg>''', encoding='utf8')

    def test_missing_pen_data(self):
        pen = dict(points=[[10,10],[20,20]], name='line', width=2, stroke='#884422', pressureDamping=3)
        with self.assertRaisesRegex(ValueError,'requires recorded pen pressure'):
            vector_set('inkscape',dict(widths=[160],curves=[pen]),dict(svg=self.input),self.root)

    @unittest.skipUnless(shutil.which("inkscape"), "Local Inkscape")
    def test_damped_width_proof(self):
        curve = dict(points=[[14,12],[32,12],[50,12],[68,12],[86,12]], pressure=[.3,.3,1,.3,.3],
                     name='line',width=20,stroke='#ff0000',fit=0)
        def thickness(item):
            report = vector_set('inkscape',dict(widths=[160],curves=[item]),dict(svg=self.input),self.root)
            self.assertEqual(report['strokes'][0].get('pressureDamping'),item.get('pressureDamping'))
            with self.image.open(self.root/'160.png') as proof:
                return sum(proof.convert('RGB').getpixel((50,y))==(255,0,0) for y in range(23))
        self.assertGreater(thickness(curve),thickness(dict(curve,pressureDamping=15)))

    def test_pen_geometry(self):
        from art_vector import ink_outline
        pen = dict(points=[[0,0],[100,0]], pressure=[1,0], width=30, taper=[100,0])
        self.assertIn('50,3.75',ink_outline({**pen,'fit':0}))
        pen.update(points=[[0,0],[100,0],[0,0]],pressure=[1,1,1],taper=[0,0])
        path = ink_outline(pen)
        self.assertEqual(path.count('M'),2)
        self.assertIn('A15,15',path)
        for bad in (dict(width=-1),dict(pressure=[1]),dict(pressure=[1,1,2]),
                    dict(angle=float('nan')),dict(aspect=0),dict(pressure=[0,0,0])):
            with self.assertRaises(ValueError):
                ink_outline({**pen,**bad})

    @unittest.skipUnless(shutil.which("inkscape"), "Local Inkscape")
    def test_turn_round_trip(self):
        pen = dict(name='turn',points=[[10,70],[100,70],[10,70]],pressure=[1,1,1],
                   width=20,stroke='#ff0000')
        result = vector_set('inkscape',dict(widths=[160],curves=[pen]),dict(svg=self.input),self.root)
        self.assertEqual(result['strokes'][0]['samples'],3)
        with self.image.open(self.root/'160.png') as proof:
            for x,y in [(87,63),(87,77),(108,70)]:
                self.assertEqual(proof.convert('RGB').getpixel((x,y)),(255,0,0))

    def compose(self, *operations):
        recipe = dict(widths=[160], booleans=[dict(op=op,ids=ids) for op,ids in operations])
        return vector_set('inkscape', recipe, dict(svg=self.input), self.root)

    def test_invalid_operands(self):
        with patch("art_vector.subprocess.run") as run:
            for ids in (['body','body'], ['group','body'], ['reference','body'], 'ab',
                        ['body','unknown'], ['body','a,b'], ['body'], [[], 'body']):
                with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, 'distinct'):
                    self.compose(('union', ids))
            run.assert_not_called()

    def test_successful_exit_without_edit(self):
        def ignore(*args, **kwargs):
            shutil.copy(self.input, self.root / "boolean.svg")
            return type("Exit", (), dict(stdout=b""))

        with patch("art_vector.subprocess.run", side_effect=ignore):
            with self.assertRaisesRegex(ValueError, 'one named path'):
                self.compose(('difference', ['body','lens']))

    @unittest.skipUnless(shutil.which("inkscape"), "Local Inkscape")
    def test_chain_and_render(self):
        evidence = self.compose(('union', ['body', 'lens']), ('difference', ['body', 'bar']))
        self.assertEqual([item['result'] for item in evidence['booleans']], ['body', 'body'])
        root = ET.parse(self.root / 'editable.svg')
        self.assertTrue(root.find(".//{*}path[@id='body']").get("d"))
        for key in ['bar', 'lens']:
            self.assertIsNone(root.find(".//*[@id='" + key + "']"))
        with self.image.open(self.root / "160.png") as png:
            alpha = png.convert("RGBA").getchannel("A")
            self.assertEqual([alpha.getpixel((x,50)) for x in (40,68,105)], [255,0,255])

    @unittest.skipUnless(shutil.which("inkscape"), "Local Inkscape")
    def test_consumed_name(self):
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.compose(('intersection',['body','lens']), ('exclusion',['body','lens']))


if __name__ == "__main__":
    unittest.main()
