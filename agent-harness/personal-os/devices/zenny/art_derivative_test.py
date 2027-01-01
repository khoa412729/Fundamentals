"""Exercise actual GLB generation using Blender in a temporary project.

Run blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P art_derivative_test.py
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

try:
    import bpy
except ImportError:
    bpy = None

if bpy:
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import art_surface as studio


@unittest.skipUnless(bpy, 'Requires Blender')
class Derivative(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.source = self.base / 'source.glb'
        self.dest = self.base / 'output'
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2)
        self.obj = bpy.context.object

    def export(self):
        bpy.ops.export_scene.gltf(filepath=str(self.source), export_format='GLB')

    def convert(self, *args):
        previous = hashlib.sha256(self.source.read_bytes()).digest()
        argv = ['studio', '--', str(self.dest), '--derive', '--model', str(self.source), *args]
        try:
            with patch.object(sys, 'argv', argv):
                studio.main()
        finally:
            self.assertEqual(previous, hashlib.sha256(self.source.read_bytes()).digest())

    def test_generated_uv_collision_reopen(self):
        layers = self.obj.data.uv_layers
        while layers:
            layers.remove(layers[0])
        self.export()
        self.convert('--ratio', '0.6')
        report = json.loads((self.dest / 'game.json').read_bytes())
        self.assertGreater(report['sourceTriangles'], report['gameTriangles'])
        self.assertGreater(report['collisionTriangles'], 0)
        self.assertTrue(next(iter(report['objects'].values()))['generatedUV'])
        self.assertTrue((self.dest / 'game.png').stat().st_size)
        self.assertTrue((self.dest / 'game.blend').is_file())
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(self.dest / 'game.glb'))
        obj, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        self.assertTrue(obj.data.uv_layers)
        self.assertEqual(len(obj.data.loop_triangles), report['gameTriangles'])
        with self.assertRaises(FileExistsError):
            self.convert()

    def test_shape_keys_preserved(self):
        self.obj.shape_key_add(name='Basis')
        target = self.obj.shape_key_add(name='Smile')
        target.data[0].co.x += 0.12
        self.export()
        with self.assertRaisesRegex(ValueError, 'morph'):
            self.convert()
        self.assertFalse((self.dest / 'game.blend').exists())

    def test_nonfinite_ratio(self):
        self.export()
        with self.assertRaises(SystemExit):
            self.convert('--ratio', 'nan')
        self.assertFalse(self.dest.exists())

    def test_planar_proxy(self):
        bpy.ops.mesh.primitive_plane_add()
        self.assertIsNone(studio.hull(bpy.context.object.data))

    def test_skin_preflight(self):
        with self.assertRaisesRegex(ValueError, 'skinning'):
            self.artificial_glb({'skins':[{}]})

    def test_external_buffer_preflight(self):
        with self.assertRaisesRegex(ValueError, 'external'):
            self.artificial_glb({'buffers':[{'uri':'unpacked.bin'}]})

    def artificial_glb(self, fields):
        blob = json.dumps(fields).encode()
        blob += b' ' * (-len(blob) % 4)
        self.source.write_bytes(struct.pack('<4sIII4s', b'glTF', 2, len(blob)+20, len(blob), b'JSON') + blob)
        self.convert()


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Derivative)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError('Derivative checks failed')
