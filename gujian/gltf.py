"""Binary glTF 2.0. Keep one mesh per recipe and one pickable node per occurrence."""

from __future__ import annotations

import json
import struct
import sys
from array import array
from dataclasses import asdict
from math import cos, isfinite, sin

from .assembly import Assembly
from .mesh import PALETTE

FLOAT, UNSIGNED_SHORT, UNSIGNED_INT = 5126, 5123, 5125
VERTICES, INDICES = 34962, 34963


def _pack(values, fmt):
    data = array(fmt, values)
    if fmt == "f" and not all(map(isfinite, data)):
        raise ValueError("Non-finite float32 data")
    if sys.byteorder != "little":
        data.byteswap()
    return data.tobytes()


def _pad(data, pad=b"\0"):
    return data + pad * (-len(data) % 4)


def linear(color):
    return [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in color]


def y_up(x, y, z):
    return x, z, -y


class Document:
    def __init__(self, name):
        self.data = bytearray()
        self.doc = {
            "asset": {
                "version": "2.0",
                "generator": "Tiantan / Gujian",
                "copyright": "Gujian design assets · kelaocai and the Tiantan contributors · Tiantan Project License 1.0",
                "extras": {
                    "designSource": "https://github.com/kelaocai/tiantan",
                    "designLicense": "https://github.com/kelaocai/tiantan/blob/main/LICENSE",
                },
            },
            "scenes": [{"name": name, "nodes": []}],
            "scene": 0,
            "nodes": [],
            "meshes": [],
            "materials": [],
            "accessors": [],
            "bufferViews": [],
        }

    def append(self, section, entry):
        items = self.doc.setdefault(section, [])
        items.append(entry)
        return len(items) - 1

    def view(self, data, target=None):
        entry = dict(buffer=0, byteOffset=len(self.data), byteLength=len(data))
        if target:
            entry["target"] = target
        self.data.extend(_pad(data))
        return self.append("bufferViews", entry)

    def accessor(self, data, component, kind, count, target=None, **extra):
        return self.append(
            "accessors",
            dict(
                bufferView=self.view(data, target),
                componentType=component,
                type=kind,
                count=count,
                **extra,
            ),
        )

    def vectors(self, points, *, bounds=False, target=VERTICES):
        values = [y_up(*p) for p in points]
        kwargs = {}
        if bounds:
            kwargs = dict(min=list(map(min, zip(*values))), max=list(map(max, zip(*values))))
        return self.accessor(
            _pack((v for p in values for v in p), "f"), FLOAT, "VEC3", len(points), target, **kwargs
        )

    def node(self, **entry):
        idx = self.append("nodes", entry)
        self.doc["scenes"][0]["nodes"].append(idx)
        return idx

    def finish(self):
        self.doc["buffers"] = [{"byteLength": len(self.data)}]
        src = _pad(
            json.dumps(
                self.doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode(),
            b" ",
        )
        size = 28 + len(src) + len(self.data)
        return (
            struct.pack("<4sIII4s", b"glTF", 2, size, len(src), b"JSON")
            + src
            + struct.pack("<I4s", len(self.data), b"BIN\0")
            + self.data
        )


def _prototype(out, part, materials):
    mesh = part.mesh()
    if not mesh.positions or not mesh.faces:
        raise ValueError(f"Empty geometry for {type(part).__name__}")
    if len(mesh.positions) != len(mesh.normals):
        raise ValueError("Each vertex needs a normal")
    if not all(isfinite(v) for row in mesh.positions + mesh.normals for v in row):
        raise ValueError(f"Non-finite vertex in {type(part).__name__}")
    attributes = {
        "POSITION": out.vectors(mesh.positions, bounds=True),
        "NORMAL": out.vectors(mesh.normals),
    }
    primitives = []
    for name, indices in mesh.faces.items():
        if (
            not indices
            or len(indices) % 3
            or min(indices) < 0
            or max(indices) >= len(mesh.positions)
        ):
            raise ValueError(f"Invalid triangle indices in {type(part).__name__}")
        color, rough, metal = mesh.finishes.get(name) or PALETTE[name]
        texture = mesh.textures.get(name)
        key = (name, color, rough, metal, texture)
        attrs = dict(attributes)
        if texture:
            if len(mesh.uv) != len(mesh.positions):
                raise ValueError("Each textured vertex needs a UV")
            attrs["TEXCOORD_0"] = out.accessor(
                _pack((v for uv in mesh.uv for v in uv), "f"), FLOAT, "VEC2", len(mesh.uv), VERTICES
            )
        if key not in materials:
            rgb = linear(c / 255 for c in bytes.fromhex(color))
            pbr = dict(baseColorFactor=rgb + [1.0], metallicFactor=metal, roughnessFactor=rough)
            if texture:
                image = out.append(
                    "images", dict(bufferView=out.view(texture), mimeType="image/jpeg")
                )
                pbr["baseColorTexture"] = dict(index=out.append("textures", dict(source=image)))
            materials[key] = out.append(
                "materials", dict(name=name, doubleSided=True, pbrMetallicRoughness=pbr)
            )
        fmt, component = ("H", UNSIGNED_SHORT) if max(indices) < 65535 else ("I", UNSIGNED_INT)
        idx = out.accessor(_pack(indices, fmt), component, "SCALAR", len(indices), INDICES)
        primitives.append(dict(attributes=attrs, indices=idx, material=materials[key]))
    return out.append("meshes", dict(name=type(part).__name__, primitives=primitives))


def encode(assembly: Assembly, *, animate=False):
    if not assembly.parts:
        raise ValueError("Cannot export an empty assembly")
    out = Document(assembly.name)
    prototypes, materials = {}, {}
    animation = dict(name="Open and reassemble", channels=[], samplers=[])
    if animate and any(p.level for p in assembly.parts.values()):
        times = out.accessor(_pack([0.0, 2.0, 3.0, 5.0], "f"), FLOAT, "SCALAR", 4, min=[0], max=[5])
    for obj in assembly.parts.values():
        if obj.part not in prototypes:
            prototypes[obj.part] = _prototype(out, obj.part, materials)
        pose = obj.pose
        at = (pose.x, pose.y, pose.z)
        lift = obj.level * 0.43
        meta = dict(
            id=obj.id,
            kind=type(obj.part).__name__,
            group=obj.part.layer,
            lift=lift,
            supports=[j.parent for j in obj.joints],
            joints=[asdict(j) for j in obj.joints],
            parameters=asdict(obj.part),
        )
        if hasattr(obj.part, "source_id"):
            meta.update(source=obj.part.source_id)
        node = out.node(
            name=obj.id,
            mesh=prototypes[obj.part],
            translation=y_up(*at),
            rotation=[0.0, sin(pose.yaw / 2), 0.0, cos(pose.yaw / 2)],
            extras=meta,
        )
        if animate and lift:
            high = (pose.x, pose.y, pose.z + lift)
            output = out.vectors([at, high, high, at], target=None)
            samplers = animation["samplers"]
            animation["channels"].append(
                dict(sampler=len(samplers), target=dict(node=node, path="translation"))
            )
            samplers.append(dict(input=times, output=output, interpolation="LINEAR"))
    if animation["channels"]:
        out.append("animations", animation)
    return out.finish()
