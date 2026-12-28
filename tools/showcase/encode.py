"""Verify the numbered PNGs, then encode a silent film and a looping WebP preview."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageSequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SHOT = json.loads((HERE / "shot.json").read_text(encoding="utf-8"))


def verify_frames(folder: Path, shot: dict):
    sequence = [folder / f"{f:04d}.png" for f in range(1, shot["duration"] * shot["fps"] + 1)]
    expected = (shot["width"], shot["height"])
    for path in sequence:
        with Image.open(path) as image:
            if image.format != "PNG" or image.size != expected:
                raise ValueError(f"{path} must be a PNG of size {expected}")
            image.verify()
    return sequence


def film(frames: Path, target: Path, shot: dict, crf: int):
    fps, duration = shot["fps"], shot["duration"]
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-xerror",
            "-nostdin",
            "-n",
            "-framerate",
            str(fps),
            "-start_number",
            "1",
            "-i",
            str(frames / "%04d.png"),
            "-frames:v",
            str(duration * fps),
            "-map",
            "0:v:0",
            "-an",
            "-map_metadata",
            "-1",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:v",
            "libx264",
            "-crf",
            str(crf),
            "-preset",
            "slow",
            "-g",
            str(2 * fps),
            "-movflags",
            "+faststart",
            str(target),
        ],
        check=True,
    )
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(target)]
    )
    (stream,) = json.loads(probe)["streams"]
    if not (
        stream["codec_name"] == "h264"
        and stream["pix_fmt"] == "yuv420p"
        and stream["width"] == shot["width"]
        and stream["height"] == shot["height"]
        and int(stream["nb_read_frames"]) == duration * fps
        and Fraction(stream["avg_frame_rate"]) == fps
        and Fraction(stream["duration"]) == duration
    ):
        raise ValueError("Unexpected MP4 dimensions or timing")


def preview(sequence, target, shot, width, quality):
    """Use the original frames to avoid a second pass through the lossy MP4."""
    size = (width, round(width * shot["height"] / shot["width"]))
    frames = []
    for path in sequence[::2]:
        with Image.open(path) as image:
            frames.append(image.convert("RGB").resize(size, Image.Resampling.LANCZOS))
    # Error diffusion by absolute timestamps avoids a drift of 60 ms per loop at 12 fps.
    times = [round(2000 * i / shot["fps"]) for i in range(len(frames) + 1)]
    times[-1] = shot["duration"] * 1000
    durations = [b - a for a, b in zip(times, times[1:])]
    frames[0].save(
        target,
        "WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        quality=quality,
        loop=0,
        method=4,
    )
    frames.clear()
    with Image.open(target) as check:
        if check.size != size or not check.is_animated or check.info["loop"] != 0:
            raise ValueError("Invalid WebP")
        elapsed = 0
        for frame in ImageSequence.Iterator(check):
            frame.load()
            elapsed += frame.info["duration"]
        if elapsed != shot["duration"] * 1000:
            raise ValueError(f"Unexpected loop length {elapsed} ms")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="Directory with 0001.png to 0360.png")
    parser.add_argument("--movie", type=Path, default=ROOT / "examples/assembly.mp4")
    parser.add_argument("--preview", type=Path, default=ROOT / "docs/images/assembly.webp")
    parser.add_argument("--width", type=int, default=800, help="Preview width in pixels")
    parser.add_argument("--quality", type=int, default=68, help="WebP quality, 1–100")
    parser.add_argument("--crf", type=int, default=21, help="H.264 rate factor, 0–51")
    parser.add_argument(
        "--replace", action="store_true", help="Replace an existing pair after checking both"
    )
    args = parser.parse_args()
    if (
        args.movie.suffix.lower() != ".mp4"
        or args.preview.suffix.lower() != ".webp"
        or not 1 <= args.quality <= 100
        or not 0 <= args.crf <= 51
        or not 128 <= args.width <= 1920
    ):
        parser.error("Check the output suffixes, quality, width and crf")
    for path in (args.movie, args.preview):
        if path.is_symlink() or (path.exists() and (not args.replace or not path.is_file())):
            parser.error(f"Choose a new file or use --replace: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
    sequence = verify_frames(args.frames, SHOT)
    print(len(sequence), "frames verified", flush=True)
    with (
        tempfile.TemporaryDirectory(dir=args.movie.parent) as a,
        tempfile.TemporaryDirectory(dir=args.preview.parent) as b,
    ):
        mp4, webp = Path(a) / "film.mp4", Path(b) / "loop.webp"
        film(args.frames, mp4, SHOT, args.crf)
        preview(sequence, webp, SHOT, args.width, args.quality)
        for src, dest in ((mp4, args.movie), (webp, args.preview)):
            src.replace(dest)
            print(dest, dest.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
