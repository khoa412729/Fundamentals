"""Focused source tests. No access to a live Krita profile."""
import hashlib
from io import BytesIO
import json
import subprocess
import sys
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


class WetPaint(unittest.TestCase):
    """Exercise the isolated installed worker, without PIL or NumPy in its process."""
    def setUp(self):
        base = Path(__file__).parent
        self.code = (base/'art_plan.py').read_bytes()+b'\n'+(base/'art_physical.py').read_bytes()
        self.plan = dict(version=1,backend="PHYSICAL_PAINT",seed=16,canvas=[88,70],
                         space="normalized",batch=2,wet=dict(grain=.4),ops=[
            dict(op='stroke',layer='Silk',colors=['317899'],width=25,path=[[.4,.1],[.4,.9]]),
            dict(op='stroke',layer='Silk',colors=['d39916'],width=12,path=[[.05,.42],[.95,.52]])])
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def paint(self, name, plan, cancel=False):
        root = self.root/name
        root.mkdir()
        (root/'plan.json').write_text(json.dumps(plan))
        if cancel:
            (root/'cancel').touch()
        subprocess.run([sys.executable,'-I','-B','-S','-',str(root)],input=self.code,check=True)
        report = json.loads((root/'done.json').read_bytes())
        if cancel:
            self.assertEqual(report['status'],'CANCELLED')
            for f in ('editable.ora','final.png'):
                self.assertFalse((root/f).exists())
            return
        for path,key in [('editable.ora','ora'),('final.png','png'),('journal.jsonl','journal')]:
            self.assertEqual(hashlib.sha256((root/path).read_bytes()).hexdigest(),report[key])
        return report

    def test_materials(self):
        report = self.paint('wet',self.plan)
        self.paint('cancel',self.plan,True)
        self.assertEqual(report['ora'],self.paint('again',self.plan)['ora'])
        for patch in [dict(wet=dict(drying=1)),dict(wet=dict(diffusion=0)),
                      *[dict(ops=[self.plan['ops'][0],dict(self.plan['ops'][1],**change)])
                        for change in [dict(load=.5),dict(pickup=0),dict(water=0),
                                       dict(tilt=.7,rotation=75)]]]:
            with self.subTest(patch=patch):
                self.assertNotEqual(report['png'],
                                    self.paint(str(len(list(self.root.iterdir()))),
                                               dict(self.plan,**patch))['png'])

    def test_mask_and_layers(self):
        self.plan.update(selection=[[0,0],[.5,0],[.5,1],[0,1]])
        self.plan['ops'][-1]['layer']='Gold'
        report = self.paint('masked',self.plan)
        self.assertEqual(report['outsideSelectionChanged'],0)
        self.assertEqual(report['layers'],['Gold','Silk','Paper'])
        with ZipFile(self.root/'masked'/'editable.ora') as layers:
            stack = ET.fromstring(layers.read('stack.xml')).find('stack')
            image = Image.new('RGBA',(88,70))
            for item in reversed(stack):
                image.alpha_composite(Image.open(BytesIO(layers.read(item.get('src')))).convert('RGBA'))
            merged = Image.open(BytesIO(layers.read('mergedimage.png')))
            self.assertEqual(image.convert('RGB').tobytes(),merged.tobytes())
            self.assertEqual(merged.crop((44,0,88,70)).getcolors(),[(44*70,(243,232,212))])

    def test_schema(self):
        for bad in [dict(wet=None),dict(wet=dict(source='file')),
                    dict(wet=dict(grain=False)),dict(backend='KRITA_NATIVE'),
                    dict(layerStyles={}),dict(ops=[dict(self.plan['ops'][0],water=-1)])]:
            with self.assertRaises(ValueError):
                expand(json.dumps(dict(self.plan,**bad)))
        style = json.loads((Path(__file__).parent/'studies/glaze.json').read_bytes())
        expand(json.dumps(style))
        for bad in [dict(Study=dict(blend='no')),dict(Study=dict(opacity=2)),dict(Unknown={})]:
            with self.assertRaises(ValueError):
                expand(json.dumps(dict(style,layerStyles=bad)))


class Plugin(unittest.TestCase):
    def test_upgrade_130_and_reject_mixed_pair(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp).resolve()
            backup = folder/'archive'
            pair = {key: (key+" 1.3\r\n").encode() for key in plugin.PARTS}
            def digest(data):
                return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
            pins = {key:digest(value) for key,value in pair.items()}
            old = {key:digest(b"1.2") for key in pair}
            with patch.object(plugin, 'STUDIO_130', pins), patch.object(plugin, 'PRIOR', old):
                for key,value in pair.items():
                    (folder/key).write_bytes(value)
                (folder/'__init__.py').write_bytes(b"1.2")
                with self.assertRaises(ValueError):
                    plugin.update(folder, backup)
                self.assertFalse(backup.exists())
                (folder/'__init__.py').write_bytes(pair['__init__.py'])
                plugin.update(folder, backup)
                self.assertEqual(plugin.read_pair(backup),pair)
                plugin.update(folder, backup,rollback=True)
                self.assertEqual(plugin.read_pair(folder),pair)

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
