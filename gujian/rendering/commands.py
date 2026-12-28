"""Keep the planning command and the original toolkit free of optional imports."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from .plan import PRESET, Shot, schedule


def register(sub):
    render = sub.add_parser("render", help="Render a packed Cycles scene into a resumable job")
    render.add_argument("source", help="'showcase' from this checkout or a packed .blend")
    render.add_argument("--scene", type=Path, help="Use an existing showcase .blend")
    render.add_argument("--progressive", action="store_true", help="Key poses, then finer grids")
    render.add_argument("--until", help="Stop after beats or a preview rate, e.g. 3")
    render.add_argument("--plan", action="store_true", help="Print the schedule as JSON and exit")
    render.add_argument(
        "--device",
        type=str.upper,
        default="CPU",
        choices=("CPU", "METAL", "CUDA", "OPTIX", "HIP", "ONEAPI"),
    )
    render.add_argument("--reuse-from", type=Path, help="Read matching PNGs and receipts only")
    inspect = sub.add_parser("inspect", help="Review a job, numbered PNG folder or local MP4")
    inspect.add_argument("source", type=Path)
    inspect.add_argument("--showcase", action="store_true", help="Apply the Hall loop and 3D links")
    inspect.add_argument("--until", help="Check only the PNGs due through this progressive pass")
    inspect.add_argument("--reference", type=Path, help="Compare against a known-good PNG sequence")
    inspect.add_argument(
        "--tolerance", type=int, default=0, help="Allowed RGB channel difference (0–255)"
    )
    for cmd in [render, inspect]:
        cmd.add_argument(
            "--shot", type=Path, help="Shot JSON with width, height, fps, duration or frames"
        )
        cmd.add_argument("-o", "--output", type=Path, help="Separate managed output folder")
        cmd.add_argument("--strict", action="store_true", help="Fail on review warnings too")


def execute(args):
    if args.command == "render":
        showcase = args.source == "showcase"
        if not showcase and (args.scene or not args.shot):
            raise ValueError("For other scenes use render FILE.blend --shot FILE.json")
        if args.until and not args.progressive:
            raise ValueError("--until requires --progressive")
        if showcase and args.shot and not args.scene:
            raise ValueError("Use --scene with a custom shot table")
        shot = Shot.read(args.shot or PRESET, showcase=showcase)
        stages = schedule(shot, args.progressive, args.until)
        if args.plan:
            total = 0
            plan = []
            for stage in stages:
                total += len(stage.new)
                plan.append(
                    dict(
                        stage=stage.name,
                        frames=stage.new,
                        total=total,
                        fps=stage.rate,
                        previewFrames=shot.frames if stage.name == "beats" else len(stage.grid),
                    )
                )
            print(json.dumps(plan, indent=2))
            return
    try:
        from PIL.Image import Resampling  # noqa: F401
    except ImportError as exc:
        raise ValueError(
            "Install Pillow for rendering and inspection: python -m pip install 'Pillow>=10.2,<13'"
        ) from exc
    if args.command == "inspect":
        from .inspection import inspect

        result = inspect(args)
    else:
        for exe in ("ffmpeg", "ffprobe"):
            if not shutil.which(exe):
                raise ValueError(f"Install {exe} before rendering")
        from .runner import render

        try:
            result = render(args, shot, stages)
        except KeyboardInterrupt:
            print("Stopped. Run the same command to resume.", file=sys.stderr)
            raise SystemExit(130) from None
    return bool(result["errors"] or (args.strict and result["warnings"]))
