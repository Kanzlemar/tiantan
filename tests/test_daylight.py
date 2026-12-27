"""Small regression checks. These don't require Blender, a GPU or a network."""
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools.daylight import build as stage, import_maps as maps
from tools.daylight.profiles import STEPS, finishes, lights

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "daylight"


class DaylightTests(unittest.TestCase):
    def test_component_builds_are_isolated(self):
        self.assertEqual(stage.tasks("finial"), ("finial_base", "crest"))
        full = stage.tasks("hall")
        self.assertEqual(len(full), 24)
        self.assertEqual(len(stage.PARTS), 16)
        self.assertEqual(len(full), len(set(full)))
        templates = stage.stage_sources()
        for step in set(full + stage.tasks("finial")):
            self.assertTrue(step + ".py" in templates or (SOURCE / "hall" / (step + ".py")).exists())
            for filename in stage.expected(step):
                self.assertIn(filename.split("/", 1)[0], ("parts", "base"))
                self.assertNotIn("..", Path(filename).parts)
        with self.assertRaises(ValueError):
            stage.tasks("../")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            original = root / "source.txt"
            original.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                stage.run(root, "finial")
            self.assertEqual(original.read_bytes(), b"keep")
            with self.assertRaises(FileNotFoundError):
                stage.run(root, "finial", resume=True)

    def test_resume_rejects_modified_generation(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with patch.object(stage.subprocess, "run", side_effect=InterruptedError) as compiler:
                with self.assertRaises(InterruptedError):
                    stage.run(root, "finial")
                self.assertTrue((root / "stage.json").exists())
                file = root / "base" / "src" / "finial_base.py"
                file.write_bytes(file.read_bytes() + b"\n# Changed\n")
                with self.assertRaisesRegex(ValueError, "Unexpected edit"):
                    stage.run(root, "finial", resume=True)
                self.assertEqual(compiler.call_count, 1)

    def test_reject_truncated_mesh_buffers(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            parts = root / "parts"
            parts.mkdir()
            stage.save(parts / "crest.json", {"meshes": [["test", 3, 3]], "items": [1]})
            buf = parts / "crest.bin"
            buf.write_bytes(b"0" * 132)
            self.assertIn("parts/crest.bin", stage.receipts(root, "crest"))
            buf.write_bytes(b"0" * 131)
            with self.assertRaisesRegex(ValueError, "mesh buffer"):
                stage.receipts(root, "crest")

    def test_camera_profiles(self):
        shots = json.loads((SOURCE / "shots.json").read_text(encoding="utf-8"))
        self.assertEqual(len(shots), 47)
        self.assertEqual(list(STEPS), list("AMLB"))
        for key, item in shots.items():
            self.assertEqual(len(item["name"]), 2)
            eye, aim, span, size, _, _, light = item["camera"]
            self.assertEqual(len(eye), 3)
            self.assertEqual(len(aim), 3)
            self.assertGreater(math.dist(eye, aim), 0)
            self.assertGreater(span, 0)
            self.assertTrue(len(size) == 2 and all(x > 0 for x in size))
            self.assertGreater(math.hypot(*light["sun"]), 0)
            self.assertTrue(math.isfinite(light["ev"]))
            settings = lights(key, light)
            self.assertEqual(set(settings), {"beam" if light.get("interior") else "dome"})
            for value in finishes(key).values():
                self.assertTrue(0 < value <= 1)
        self.assertEqual(shots["marble"]["camera"][3], [6000, 4000])
        self.assertIn("反射 · 明镜", lights("mirror", shots["mirror"]["camera"][6])["beam"])

    def test_assets_and_provenance(self):
        specs = maps.catalogue()
        self.assertEqual(len(specs), 5)
        self.assertEqual(sum(len(r["files"]) for r in specs.values()), 12)
        for record in specs.values():
            self.assertEqual(record["license"], "CC0 1.0")
            self.assertTrue(record["origin"].startswith("https://"))
            for item in record["files"].values():
                self.assertRegex(item["sha256"], r"^[a-f0-9]{64}$")
                self.assertGreater(item["bytes"], 0)
        spec = {"providerFile": "map.jpg", "sha256": hashlib.sha256(b"abc").hexdigest(), "bytes": 3}
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with zipfile.ZipFile(root / "source.zip", "w") as z:
                z.writestr("map.jpg", b"abc")
                z.writestr("../unrelated.txt", b"ignore")
            rec = dict(id="stone", archive="https://example.org/get?file=source.zip")
            self.assertEqual(maps.from_package(root, rec, "map.jpg", spec), b"abc")
            self.assertEqual([p.name for p in root.iterdir()], ["source.zip"])
        for changed in (b"ab", b"xyz", b"abcd"):
            with self.assertRaises(ValueError):
                maps.verified(io.BytesIO(changed), spec)


if __name__ == "__main__":
    unittest.main()
