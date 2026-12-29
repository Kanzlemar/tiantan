"""Turn Blender's construction snapshots into a short fixed-camera timelapse."""

import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

if __package__:
    from .construction_frames import FINAL_HOLD, verified
else:
    from construction_frames import FINAL_HOLD, verified

ROOT = Path(__file__).resolve().parent.parent


def encode(frames, output, sound=None, seconds_per_frame=None, final_hold=FINAL_HOLD):
    timing = json.loads((frames / "timing.json").read_text())
    seconds_per_frame = (
        seconds_per_frame if seconds_per_frame is not None else timing.get("seconds_per_frame", 0.4)
    )
    if not timing.get("clocks") or any(
        not math.isfinite(v) or v <= 0 for v in (seconds_per_frame, final_hold)
    ):
        raise ValueError("Provide a non-empty sequence and positive, finite durations")
    images = [frames / f"{index:04d}.png" for index in range(len(timing["clocks"]))]
    missing = [image for image in images if not image.is_file()]
    if missing:
        raise FileNotFoundError(f"Incomplete sequence: {len(missing)} frames missing, first {missing[0]}")
    signature = timing.get("fingerprint")
    version = timing.get("receipts", 1)
    if (
        not signature
        or version not in (1, 2)
        or any(not verified(image, signature, legacy=version == 1) for image in images)
    ):
        raise ValueError("Mixed or unverified frames; rerender the construction sequence")
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    # A PNG defaults to a 25 Hz time base. 120 Hz represents both state
    # cadences (2.5 and 10 Hz) and the final 24 fps timeline exactly.
    for index, image in enumerate([*images, images[-1]]):
        quoted = str(image.resolve()).replace("'", "'\\''")
        if "\n" in quoted or "\r" in quoted:
            raise ValueError("Frame paths must be on one line")
        lines.extend([f"file '{quoted}'", "option framerate 120"])
        if index < len(images):
            lines.append(f"duration {final_hold if index == len(images) - 1 else seconds_per_frame:.6f}")
    duration = (len(images) - 1) * seconds_per_frame + final_hold
    with tempfile.TemporaryDirectory() as folder:
        playlist = Path(folder) / "frames.ffconcat"
        playlist.write_text("\n".join(lines) + "\n", encoding="utf-8")
        _encode_list(playlist, sound, duration, output)
    print(f"{output} ({duration:.1f}s; {len(images)} construction states)", flush=True)


def _encode_list(playlist, sound, duration, output):
    command = [
        "ffmpeg",
        "-hide_banner",
        "-y",
        "-loglevel",
        "warning",
        "-safe",
        "0",
        "-f",
        "concat",
        "-i",
        str(playlist),
    ]
    if sound:
        command += [
            "-i",
            str(sound),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-af",
            f"apad=pad_dur={duration}",
        ]
    else:
        command += ["-map", "0:v:0"]
    command += [
        "-vf",
        "fps=24,pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        "-t",
        f"{duration:.3f}",
        "-r",
        "24",
        "-pix_fmt",
        "yuv420p",
        str(output),
    ]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, default=ROOT / "renders" / "祈年殿_营造延时帧")
    parser.add_argument("--output", type=Path, default=ROOT / "renders" / "祈年殿_从零营造延时.mp4")
    parser.add_argument("--sound", type=Path, help="Optional original ambience WAV")
    parser.add_argument("--seconds-per-frame", type=float, help="Override sequence pacing")
    args = parser.parse_args()
    encode(args.frames, args.output, args.sound, args.seconds_per_frame)
