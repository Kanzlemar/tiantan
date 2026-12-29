"""Photograph a generated finial or hall with Blender 5.3 in background mode.

Run build.py first. A single baseline shot needs no extensions. For --compare
install the three optional extensions listed in docs/daylight. No downloads
or automatic preference changes are made here.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "hall")]
from build import tasks, receipts, digest, save
from profiles import lights, finishes, STEPS


def arguments(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path, help="The folder produced by build.py")
    p.add_argument("--shot", default="crown", help="Camera ID from shots.json")
    p.add_argument("--sky", type=Path, help="Optional local 2:1 Radiance HDR environment")
    p.add_argument(
        "--side", type=int, default=1080, help="Longest side in pixels. 0 uses the full size"
    )
    p.add_argument("--samples", type=int, default=16)
    p.add_argument(
        "--device", choices=("CPU", "METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"), default="CPU"
    )
    p.add_argument("--compare", action="store_true", help="Write all four plates A, M, L and B")
    p.add_argument("--save", action="store_true", help="Also save the final shot as a packed .blend")
    p.add_argument("--model-only", action="store_true", help="Write the packed scene without rendering")
    args = p.parse_args(argv)
    if args.side and not 64 <= args.side <= 16384:
        p.error("--side must be 0 or between 64 and 16384")
    if not 1 <= args.samples <= 4096:
        p.error("Choose 1–4096 samples")
    args.stage = args.stage.expanduser().resolve()
    if args.sky:
        args.sky = args.sky.expanduser().resolve()
        if not args.sky.is_file() or args.sky.suffix.lower() != ".hdr":
            p.error("--sky must be an existing .hdr file")
    return args


def check(stage, key, views):
    if key not in views:
        raise ValueError("Choose one of " + ", ".join(views))
    state = json.loads((stage / "stage.json").read_text(encoding="utf-8"))
    part = state["part"]
    if state["version"] != 1 or part not in ("finial", "hall"):
        raise ValueError("Unrecognised build. Run build.py first.")
    if part == "finial" and key != "crown":
        raise ValueError("The finial example uses --shot crown. Build --part hall for the other shots.")
    if (stage / "maps").exists():
        from import_maps import check_maps

        check_maps(stage / "maps")
    for task in tasks(part):
        if task not in state["done"] or state["done"][task]["outputs"] != receipts(stage, task):
            raise ValueError(f"Incomplete or modified stage: {task}")
    return part


def build_scene(args, part):
    os.environ["TT_STAGE"] = str(args.stage)
    import convert

    if part == "hall":
        convert.base()
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        convert.scene = bpy.context.scene
        convert.scene.unit_settings.system = "METRIC"
    # Import the assembly helpers only after Blender has reset its data blocks.
    from amend import apply
    from looks import setup

    apply()
    for mat in list(bpy.data.materials):
        if not mat.users:
            bpy.data.materials.remove(mat)
        elif "index" in mat:
            setup(mat)
    if args.compare:
        from templates import make_templates

        make_templates()
    return bpy.context.scene


def configure(scene, args):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    if args.device == "CPU":
        c.device = "CPU"
    else:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = args.device
        devices = prefs.get_devices_for_type(args.device)
        for d in devices:
            d.use = d.type == args.device
        if not any(d.use for d in devices):
            raise RuntimeError("Device unavailable. Omit --device to render on CPU.")
        c.device = "GPU"
    scene.render.resolution_percentage = 100
    # Leave space for denoising and fresh shader graphs between large passes.
    scene.render.use_persistent_data = 0 < args.side <= 1600
    if hasattr(c, "use_auto_tile") and not scene.render.use_persistent_data:
        c.use_auto_tile = True
        c.tile_size = 768
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "16"
    scene.render.image_settings.compression = 16
    scene.render.use_motion_blur = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.film_transparent = False
    c.samples = args.samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.012 if args.samples >= 64 else 0.032
    c.adaptive_min_samples = min(c.samples, 14, max(4, c.samples // 4))
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 3
    c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 4
    c.seed = 145
    c.pixel_filter_type = "BLACKMAN_HARRIS"
    c.filter_width = 1.38
    scene.view_settings.view_transform = "AgX"


def pack(scene, file):
    bpy.ops.file.pack_all()
    for image in bpy.data.images:
        if image.source == "FILE":
            if not image.packed_file:
                raise ValueError("Missing packed image: " + image.name)
            image.filepath_raw = "//textures/" + image.name
    scene.render.filepath = "//" + file.stem + ".png"
    if bpy.ops.wm.save_as_mainfile(filepath=str(file), check_existing=True) != {"FINISHED"}:
        raise RuntimeError("Could not save the working scene")


def expose(scene, key, settings, rows, step, views, side, sky):
    from rig import rig
    from surfaces import activate
    from lighting import feather, daylight

    rig(scene, key, views, side, sky)
    for row in rows:
        activate(row, finishes(key)[row[3]] if step in ("M", "B") else 0)
    if step in ("L", "B"):
        if "dome" in settings:
            scene.world = daylight(scene.world, views[key][6]["sun"], **settings["dome"])
        for name, gain in settings.get("beam", {}).items():
            feather(scene.objects[name], gain)
    bpy.context.view_layer.update()


def main(argv):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run Blender in background mode from a new session with no .blend open.")
    args = arguments(argv)
    views = {
        k: v["camera"] for k, v in json.loads((HERE / "shots.json").read_text(encoding="utf-8")).items()
    }
    key = args.shot
    part = check(args.stage, key, views)
    scene = build_scene(args, part)
    configure(scene, args)
    from surfaces import prepare

    rows = [r for m in bpy.data.materials if (r := prepare(m))] if args.compare else []
    if args.compare and not rows:
        raise RuntimeError("No materials to compare")
    layers = dict.fromkeys((r[3] for r in rows), 0)
    for row in rows:
        layers[row[3]] += 1
    settings = lights(key, views[key][6])
    base_world = scene.world or bpy.data.worlds.new("Base")
    base_world.use_fake_user = True
    out = args.stage / "results" / (key + "-" + time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}")
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(
        shot=key,
        part=part,
        camera=views[key],
        version=bpy.app.version_string,
        engine=scene.render.engine,
        samples=args.samples,
        device=args.device,
        maps=(args.stage / "maps").is_dir(),
        sky=digest(args.sky) if args.sky else "procedural",
        finishes=finishes(key) if args.compare else {},
        lights=settings if args.compare else {},
        families=layers,
        objects=len(scene.objects),
        passes={},
    )
    steps = list(STEPS) if args.compare else ["A"]
    if args.model_only:
        steps = steps[-1:]
    for step in steps:
        previous = scene.world
        scene.world = base_world
        if previous and previous != base_world and previous.get("provider") and not previous.users:
            bpy.data.worlds.remove(previous)
        expose(scene, key, settings, rows, step, views, args.side, args.sky)
        scene["Study"] = f"{key} / {step} / {STEPS[step]}"
        meta["size"] = [scene.render.resolution_x, scene.render.resolution_y]
        if args.model_only:
            break
        target = out / f"{key}-{step}.png"
        scene.render.filepath = str(target)
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        meta["passes"][step] = dict(sha256=digest(target), seconds=round(time.monotonic() - start, 2))
        save(out / "shot.json", meta)
    if args.save or args.model_only:
        file = out / f"{key}-{steps[-1]}.blend"
        pack(scene, file)
        meta["packed"] = digest(file)
    save(out / "shot.json", meta)
    print("Ready:", out, flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
