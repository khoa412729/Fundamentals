"""Run python -B art_paint_test.py with Pillow. Include -v for individual checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

import art_paint as paint
from scoped_client_test import check_pixels

BASE = Path(__file__).resolve().parent


class PhysicalPaint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.worker = b"\n".join((BASE/f).read_bytes() for f in ("art_plan.py", "art_physical.py"))
        for name in ("bristle", "wet"):
            folder = cls.root/name
            folder.mkdir()
            (folder/"plan.json").write_bytes((BASE/"studies"/(name+".json")).read_bytes())
            subprocess.run([sys.executable, "-I", "-B", "-S", "-", folder],
                           input=cls.worker, check=True)

    def test_dry_compatibility(self):
        check_pixels(self.root/"bristle"/"final.png")
        for name in ("bristle", "wet"):
            folder = self.root/name
            layers, digest = paint.load(folder/"editable.ora")
            self.assertEqual(digest, json.loads((folder/"done.json").read_bytes())["ora"])
            self.assertGreater(len(layers), 1)
            with Image.open(folder/"final.png") as image:
                self.assertEqual(paint.compose(layers).tobytes(), image.convert("RGBA").tobytes())

    def test_revise(self):
        source = self.root/"bristle"/"editable.ora"
        folder = self.root/"revised"
        layers, digest = paint.load(source)
        receipt = paint.revise(source, folder, hide=[1], opacity=[(0, .63)], additions=[source])
        revised, result = paint.load(folder/"editable.ora")
        self.assertEqual(result, receipt["ora"])
        self.assertEqual(len(revised), len(layers)*2-1)
        self.assertEqual(revised[0].opacity, .63)
        self.assertFalse(revised[1].visible)
        self.assertEqual(layers[0].pixels.tobytes(), revised[0].pixels.tobytes())
        with self.assertRaises(FileExistsError):
            paint.revise(source, folder)
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)

    def test_offset_and_blend_roundtrip(self):
        source = self.root/"bristle"/"editable.ora"
        original, _ = paint.load(source)
        for mode in ("screen","multiply","overlay"):
            folder = self.root/mode
            paint.revise(source,folder,blend=[(0,mode)],offset=[(0,8,-3)])
            changed,_ = paint.load(folder/"editable.ora")
            self.assertEqual((changed[0].blend,changed[0].x,changed[0].y),(mode,8,-3))
            self.assertEqual(original[0].pixels.tobytes(),changed[0].pixels.tobytes())
            self.assertNotEqual(paint.compose(original).tobytes(),paint.compose(changed).tobytes())

    def test_incompatible(self):
        source = self.root/"bristle"/"editable.ora"
        for bad in [dict(opacity=[(0, float("nan"))]),dict(hide=[-1]),
                    dict(additions=[self.root/"wet"/"editable.ora"])]:
            with self.assertRaises(ValueError):
                paint.revise(source, self.root/"bad", **bad)
        self.assertFalse((self.root/"bad").exists())

    def test_embedded(self):
        program = b"__name__='studio'\n" + self.worker + b"\n" + (BASE/"art_paint.py").read_bytes()
        program += b"\nfolder=Path(sys.argv[-1])\nrevise(folder/'wet'/'editable.ora',folder/'embedded')\n"
        subprocess.run([sys.executable, "-I", "-B", "-", self.root], input=program, check=True)
        self.assertTrue((self.root/"embedded"/"revision.json").exists())


if __name__ == "__main__":
    unittest.main()
