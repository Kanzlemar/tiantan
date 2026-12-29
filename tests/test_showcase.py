"""A reproducible link between the film, the three online examples and the toolkit."""

import base64
import gzip
import json
import math
import shutil
import struct
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from gujian import HallBracket, load
from tools.showcase.choreography import camera, height
from tools.showcase.hall import LAYERS, layer_for, sector
from tools.showcase.stage_site import stage

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs/explore"
SHOT = json.loads((ROOT / "tools/showcase/shot.json").read_bytes())


def unpack(key):
    script = (SITE / "models" / (key + ".js")).read_text(encoding="ascii")
    start = f'GujianModels("{key}","'
    end = '");\n'
    if not script.startswith(start) or not script.endswith(end):
        raise ValueError("Bad model envelope")
    payload = gzip.decompress(base64.b64decode(script[len(start) : -len(end)], validate=True))
    magic, version, total, length, tag = struct.unpack_from("<4sIII4s", payload)
    if (magic, version, total, tag) != (b"glTF", 2, len(payload), b"JSON"):
        raise ValueError("Invalid GLB")
    return json.loads(payload[20 : 20 + length]), payload


class ShowcaseTests(unittest.TestCase):
    def test_loop_has_matching_camera_and_geometry(self):
        self.assertEqual(
            (SHOT["width"], SHOT["height"], SHOT["fps"], SHOT["duration"]), (1920, 1080, 24, 15)
        )
        self.assertEqual(camera(SHOT, 0), camera(SHOT, SHOT["duration"]))
        for frame in range(361):
            t = frame / 24
            eye, aim, lens = camera(SHOT, t)
            self.assertTrue(all(math.isfinite(x) for x in (*eye, *aim, lens)))
            self.assertGreater(math.dist(eye, aim), 2.0)
            self.assertTrue(18 <= lens <= 45)
            previous = 0
            for layer in LAYERS:
                base = height(layer.key, -1, t)
                self.assertGreaterEqual(base, previous)
                if layer.key.endswith("tiles") and 2 <= t <= 7.5:
                    for i in range(48):
                        z = height(layer.key, i, t)
                        self.assertLessEqual(previous, z)
                        self.assertLessEqual(z, base)
                if frame in (0, 360):
                    self.assertEqual(base, 0)
                previous = base
        self.assertGreater(height("finial", -1, 8), 30)
        self.assertGreater(height("lower-tiles", 0, 3.7), height("lower-tiles", 24, 3.7))

    def test_late_pose_filter_and_instance_sector(self):
        row = [
            1,
            "瓦",
            "祈年殿 · 下檐 · 光绪筒瓦",
            [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0],
            [(105, 133)],
        ]
        self.assertEqual(layer_for(row), "lower-tiles")
        self.assertEqual(sector(row, [0, 0, 0, [0, -1, 0]]), 0)
        self.assertEqual(sector(row, [0, 0, 0, [1, 0, 0]]), 12)
        row[4] = [(10, 120)]
        self.assertIsNone(layer_for(row))
        row[4] = [(0, 200)]
        row[2] = "皇穹宇 · 圆院"
        self.assertIsNone(layer_for(row))

    def test_hall_can_trace_every_instance_to_a_source(self):
        doc, _ = unpack("hall")
        self.assertIn("EXT_mesh_gpu_instancing", doc["extensionsRequired"])
        ids = set()
        by_group = Counter()
        for node in doc["nodes"]:
            extras = node["extras"]
            group = extras["group"]
            members = extras["ids"]
            if extras["layer"].endswith("tiles"):
                self.assertEqual(len(extras["sectors"]), len(members))
                self.assertTrue(all(0 <= i < 48 for i in extras["sectors"]))
            if len(members) > 1:
                attributes = node["extensions"]["EXT_mesh_gpu_instancing"]["attributes"]
                for index in attributes.values():
                    self.assertEqual(doc["accessors"][index]["count"], len(members))
            self.assertGreaterEqual(extras["lift"], 0)
            by_group[group] += len(members)
            ids.update(members)
        self.assertEqual(len(doc["meshes"]), 320)
        self.assertEqual(sum(by_group.values()), 39294)
        self.assertEqual(len(ids), sum(by_group.values()))
        self.assertEqual(by_group["tiles"], 32400)
        self.assertEqual(by_group["brackets"], 1176)
        self.assertTrue(all(p.part.source_id in ids for p in HallBracket().build().parts.values()))
        self.assertTrue(all("uri" not in v for k in ("buffers", "images") for v in doc[k]))

    def test_web_camera_track_matches_blender(self):
        doc, _ = unpack("hall")
        motion = doc["scenes"][0]["extras"]["reel"]
        self.assertEqual(motion["fps"], SHOT["fps"])
        self.assertEqual(motion["sensor"], 36)
        self.assertEqual(len(motion["eyes"]), 360)
        self.assertEqual(set(motion["layers"]), {layer.key for layer in LAYERS})
        for f, frame in enumerate(motion["eyes"]):
            t = f / SHOT["fps"]
            (x, y, z), (u, v, w), lens = camera(SHOT, t)
            for actual, expected in zip(frame, (x, z, -y, u, w, -v, lens), strict=True):
                self.assertAlmostEqual(actual, expected, places=5)
            for key, track in motion["layers"].items():
                self.assertAlmostEqual(track[f], height(key, -1, t), places=5)
                if key.endswith("tiles") and f + 1 in SHOT["beats"]:
                    offsets = motion["tiles"][key].get(str(f), [0] * 48)
                    self.assertEqual(len(offsets), 48)
                    for i, delta in enumerate(offsets):
                        self.assertAlmostEqual(track[f] + delta, height(key, i, t), places=5)

    def test_web_examples_match_cli(self):
        for key in ("bracket", "pavilion"):
            doc, payload = unpack(key)
            assembly = load(ROOT / "examples" / key)
            self.assertEqual(len(doc["nodes"]), len(assembly.parts))
            self.assertEqual([node["name"] for node in doc["nodes"]], list(assembly.parts))
            # libm can differ by a few ulps on different platforms. Compare
            # rounded poses and topology rather than compressed file bytes.
            other = assembly.glb()
            copy = json.loads(other[20 : 20 + struct.unpack_from("<I", other, 12)[0]])
            for a, b in zip(doc["nodes"], copy["nodes"], strict=True):
                self.assertEqual(a["extras"], b["extras"])
                for trans in ("translation", "rotation"):
                    for x, y in zip(a[trans], b[trans], strict=True):
                        self.assertAlmostEqual(x, y)
            self.assertEqual(doc["meshes"], copy["meshes"])
            self.assertEqual(len(doc["accessors"]), len(copy["accessors"]))
            self.assertGreater(len(payload), 100000)

    def test_self_contained_studio(self):
        html = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="three.min.js"', html)
        self.assertIn('src="app.js"', html)
        self.assertNotIn('<script src="http', html)
        self.assertIn("three.js authors", (SITE / "THREE.txt").read_text(encoding="utf-8"))
        self.assertIn("three.js authors", (SITE / "three.min.js").read_text(encoding="utf-8"))

    def test_animated_preview_duration(self):
        data = (ROOT / "docs/images/assembly.webp").read_bytes()
        self.assertEqual(data[:4], b"RIFF")
        self.assertEqual(data[8:12], b"WEBP")
        self.assertEqual(struct.unpack_from("<I", data, 4)[0] + 8, len(data))
        index = 12
        total = frames = 0
        loops = None
        while index + 8 <= len(data):
            tag, size = struct.unpack_from("<4sI", data, index)
            start = index + 8
            if tag == b"ANMF":
                frames += 1
                total += int.from_bytes(data[start + 12 : start + 15], "little")
            elif tag == b"ANIM":
                loops = struct.unpack_from("<H", data, start + 4)[0]
            index = start + size + size % 2
        self.assertEqual(loops, 0)
        self.assertGreater(frames, 1)
        self.assertEqual(total, SHOT["duration"] * 1000)

    def test_portable_site_is_additive(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            existing = root / "index.html"
            existing.write_bytes(b"atlas")
            target = root / "explore"
            with self.assertRaises(ValueError):
                stage(target, "main")
            page = stage(target, "1" * 40)
            src = page.read_text(encoding="utf-8")
            self.assertIn('data-src="assembly.mp4"', src)
            self.assertIn('src="quanxu_logo.png"', src)
            self.assertEqual(
                (target / "quanxu_logo.png").read_bytes(), (SITE / "quanxu_logo.png").read_bytes()
            )
            self.assertIn("1" * 40, src)
            self.assertEqual(
                (target / "assembly.mp4").stat().st_size,
                (ROOT / "examples/assembly.mp4").stat().st_size,
            )
            self.assertEqual(existing.read_bytes(), b"atlas")
            with self.assertRaises(FileExistsError):
                stage(target, "1" * 40)

    @unittest.skipUnless(shutil.which("ffprobe"), "FFprobe is optional")
    def test_showreel(self):
        path = ROOT / "examples/assembly.mp4"
        doc = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
            )
        )
        (stream,) = doc["streams"]
        self.assertEqual(
            (stream["codec_name"], stream["width"], stream["height"]), ("h264", 1920, 1080)
        )
        self.assertEqual(stream["avg_frame_rate"], "24/1")
        self.assertEqual(int(stream["nb_frames"]), 360)
        self.assertEqual(float(stream["duration"]), 15)


if __name__ == "__main__":
    unittest.main()
