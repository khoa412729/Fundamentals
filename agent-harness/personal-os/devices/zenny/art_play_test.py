"""Dependency-free generator tests. Real game assertions live in flight_test.gd."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
import wave

import art_play


class PlayStudy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_template_and_repeatable_audio(self):
        folder = self.root / "trial"
        scene = art_play.game(folder)
        self.assertTrue(scene.is_file())
        for name in art_play.GAME_FILES:
            self.assertTrue((folder / name).stat().st_size)
        with wave.open(str(folder / "impact.wav")) as audio:
            self.assertEqual(audio.getframerate(), 44100)
            self.assertGreater(audio.getnframes(), 0)
        art_play.game(self.root / "second", {"mines": [], "title": "Trial"},
                      sound=folder / "impact.wav")
        self.assertEqual((folder / "impact.wav").read_bytes(), (self.root / "second/relay.wav").read_bytes())
        self.assertEqual((folder / "impact.wav").read_bytes(), (self.root / "second/impact.wav").read_bytes())
        config = json.loads((self.root / "second/flight.json").read_text())
        self.assertEqual((config["mines"], config["title"]), ([], "Trial"))
        scene.write_text("Edited")
        with self.assertRaises(FileExistsError):
            art_play.game(folder)
        self.assertEqual(scene.read_text(), "Edited")

    def test_invalid_settings(self):
        for bad in [{"speed": float("inf")}, {"frames": False}, {"mines": [[]]},
                    {"relays": []}, {"script": "arbitrary"}, {"signal": "123xy5"}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                art_play.game(self.root / "bad", bad)
        self.assertFalse((self.root / "bad").exists())

    def test_viewer(self):
        glb = self.root / "in.glb"
        three = self.root / "three"
        for name in ["LICENSE", "build/three.module.js", "examples/jsm/loaders/GLTFLoader.js",
                     "examples/jsm/controls/OrbitControls.js", "examples/jsm/utils/BufferGeometryUtils.js"]:
            (three / name).parent.mkdir(parents=True, exist_ok=True)
            (three / name).write_text("fixture")
        for uri in ("https://example.invalid/x", "../image.png", "data:image/png;base64,"):
            raw = json.dumps({"images": [{"uri": uri}]}).encode()
            raw += b" " * (-len(raw) % 4)
            glb.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, len(raw) + 20, len(raw), b"JSON") + raw)
            out = self.root / "view"
            if uri.startswith("data:"):
                entry = art_play.viewer(out, glb, three)
                self.assertIn("viewer.js", entry.read_text(encoding="utf-8"))
                self.assertEqual((out / "three/LICENSE").read_text(), "fixture")
                snapshot = art_play.viewer(self.root / "portable", glb, three, portable=True)
                inline = snapshot.read_text(encoding="utf-8")
                self.assertIn("<pre hidden>fixture</pre>", inline)
                self.assertIn("data:model/gltf-binary;base64,", inline)
                self.assertNotIn("./study.glb", inline)
            else:
                with self.assertRaises(ValueError):
                    art_play.viewer(out, glb, three)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
