"""A small shot exercises real encoders. Only the Cycles process is replaced in unit tests."""

from __future__ import annotations

import base64
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from gujian.cli import main
from gujian.rendering.plan import PRESET, Shot, schedule
from gujian.rendering.storage import MARKER, sha, workspace

try:
    from PIL import Image
except ImportError:
    Image = None

FFMPEG = all(shutil.which(x) for x in ("ffmpeg", "ffprobe"))
SHOT = dict(
    title="Tiles </script><script>alert(1)</script> · 瓦",
    fps=24,
    width=96,
    height=54,
    duration=1,
    beats=[1, 6, 11, 24],
    samples=1,
    loop=True,
)


class Planning(unittest.TestCase):
    def test_actual_shot_order(self):
        shot = Shot.read(PRESET, showcase=True)
        stages = schedule(shot, True)
        self.assertEqual([s.name for s in stages], ["beats", "3", "6", "12", "24"])
        self.assertEqual([len(s.new) for s in stages], [14, 41, 45, 90, 170])
        self.assertEqual(stages[0].new, shot.beats)
        self.assertNotIn(105, stages[1].new)
        self.assertIn(105, stages[1].grid)
        self.assertNotIn(190, stages[1].grid)
        self.assertEqual(sorted(n for step in stages for n in step.new), list(range(1, 361)))
        self.assertEqual(schedule(shot, True, "3"), stages[:2])
        for stage in stages[1:]:
            self.assertEqual(len(stage.grid), 15 * stage.rate)
            self.assertEqual(stage.grid, tuple(range(1, 361, 24 // stage.rate)))
        self.assertEqual(schedule(shot, False)[0].new, tuple(range(1, 361)))

    def test_no_dependencies_for_plan(self):
        result = subprocess.check_output(
            [
                sys.executable,
                "-S",
                "-m",
                "gujian",
                "render",
                "showcase",
                "--plan",
                "--progressive",
                "--until",
                "3",
            ],
            cwd=PRESET.parents[2],
        )
        plans = json.loads(result)
        self.assertEqual(sum(len(stage["frames"]) for stage in plans), 55)
        self.assertEqual([p["total"] for p in plans], [14, 55])
        self.assertEqual([p["previewFrames"] for p in plans], [360, 45])
        self.assertEqual([p["previewFrames"] / p["fps"] for p in plans], [15, 15])

    def test_non_divisible_grid_and_bad_input(self):
        s = Shot.parse(SHOT)
        self.assertEqual(
            [p.name for p in schedule(replace(s, frames=25, fps=25), True)], ["beats", "25"]
        )
        for params in (
            dict(width=33),
            dict(height=False),
            dict(fps=0),
            dict(duration=0.1),
            dict(frames=1),
            dict(beats=[0]),
            dict(beats=[9, 1]),
            dict(beats=[1, 1]),
            dict(beats=[1.5]),
            dict(loop="yes"),
            dict(samples=-1),
        ):
            with self.subTest(params=params), self.assertRaises(ValueError):
                Shot.parse({**SHOT, **params})
        with self.assertRaises(ValueError):
            schedule(s, True, "7")

    def test_lock_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with workspace(root, "review", dict(x=1)):
                with self.assertRaises(ValueError), workspace(root, "review", dict(x=1)):
                    pass
            with self.assertRaises(ValueError), workspace(root, "render", dict(x=1)):
                pass
            with self.assertRaises(ValueError), workspace(root, "review", dict(x=2)):
                pass


@unittest.skipUnless(Image, "Pillow is optional")
class MediaJob(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / "shot.json"
        self.config.write_text(json.dumps(SHOT), encoding="utf8")
        self.scene = self.root / "scene.blend"
        self.scene.write_bytes(b"fixture")
        self.run_dir = self.root / "Render 渲染"
        self.raw = self.root / "png"
        self.raw.mkdir()
        self.review = self.root / "report"
        self.new = []
        self.stop = None
        self.identity = dict(
            first=1,
            last=24,
            fps=24,
            width=96,
            height=54,
            camera="Orbit",
            device="CPU",
            samples=1,
            build="test-build",
        )
        fake = patch("gujian.rendering.runner.worker", self.worker)
        fake.start()
        self.addCleanup(fake.stop)

    @contextmanager
    def worker(self, scene, device, path):
        job = self

        class TestCamera:
            info = job.identity

            def frame(self, n, render):
                if render:
                    job.new.append(n)
                    if n == job.stop:
                        raise KeyboardInterrupt
                    job.image(path, 50 + n)
                hits = [dict(kind="crossing", object="梁", distance=0.08)] if n == 6 else []
                return dict(frame=n, hits=hits, seconds=0.25)

        yield TestCamera()

    def image(self, path, color):
        Image.new("RGB", (96, 54), color if isinstance(color, tuple) else (color,) * 3).save(path)

    def call(self, *args, status=0):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            if status:
                with self.assertRaises(SystemExit) as exit_status:
                    main(list(map(str, args)))
                self.assertEqual(exit_status.exception.code, status)
            else:
                main(list(map(str, args)))

    def run_shot(self, *args, status=0, output=None):
        self.call(
            "render",
            self.scene,
            "--shot",
            self.config,
            "--progressive",
            "-o",
            output or self.run_dir,
            *args,
            status=status,
        )

    def report(self, folder):
        return json.loads((folder / "report.json").read_bytes())

    def test_read_only_inspection_and_faults(self):
        for n in range(1, 25):
            self.image(self.raw / f"{n:04d}.png", 80 + n)
        (self.raw / "0002.png").unlink()
        (self.raw / "0003.png").write_bytes(b"invalid file")
        Image.new("RGB", (64, 36)).save(self.raw / "0004.png")
        Image.new("I;16", (96, 54)).save(self.raw / "0005.png")
        self.image(self.raw / "0007.png", 0)
        self.image(self.raw / "0009.png", 255)
        self.image(self.raw / "0011.png", (255, 0, 255))
        self.image(self.raw / "0014.png", 125)
        self.image(self.raw / "0025.png", 125)
        old = {f.name: sha(f) for f in self.raw.iterdir()}
        self.call("inspect", self.raw, "--shot", self.config, "-o", self.review, status=1)
        data = self.report(self.review)
        self.assertTrue(
            {"missing", "format", "depth", "size", "extra"} <= {i["code"] for i in data["errors"]}
        )
        self.assertTrue(
            {"dark", "bright", "magenta", "exposure", "flash", "cut"}
            <= {i["code"] for i in data["warnings"]}
        )
        self.assertIsNone(data["seam"])
        self.assertEqual(old, {f.name: sha(f) for f in self.raw.iterdir()})
        html = (self.review / "index.html").read_text(encoding="utf8")
        self.assertNotIn(SHOT["title"], html)
        self.assertNotIn(str(self.root), html)
        self.assertNotIn("<script src=", html)
        self.assertIn("data:image/jpeg;base64,", html)

    def test_suspicion_is_not_corruption(self):
        for n in range(1, 25):
            self.image(self.raw / f"{n:04d}.png", 120 if n < 22 else 165)
        args = ("inspect", self.raw, "--shot", self.config, "-o", self.review)
        self.call(*args)
        data = self.report(self.review)
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["seam"], 45)
        self.assertTrue({"loop", "hold"} <= {x["code"] for x in data["warnings"]})
        self.call(*args, "--strict", status=1)

    def test_unmanaged_output_and_symlinks(self):
        self.call("inspect", self.raw, "--shot", self.config, "-o", self.raw, status=2)
        self.call("inspect", self.raw, "--shot", self.config, "-o", self.root, status=2)
        self.assertFalse((self.root / MARKER).exists())
        self.call("inspect", self.raw, "--shot", self.config, "-o", self.review, status=1)
        linked = self.review / "report.json"
        linked.unlink()
        linked.symlink_to(self.scene)
        self.call("inspect", self.raw, "--shot", self.config, "-o", self.review, status=2)
        self.assertEqual(self.scene.read_bytes(), b"fixture")

    def test_irregular_timestamps_despite_matching_duration_and_rate(self):
        from gujian.rendering.movies import timing_error

        info = dict(
            time_base="1/48",
            pts=list(range(10, 58, 2)),
            nb_read_frames=24,
            avg_frame_rate="24/1",
            duration="1",
        )
        self.assertIsNone(timing_error(info, 24, 24))
        info["pts"][5] += 1
        self.assertEqual(timing_error(info, 24, 24), 6)
        info["pts"][5] -= 1
        info["duration"] = "1.1"
        self.assertEqual(timing_error(info, 24, 24), 1)

    def test_partial_pass_and_full_resolution_reference(self):
        ref = self.root / "baseline"
        ref.mkdir()
        for n in [1, 6, 9, 11, 17, 24]:
            for folder in [ref, self.raw]:
                self.image(folder / f"{n:04}.png", 80 + n)
        with Image.open(self.raw / "0011.png") as im:
            im.putpixel((13, 30), (92, 93, 90))
            im.save(self.raw / "0011.png")
        args = ("inspect", self.raw, "--shot", self.config, "-o", self.review)
        partial = (*args, "--until", "3", "--reference", ref)
        self.call(*partial, "--tolerance", 1, "--strict", status=1)
        result = self.report(self.review)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [dict(code="delta", frame=11, value=2)])
        self.assertEqual(result["referenceFrames"], 6)
        self.assertEqual(result["state"], "paused")
        comparison = next(r["comparison"] for r in result["frames"] if r["frame"] == 11)
        self.assertEqual(comparison["pixels"], 1)
        self.assertEqual(comparison["maximum"], 2)
        self.assertEqual(comparison["peak"], [13, 30])
        self.assertEqual(comparison["box"], [0, 0, 96, 54])
        doc = (self.review / "index.html").read_text(encoding="utf8")
        embedded = json.loads(
            doc.split('id="data" type="application/json">')[1].split("</script>")[0]
        )
        crops = embedded["crops"]["11"]
        for content, expected in zip(crops, [(92, 93, 90), (91, 91, 91)], strict=True):
            with Image.open(io.BytesIO(base64.b64decode(content))) as patch:
                self.assertEqual(patch.format, "PNG")
                self.assertEqual(patch.getpixel((13, 30)), expected)
        self.assertAlmostEqual(comparison["mean"], 4 / (96 * 54 * 3), places=7)
        self.call(*partial, "--tolerance", 2, "--strict")
        self.call(*partial, "--tolerance", -1, status=2)
        self.call(*args, "--reference", self.raw, status=2)
        self.call(*args, "--tolerance", 2, status=2)
        (ref / "0006.png").unlink()
        self.call(*partial, status=1)
        self.assertEqual(self.report(self.review)["errors"], [dict(code="reference", frame=6)])
        self.call(*args, status=1)
        self.assertEqual(len(self.report(self.review)["errors"]), 18)

    def test_consistent_batch_tint_and_real_motion(self):
        from gujian.rendering.quality import measure, review

        def warnings(offset):
            samples = {}
            for n in range(1, 25):
                c = 80 + n
                image = Image.new("RGB", (96, 54), (c + offset * (n % 2), c, c))
                samples[n] = measure(image, dict(frame=n, job="a" if n % 2 else "b"))
            return review(samples, Shot.parse({**SHOT, "loop": False}))[0]

        self.assertEqual(warnings(0), [])
        self.assertEqual(warnings(9), [dict(frame=2, code="batchTint", value=-8, boundaries=23)])

    @unittest.skipUnless(FFMPEG, "ffmpeg required")
    def test_preview_color_matches_final_and_refreshes_old_cache(self):
        from PIL.PngImagePlugin import PngInfo

        from gujian.rendering.storage import digest, encode

        def tagged(path, gray):
            metadata = PngInfo()
            metadata.add(b"sRGB", b"\x03")  # Same rendering intent as the Hall PNGs.
            Image.new("RGB", (96, 54), (gray,) * 3).save(path, pnginfo=metadata)

        def color(movie):
            data = subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=color_primaries,color_transfer,color_range,color_space",
                    "-of",
                    "json",
                    str(movie),
                ]
            )
            return json.loads(data)["streams"][0]

        with patch.object(self, "image", tagged):
            self.run_shot()
        previews = self.run_dir / "previews"
        final = previews / "24.mp4"
        output = sha(final)
        profile = color(final)
        self.assertEqual(profile["color_primaries"], "bt709")
        self.assertIn(profile["color_transfer"], ("iec61966-2-1", "bt709"))
        for stage in ("beats", "3", "6", "12"):
            self.assertEqual(color(previews / f"{stage}.mp4"), profile, stage)

        # A matching PNG list alone used to keep previews with missing color tags.
        record = previews / "3.json"
        receipt = json.loads(record.read_bytes())
        hashes = [sha(self.run_dir / "frames" / f"{n:04}.png") for n in (1, 9, 17)]
        legacy = digest(encode(hashes))
        record.write_bytes(encode(dict(receipt, key=legacy)))
        self.new.clear()
        self.run_shot()
        self.assertNotEqual(json.loads(record.read_bytes())["key"], legacy)
        self.assertEqual(self.new, [])
        self.assertEqual(sha(final), output)

    @unittest.skipUnless(FFMPEG, "ffmpeg required")
    def test_resume_verified_png_and_quarantine(self):
        self.stop = 11
        self.run_shot(status=130)
        self.assertEqual(self.report(self.run_dir)["state"], "interrupted")
        self.stop = None
        self.new.clear()
        self.run_shot("--until", "3")
        self.assertEqual(self.new, [11, 24, 9, 17])
        interim = self.report(self.run_dir)
        self.assertEqual(interim["state"], "paused")
        self.assertEqual(len(interim["frames"]), 6)
        self.assertFalse((self.run_dir / "previews/24.mp4").exists())
        self.new.clear()
        self.run_shot()
        self.assertEqual(len(self.new), 18)
        self.assertEqual(len(set(self.new)), 18)
        finished = self.report(self.run_dir)
        self.assertEqual([m["count"] for m in finished["movies"]], [24, 3, 6, 12, 24])
        self.assertEqual(finished["cameraFrames"], 24)
        self.assertEqual(finished["production"]["rendered"], 18)
        self.assertEqual(finished["production"]["cached"], 6)
        self.assertEqual(finished["production"]["seconds"], 4.5)
        self.assertEqual(finished["state"], "complete")
        self.assertIn("crossing", [i["code"] for i in finished["warnings"]])
        self.new.clear()
        self.run_shot("--until", "beats", status=2)
        self.assertEqual(self.report(self.run_dir), finished)
        metadata = self.run_dir / "previews/3.json"
        real = metadata.read_bytes()
        metadata.write_text(
            json.dumps(dict(json.loads(real), file="../other.mp4")), encoding="utf8"
        )
        self.run_shot()
        self.assertEqual(json.loads(metadata.read_bytes())["file"], "previews/3.mp4")
        self.assertEqual(self.report(self.run_dir)["production"]["seconds"], 0)
        self.assertEqual(self.new, [])
        saved = self.run_dir / "frames/0006.png"
        correct = sha(saved)
        self.image(saved, 7)
        self.call("inspect", self.run_dir, "-o", self.review, status=1)
        self.assertIn("checksum", [x["code"] for x in self.report(self.review)["errors"]])
        self.run_shot()
        self.assertEqual(self.new, [6])
        self.assertEqual(self.report(self.run_dir)["repairs"], [6])
        self.assertEqual(sha(saved), correct)
        self.assertEqual(len(list(self.run_dir.glob("replaced/*/0006.png"))), 1)
        self.call("inspect", self.run_dir, "-o", self.review)
        self.assertEqual(self.report(self.review)["cameraFrames"], 24)
        self.call(
            "inspect",
            self.run_dir / "previews/24.mp4",
            "--shot",
            self.config,
            "-o",
            self.root / "movie",
        )
        self.assertEqual(len(self.report(self.root / "movie")["frames"]), 24)

    @unittest.skipUnless(FFMPEG, "ffmpeg required")
    def test_receipt_import_and_refusal_of_changed_inputs(self):
        self.run_shot("--until", "beats")
        self.new.clear()
        output = self.root / "replay"
        self.run_shot("--until", "3", "--reuse-from", self.run_dir, output=output)
        self.assertEqual(self.new, [9, 17])
        self.assertEqual(sum(x["origin"] == "imported" for x in self.report(output)["frames"]), 4)
        self.new.clear()
        self.run_shot("--reuse-from", self.run_dir, output=self.run_dir / "other", status=2)
        self.run_shot(
            "--reuse-from", self.run_dir / "frames", output=self.run_dir / "other", status=2
        )
        self.call("inspect", self.run_dir / "frames", "-o", self.run_dir / "other", status=2)
        self.assertFalse((self.run_dir / "other").exists())
        self.run_shot("--reuse-from", self.raw, output=self.root / "invalid", status=2)
        self.assertFalse((self.root / "invalid").exists())
        self.identity["build"] = "different"
        self.run_shot(status=2)
        self.run_shot("--reuse-from", self.run_dir, output=self.root / "another", status=2)
        self.scene.write_bytes(b"changed")
        self.run_shot(status=2)
        self.assertEqual(self.new, [])
