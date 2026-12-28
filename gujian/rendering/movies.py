"""Time-correct silent previews, always made from original frames, never from earlier movies."""

from __future__ import annotations

import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image

from .storage import digest, encode, folder, read, safe, sha, write

MP4_INPUT = ["-protocol_whitelist", "file,pipe", "-f", "mov"]


def stream_info(source):
    data = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-count_frames",
            "-show_entries",
            "stream=codec_name,pix_fmt,width,height,avg_frame_rate,nb_read_frames,duration,"
            "time_base:frame=best_effort_timestamp",
            "-of",
            "json",
            *MP4_INPUT,
            str(source.resolve()),
        ]
    )
    probe = json.loads(data)
    if not probe.get("streams"):
        raise ValueError("No video stream")
    info = probe["streams"][0]
    info["pts"] = [f.get("best_effort_timestamp") for f in probe.get("frames", [])]
    return info


def timing_error(info, fps, count):
    """Return the first irregular timestamp, then check the declared duration and count."""
    try:
        tick = Fraction(info["time_base"])
        stamps = info["pts"]
        for i, pts in enumerate(stamps):
            if pts is None or (i and pts <= stamps[i - 1]):
                return i + 1
            if abs((pts - stamps[0]) * tick - Fraction(i, fps)) > tick / 2:
                return i + 1
        if (
            len(stamps) == int(info["nb_read_frames"]) == count
            and Fraction(info["avg_frame_rate"]) == fps
            and abs(Fraction(info["duration"]) - Fraction(count, fps))
            <= max(tick / 2, Fraction(1, 100000))
        ):
            return None
    except (KeyError, ZeroDivisionError, TypeError, ValueError):
        pass
    return 1


def _frames(root, stage, count, size, pipe):
    for i, n in enumerate(stage.grid):
        repeats = 1
        if stage.name == "beats":
            # Hold each key pose until its exact successor, including the final interval.
            repeats = (stage.grid[i + 1] if i + 1 < len(stage.grid) else count + 1) - n
        with Image.open(root / "frames" / f"{n:04}.png") as im:
            pixels = im.resize(size, Image.Resampling.LANCZOS).tobytes()
        for _ in range(repeats):
            pipe.write(pixels)


def _raw_color_args(first_png):
    # Pillow's RGB pipe carries no color tags. Use the same PNG decoder as the
    # full pass so that players apply the same transfer curve to both movies.
    data = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-f",
            "png_pipe",
            "-show_entries",
            "stream=color_primaries,color_transfer",
            "-of",
            "json",
            str(first_png.resolve()),
        ]
    )
    streams = json.loads(data).get("streams")
    if not streams:
        raise ValueError("Could not read the preview source PNG")
    args = []
    for key, flag in (("color_primaries", "-color_primaries"), ("color_transfer", "-color_trc")):
        value = streams[0].get(key)
        if value and value != "unknown":
            args.extend([flag, value])
    return args


def preview(root, stage, shot, samples):
    directory = folder(root / "previews")
    path = safe(directory / (stage.name + ".mp4"))
    receipt = safe(path.with_suffix(".json"))
    count = shot.frames if stage.name == "beats" else len(stage.grid)
    full = stage.name == str(shot.fps)
    color = [] if full else _raw_color_args(root / "frames" / "0001.png")
    hashes = [samples[n].stats["sha256"] for n in stage.grid]
    # Only invalidate previews that previously dropped source metadata.
    key = digest(encode({"frames": hashes, "color": color} if color else hashes))
    scale = 1 if full else min(1.0, 960 / shot.width, 960 / shot.height)
    w, h = (max(2, int(x * scale / 2) * 2) for x in (shot.width, shot.height))
    expected = dict(
        name=stage.name,
        key=key,
        fps=stage.rate,
        count=count,
        width=w,
        height=h,
        file="previews/" + path.name,
    )
    if path.is_file() and receipt.is_file():
        try:
            old = read(receipt)
            if old == dict(expected, sha256=sha(path)):
                return old
        except ValueError:
            pass
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        tmp = Path(temp) / "preview.mp4"
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-n", "-framerate", str(stage.rate)]
        if full:
            sequence = str((root / "frames").resolve()).replace("%", "%%")
            cmd.extend(["-start_number", "1", "-i", str(Path(sequence) / "%04d.png")])
        else:
            cmd.extend(["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}"])
            cmd.extend([*color, "-i", "pipe:0"])
        cmd.extend(
            [
                "-frames:v",
                str(count),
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
                "21",
                "-preset",
                "slow" if full else "fast",
                "-g",
                str(2 * stage.rate),
                "-movflags",
                "+faststart",
                str(tmp.resolve()),
            ]
        )
        if full:
            subprocess.run(cmd, check=True)
        else:
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                with proc.stdin as pipe:
                    _frames(root, stage, shot.frames, (w, h), pipe)
                if proc.wait() != 0:
                    raise ValueError(f"Encoding failed at stage {stage.name}")
        info = stream_info(tmp)
        if not (
            info["codec_name"] == "h264"
            and info["pix_fmt"] == "yuv420p"
            and (info["width"], info["height"]) == (w, h)
            and timing_error(info, stage.rate, count) is None
        ):
            raise ValueError("Preview dimensions or timing differ from the shot")
        record = dict(expected, sha256=sha(tmp))
        tmp.replace(path)
        write(receipt, encode(record))
        return record
