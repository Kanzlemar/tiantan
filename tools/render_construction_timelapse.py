"""Render a fixed-camera construction timelapse from the generated Blender scene."""

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construction_frames as states


def fingerprint(*paths):
    digest = hashlib.sha256()
    for path in paths:
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


root = Path(bpy.data.filepath).parent.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--profile", choices=("preview", "high"), default="preview")
parser.add_argument(
    "--device", choices=("cpu", "gpu", "auto"), help="High defaults to GPU; preview defaults to CPU"
)
parser.add_argument("--width", type=int, help="Output width in pixels; height is 9/16 of width")
parser.add_argument("--samples", type=int, help="Cycles samples per construction state")
parser.add_argument("--output", type=Path, help="Separate directory for generated frames")
parser.add_argument(
    "--states", type=int, nargs="+", help="Render selected 1-based states before the full run"
)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
density = 4 if args.profile == "high" else 1
width = args.width if args.width is not None else (1920 if args.profile == "high" else 960)
samples = args.samples if args.samples is not None else (48 if args.profile == "high" else 6)
if width < 320 or width % 16 or samples < 1:
    parser.error("Width must be a multiple of 16 and >=320; samples must be >=1")
progress, seconds_per_frame = states.sampling(density)
if args.states and not all(1 <= i <= len(progress) for i in args.states):
    parser.error(f"States must be between 1 and {len(progress)}")
device = args.device or ("gpu" if args.profile == "high" else "cpu")
folder = args.output or root / "renders" / (
    "祈年殿_营造高清帧" if args.profile == "high" else "祈年殿_营造延时帧"
)
if not folder.is_absolute():
    folder = root / folder
folder.mkdir(parents=True, exist_ok=True)

scene = bpy.context.scene
scene.frame_set(13955)
reference = next(o for o in bpy.data.objects if o.type == "CAMERA" and o.get("镜头号") == 89)
fixed_data = bpy.data.cameras.new("营造延时 · 固定机位")
fixed_data.lens = reference.data.lens
fixed_data.sensor_width = reference.data.sensor_width
fixed_data.clip_end = 4300
fixed_data.dof.use_dof = False
fixed = bpy.data.objects.new("营造延时 · 固定机位", fixed_data)
scene.collection.objects.link(fixed)
fixed.matrix_world = reference.matrix_world.copy()
for marker in scene.timeline_markers:
    marker.camera = None
scene.camera = fixed
# Construction is replayed under steady daylight instead of the documentary's fire/night lighting.
scene.world.node_tree.animation_data_clear()
for ob in bpy.data.objects:
    if ob.type == "LIGHT":
        ob.animation_data_clear()
        ob.data.animation_data_clear()
scene.render.engine = "CYCLES"
scene.cycles.samples = samples
scene.cycles.max_bounces = 4 if args.profile == "high" else 2
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
hardware = "CPU"
if device != "cpu":
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            preferences.compute_device_type = backend
            preferences.get_devices()
            available = [dev for dev in preferences.devices if dev.type == backend]
            if available:
                for dev in preferences.devices:
                    dev.use = dev in available
                scene.cycles.device = "GPU"
                hardware = backend + " " + ", ".join(dev.name for dev in available)
                print("GPU:", backend, ", ".join(dev.name for dev in available), flush=True)
                break
        except (RuntimeError, TypeError, ValueError):
            continue
    else:
        if device == "gpu":
            raise RuntimeError("No compatible Cycles GPU; use --device cpu or enable GPU in Blender")
        print("No compatible Cycles GPU; using CPU", flush=True)
scene.render.resolution_x = width
scene.render.resolution_y = width * 9 // 16
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.render.threads_mode = "FIXED" if args.profile == "preview" else "AUTO"
if args.profile == "preview":
    scene.render.threads = 2
cameras = json.loads((root / "build" / "cameras.json").read_text())
clocks = [row[0] for row in cameras]
# Keep the original site clearance at clock 70. The collection's visibility keys
# are re-evaluated by Cycles on render, so do not override individual hide flags.
ruin_group = bpy.data.collections.get("光绪 · 雷火后")
ruins = list(ruin_group.objects) if ruin_group else []
posts = []
for ob in bpy.data.objects:
    if ob.type == "MESH" and re.match(r"^(龙井柱|金柱|檐柱) \d+$", ob.name):
        posts.append(ob)
print("FOUND", len(posts), "columns", len(ruins), "ruins", flush=True)
inputs = fingerprint(
    Path(bpy.data.filepath), root / "build" / "cameras.json", Path(__file__), Path(states.__file__)
)
settings = {
    "width": width,
    "samples": samples,
    "density": density,
    "device": hardware,
    "blender": bpy.app.version_string,
}
source_fingerprint = hashlib.sha256((inputs + json.dumps(settings, sort_keys=True)).encode()).hexdigest()
timing_file = folder / "timing.json"
frames = [states.source_frame(clocks, clock) for clock in progress]
print(
    "RENDER",
    args.profile,
    len(progress),
    "states",
    width,
    "x",
    width * 9 // 16,
    "samples",
    samples,
    flush=True,
)
for n, clock in enumerate(progress):
    if args.states and n + 1 not in args.states:
        continue
    path = folder / f"{n:04d}.png"
    stamp = path.with_suffix(".sha256")
    if states.verified(path, source_fingerprint):
        print(f"EXIST {n + 1}/{len(progress)} {clock}", flush=True)
        continue
    timing_file.unlink(missing_ok=True)
    stamp.unlink(missing_ok=True)
    frame = frames[n]
    scene.frame_set(frame)
    scene.camera = fixed
    # Column visibility and position use their original Guangxu animation.
    scene.cycles.samples = samples * 4 if n == len(progress) - 1 else samples
    scene.render.filepath = str(path)
    now = time.monotonic()
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(f"Cancelled at state {n + 1}")
    stamp.write_bytes(states.receipt(path, source_fingerprint).encode("ascii"))
    print(
        f"FRAME {n + 1}/{len(progress)} clock={clock:.2f} source={frame} seconds={time.monotonic() - now:.1f}",
        flush=True,
    )
if not args.states or len(set(args.states)) == len(progress):
    timing = {
        **settings,
        "clocks": progress,
        "frames": frames,
        "source": "build/cameras.json",
        "still_frame": 13955,
        "fingerprint": source_fingerprint,
        "receipts": 2,
        "seconds_per_frame": seconds_per_frame,
    }
    pending = timing_file.with_suffix(".tmp")
    pending.write_text(json.dumps(timing, indent=1))
    pending.replace(timing_file)
