"""Matched timber, boards and glazed skin for an upturned polygonal roof."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin, tau

from .assembly import Pose, positive
from .mesh import Mesh
from .parameters import TILES
from .timber import bay, polygon


@dataclass(frozen=True)
class Profile:
    sides: int = 6
    radius: float = 2.65  # circumradius of the supporting posts
    overhang: float = 1.05
    rise: float = 2.42
    upturn: float = 0.43

    def __post_init__(self):
        polygon(self.sides)
        positive(radius=self.radius, overhang=self.overhang, rise=self.rise, upturn=self.upturn)
        if self.radius < 1 or self.rise <= 1.6 * self.upturn or self.overhang >= self.radius:
            raise ValueError("Check radius, overhang and roof rise relative to upturn")

    @property
    def eaves(self):
        return self.radius + self.overhang

    @property
    def apex(self):
        return self.eaves * 0.047

    @property
    def bearing(self):
        return self.overhang / (self.eaves - self.apex)

    @property
    def runs(self):
        return max(8, min(32, 2 * round(self.eaves * sin(pi / self.sides) / 0.165)))

    def point(self, i, x, t, dz=0.0):
        """i = bay, x = -1..1 across a facet, t = 0..1 from eaves to crown."""
        yaw = tau * i / self.sides
        r = self.eaves + t * (self.apex - self.eaves)
        a = r * cos(pi / self.sides)
        b = r * sin(pi / self.sides) * x

        def lift(u):
            return self.rise * (0.27 * u + 0.73 * u * u)

        z = lift(t) - lift(self.bearing) + self.upturn * x * x * (1 - t) ** 3 + dz
        return a * sin(yaw) + b * cos(yaw), -a * cos(yaw) + b * sin(yaw), z

    def row(self, i, t, dz, divisions=12):
        return [self.point(i, 2 * j / divisions - 1, t, dz) for j in range(divisions + 1)]

    def line(self, i, x, dz, divisions=12):
        return [self.point(i, x, j / divisions, dz) for j in range(divisions + 1)]


@dataclass(frozen=True)
class Rafters:
    profile: Profile = Profile()
    layer = "rafters"

    def anchors(self):
        p = self.profile
        return {
            "top": Pose(z=0.19),
            **{
                f"tie-{i + 1}": bay(p.sides, i, p.radius * cos(pi / p.sides))
                for i in range(p.sides)
            },
        }

    def mesh(self):
        p, m = self.profile, Mesh()
        for i in range(p.sides):
            for u in (p.bearing, 0.62, 0.87):
                m.tube(p.row(i, u, 0.052), 0.053, "oxblood", 10)
            for j in range(0, p.runs, 2):
                x = 2 * j / p.runs - 1
                pts = p.line(i, x, 0.143)
                m.tube(
                    pts,
                    [0.048 - 0.025 * k / (len(pts) - 1) for k in range(len(pts))],
                    "teal" if j else "oxblood",
                )
                cap = [p.point(i, x, t, 0.143) for t in (-0.009, 0.002)]
                m.tube(cap, 0.049, "gold", 10)
                m.tube([p.point(i, x, t, 0.143) for t in (-0.010, -0.009)], 0.034, "indigo", 10)
            m.tube(p.row(i, 0.014, 0.155), 0.052, "vermilion")
            # A short strut between the straight tie and each raised corner.
            x, y, z = p.point(i, -1, p.bearing)
            m.lathe([(0.075, 0), (0.075, z + 0.052)], "teal", 12, center=(x, y))
        return m


@dataclass(frozen=True)
class Boards:
    profile: Profile = Profile()
    layer = "boards"

    def anchors(self):
        return {"base": Pose(), "top": Pose(z=0.063)}

    def mesh(self):
        p, m = self.profile, Mesh()
        for i in range(p.sides):
            for j in range(14):
                a, b = j / 14, (j + 1) / 14
                x, y = p.row(i, a, 0), p.row(i, b, 0)
                u, v = p.row(i, a, 0.063), p.row(i, b, 0.063)
                for k in range(12):
                    m.face((x[k], y[k], y[k + 1], x[k + 1]), "timber")
                    m.face((u[k], u[k + 1], v[k + 1], v[k]), "cedar" if j % 2 else "timber")
                    if j == 0:
                        m.face((x[k], x[k + 1], u[k + 1], u[k]), "vermilion")
                    if j == 13:
                        m.face((y[k + 1], y[k], v[k], v[k + 1]), "timber")
            m.tube(p.row(i, 0, 0.02), 0.017, "gold")
        return m


@dataclass(frozen=True)
class Roof:
    """Tapered courses, raised ridge caps and projecting tile ends."""

    profile: Profile = Profile()
    finish: str = "green"
    layer = "tiles"

    def __post_init__(self):
        if self.finish not in TILES:
            raise ValueError("Unknown glazed roof finish")

    def anchors(self):
        return {"base": Pose(), "top": Pose(z=self.profile.point(0, 0, 1, 0.065)[2])}

    def mesh(self):
        p, m, f = self.profile, Mesh(), self.finish
        for i in range(p.sides):
            # Face and underside meet the boards. Courses taper with the roof.
            for j in range(16):
                a, b = j / 16, (j + 1) / 16
                outer = p.row(i, a, 0.055, p.runs)
                inner = p.row(i, b, 0.044, p.runs)
                lip = p.row(i, a, 0 if j == 0 else 0.042, p.runs)
                for k in range(p.runs):
                    m.face((outer[k], outer[k + 1], inner[k + 1], inner[k]), f)
                    m.face((lip[k], lip[k + 1], outer[k + 1], outer[k]), f)
                    m.face(
                        (
                            p.point(i, 2 * k / p.runs - 1, a, 0),
                            p.point(i, 2 * k / p.runs - 1, b, 0),
                            p.point(i, 2 * (k + 1) / p.runs - 1, b, 0),
                            p.point(i, 2 * (k + 1) / p.runs - 1, a, 0),
                        ),
                        f,
                    )
            for j in range(1, p.runs):
                x = 2 * j / p.runs - 1
                m.tube(p.line(i, x, 0.055), [0.052 - 0.047 * k / 12 for k in range(13)], f)
                m.tube([p.point(i, x, t, 0.029) for t in (-0.020, 0.003)], 0.063, f, 12)
                m.tube([p.point(i, x, t, 0.029) for t in (-0.022, -0.020)], 0.031, "brass", 10)
            tip = [p.point(i, -1, -0.06, 0.29), p.point(i, -1, -0.026, 0.147)]
            m.tube(tip + p.line(i, -1, 0.094), 0.095, f, 12)
            m.tube(
                [p.point(i, -1, -0.06, 0.38), p.point(i, -1, -0.026, 0.237)] + p.line(i, -1, 0.184),
                0.018,
                "gold",
            )
        return m


@dataclass(frozen=True)
class Finial:
    radius: float = 0.22
    layer = "finial"

    def __post_init__(self):
        positive(radius=self.radius)

    def anchors(self):
        return {"base": Pose(), "top": Pose(z=3.2 * self.radius)}

    def mesh(self):
        m = Mesh()
        for profile, f in (
            ([(1.13, -0.37), (1.29, -0.22), (1.24, 0.02), (0.69, 0.28), (0.62, 0.52)], "indigo"),
            ([(0.70, 0.52), (0.82, 0.62), (0.82, 0.78), (0.41, 0.88), (0.45, 1.07)], "brass"),
            (
                [
                    (0.54, 1.07),
                    (0.74, 1.28),
                    (0.81, 1.62),
                    (0.74, 1.98),
                    (0.51, 2.22),
                    (0.27, 2.39),
                    (0.37, 2.54),
                    (0.28, 2.79),
                    (0.035, 3.2),
                ],
                "gold",
            ),
        ):
            m.lathe([(r * self.radius, z * self.radius) for r, z in profile], f)
        return m
