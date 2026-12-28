"""Make a tiny, path-independent Cycles fixture with deliberate camera intersections.

Run from background Blender with -- /path/to/new.blend. See docs/RENDERING.en.md.
"""

import sys
from pathlib import Path

import bpy

target = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
if not bpy.app.background or target.exists() or target.suffix != ".blend":
    raise ValueError("Choose a new .blend and run in a background process")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.frame_start, scene.frame_end = 1, 24
scene.render.fps = 24
scene.render.resolution_x, scene.render.resolution_y = 96, 54
scene.render.resolution_percentage = 100
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.world = bpy.data.worlds.new("Grey")
scene.world.color = (0.33, 0.4, 0.49)
bpy.ops.mesh.primitive_cube_add(size=2)
bpy.context.object["Part ID"] = "probe-01"
bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.clip_start = 0.1
for n, z in enumerate([6, 5, 4, 3, 2, 1.05, 0.9, 1.5, *range(2, 18)], 1):
    camera.location = (0, 0, z)
    camera.keyframe_insert("location", frame=n)
scene.frame_set(1)
if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(target)):
    raise RuntimeError("Could not save the camera probe")
