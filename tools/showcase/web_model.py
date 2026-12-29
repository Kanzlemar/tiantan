"""Publish a light, instanced Hall from tt.py world. Never writes to the source scene."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from io import BytesIO
from math import cos, pi, sin, tau
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# The film modules use local imports. Resolve them against this checkout first.
# ruff: noqa: E402
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from choreography import reel
from hall import BY_KEY, LAYERS, layer_for, sector

from components import addresses
from gujian import load
from gujian.gltf import FLOAT, INDICES, VERTICES, Document, linear
from gujian.viewer import packet
from tiantan import BLITE, BLUE, BSH, ROOFS, roof_pt

BUILD = ROOT / "build"
SITE = ROOT / "docs/explore/models"
SWIZZLE = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
EXT = "EXT_mesh_gpu_instancing"


def tile_lod(key, title, points):
    """Keep each tile address. Evaluate the same taper at a lower tessellation."""
    spec = ROOFS[["lower", "middle", "upper"].index(key.split("-")[0])]
    ro, ri, _, _, _, sectors, runs = spec
    delta = tau / (sectors * runs)
    # The end caps on course one shift its median towards the lip.
    if points[:, 0].max() > ro - 0.04:
        step = 0
    else:
        step = max(1, min(13, round((ro - points[:, 0].max()) / (ro - ri) * 14)))
    cap = title.startswith("筒瓦")
    n = 5 if cap else 2
    vertices, faces = [], []
    for j in (0, 1):
        u = (step + j) / 14
        r = ro + (ri - ro) * u
        for i in range(n + 1):
            if cap:
                angle = pi * i / n
                w = min(0.086, 0.296 * ro * delta) * (r / ro) ** 0.94
                a, h = delta * 0.5 - cos(angle) * w / r, 0.008 + sin(angle) * w
                mat = BLITE
            else:
                a, h = (i / n - 0.5) * delta, -0.034 + 0.052 * (2 * i / n - 1) ** 2
                mat = BLUE
            pos = roof_pt(spec, u, a, h + (0.003 if not j else -0.003))
            vertices.append([*pos, 0, 0, 0, 0, 0, mat, 1.0])
    for i in range(n):
        a, b = i, i + n + 1
        faces.extend([(a, a + 1, b + 1), (a, b + 1, b)])
    if step == 0:
        tip = roof_pt(spec, 0, delta / 2 if cap else 0, -0.083 if cap else -0.166)
        tip[0] += 0.019
        vertices.append([*tip, 0, 0, 0, 0, 0, BSH, 1.0])
        for i in range(n):
            faces.append((i + 1, i, len(vertices) - 1))
    v, f = np.array(vertices, dtype="f"), np.array(faces, dtype="i")
    tri = v[f, :3]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for c in range(3):
        np.add.at(v[:, 3:6], f[:, c], normal)
    return v, f


def decimate(v, f, cell):
    """Cluster tiny bevels for the screen model. Keep normals, paint and UV seams."""
    if cell:
        cells = np.rint(v[:, :3] / cell).astype("<i4")
        _, remap = np.unique(cells, axis=0, return_inverse=True)
        remap = remap.ravel()
        count = np.bincount(remap)
        for i in range(3):
            v[:, i] = (np.bincount(remap, weights=v[:, i]) / count)[remap]
    xyz = v[f, :3]
    cross = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    return f[np.sum(cross**2, axis=1) > 1.0e-16]


def transforms(entries):
    transforms = np.array([it[0][3] for it in entries]).reshape(-1, 3, 4)
    pos = transforms[:, :, 3] @ SWIZZLE.T
    matrices = SWIZZLE @ transforms[:, :, :3] @ SWIZZLE.T
    scale = np.linalg.norm(matrices, axis=1)
    if np.any(scale < 0.00001):
        raise ValueError("Invalid scale")
    scale[:, 0] *= np.sign(np.linalg.det(matrices))
    rot = Rotation.from_matrix(matrices / scale[:, None, :])
    if not np.allclose(rot.as_matrix() * scale[:, None, :], matrices, atol=1e-5):
        raise ValueError("Sheared source transform")
    return {"TRANSLATION": pos, "ROTATION": rot.as_quat(), "SCALE": scale}


class Hall(Document):
    def __init__(self, info):
        super().__init__("Hall of Prayer for Good Harvests")
        extensions = [EXT, "KHR_mesh_quantization"]
        self.doc.update(extensionsUsed=extensions, extensionsRequired=extensions)
        self.doc["asset"]["copyright"] = "kelaocai and the Tiantan contributors · Tiantan Project License 1.0"
        self.original_meshes = info["meshes"]
        self.mats = info["materials"]
        self.cache = {}
        self.colors = np.array([linear(m[1]) for m in self.mats])
        self.maps = np.array([m[4] if m[1] == [1, 1, 1] else "" for m in self.mats])
        self.triangles = 0

    def material(self, key):
        if key not in self.cache:
            pbr = {"roughnessFactor": 0.55, "metallicFactor": 0.04}
            if key:
                data = BytesIO()
                with Image.open(BUILD / "textures" / (key + ".png")) as source:
                    image = source.convert("RGB")
                    image.thumbnail((512, 384), Image.Resampling.LANCZOS)
                    image.save(data, "JPEG", quality=85, subsampling=0)
                ref = self.append(
                    "images", dict(bufferView=self.view(data.getvalue()), mimeType="image/jpeg")
                )
                pbr["baseColorTexture"] = dict(index=self.append("textures", dict(source=ref)))
            self.cache[key] = self.append(
                "materials", dict(name=key or "Paint", doubleSided=True, pbrMetallicRoughness=pbr)
            )
        return self.cache[key]

    def packed(self, values, count, kind, fmt, gltype, **opts):
        # glTF vertex attributes start on four-byte boundaries.
        vec = np.zeros((count, 4), dtype=fmt)
        vec[:, :3] = values
        idx = self.accessor(vec.tobytes(), gltype, kind, count, VERTICES, **opts)
        self.doc["bufferViews"][-1]["byteStride"] = vec.strides[0]
        return idx

    def prototype(self, v, f, title):
        primitives = []
        keys = self.maps[v[f[:, 0], 8].astype(int)]
        for key in sorted(set(keys)):
            keep, inverse = np.unique(f[keys == key].ravel(), return_inverse=True)
            points = v[keep]
            p = np.rint((points[:, :3] @ SWIZZLE.T) * 1000)
            if abs(p).max() > 32767:
                raise ValueError("Screen geometry exceeds the millimetre grid")
            p = p.astype("<i2")
            normal = points[:, 3:6] @ SWIZZLE.T
            length = np.linalg.norm(normal, axis=1)
            normal[length < 1e-10] = (0, 1, 0)
            normal /= np.linalg.norm(normal, axis=1)[:, None]
            color = self.colors[points[:, 8].astype(int)] * points[:, 9, None]
            color = np.clip(np.rint(color * 255), 0, 255).astype("u1")
            color = np.column_stack((color, np.full(len(color), 255, "u1")))
            attrs = dict(
                POSITION=self.packed(
                    p, len(p), "VEC3", "<i2", 5122, min=p.min(0).tolist(), max=p.max(0).tolist()
                ),
                NORMAL=self.packed(
                    np.rint(normal * 127), len(p), "VEC3", "i1", 5120, normalized=True
                ),
                COLOR_0=self.accessor(
                    color.tobytes(), 5121, "VEC4", len(p), VERTICES, normalized=True
                ),
            )
            if key:
                uv = points[:, 6:8].copy()
                uv[:, 1] = 1 - uv[:, 1]
                attrs["TEXCOORD_0"] = self.accessor(uv.tobytes(), FLOAT, "VEC2", len(p), VERTICES)
            fmt, component = ("<u2", 5123) if len(p) < 65536 else ("<u4", 5125)
            idx = self.accessor(
                inverse.astype(fmt).tobytes(), component, "SCALAR", inverse.size, INDICES
            )
            primitives.append(dict(attributes=attrs, indices=idx, material=self.material(key)))
        return self.append("meshes", dict(name=title, primitives=primitives))

    def place(self, entries, key, mesh, title, lift):
        attrs = transforms(entries)
        attrs["SCALE"] *= 0.001
        group = BY_KEY[key].group
        if key == "lower-wall" and "隔扇" in entries[0][0][2]:
            group = "doors"
        if "藻井" in entries[0][0][2]:
            group = "ceiling"
        ids = [uid for _, uid in entries]
        opts = dict(
            name=title,
            mesh=mesh,
            extras=dict(group=group, kind=title, layer=key, lift=lift, ids=ids),
        )
        if key.endswith("tiles"):
            opts["extras"]["sectors"] = [
                sector(item, self.original_meshes[item[0]]) for item, _ in entries
            ]
        if len(entries) > 1:
            refs = {
                k: self.accessor(
                    v.astype("<f4").tobytes(), FLOAT, f"VEC{v.shape[1]}", len(v), VERTICES
                )
                for k, v in attrs.items()
            }
            opts["extensions"] = {EXT: dict(attributes=refs)}
        else:
            opts.update({k.lower(): v[0].tolist() for k, v in attrs.items()})
        self.node(**opts)


def build_hall():
    info = json.loads((BUILD / "scene.json").read_text())
    hall = Hall(info)
    groups = defaultdict(lambda: defaultdict(list))
    for row, uid in zip(info["items"], addresses(info["items"])):
        key = layer_for(row)
        # Include just the Hall's own front steps. The vast surrounding terraces are in the film.
        if key is None or (key == "stone" and row[1] != "殿前踏跺"):
            continue
        groups[row[0]][key].append((row, uid))
    lifts = {}
    total = 0.0
    for layer in LAYERS:
        total += layer.lift
        lifts[layer.key] = round(total, 4)
    count = 0
    merged = {}
    with (BUILD / "scene.bin").open("rb") as stream:
        for i, (title, n, k, *_) in enumerate(info["meshes"]):
            if i not in groups:
                stream.seek(n * 40 + k * 4, 1)
                continue
            v = np.fromfile(stream, "<f4", n * 10).reshape(-1, 10)
            f = np.fromfile(stream, "<i4", k).reshape(-1, 3)
            fingerprint = hashlib.sha256(v).digest(), hashlib.sha256(f).digest()
            if fingerprint in merged:
                for key, entries in groups[i].items():
                    merged[fingerprint][2][key].extend(entries)
                continue
            if title in ("板瓦", "筒瓦与板瓦"):
                v, f = tile_lod(next(iter(groups[i])), title, v)
            else:
                cell = 0.0
                if n > 70000:
                    cell = 0.022 if title.startswith("龙凤明镜") else 0.055
                elif n > 10000:
                    cell = 0.027
                elif title.startswith("飞椽"):
                    cell = 0.025
                # Retain both skins of the bedding and each individual board.
                # Their thickness is well below the old clustering threshold.
                elif "斗栱" in next(iter(groups[i].values()))[0][0][2]:
                    cell = 0.043
                f = decimate(v, f, cell)
            if not len(f):
                raise ValueError(f"Lost prototype {title}")
            mesh = hall.prototype(v, f, title)
            merged[fingerprint] = (mesh, title, groups[i], len(f))
    for mesh, title, batches, triangles in merged.values():
        for key, entries in batches.items():
            hall.place(entries, key, mesh, title, lifts[key])
            hall.triangles += len(entries) * triangles
            count += len(entries)
    print(f"{count:,} instances, {len(merged)} prototypes, {hall.triangles:,} triangles")
    shot = json.loads((HERE / "shot.json").read_text(encoding="utf-8"))
    hall.doc["scenes"][0]["extras"] = {"reel": reel(shot)}
    return hall.finish()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", choices=("hall", "pavilion", "bracket", "all"), default="all")
    p.add_argument("--out", type=Path, default=SITE)
    p.add_argument("--glb", type=Path, help="Also write uncompressed GLBs for validation")
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for key in ("hall", "pavilion", "bracket"):
        if args.model not in ("all", key):
            continue
        data = build_hall() if key == "hall" else load(ROOT / "examples" / key).glb()
        if args.glb:
            args.glb.mkdir(exist_ok=True, parents=True)
            (args.glb / (key + ".glb")).write_bytes(data)
        script = f'GujianModels("{key}","{packet(data)}");\n'
        (args.out / (key + ".js")).write_text(script, encoding="ascii")
        print(key, len(data), "bytes →", len(script), "bytes")


if __name__ == "__main__":
    main()
