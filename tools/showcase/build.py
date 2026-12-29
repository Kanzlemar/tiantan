"""Blender 5.3 background builder. Creates a new film, never loads a user's .blend."""

from math import sin, cos, pi, tau
import argparse
import json
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# The film modules use local imports. Resolve them against this checkout first.
# ruff: noqa: E402
sys.path.insert(0, str(ROOT / "tools/daylight/hall"))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
os.environ["TT_STAGE"] = str(ROOT / "build")
import blender_scene as base
from components import addresses
from convert import readmesh
from choreography import camera, height
from hall import layer_for, sector


def link(collection, name, data=None):
    ob = bpy.data.objects.new(name, data)
    collection.objects.link(ob)
    return ob


def assemble(scene, times):
    data = base.read("scene.json")
    mats = [base.material(row) for row in data["materials"]]
    parts = [
        (row, uid, layer)
        for row, uid in zip(data["items"], addresses(data["items"]))
        if (layer := layer_for(row))
    ]
    used = {row[0] for row, _, _ in parts}
    meshes = {}
    with (base.BUILD / "scene.bin").open("rb") as stream:
        for i, record in enumerate(data["meshes"]):
            if i in used:
                meshes[i] = readmesh(stream, record, mats)
            else:
                stream.seek(record[1] * 40 + record[2] * 4, 1)
        if stream.read(1):
            raise ValueError("Unexpected mesh data")
    groups, carriers = {}, {}
    frames = list(range(1, len(times) + 1))
    for item, uid, key in parts:
        idx, name, _, matrix = item[:4]
        if key not in groups:
            groups[key] = bpy.data.collections.new(key)
            scene.collection.children.link(groups[key])
        s = sector(item, data["meshes"][idx]) if key.endswith("tiles") else -1
        if (key, s) not in carriers:
            root = link(groups[key], f"{key}.{s}")
            offsets = [height(key, s, t) for t in times]
            if max(offsets):
                base.Action(root).curve("location", 2, frames, offsets)
            carriers[key, s] = root
        ob = link(groups[key], name, meshes[idx])
        ob.parent = carriers[key, s]
        ob.matrix_local = base.v3(matrix)
        ob.color = (item[7],) * 3 + (1.0,)
        ob["Part ID"] = uid
    base.note("Hall and terraces", len(parts), "instances", len(used), "prototypes")


def lighting(scene):
    world = scene.world = bpy.data.worlds.new("Morning")
    world.use_nodes = True
    tree = world.node_tree
    tex = tree.nodes.new("ShaderNodeTexEnvironment")
    tex.image = base.packed(base.BUILD / "skies/morning.hdr")
    bg = tree.nodes.get("Background")
    bg.inputs["Strength"].default_value = 0.92
    tree.links.new(tex.outputs["Color"], bg.inputs["Color"])
    sun = link(scene.collection, "Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.rotation_euler = Vector((-1, -0.62, 0.81)).to_track_quat("Z", "Y").to_euler()
    sun.data.energy, sun.data.angle = 3.3, 0.075
    sun.data.color = (1.0, 0.86, 0.69)
    bounce = link(scene.collection, "Bounce", bpy.data.lights.new("Bounce", "AREA"))
    bounce.location = (6, -35, 10)
    bounce.rotation_euler = Vector((-6, 35, 10)).to_track_quat("-Z", "Y").to_euler()
    bounce.data.shape = "DISK"
    bounce.data.size = 27
    bounce.data.energy = 4600
    bounce.data.specular_factor = 0.25

    rim = link(scene.collection, "Skylight", bpy.data.lights.new("Skylight", "SUN"))
    rim.rotation_euler = Vector((0.45, -1, 0.16)).to_track_quat("Z", "Y").to_euler()
    rim.data.energy, rim.data.angle = 1.38, 0.63
    rim.data.color = (0.78, 0.90, 1.0)

    # A curved studio sweep. Off camera, keep the original sky for lighting and reflections.
    profile = (
        [(0, -0.04), (70, -0.04)]
        + [(70 + 85 * sin(i * pi / 64), 85 * (1 - cos(i * pi / 64)) - 0.04) for i in range(1, 33)]
        + [(155, 280)]
    )
    segments = 160
    vertices = [
        (r * cos(tau * i / segments), r * sin(tau * i / segments), z)
        for r, z in profile
        for i in range(segments)
    ]
    faces = []
    for j in range(len(profile) - 1):
        for i in range(segments):
            a = j * segments + i
            b = j * segments + (i + 1) % segments
            faces.append((a, a + segments, b + segments, b))
    mesh = bpy.data.meshes.new("Cyclorama")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    floor = link(scene.collection, "Studio", mesh)
    floor.visible_shadow = floor.visible_glossy = floor.visible_diffuse = False
    mat = bpy.data.materials.new("Jade sky")
    mat.use_nodes = True
    tree = mat.node_tree
    wire = tree.links.new
    bsdf = tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.95
    point = tree.nodes.new("ShaderNodeNewGeometry")
    xyz = tree.nodes.new("ShaderNodeSeparateXYZ")
    wire(point.outputs["Position"], xyz.inputs[0])
    scale = tree.nodes.new("ShaderNodeMapRange")
    scale.inputs["From Max"].default_value = 102
    wire(xyz.outputs["Z"], scale.inputs[0])
    fade = tree.nodes.new("ShaderNodeValToRGB")
    fade.color_ramp.elements[0].color = (0.68, 0.66, 0.55, 1)
    fade.color_ramp.elements[1].color = (0.125, 0.265, 0.415, 1)
    fade.color_ramp.elements.new(0.52).color = (0.22, 0.42, 0.52, 1)
    wire(scale.outputs[0], fade.inputs[0])
    wire(fade.outputs[0], bsdf.inputs["Base Color"])
    wire(fade.outputs[0], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.35
    floor.data.materials.append(mat)


def animate(scene, shot):
    scene.render.engine = "CYCLES"
    scene.unit_settings.system = "METRIC"
    scene.render.fps = shot["fps"]
    scene.frame_start, scene.frame_end = 1, shot["duration"] * shot["fps"]
    times = [f / shot["fps"] for f in range(scene.frame_end + 1)]
    bpy.context.view_layer.update()
    base.pics = {}
    lighting(scene)
    assemble(scene, times)
    cam = link(scene.collection, "Orbit", bpy.data.cameras.new("Orbit"))
    scene.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.clip_end = 5000
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    for f, t in enumerate(times, 1):
        eye, aim, lens = camera(shot, t)
        cam.location = eye
        cam.rotation_quaternion = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y")
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    scene.frame_set(1)
    scene.cycles.samples = shot["samples"]
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.seed = 1420
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.adaptive_min_samples = 6
    scene.cycles.filter_width = 1.55
    scene.render.use_persistent_data = True
    scene.render.resolution_x = shot["width"]
    scene.render.resolution_y = shot["height"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = "//frames/"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.22


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    target = args.output.resolve()
    if target.exists() or target.suffix != ".blend":
        p.error("Choose an unused .blend path")
    shot = json.loads((HERE / "shot.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    animate(bpy.context.scene, shot)
    if any(not image.packed_file for image in base.pics.values()):
        raise RuntimeError("Missing packed texture")
    base.note("Saving", target)
    if bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True) != {"FINISHED"}:
        raise RuntimeError("Cannot save")


if __name__ == "__main__":
    main()
