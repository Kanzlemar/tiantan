"""Construction timing, frame reuse and the portable assembly lesson."""

import base64
import gzip
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from tools import construction_frames as frames
from tools import export_temple_game as game
from tools.encode_construction_timelapse import encode


class ConstructionTests(unittest.TestCase):
    def test_sampling_uses_the_same_camera_clock(self):
        coarse, dt = frames.sampling(1)
        fine, sub_dt = frames.sampling(4)
        self.assertEqual((len(coarse), len(fine)), (53, 209))
        self.assertEqual(coarse, fine[::4])
        self.assertEqual((coarse[0], coarse[-1]), (69, 120))
        self.assertTrue(all(a < b for a, b in pairwise(fine)))
        for sequence, period in ((coarse, dt), (fine, sub_dt)):
            self.assertAlmostEqual((len(sequence) - 1) * period + frames.FINAL_HOLD, 24)
        self.assertEqual(frames.source_frame([0, 60, 41, 59, 70], 60), 2)
        self.assertEqual(frames.source_frame([70, 72, 72, 80], 72), 2)

    def test_swapped_damaged_and_legacy_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            images = [folder / f"{i:04d}.png" for i in range(2)]
            sig = "same source"
            for i, image in enumerate(images):
                image.write_bytes(bytes([i]))
                image.with_suffix(".sha256").write_text(frames.receipt(image, sig), newline="")
                self.assertTrue(frames.verified(image, sig))
                self.assertFalse(frames.verified(image, "new source"))
            a, b = images
            shutil.copyfile(a, b)
            self.assertFalse(frames.verified(b, sig))
            shutil.copyfile(a.with_suffix(".sha256"), b.with_suffix(".sha256"))
            self.assertFalse(frames.verified(b, sig))
            a.write_bytes(b"corrupt")
            self.assertFalse(frames.verified(a, sig))
            a.with_suffix(".sha256").write_text(sig)
            self.assertTrue(frames.verified(a, sig, legacy=True))
            self.assertFalse(frames.verified(a, sig))

    def test_incomplete_and_mixed_sequences_never_encode(self):
        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.run") as run:
            folder = Path(tmp)
            out = folder / "movie.mp4"
            manifest = {"clocks": [69], "fingerprint": "scene", "receipts": 2}
            (folder / "timing.json").write_text(json.dumps(manifest))
            with self.assertRaises(FileNotFoundError):
                encode(folder, out)
            img = folder / "0000.png"
            img.write_bytes(b"another source")
            img.with_suffix(".sha256").write_text("scene")
            with self.assertRaises(ValueError):
                encode(folder, out)
            for invalid in (0, -1, float("nan")):
                with self.assertRaises(ValueError):
                    encode(folder, out, seconds_per_frame=invalid)
            run.assert_not_called()
            self.assertFalse(out.exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is optional")
    def test_both_cadences_include_the_final_hold(self):
        for density in (1, 4):
            with self.subTest(density=density), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / "site's frames"
                folder.mkdir()
                clocks, dt = frames.sampling(density)
                manifest = {"clocks": clocks, "seconds_per_frame": dt, "fingerprint": "test", "receipts": 2}
                (folder / "timing.json").write_text(json.dumps(manifest))
                for i in range(len(clocks)):
                    img = folder / f"{i:04d}.png"
                    # Alternate distinct grey levels so any missing state is visible.
                    value = 255 if i == len(clocks) - 1 else (140 if i % 2 else 20)
                    Image.new("RGB", (32, 18), (value,) * 3).save(img)
                    img.with_suffix(".sha256").write_text(frames.receipt(img, "test"), newline="")
                out = folder / "movie.mp4"
                encode(folder, out)
                game.check_film(out)
                values = subprocess.check_output(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-i",
                        str(out),
                        "-vf",
                        "scale=1:1",
                        "-pix_fmt",
                        "gray",
                        "-f",
                        "rawvideo",
                        "-",
                    ]
                )
                self.assertEqual(len(values), 576)
                self.assertEqual(sum(v > 220 for v in values), 77)
                self.assertEqual(sum(abs(a - b) > 60 for a, b in pairwise(values)), len(clocks) - 1)
                self.assertFalse((folder / "concat.txt").exists())


class AssemblyTests(unittest.TestCase):
    def test_translations_keep_unit_order_and_source_questions(self):
        translations = json.loads(game.TEMPLATE.with_name("temple_game.en.json").read_bytes())
        self.assertEqual(len(translations), 21)
        rows = [("三抹槛窗 01", [1], [0, 1, 2]), ("五抹隔扇门 02", [2], [1, 0, 2])]
        stages = [("隔扇与槛窗", "围护", "隔扇", rows)]
        result = game.bilingual(stages, {"隔扇与槛窗": translations["隔扇与槛窗"]})
        self.assertEqual(
            [r[0] for r in result[0]["units"]],
            [["三抹槛窗 01", "Lattice window 01"], ["五抹隔扇门 02", "Lattice door 02"]],
        )
        with self.assertRaises(ValueError):
            game.bilingual(stages, {})
        self.assertEqual(set(game.QUESTIONS.values()), {"QN-001", "QN-003", "QN-004", "QN-006"})
        for key in set(game.QUESTIONS.values()):
            data = json.loads((game.ROOT / "research" / "questions" / (key + ".json")).read_bytes())
            self.assertEqual(data["id"], key)
            self.assertEqual(len(data["title"]), 2)

    def test_no_dependency_on_remote_assets_or_generated_media(self):
        data = {"source": "双语 · test </script>"}
        html = game.page(data)
        self.assertEqual(html, game.page(data))
        self.assertNotRegex(html, r'@@[A-Z_]+@@|<(?:script|img|video)\s+[^>]*\bsrc="https?://')
        self.assertIn('data-src=""', html)
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("data:font/ttf;base64,", html)
        self.assertIn("SIL OPEN FONT LICENSE", html)
        self.assertIn("three.js authors", html)
        packed = re.search(r'<script id="scene-data" type="text/plain">([^<]+)</script>', html)[1]
        self.assertEqual(json.loads(gzip.decompress(base64.b64decode(packed))), data)

    def test_additive_staging_requires_film_and_revision(self):
        payload = {"phases": [], "counts": {"playable_units": 0, "playable_prototypes": 0}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "film.mp4"
            video.write_bytes(b"test")
            target = root / "assemble"
            with self.assertRaises(ValueError):
                game.build(site=target, film=video)
            self.assertFalse(target.exists())
            with self.assertRaises(ValueError):
                game.page(payload, 'bad "source"', True)
            with (
                patch.object(game, "check_film") as probe,
                patch.object(game, "model", return_value=payload),
            ):
                index = game.build(site=target, film=video, revision="a" * 40)
                probe.assert_called_once_with(video)
                html = index.read_text(encoding="utf-8")
                self.assertIn('data-src="construction.mp4"', html)
                self.assertIn("a" * 40, html)
                self.assertEqual((target / "construction.mp4").read_bytes(), b"test")
                with self.assertRaises(FileExistsError):
                    game.build(site=target, film=video, revision="b" * 40)
                self.assertEqual(index.read_text(encoding="utf-8"), html)
