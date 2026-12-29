"""Small, renderer-independent triangle builder. Coordinates are right-handed, Z up."""

from __future__ import annotations

from collections import defaultdict
from math import cos, hypot, isfinite, sin, tau

# sRGB swatches from the Tiantan palette, with independent PBR controls.
PALETTE = {
    "stone": ("e6dfce", 0.70, 0.0),
    "plinth": ("a29c90", 0.75, 0.0),
    "paving": ("bbb2a1", 0.68, 0.0),
    "vermilion": ("ad2f1d", 0.38, 0.0),
    "oxblood": ("721e17", 0.50, 0.0),
    "timber": ("a16439", 0.53, 0.0),
    "cedar": ("cf9359", 0.55, 0.0),
    "teal": ("13655f", 0.45, 0.05),
    "jade": ("2b907c", 0.42, 0.04),
    "indigo": ("164268", 0.44, 0.08),
    "gold": ("efb44d", 0.30, 0.65),
    "brass": ("ac702a", 0.42, 0.48),
    "blue": ("204477", 0.29, 0.14),
    "green": ("176250", 0.29, 0.14),
    "charcoal": ("414552", 0.46, 0.04),
    "ochre": ("c88623", 0.30, 0.10),
    "milk": ("f5e6c2", 0.59, 0.0),
}

Point = tuple[float, float, float]


def radial(r: float, theta: float, z: float = 0.0) -> Point:
    return r * cos(theta), r * sin(theta), z


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y * k - z * j, z * i - x * k, x * j - y * i


def unit(v):
    length = hypot(*v)
    if length < 1e-12 or not isfinite(length):
        raise ValueError("Degenerate or nonfinite direction")
    return tuple(x / length for x in v)


class Mesh:
    """Hard edges use separate vertices. Adjacent faces may share a smooth normal."""

    def __init__(self):
        self.positions: list[Point] = []
        self.normals: list[Point] = []
        self.faces: dict[str, list[int]] = defaultdict(list)
        self.finishes = {}
        self.uv = []
        self.textures: dict[str, bytes] = {}
        self._index = {}

    def face(self, points, finish, normals=None):
        if finish not in PALETTE and finish not in self.finishes:
            raise ValueError(f"Unknown finish {finish!r}")
        if normals is None:
            n = unit(cross(sub(points[1], points[0]), sub(points[-1], points[0])))
            normals = [n] * len(points)
        idx = []
        for point, normal in zip(points, normals, strict=True):
            key = (point, normal)
            if key not in self._index:
                self._index[key] = len(self.positions)
                self.positions.append(point)
                self.normals.append(normal)
            idx.append(self._index[key])
        for i in range(1, len(idx) - 1):
            self.faces[finish].extend((idx[0], idx[i], idx[i + 1]))

    def loft(self, rings, finish, *, closed=True):
        """Join counter-clockwise cross sections, from bottom towards top."""
        for a, b in zip(rings, rings[1:]):
            if len(a) != len(b):
                raise ValueError("Mismatched cross sections")
            for j in range(len(a)):
                self.face((a[j - 1], a[j], b[j], b[j - 1]), finish)
        if closed:
            self.face(rings[0][::-1], finish)
            self.face(rings[-1], finish)

    def box(self, center, size, finish, bevel=0.0, yaw=0.0):
        x, y, z = center
        w, d, h = (i / 2 for i in size)
        b = min(bevel, w * 0.45, d * 0.45, h * 0.45)
        c, s = cos(yaw), sin(yaw)

        def ring(dz, dw):
            u, v = w - dw, d - dw
            corner = b * 0.6 if dw else b
            xy = (
                (-u + corner, -v),
                (u - corner, -v),
                (u, -v + corner),
                (u, v - corner),
                (u - corner, v),
                (-u + corner, v),
                (-u, v - corner),
                (-u, -v + corner),
            )
            return [
                (x + c * i - s * j, y + s * i + c * j, z + dz) for i, j in (xy if b else xy[::2])
            ]

        levels = [(-h, b), (-h + b, 0), (h - b, 0), (h, b)] if b else [(-h, 0), (h, 0)]
        self.loft([ring(dz, dw) for dz, dw in levels], finish)

    def lathe(self, profile, finish, count=32, *, center=(0, 0), start=0.0, smooth=True):
        """An ordered (radius, height) path, including optional horizontal ledges."""
        x, y = center
        angles = [start + i * tau / count for i in range(count)]

        def make(r, z):
            return [(x + r * cos(a), y + r * sin(a), z) for a in angles]

        rings = [make(r, z) for r, z in profile]
        for (r0, z0), (r1, z1), low, high in zip(profile, profile[1:], rings, rings[1:]):
            ns = [unit(radial(z1 - z0, a, r0 - r1)) for a in angles]
            for j in range(count):
                n = [ns[j - 1], ns[j], ns[j], ns[j - 1]] if smooth else None
                self.face((low[j - 1], low[j], high[j], high[j - 1]), finish, n)
        self.face(rings[0][::-1], finish)
        self.face(rings[-1], finish)

    def tube(self, path, radius, finish, sides=8, *, up=(0.0, 0.0, 1.0)):
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(path)
        rows, directions = [], []
        for i, (p, r) in enumerate(zip(path, radii, strict=True)):
            tangent = unit(sub(path[min(i + 1, len(path) - 1)], path[max(0, i - 1)]))
            u = unit(cross(up, tangent))
            v = cross(tangent, u)
            ns = [
                tuple(cos(j * tau / sides) * x + sin(j * tau / sides) * y for x, y in zip(u, v))
                for j in range(sides)
            ]
            rows.append([tuple(x + r * y for x, y in zip(p, n)) for n in ns])
            directions.append(ns)
        for a, b, na, nb in zip(rows, rows[1:], directions, directions[1:]):
            for j in range(sides):
                self.face(
                    (a[j - 1], a[j], b[j], b[j - 1]), finish, (na[j - 1], na[j], nb[j], nb[j - 1])
                )
        self.face(rows[0][::-1], finish)
        self.face(rows[-1], finish)
