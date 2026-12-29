"""Executed by background Blender. A single process handles all passes of one shot."""

import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector


def reply(**data):
    print("\nGUJIAN " + json.dumps(data), flush=True)


def configure(scene, device):
    render = scene.render
    if (
        render.engine != "CYCLES"
        or not scene.camera
        or any(m.camera for m in scene.timeline_markers)
    ):
        raise ValueError("Expected Cycles and one active camera without camera cuts")
    if render.use_border or render.use_multiview or render.fps_base != 1:
        raise ValueError("Use a full frame, a single view and an integer frame rate")
    editor = scene.sequence_editor
    if (render.use_sequencer and editor and editor.strips) or scene.rigidbody_world:
        raise ValueError("Use a single independently evaluable shot")
    data = bpy.data
    if (
        data.libraries
        or data.cache_files
        or data.volumes
        or data.movieclips
        or any(f.filepath not in ("", "<builtin>") and not f.packed_file for f in data.fonts)
        or any(
            i.source in {"SEQUENCE", "MOVIE"}
            or (i.source in {"FILE", "TILED"} and not i.packed_file)
            for i in data.images
        )
    ):
        raise ValueError("Use packed assets without external references or image sequences")
    groups = list(data.node_groups)
    for attr in ("compositing_node_group", "node_tree"):
        tree = getattr(scene, attr, None)
        if tree:
            groups.append(tree)
    for tree in groups:
        for node in tree.nodes:
            if node.type == "OUTPUT_FILE" or node.bl_idname == "CompositorNodeOutputFile":
                raise ValueError("Remove compositor file outputs before using this renderer")
            if node.type in {"SIMULATION_INPUT", "SIMULATION_OUTPUT", "BAKE"}:
                raise ValueError("Procedural simulations cannot be evaluated out of order")
    scene.cycles.device = "CPU"
    if device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.refresh_devices()
        for entry in prefs.devices:
            entry.use = entry.type == device
        if not any(d.use and d.type == device for d in prefs.devices):
            raise ValueError("Unavailable render device " + device)
        scene.cycles.device = "GPU"
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = "8"
    render.use_file_extension = True
    render.use_overwrite = True
    reply(
        build=bpy.app.build_hash.decode(),
        device=device,
        camera=scene.camera.name,
        samples=scene.cycles.samples,
        width=render.resolution_x * render.resolution_percentage // 100,
        height=render.resolution_y * render.resolution_percentage // 100,
        fps=render.fps,
        first=scene.frame_start,
        last=scene.frame_end,
    )


def camera_checks(scene, frame):
    """Two ray segments in the current pose. These are leads for review, not collision proofs."""
    if frame > 1:
        scene.frame_set(frame - 1)
        previous = scene.camera.matrix_world.translation.copy()
    scene.frame_set(frame)
    cam = scene.camera
    pos = cam.matrix_world.translation
    forward = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    rays = [("near", pos, forward * cam.data.clip_start)]
    if frame > 1:
        rays.append(("crossing", previous, pos - previous))
    deps = bpy.context.evaluated_depsgraph_get()
    hits = []
    for reason, origin, ray in rays:
        if ray.length < 1e-6:
            continue
        hit, point, _, _, obj, _ = scene.ray_cast(
            deps, origin, ray.normalized(), distance=ray.length
        )
        if hit and not obj.hide_render and obj.visible_camera:
            hits.append(
                dict(
                    kind=reason,
                    object=str(obj.get("Part ID", obj.name)),
                    distance=round((point - origin).length, 6),
                )
            )
    return hits


def main():
    output, device = sys.argv[sys.argv.index("--") + 1 :]
    scene = bpy.context.scene
    configure(scene, device)
    for line in sys.stdin:
        request = json.loads(line)
        frame = request["frame"]
        if not 1 <= frame <= scene.frame_end:
            raise ValueError("Frame out of range")
        start = time.monotonic()
        hits = camera_checks(scene, frame)
        if request["render"]:
            if Path(output).exists():
                raise ValueError("Staging frame is still in use")
            scene.render.filepath = output
            if "FINISHED" not in bpy.ops.render.render(write_still=True):
                raise RuntimeError("Blender did not finish")
        reply(frame=frame, hits=hits, seconds=round(time.monotonic() - start, 3))


if __name__ == "__main__":
    main()
