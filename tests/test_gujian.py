"""Component contracts. This module runs with the standard library alone."""

from __future__ import annotations

import json
import math
import struct
import unittest
from dataclasses import asdict, dataclass
from pathlib import Path

from examples.reuse import bay_with_hall_brackets
from gujian import (
    Assembly,
    Bay,
    Beam,
    BracketPiece,
    Column,
    Dougong,
    Footing,
    HallBracket,
    Joint,
    Mesh,
    Pavilion,
    Pose,
    load,
    schema,
)
from gujian.mesh import cross, sub
from gujian.project import RECIPES

ROOT = Path(__file__).resolve().parents[1]


def parse_glb(payload):
    tag, version, size, meta_size, kind = struct.unpack_from("<4sIII4s", payload)
    if (tag, version, size, kind) != (b"glTF", 2, len(payload), b"JSON"):
        raise ValueError("Bad GLB header")
    doc = json.loads(payload[20 : 20 + meta_size])
    length, kind = struct.unpack_from("<I4s", payload, 20 + meta_size)
    data = payload[28 + meta_size :]
    if len(data) != length or kind != b"BIN\0" or length != doc["buffers"][0]["byteLength"]:
        raise ValueError("Invalid GLB binary chunk")
    for view in doc["bufferViews"]:
        offset = view.get("byteOffset", 0)
        if offset % 4 or offset + view["byteLength"] > length:
            raise ValueError("Buffer view outside GLB")
    return doc, data


class AssemblyTests(unittest.TestCase):
    def assertPose(self, a, b):
        for key in ("x", "y", "z"):
            self.assertAlmostEqual(getattr(a, key), getattr(b, key), places=7)
        self.assertAlmostEqual(math.remainder(a.yaw - b.yaw, math.tau), 0, places=7)

    def test_pose_and_two_supports(self):
        p = Pose(1, -2, 3, math.pi / 2)
        self.assertPose(p @ Pose(x=2), Pose(1, 0, 3, math.pi / 2))
        self.assertPose(p.inverse() @ p, Pose())
        a = Assembly("梁")
        a.add("a", Column(), p)
        a.add("b", Column(), p @ Pose(2))
        j = (Joint("a", "top", "start"), Joint("b", "top", "end"))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            a.add("beam", Beam(2.001), joints=j)
        self.assertNotIn("beam", a.parts)
        beam = a.add("beam", Beam(2), joints=j)
        self.assertPose(beam.pose, p @ Pose(x=1, z=3.15))
        self.assertEqual(beam.level, 1)
        self.assertPose(beam.at("end"), a.parts["b"].at("top"))

    def test_reject_inconsistent_ports_and_bad_ids(self):
        a = Assembly("Test")
        a.add("a", Column())
        for name, port, plug in (
            ("b", "top", "base"),
            ("a", "missing", "base"),
            ("a", "top", "missing"),
        ):
            with self.assertRaises(ValueError):
                a.attach("child", Dougong(), name, port, plug)
        with self.assertRaisesRegex(ValueError, "Duplicate plug"):
            a.add("beam", Beam(2), joints=(Joint("a", "top", "start"),) * 2)
        for key in ("a", "", "with spaces", "a/b"):
            with self.assertRaises(ValueError):
                a.add(key, Footing())
        with self.assertRaises(TypeError):
            a.parts["b"] = a.parts["a"]
        with self.assertRaises(ValueError):
            Pose(yaw=float("nan"))
        with self.assertRaises(ValueError):
            Assembly("Empty").glb()

    def test_complete_polygon_closure(self):
        for sides in (4, 6, 8):
            for radius, height in ((2.65, 3.15), (1.8, 2.1), (8, 9)):
                with self.subTest(n=sides, r=radius):
                    building = Pavilion(sides=sides, radius=radius, column_height=height).build()
                    self.assertEqual(len(building.parts), 6 * sides + 4)
                    self.assertEqual(
                        sum(len(x.joints) for x in building.parts.values()), 10 * sides + 1
                    )
                    self.assertNotIn("rail-1", building.parts)
                    self.assertAlmostEqual(building.parts["crown"].pose.x, 0)
                    self.assertAlmostEqual(building.parts["crown"].pose.y, 0)
                    self.assertAlmostEqual(building.parts["column-1"].at("top").z, height + 0.72)
                    for piece in building.parts.values():
                        for j in piece.joints:
                            parent = building.parts[j.parent]
                            self.assertLess(parent.level, piece.level)
                            self.assertPose(piece.at(j.plug), parent.at(j.socket))
        self.assertEqual(len(Pavilion(railings=False).build().parts), 35)
        self.assertEqual(len(Bay().build().parts), 7)

    def test_bad_dimensions_and_types(self):
        for key, value in (
            ("radius", float("nan")),
            ("radius", True),
            ("radius", 1e10),
            ("column_height", "3"),
            ("steps", 2.0),
            ("steps", 5),
            ("sides", 6.0),
            ("sides", 7),
            ("upturn", 1.8),
            ("rise", 10),
            ("railings", 1),
            ("column_finish", "red"),
            ("doukou", 0),
            ("tiles", ["green"]),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                Pavilion(**{key: value}).build()
        for recipe in (
            Pavilion(sides=8, radius=1.8, doukou=0.12, steps=4),
            Pavilion(sides=8, radius=1.8, column_radius=0.36),
            Bay(span=float("inf")),
            Bay(span=0),
            HallBracket(False),
            HallBracket(0.01),
        ):
            with self.assertRaises(ValueError):
                recipe.build()

    def test_source_bracket_and_new_bay(self):
        base = HallBracket().build()
        double = HallBracket(2).build()
        self.assertEqual(len(base.parts), 7)
        self.assertEqual(len({part.part.source_id for part in base.parts.values()}), 7)
        self.assertEqual(base.parts["block"].part.source_id, "p-6606f5230016cd-01")
        for key, part in base.parts.items():
            with self.subTest(member=key):
                self.assertAlmostEqual(part.at("top").z * 2, double.parts[key].at("top").z)
        self.assertAlmostEqual(base.parts["cross-3"].at("top").z, 1.425 * 0.921)
        self.assertAlmostEqual(base.parts["cross-3"].at("top").y, -1.372 * 1.24)
        self.assertEqual(
            sum(len(f) // 3 for p in base.parts.values() for f in p.part.mesh().faces.values()),
            10420,
        )
        result = bay_with_hall_brackets()
        self.assertEqual(len(result.parts), 19)
        self.assertAlmostEqual(result.parts["tie"].pose.y, -1.372 * 1.24 * 0.48)
        self.assertPose(result.parts["tie"].at("end"), result.parts["right-cross-3"].at("top"))
        with self.assertRaises(ValueError):
            HallBracket().install(result, prefix="left-")
        self.assertEqual(len(result.parts), 19)
        with self.assertRaises(ValueError):
            BracketPiece("unknown")

    def test_parameters_and_example_schema(self):
        doc = schema()
        self.assertEqual(len(doc["oneOf"]), len(RECIPES))
        for option in doc["oneOf"]:
            rule = option["properties"]
            design = rule["type"]["const"]
            defaults = {k: r["default"] for k, r in rule["parameters"]["properties"].items()}
            self.assertEqual(asdict(RECIPES[design]()), defaults)
            folder = ROOT / "examples" / design
            a = load(folder)
            self.assertEqual(a.manifest(), load(folder / "building.json").manifest())
            self.assertEqual(a.manifest(), RECIPES[design]().build(a.name).manifest())


class GeometryTests(unittest.TestCase):
    def test_mesh_quality(self):
        prototypes = {
            o.part
            for recipe in (Pavilion(), HallBracket(), Bay())
            for o in recipe.build().parts.values()
        }
        for part in prototypes:
            with self.subTest(kind=type(part).__name__):
                mesh = part.mesh()
                self.assertGreater(len(mesh.positions), 0)
                self.assertEqual(len(mesh.positions), len(mesh.normals))
                for vec in mesh.normals:
                    self.assertAlmostEqual(math.hypot(*vec), 1, places=5)
                for indices in mesh.faces.values():
                    self.assertEqual(len(indices) % 3, 0)
                    for i in range(0, len(indices), 3):
                        u, v, w = indices[i : i + 3]
                        p, q, r = (mesh.positions[j] for j in (u, v, w))
                        n = cross(sub(q, p), sub(r, p))
                        self.assertGreater(math.hypot(*n), 1e-11)
                        self.assertGreaterEqual(sum(a * b for a, b in zip(n, mesh.normals[u])), 0)

    def test_glb_y_up_reuse_and_animation(self):
        a = Bay().build("Small bay")
        payload = a.glb(animate=True)
        self.assertEqual(payload, a.glb(animate=True))
        doc, data = parse_glb(payload)
        credit = doc["asset"]["extras"]
        self.assertEqual(credit["designSource"], "https://github.com/kelaocai/tiantan")
        self.assertEqual(credit["designLicense"], "https://github.com/kelaocai/tiantan/blob/main/LICENSE")
        self.assertEqual(len(doc["nodes"]), 7)
        self.assertEqual(len(doc["meshes"]), 4)
        self.assertEqual(doc["nodes"][0]["mesh"], doc["nodes"][3]["mesh"])
        self.assertEqual(doc["nodes"][1]["translation"], [-1.6, 0.24, 0])
        self.assertNotIn("animations", parse_glb(a.glb())[0])
        anim = doc["animations"][0]
        self.assertEqual(len(anim["channels"]), 5)
        for channel in anim["channels"]:
            sampler = anim["samplers"][channel["sampler"]]

            def unpack_float(idx, count):
                accessor = doc["accessors"][idx]
                view = doc["bufferViews"][accessor["bufferView"]]
                return struct.unpack_from(f"<{count}f", data, view["byteOffset"])

            self.assertEqual(unpack_float(sampler["input"], 4), (0, 2, 3, 5))
            pts = unpack_float(sampler["output"], 12)
            self.assertEqual(pts[:3], pts[9:])
            self.assertEqual(pts[3:6], pts[6:9])
            self.assertGreater(pts[4], pts[1])

    def test_bad_plugin_mesh(self):
        @dataclass(frozen=True)
        class Invalid:
            layer = "custom"

            def anchors(self):
                return {"base": Pose()}

            def mesh(self):
                m = Mesh()
                m.face([(0, 0, 0), (1, 0, 0), (1, 1, 0)], "stone")
                m.faces["stone"][0] = 3
                return m

        a = Assembly("Bad mesh")
        a.add("x", Invalid())
        with self.assertRaisesRegex(ValueError, "indices"):
            a.glb()


if __name__ == "__main__":
    unittest.main()
