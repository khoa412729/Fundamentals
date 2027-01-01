"""Offline graph and ORM preparation, no external assets or engine required."""
import json
from pathlib import Path
import tempfile
import unittest

import art_material as materials

try:
    from PIL import Image
except ImportError:
    Image = None


class Graphs(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / 'source.ptex'

    def test_create_inspect_nested_revision(self):
        preset = dict(mode='create', color='cc9911', metallic=.74, roughness=.37, accent='c87e44')
        created = materials.material_task(preset, {}, self.root)
        self.assertEqual((created['nodes'], created['connections'], created['rendered']), (5, 4, False))
        graph = json.loads((self.root / 'material.ptex').read_bytes())
        wrapper = dict(type='graph', nodes=[graph], connections=[], texture='res://assets/shell.png')
        self.source.write_text(json.dumps(wrapper))
        initial = self.source.read_bytes()
        inputs = {'graph': self.source}
        result = materials.material_task(dict(mode='inspect'), inputs, self.root)
        report = json.loads((self.root / result['main']).read_bytes())
        self.assertEqual(result['references'], ['res://assets/shell.png'])
        self.assertTrue(any(n['node'] == ['Surface', 'Pigment'] for n in report['nodes']))
        edits = [dict(node=['Surface', 'Pigment'], parameter=['gradient', 'points', 1, 'r'], value=.9),
                 dict(node=['Surface', 'Grain'], parameter=['scale_y'], value=8)]
        revised = materials.material_task(dict(mode='revise', edits=edits), inputs, self.root)
        self.assertEqual(self.source.read_bytes(), initial)
        self.assertEqual(revised['sourceSha256'], result['sourceSha256'])
        self.assertEqual(revised['changes'][1]['before'], 3)
        saved = json.loads((self.root / revised['main']).read_text())
        self.assertEqual(saved['nodes'][0]['connections'], graph['connections'])
        nodes = {n['name']: n for n in saved['nodes'][0]['nodes']}
        self.assertEqual(nodes['Grain']['parameters']['scale_y'], 8)
        self.assertEqual(nodes['Pigment']['parameters']['gradient']['points'][1]['r'], .9)
        with self.assertRaises(FileExistsError):
            materials.material_task(dict(mode='revise', edits=edits), inputs, self.root)

    def test_invalid_graphs(self):
        for raw in ('{"type":"graph","type":"graph","nodes":[]}',
                    '{"type":"graph","nodes":[],"connections":[{"from":"A","from_port":0}]}',
                    '{"type":"graph","nodes":[{"name":"N","type":"a"},{"name":"N","type":"b"}]}'):
            self.source.write_text(raw)
            with self.assertRaises(ValueError):
                materials.material_task(dict(mode='inspect'), {'graph': self.source}, self.root)
        with self.assertRaises(ValueError):
            materials.material_task(dict(mode='create', roughness=1.1), {}, self.root)

    def test_only_numeric_parameters(self):
        source = materials._new_material({})
        self.source.write_text(json.dumps(source))
        for parameter, value in [(['flags_transparent'], 1), (['unknown'], 1),
                                 (['albedo_color','type'], 1), (['size'], float('inf')), (['size'], False)]:
            edit = dict(node=['Material'], parameter=parameter, value=value)
            with self.assertRaises(ValueError):
                materials.material_task(dict(mode='revise', edits=[edit]), {'graph': self.source}, self.root)
        self.assertFalse((self.root / 'revised.ptex').exists())


@unittest.skipIf(Image is None, 'Pillow required for PNG readback')
class Packing(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.a = self.root / 'a.png'
        self.r = self.root / 'r.png'
        self.m = self.root / 'm.png'

    def test_channels(self):
        Image.new('RGB', (4, 5), (200, 200, 200)).save(self.a)
        Image.new('RGBA', (4, 5), (16, 25, 150, 19)).save(self.r)
        Image.new('I;16', (4, 5), 65535).save(self.m)
        recipe = dict(mode='orm', channels=dict(roughness='A'))
        r = materials.material_task(recipe, dict(ao=self.a, roughness=self.r, metallic=self.m), self.root)
        self.assertEqual(r['channels'], dict(R='ao', G='roughness', B='metallic'))
        with Image.open(self.root / r['main']) as packed:
            self.assertEqual(packed.getpixel((3, 4)), (200, 19, 255))

    def test_defaults_and_invalid_inputs(self):
        Image.new('RGB', (5, 5), (1, 2, 3)).save(self.r)
        Image.new('L', (4, 5), 120).save(self.m)
        recipe = dict(mode='orm', defaults=dict(ao=1))
        with self.assertRaisesRegex(ValueError, 'resolution'):
            materials.material_task(dict(recipe, channels=dict(roughness='R')),
                                    dict(roughness=self.r, metallic=self.m), self.root)
        with self.assertRaisesRegex(ValueError, 'channel'):
            materials.material_task(recipe, dict(roughness=self.r, metallic=self.m), self.root)
        with self.assertRaisesRegex(ValueError, 'default'):
            materials.material_task(recipe, dict(metallic=self.m), self.root)
        recipe['defaults']['roughness'] = .5
        result = materials.material_task(recipe, dict(metallic=self.m), self.root)
        self.assertEqual(result['ranges'], dict(ao=(255,255), roughness=(128,128), metallic=(120,120)))


if __name__ == '__main__':
    unittest.main()
