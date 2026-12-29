"""Coordinate one Blender process, validated frames, atomic previews and review."""

from __future__ import annotations

import shutil
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from .blender import build_showcase, worker
from .movies import preview
from .quality import png
from .receipts import IDENTITY, DifferentCapture, Sequence
from .report import Report
from .storage import encode, folder, read, safe, sha, workspace, write


def _capture(root, scene, info, shot):
    if not (
        info["first"] == 1
        and info["last"] == shot.frames
        and info["fps"] == shot.fps
        and (info["width"], info["height"]) == (shot.width, shot.height)
        and (shot.samples is None or info["samples"] == shot.samples)
    ):
        raise ValueError(
            "The scene frame range, timing, resolution or samples differ from the shot"
        )
    identity = dict(info, sceneHash=sha(scene))
    path = safe(root / "capture.json")
    if path.exists() and read(path) != identity:
        raise ValueError("The scene or Blender configuration changed. Choose a new output folder.")
    write(path, encode(identity))
    return identity


def _reuse(sequence, n, shot, identity, stage=None):
    try:
        return sequence.load(n, shot, identity, stage=stage)
    except FileNotFoundError:
        return None
    except DifferentCapture as exc:
        raise DifferentCapture(
            f"Frame {n} belongs to a different scene, build, device or camera"
        ) from exc
    except ValueError as exc:
        raise ValueError(f"Cannot reuse frame {n} from {sequence.frames}: {exc}") from exc


def _frame(n, job, report, blender, identity, source, scratch):
    local = Sequence(report.root / "frames", report.root / "receipts")
    target = safe(local.frames / f"{n:04d}.png")
    receipt = safe(local.receipts / f"{n:04d}.json")
    try:
        cached = _reuse(local, n, report.shot, identity)
    except DifferentCapture:
        raise
    except ValueError:
        cached = None
    if cached and "hits" in cached.stats:
        cached.stats["origin"] = "cached"
        return cached

    # Lost or invalid output is kept until a verified replacement is ready.
    imported = _reuse(source, n, report.shot, identity, scratch) if source is not None else None
    result = blender.frame(n, render=imported is None)
    if imported:
        sample = imported
        sample.stats["hits"] = result["hits"]
        origin = "imported"
    else:
        meta = {key: identity[key] for key in IDENTITY}
        meta.update(result, job=job)
        origin = "rendered"
        sample = png(scratch.read_bytes(), report.shot, meta)
    if target.exists() or receipt.exists():
        backup = folder(report.root / "replaced") / uuid4().hex
        backup.mkdir()
        for old in (target, receipt):
            if old.is_file():
                shutil.copyfile(old, backup / old.name)
        report.repairs.append(n)
    scratch.replace(target)
    write(receipt, encode(sample.stats))
    sample.stats["origin"] = origin
    return sample


def render(args, shot, stages):
    showcase = args.source == "showcase"
    scene = args.scene if showcase else Path(args.source)
    root = args.output or Path("renders") / ("showcase" if showcase else scene.stem)
    if scene is not None and (not scene.is_file() or scene.suffix != ".blend"):
        raise ValueError("Choose a packed .blend file")
    source = Sequence.find(args.reuse_from) if args.reuse_from else None
    if source and (
        not source.receipts
        or not source.receipts.is_dir()
        or not source.frames.is_dir()
        or source.frames.resolve() == (root / "frames").resolve()
        or root.resolve().is_relative_to(source.root.resolve())
    ):
        raise ValueError("Use a different source with production receipts or omit --reuse-from")
    spec = dict(
        shot=asdict(shot),
        showcase=showcase,
        scene=sha(scene) if scene else "showcase",
        device=args.device,
        progressive=args.progressive,
    )
    with workspace(root, "render", spec):
        previous = safe(root / "report.json")
        if args.until and previous.is_file():
            try:
                published = read(previous)
            except ValueError:
                published = {}  # Frame receipts and preview hashes are checked separately.
            if published.get("state") in ("complete", "paused") and published.get("stage") not in {
                stage.name for stage in stages
            }:
                raise ValueError("A later pass is already available. Resume without --until.")
        folder(root / "frames")
        folder(root / "receipts")
        report = Report(root, shot, showcase)
        if not scene:
            scene = build_showcase(root)
        with tempfile.TemporaryDirectory(dir=root) as temp:
            scratch = Path(temp) / "pending.png"
            with worker(scene, args.device, scratch) as blender:
                identity = _capture(root, scene, blender.info, shot)
                if spec["scene"] not in ("showcase", identity["sceneHash"]):
                    raise ValueError("Scene changed while opening it")
                return _run(report, stages, blender, identity, source, scratch)


def _run(report, stages, blender, identity, source, scratch):
    job = uuid4().hex
    published = time.monotonic()
    shot = report.shot
    report.publish("rendering")
    print((report.root / "index.html").resolve().as_uri(), flush=True)
    try:
        for stage in stages:
            report.stage = stage.name
            for n in stage.new:
                sample = _frame(n, job, report, blender, identity, source, scratch)
                report.samples[n] = sample
                row = sample.stats
                measured = "" if row["origin"] == "rendered" else "original "
                print(
                    f"{len(report.samples)}/{shot.frames}  {stage.name}  {n:04d}  "
                    f"{row['origin']}  {row['device']}  {measured}{row['seconds']:.2f}s",
                    flush=True,
                )
                if time.monotonic() - published >= 8:
                    report.publish("rendering", update=True)
                    published = time.monotonic()
            movie = preview(report.root, stage, shot, report.samples)
            report.movies.append(movie)
            report.publish("rendering")
            print("Preview:", report.root / movie["file"], flush=True)
    except (Exception, KeyboardInterrupt):
        report.publish("interrupted")
        raise
    return report.publish("complete" if report.stage == str(shot.fps) else "paused")
