"""Read-only analysis of independent PNGs, managed jobs and local MP4 files."""

from __future__ import annotations

import subprocess
from fractions import Fraction
from pathlib import Path

from PIL import Image

from .movies import MP4_INPUT, stream_info, timing_error
from .plan import PRESET, Shot, schedule
from .quality import compare, measure
from .receipts import IDENTITY, Sequence
from .report import Report
from .storage import MARKER, digest, read, workspace


def _sequence(report, sequence, identity, expected, reference, tolerance):
    shot = report.shot
    for n in expected:
        try:
            sample = sequence.load(n, shot, identity, embed=True, retain=bool(reference))
            if sequence.receipts:
                if shot.samples and sample.stats["samples"] != shot.samples:
                    raise ValueError("identity")
                if identity is None:
                    identity = {key: sample.stats[key] for key in IDENTITY}
            report.samples[n] = sample
            if reference:
                try:
                    baseline = reference.load(n, shot, embed=True, retain=True)
                    compare(sample, baseline, tolerance)
                except (ValueError, OSError):
                    report.errors.append(dict(frame=n, code="reference"))
                finally:
                    sample.original = None
        except FileNotFoundError:
            report.errors.append(dict(frame=n, code="missing"))
        except (OSError, ValueError) as exc:
            code = str(exc)
            if code not in {
                "receipt",
                "identity",
                "size",
                "format",
                "depth",
                "checksum",
                "corrupt",
            }:
                code = "unreadable"
            report.errors.append(dict(frame=n, code=code))
    for p in sequence.frames.glob("[0-9][0-9][0-9][0-9].png"):
        if not 1 <= int(p.stem) <= shot.frames:
            report.errors.append(dict(frame=int(p.stem), code="extra"))


def _video(report, source, info):
    shot = report.shot
    if (info.get("width"), info.get("height")) != (shot.width, shot.height):
        report.errors.append(dict(frame=1, code="size"))
    off_grid = timing_error(info, shot.fps, shot.frames)
    if off_grid:
        report.errors.append(dict(frame=off_grid, code="timing"))
    ratio = min(1, 480 / shot.width, 320 / shot.height)
    size = tuple(max(1, round(x * ratio)) for x in (shot.width, shot.height))
    w, h = size
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-xerror",
        *MP4_INPUT,
        "-i",
        str(source.resolve()),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"scale={w}:{h}:flags=area",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for n in range(1, shot.frames + 1):
            data = proc.stdout.read(w * h * 3)
            if len(data) != w * h * 3:
                report.errors.append(dict(frame=n, code="missing"))
                break
            image = Image.frombytes("RGB", size, data)
            report.samples[n] = measure(image, dict(frame=n), embed=True)
        if proc.stdout.read(1):
            report.errors.append(dict(frame=shot.frames + 1, code="extra"))
            proc.kill()
        elif proc.wait():
            report.errors.append(dict(frame=max(1, len(report.samples)), code="corrupt"))


def _probe(source):
    info = stream_info(source)
    try:
        rate = Fraction(info["avg_frame_rate"])
        frames = int(info["nb_read_frames"])
        float(info["duration"])
    except (KeyError, ValueError, ZeroDivisionError) as exc:
        raise ValueError("Could not determine the MP4 duration or rate") from exc
    if rate.denominator != 1:
        raise ValueError("Choose a constant, integer frame rate MP4")
    return info, Shot.parse(
        dict(
            title=source.stem,
            width=info["width"],
            height=info["height"],
            frames=frames,
            fps=int(rate),
        )
    )


def inspect(args):
    source = args.source
    if not source.exists():
        raise ValueError(f"Missing source: {source}")
    showcase = args.showcase
    shot_path = args.shot or (PRESET if showcase else None)
    identity = None
    if not 0 <= args.tolerance <= 255 or (args.tolerance and not args.reference):
        raise ValueError("Use --tolerance 0–255 with --reference")
    if source.is_file():
        if args.until or args.reference:
            raise ValueError("--until and --reference require a numbered PNG sequence")
        info, inferred = _probe(source)
        shot = Shot.read(shot_path, showcase=showcase) if shot_path else inferred
        inputs = [source]
    else:
        sequence = Sequence.find(source)
        inputs = [sequence.root]
        if sequence.root != sequence.frames:
            root = sequence.root
            spec = read(root / MARKER)
            if spec.get("kind") != "render" or args.shot:
                raise ValueError("A render job already defines its own shot table")
            shot = Shot.parse(spec.get("shot"))
            showcase = spec.get("showcase") is True
            identity = read(root / "capture.json")
            if not all(k in identity for k in IDENTITY):
                raise ValueError("Invalid capture identity")
        elif shot_path:
            shot = Shot.read(shot_path, showcase=showcase)
        else:
            raise ValueError("Supply --shot FILE.json or --showcase for an unmanaged PNG sequence")
        stages = schedule(shot, bool(args.until), args.until)
        expected = sorted(n for stage in stages for n in stage.new)
        reference = Sequence.find(args.reference) if args.reference else None
        if reference:
            if reference.frames.resolve() == sequence.frames.resolve():
                raise ValueError("Choose a separate reference sequence")
            inputs.append(reference.root)
    root = args.output or Path("renders") / (source.resolve().stem + "-review")
    if any(root.resolve().is_relative_to(p.resolve()) for p in inputs):
        raise ValueError("Write the report outside the input directory")
    with workspace(root, "review", dict(source=digest(str(source.resolve()).encode()))):
        report = Report(root, shot, showcase, portable=True)
        if source.is_file():
            _video(report, source, info)
        else:
            report.stage = args.until
            _sequence(report, sequence, identity, expected, reference, args.tolerance)
        if report.errors:
            return report.publish("incomplete")
        return report.publish("complete" if len(report.samples) == shot.frames else "paused")
