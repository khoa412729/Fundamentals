"""Dependency-free generator tests. Real game assertions live in flight_test.gd."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
import wave

import art_media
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
                    {"shots": [[42, 0, 0, 0]]}, {"shots": [[4, 0, 1, 0], [2, 0, 1, 0]]},
                    {"trail_seconds": -1}, {"impact_hold": float("nan")}, {"relay_tone": 20000},
                    {"relays": []}, {"script": "arbitrary"}, {"signal": "123xy5"}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                art_play.game(self.root / "bad", bad)
        self.assertFalse((self.root / "bad").exists())

    def test_contact_geometry(self):
        out = self.root / "unreachable"
        for target in [[600, 700], [600, 506], [600, 46], [4, 110], [12, 58]]:
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "36 px"):
                art_play.game(out, {"relays": [target], "mines": []})
            self.assertFalse(out.exists())
        # The hull may still collect outside its movement rectangle.
        for target in [[600, 505], [600, 47], [5, 110], [15, 57]]:
            art_play.settings({"relays": [target], "mines": []})
        for mine in [[600, 301], [168, 270]]:
            with self.assertRaisesRegex(ValueError, "lethal"):
                art_play.settings({"relays": [[600, 300]], "mines": [mine], "hull": 1})
        art_play.settings({"relays": [[600, 300]], "mines": [[600, 301]], "hull": 2})

    def test_chart_proof(self):
        def chart(route):
            return {"mode": "harbor", "levels": [{"name": "Twin tides", "route": route}]}

        for route in ("", 222, "RDLU", "LR", "RU?", "0"):
            with self.subTest(route=route), self.assertRaises(ValueError):
                art_play.game(self.root / "bad", chart(route))
        with self.assertRaisesRegex(ValueError, "PNG strip"):
            art_play.game(self.root / "bad", chart("U"), sprite="absent.png")
        self.assertFalse((self.root / "bad").exists())
        scene = art_play.game(self.root / "harbor", chart("LLUURR"))
        self.assertIn("res://harbor.tscn", scene.read_text())
        self.assertEqual(set(p.name for p in scene.parent.iterdir()),
                         set(art_play.HARBOR_FILES) | {"impact.wav", "relay.wav", "flight.json"})
        self.assertEqual(art_play.route_cells("LLUURR")[0, -2], 6)

    def test_decoder_feedback(self):
        for decoder in ("EXT_meshopt_compression", "KHR_texture_basisu", "KHR_draco_mesh_compression"):
            raw = json.dumps({"extensionsRequired": [decoder]}).encode()
            raw += b" " * (-len(raw) % 4)
            model = self.root / "compressed.glb"
            model.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, len(raw) + 20, len(raw), b"JSON") + raw)
            with self.assertRaisesRegex(ValueError, decoder):
                art_play.check_glb(model)

    def make_clip(self, name, count=10, rate=1000, channels=1):
        with wave.open(str(self.root / name), "wb") as wav:
            wav.setparams((channels, 2, rate, count, "NONE", "PCM"))
            wav.writeframes(struct.pack("<h", 30000) * count * channels)

    def render(self, *cues):
        plan = self.root / "mix.json"
        plan.write_text(json.dumps({"cues": cues}))
        return art_media.mix(plan, self.root, self.root / "out")

    def samples(self, name):
        with wave.open(str(self.root / "out" / name)) as wav:
            self.assertEqual(wav.getnchannels(), 2)
            return list(struct.iter_unpack("<hh", wav.readframes(wav.getnframes())))

    def test_mixer_headroom_and_stems(self):
        self.make_clip("mono.wav", 9000)
        self.make_clip("stereo.wav", 9000, channels=2)
        report = self.render({"file": "mono.wav", "offset": -.003, "automation": [[0, 0, -1]]},
                             {"file": "stereo.wav"})
        self.assertEqual(report["frames"], 9003)
        self.assertAlmostEqual(report["origin"], -.003)
        self.assertLess(report["gain"], 1)
        self.assertEqual(report["pre_mix_overs"], 8997)
        self.assertLessEqual(report["sample_peaks"]["mix.wav"], 10 ** (-1/20))
        a, b = [self.samples(cue["stem"]) for cue in report["cues"]]
        result = self.samples("mix.wav")
        self.assertEqual([len(a), len(b), len(result)], [9003]*3)
        self.assertEqual(b[:3], [(0, 0)] * 3)
        self.assertEqual(result[-1][0], result[-1][1])
        self.assertGreater(result[-1][0], 0)
        for i in (0, 3, 8192, 8999, 9002):
            for j in (0, 1):
                self.assertAlmostEqual(a[i][j] + b[i][j], result[i][j], delta=1)

    def test_automation_and_fades(self):
        self.make_clip("a.wav")
        self.render({"file": "a.wav", "automation": [[0, 0, -1], [.008, -6, 1]],
                     "fade_in": .002, "fade_out": .001})
        data = self.samples("mix.wav")
        self.assertEqual(data[0], (0, 0))
        self.assertGreater(data[1][0], data[1][1])
        self.assertEqual(data[4][0], data[4][1])
        self.assertAlmostEqual(data[4][0], 30000 * 10**(-3/20) / 2**.5, delta=1)
        self.assertEqual(data[8], (0, round(30000 * 10**(-6/20))))
        self.assertEqual(data[-1], (0, 0))

    def test_bad_mix(self):
        self.make_clip("a.wav")
        self.make_clip("b.wav", rate=2000)
        for cue in [{"file": "../a.wav"}, {"file": "b.wav"}, {"file": "a.wav", "pan": 2},
                    {"file": "a.wav", "automation": [[0, 0, -2]]},
                    {"file": "a.wav", "automation": [[1, 0, -1], [0, 0, 1]]}]:
            with self.subTest(cue=cue), self.assertRaises(ValueError):
                self.render({"file": "a.wav"}, cue)
        self.assertFalse((self.root / "out").exists())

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
