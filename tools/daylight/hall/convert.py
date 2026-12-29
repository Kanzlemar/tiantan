"""Read the completed assembly at 118 s without loading any external project."""
import sys, os, json, time, math
from pathlib import Path
from collections import Counter
import bpy, numpy as np
from mathutils import Matrix, Vector

R = Path(os.environ["TT_STAGE"])
A = R / "base"
AS = A / "build"
D = R / "parts"
scene = bpy.context.scene


def note(*a):
    print("QINIAN", *a, flush=True)


def mf(x):
    return Matrix((x[:4], x[4:8], x[8:12], [0, 0, 0, 1]))


def bucket(name):
    if c := bpy.data.collections.get(name):
        return c
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def material(record, index):
    name, rgb, rough, metal, key, bump, shine, sp = record
    m = bpy.data.materials.new(name)
    m["index"] = index
    m["pattern"] = key
    m["srgb"] = rgb
    m["rough"] = rough
    m["metal"] = metal
    m["sp"] = sp
    m["bump"] = bump
    m["shine"] = shine
    m.diffuse_color = (*[float(i) ** 2.2 for i in rgb], 1)
    return m


def readmesh(stream, rec, materials):
    name, n, l, *_ = rec
    ar = np.fromfile(stream, dtype="<f4", count=n * 10).reshape(-1, 10)
    face = np.fromfile(stream, dtype="<i4", count=l).reshape(-1, 3)
    assert len(face) == l // 3 and np.isfinite(ar).all() and face.min() >= 0 and face.max() < n
    # Remove degenerate triangles at rotational poles, don't weld painted seams.
    xyz = ar[:, :3]
    if len(face) < 1600000:
        p0 = xyz[face[:, 0]]
        a = np.cross(xyz[face[:, 1]] - p0, xyz[face[:, 2]] - p0)
        face = face[(a * a).sum(1) > 1.0e-23]
    pn = len(face)
    face = face.ravel()
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.loops.add(pn * 3)
    me.polygons.add(pn)
    me.vertices.foreach_set("co", ar[:, :3].copy().ravel())
    me.loops.foreach_set("vertex_index", face)
    me.polygons.foreach_set("loop_start", np.arange(0, len(face), 3, dtype="i"))
    me.update(calc_edges=True)
    ids, rev = np.unique(ar[face[::3], 8].astype("i"), return_inverse=True)
    for k in ids:
        me.materials.append(materials[int(k)])
    me.polygons.foreach_set("material_index", rev.astype("i").ravel())
    me.polygons.foreach_set("use_smooth", np.ones(pn, dtype=bool))
    me.uv_layers.new(name="纹理").uv.foreach_set("vector", ar[face, 6:8].astype("f").ravel())
    att = me.attributes.new(name="Tone", type="FLOAT", domain="POINT")
    att.data.foreach_set("value", ar[:, 9].copy())
    normal = ar[:, 3:6].copy()
    d = np.linalg.norm(normal, axis=1)
    normal /= np.maximum(1.0e-10, d[:, None])
    normal[d < 1.0e-9] = [0, 0, 1]
    if n < 1000000:
        me.normals_split_custom_set_from_vertices(normal.tolist())
    else:
        # Preserve per-vertex normals on the fine relief without building nested Python lists.
        me.normals_split_custom_set_from_vertices(normal)
    me.update()
    return me


def include(item):
    k, t, g, v, life, *_ = item
    if not any(a <= 118 < b for a, b in life):
        return False
    if g == "祈年殿 · 匾额":
        return False
    if g.startswith("祈年殿") or g == "特写 · 平身科斗栱":
        return True
    if g in ("祈谷坛 · 砖城与配殿", "祈谷坛 · 炉与灯罩"):
        return True
    if g in ("祈谷坛 · 上成", "祈谷坛 · 中成", "祈谷坛 · 下成"):
        return True
    if g.startswith("坛域 · 古柏"):
        return abs(v[3]) < 200 and 65 < v[7] < 205 and t in ("古柏", "松")
    return False


def loadset(info, binpath, materials, source):
    entries = info["items"]
    used = {i[0] for i in entries}
    models = {}
    note(source, len(entries), len(used))
    with open(binpath, "rb") as stream:
        for i, rec in enumerate(info["meshes"]):
            if i in used:
                if rec[1] > 100000:
                    note(i, rec[0], rec[1])
                models[i] = readmesh(stream, rec, materials)
            else:
                stream.seek(int(rec[1]) * 40 + int(rec[2]) * 4, 1)
    for index, entry in enumerate(entries):
        mid, title, group, mat = entry[:4]
        ob = bpy.data.objects.new(title, models[mid])
        bucket(group).objects.link(ob)
        ob.matrix_world = mf(mat)
        ob["分件"] = title
        ob["组"] = group
        ob["原型"] = int(mid)
        ob["来源"] = source
        ob["序号"] = index
        value = entry[7] if len(entry) > 7 else 1.0
        ob.color = (value, value, value, 1.0)
    bpy.context.view_layer.update()


def base():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global scene
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.unit_settings.system = "METRIC"
    scene["复原口径"] = "现状构件 / 米 / 正南 -Y / 原档案装配态 118"
    a = json.loads((AS / "scene.json").read_text())
    a["items"] = [item for item in a["items"] if include(item)]
    mat = {k: material(row, k) for k, row in enumerate(a["materials"])}
    loadset(a, AS / "scene.bin", mat, "主装配")
    for ob in scene.objects:
        if ob.get("组") == "祈年殿 · 华带研究":
            ob["组"] = "祈年殿 · 匾额"
    scene.render.use_persistent_data = True
    scene.render.use_file_extension = True
    scene.render.film_transparent = False
    bpy.context.preferences.filepaths.save_version = 0
    note("Assembled", len(scene.objects))
