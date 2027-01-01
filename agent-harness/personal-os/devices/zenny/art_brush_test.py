"""Focused source tests. No access to a live Krita profile."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from PIL import Image

from art_brush import render
from art_plan import expand, selection_bytes
from art_retouch import propose
import upgrade_art_plugin as plugin

SAMPLE = (Path(__file__).parent/"studies"/"brush.json").read_bytes()


class Brushes(unittest.TestCase):
    def test_controls(self):
        plan, strokes = expand(SAMPLE)
        self.assertEqual(len(strokes), 14)
        first = strokes[11]
        self.assertEqual(first["flow"], .8)
        self.assertEqual(first["rotation"], 25)
        self.assertEqual(first["preset"], "b) Basic-5 Size")
        self.assertEqual(first["path"][0][2], .1)
        self.assertEqual(first["path"][6][2], 1)
        self.assertNotEqual(first["path"][0][1], .6*199)
        for bad in ({"rotation":float("nan")}, {"preset":"bad\n"}, {"flow":2},
                    {"paths":[]}, {"paths":[[[1,1],[0,0,2]]]}, {"taper":-1}, {"script":"draw"}):
            with self.subTest(change=bad), self.assertRaises(ValueError):
                op = dict(plan["ops"][1], **bad)
                expand(json.dumps(dict(plan, ops=[op])))
        with self.assertRaises(ValueError):
            expand(json.dumps(dict(plan, backend="PHYSICAL_PAINT")))

    def test_selection(self):
        vertices = [[0,0],[.5,0],[.5,.5],[1,.5],[1,1],[0,1]]
        expected = bytes([255,0,255,255])
        for v in [vertices, vertices[::-1]]:
            self.assertEqual(selection_bytes(v,2,2), expected)
        for invalid in [[], [[.2,.1]]*3, [[0,0],[1,2],[0,1]]]:
            with self.assertRaises(ValueError):
                selection_bytes(invalid, 2, 2)

    def test_ground_and_openraster(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            base = Image.new("RGBA", (320,200), (11,22,33,255))
            base.save(root/"base.png")
            out = root/"draft"
            render(SAMPLE, out, ground=root/"base.png", tilt=(.4,.5))
            with ZipFile(out/"editable.ora") as archive:
                self.assertEqual(archive.namelist()[0], "mimetype")
                self.assertIsNone(archive.testzip())
                stack = ET.fromstring(archive.read("stack.xml")).find("stack")
                self.assertEqual([s.get("name") for s in stack], ["Study","Paper","Ground"])
                image = Image.new("RGBA", base.size)
                for item in reversed(stack):
                    image.alpha_composite(Image.open(BytesIO(archive.read(item.get("src")))))
                self.assertEqual(image.tobytes(), Image.open(out/"final.png").tobytes())
                self.assertEqual(archive.read("mergedimage.png"), (out/"final.png").read_bytes())
            mask = selection_bytes(json.loads(SAMPLE)["selection"], *image.size)
            changed = (np.asarray(image) != np.asarray(base)).any(axis=2).ravel()
            self.assertTrue(changed.any())
            self.assertFalse(changed[np.frombuffer(mask, dtype=np.uint8)==0].any())
            with self.assertRaises(FileExistsError):
                render(SAMPLE, out)

    def test_follow_form(self):
        ground = np.zeros((96, 128, 3), np.uint8)
        target = ground.copy()
        target[8:50, :] = 200
        polygon = [[.5,0],[1,0],[1,1],[.5,1]]
        study = propose(target, ground, [10, 5], 8, polygon, True)
        plan, strokes = expand(json.dumps(study.plan))
        self.assertEqual(plan["selection"], polygon)
        self.assertTrue(strokes)
        for mark in strokes:
            self.assertGreaterEqual(mark["path"][1][0], 64)
            self.assertLess(mark["path"][0][2], mark["path"][1][2])


class Plugin(unittest.TestCase):
    def test_recovery(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp).resolve()
            prior = {key: (key+"\r\n").encode() for key in plugin.PARTS}
            for key,data in prior.items():
                (folder/key).write_bytes(data)
            backup = folder/"backup"
            with self.assertRaises(ValueError):
                plugin.update(folder, backup)
            self.assertFalse(backup.exists())
            pins = {key:hashlib.sha256((key+"\n").encode()).hexdigest() for key in prior}
            with patch.object(plugin, "PRIOR", pins):
                plugin.update(folder, backup)
                self.assertEqual(plugin.read_pair(backup), prior)
                (folder/"__init__.py").write_bytes(b"new local edits")
                with self.assertRaises(ValueError):
                    plugin.update(folder, backup, True)
                (folder/"__init__.py").write_bytes(prior["__init__.py"])
                plugin.update(folder, backup, True)
                self.assertEqual(plugin.read_pair(folder), prior)
                original = plugin.replace

                def interrupt_second(path, data):
                    if path.name == "__init__.py":
                        raise OSError("locked")
                    original(path, data)

                with patch.object(plugin, "replace", interrupt_second), self.assertRaises(OSError):
                    plugin.update(folder, folder/"second")
                self.assertEqual(plugin.read_pair(folder), prior)


if __name__ == "__main__":
    unittest.main()
