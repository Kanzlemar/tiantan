"""Executed only by Blender in an empty background session."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

source, target = map(Path, sys.argv[sys.argv.index("--") + 1 :])
if target.exists():
    raise FileExistsError(target)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.filepaths.file_preview_type = "NONE"
if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(source)):
    raise ValueError("Could not open GLB")
if not any(obj.type == "MESH" for obj in bpy.context.scene.objects):
    raise ValueError("No geometry imported")
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
ends = [a.frame_range.y for a in bpy.data.actions]
if ends:
    scene.frame_start = 0
    # Keep the closing key for interpolation but play each pose only once.
    scene.frame_end = max(0, round(max(ends)) - 1)
    scene.frame_set(0)
corners = [
    obj.matrix_world @ Vector(p)
    for obj in scene.objects
    if obj.type == "MESH"
    for p in obj.bound_box
]
lo = Vector(map(min, zip(*corners)))
hi = Vector(map(max, zip(*corners)))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False
            view.region_3d.view_location = (lo + hi) * 0.5
            view.region_3d.view_distance = (hi - lo).length * 1.18
if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True):
    raise RuntimeError("Could not save the new scene")
