"""Freestanding pavilion components. Visual design parameters, not structural calculations."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin, tau

from .assembly import Pose, positive
from .mesh import Mesh, radial
from .parameters import COLUMNS


def polygon(sides):
    if type(sides) is not int or sides not in (4, 6, 8):
        raise ValueError("sides must be 4, 6 or 8")


def bay(n, i, radius, z=0.0, *, corner=False):
    yaw = (i + (0.5 if corner else 0)) * tau / n
    return Pose(*radial(radius, yaw - pi / 2, z), yaw)


@dataclass(frozen=True)
class Platform:
    sides: int = 6
    radius: float = 2.65
    height: float = 0.48
    apron: float = 0.68
    layer = "stone"

    def __post_init__(self):
        polygon(self.sides)
        positive(radius=self.radius, height=self.height, apron=self.apron)

    def anchors(self):
        return {
            "base": Pose(),
            "top": Pose(z=self.height),
            **{
                f"post-{i + 1}": bay(self.sides, i, self.radius, self.height, corner=True)
                for i in range(self.sides)
            },
        }

    def mesh(self):
        m = Mesh()
        a = -pi / 2 + pi / self.sides
        r, h = self.radius + self.apron, self.height
        for lo, hi, w, finish in (
            (0, 0.16, 1.01, "plinth"),
            (0.16, 0.83, 0.973, "stone"),
            (0.83, 0.96, 1.0, "plinth"),
            (0.96, 1.0, 0.995, "paving"),
        ):
            m.lathe(
                [(r * w, lo * h), (r * w, hi * h - 0.02 * h), (r * (w - 0.004), hi * h)],
                finish,
                self.sides,
                start=a,
                smooth=False,
            )
        # Set narrow concentric stone bands and radial joints into the paving.
        for f, finish in ((0.078, "plinth"), (0.42, "stone"), (0.93, "plinth"), (0.95, "stone")):
            loops = [
                [radial(w, a + i * tau / self.sides, h + 0.001) for i in range(self.sides)]
                for w in (r * f, r * f - min(0.028, r * 0.021))
            ]
            m.loft(loops, finish, closed=False)
        for i in range(self.sides):
            angle = a + i * tau / self.sides
            m.box(
                radial(r * 0.50, angle, h + 0.0003), (0.84 * r, 0.011, 0.0007), "plinth", yaw=angle
            )
        run = r * cos(pi / self.sides)
        width = min(1.85, r * sin(pi / self.sides) * 1.4)
        for i in range(3):
            depth = (3 - i) * 0.32 + 0.10
            m.box(
                (0, -run + 0.08 - depth / 2, h * (2 * i + 1) / 8),
                (width, depth, h / 4),
                "stone",
                0.012,
            )
        return m


@dataclass(frozen=True)
class Footing:
    radius: float = 0.16
    height: float = 0.24
    layer = "stone"

    def __post_init__(self):
        positive(radius=self.radius, height=self.height)

    def anchors(self):
        return {"base": Pose(), "top": Pose(z=self.height)}

    def mesh(self):
        m = Mesh()
        r, h = self.radius, self.height
        m.box((0, 0, 0.12 * h), (r * 3.1, r * 3.1, h * 0.24), "plinth", 0.018)
        m.lathe(
            [
                (r * x, h * z)
                for x, z in (
                    (1.48, 0.24),
                    (1.48, 0.37),
                    (1.25, 0.46),
                    (1.19, 0.59),
                    (1.34, 0.76),
                    (1.34, 0.87),
                    (1.13, 1.0),
                )
            ],
            "stone",
        )
        return m


@dataclass(frozen=True)
class Column:
    height: float = 3.15
    radius: float = 0.16
    finish: str = "vermilion"
    layer = "frame"

    def __post_init__(self):
        positive(height=self.height, radius=self.radius)
        if self.finish not in COLUMNS:
            raise ValueError("Column finish must be vermilion, timber or oxblood")

    def anchors(self):
        return {
            "base": Pose(),
            "top": Pose(z=self.height),
            "rail": Pose(z=0.12),
            "head": Pose(z=self.height * 0.942),
        }

    def mesh(self):
        m = Mesh()
        r, h = self.radius, self.height
        m.lathe([(r, 0), (r * 1.008, h * 0.2), (r * 0.98, h * 0.78), (r * 0.934, h)], self.finish)
        for z, d, w, f in (
            (0, 0.027, 1.03, "brass"),
            (0.027, 0.004, 1.04, "gold"),
            (0.90, 0.075, 0.982, "teal"),
            (0.89, 0.01, 0.99, "gold"),
            (0.975, 0.025, 1.02, "indigo"),
        ):
            m.lathe([(r * w, h * z), (r * w, h * (z + d))], f)
        return m


@dataclass(frozen=True)
class Dougong:
    """A simplified stack of crossing bracket arms, scaled in multiples of doukou."""

    doukou: float = 0.066
    steps: int = 3
    layer = "brackets"

    def __post_init__(self):
        positive(doukou=self.doukou)
        if type(self.steps) is not int or not 1 <= self.steps <= 4:
            raise ValueError("steps must be an integer from 1 to 4")

    @property
    def height(self):
        return (2 + 2.2 * self.steps) * self.doukou

    def anchors(self):
        return {
            "base": Pose(),
            "top": Pose(z=self.height),
            **{f"course-{i + 1}": Pose(z=(2 + 2.2 * i) * self.doukou) for i in range(self.steps)},
        }

    def mesh(self):
        m = Mesh()
        u = self.doukou

        def square(x, y, z, width):
            return [
                ((x + i * width / 2) * u, (y + j * width / 2) * u, z * u)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]

        def block(x, y, z, w, h):
            m.loft(
                [square(x, y, z, w * 0.70), square(x, y, z + h * 0.4, w), square(x, y, z + h, w)],
                "indigo",
            )
            m.box(
                (x * u, y * u, (z + h * 0.8) * u),
                (w * u * 1.02, w * u * 1.02, 0.09 * h * u),
                "gold",
            )

        block(0, 0, 0, 3.52, 2)
        for i in range(self.steps):
            z = 2 + i * 2.2
            length = 3.4 + 1.36 * i
            across = i % 2 == 0

            def point(x, y, dz):
                return (x * u, y * u, (z + dz) * u) if across else (-y * u, x * u, (z + dz) * u)

            # Ascending shoulders leave a square bearing at each end.
            rings = []
            for dz, k in (
                (0, 0.43),
                (0.2, 0.60),
                (0.42, 0.67),
                (0.56, 0.83),
                (0.89, 0.90),
                (1.0, 1.0),
                (1.34, 1.0),
            ):
                rings.append(
                    [
                        point(a * k * length, b * 0.72, dz)
                        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                )
            m.loft(rings, "teal" if across else "jade")
            for sign in (-1, 1):
                m.box(
                    point(0, sign * 0.73, 1.15),
                    (2 * length * u, 0.04 * u, 0.098 * u),
                    "gold",
                    yaw=0 if across else pi / 2,
                )
                p = sign * (length - 0.95)
                block(p if across else 0, 0 if across else p, z + 1.34, 1.83, 0.86)
                m.box(
                    point(p, 0, 1.01),
                    (1.55 * u, 1.49 * u, 0.39 * u),
                    "oxblood",
                    0.005,
                    yaw=0 if across else pi / 2,
                )
            block(0, 0, z + 1.34, 1.83, 0.86)
        return m


@dataclass(frozen=True)
class Beam:
    length: float
    width: float = 0.235
    height: float = 0.255
    half_angle: float = 0.0
    layer = "beams"

    def __post_init__(self):
        positive(length=self.length, width=self.width, height=self.height)
        if type(self.half_angle) not in (int, float) or not 0 <= self.half_angle < pi / 2:
            raise ValueError("half_angle must be in [0, pi/2)")

    def anchors(self):
        return {
            "start": Pose(-self.length / 2, yaw=-self.half_angle),
            "end": Pose(self.length / 2, yaw=self.half_angle),
            "top": Pose(z=self.height),
            "base": Pose(),
        }

    def mesh(self):
        m = Mesh()
        span, w, h = self.length, self.width, self.height
        m.box((0, 0, h / 2), (span, w, h), "indigo", 0.012)
        # Set a framed lozenge and smaller stepping bands on both faces.
        for side in (-1, 1):
            for z in (0.12, 0.88):
                m.box((0, side * 0.502 * w, z * h), (0.98 * span, 0.026 * w, 0.05 * h), "gold")
            m.box((0, side * 0.506 * w, 0.5 * h), (0.82 * span, 0.024 * w, 0.55 * h), "teal")
            for i in range(-3, 4):
                x = i * span * 0.115
                for length, depth, f in ((0.19, 0.53, "gold"), (0.128, 0.55, "indigo")):
                    p = [
                        (x + a * length * h, side * depth * w, (0.5 + b * length) * h)
                        for a, b in ((-1.55, 0), (0, -1), (1.55, 0), (0, 1))
                    ]
                    m.face(p if side == -1 else p[::-1], f)
        return m


@dataclass(frozen=True)
class Railing:
    """Openwork rail between two columns, with a short tenon at either end."""

    length: float
    column_radius: float = 0.16
    half_angle: float = 0.0
    layer = "joinery"

    def __post_init__(self):
        positive(length=self.length, column_radius=self.column_radius)
        if self.length - 2 * self.column_radius < 0.6:
            raise ValueError("Too little space for a railing")
        if type(self.half_angle) not in (float, int) or not 0 <= self.half_angle < pi / 2:
            raise ValueError("half_angle must be in [0, pi/2)")

    def anchors(self):
        return {
            "start": Pose(-self.length / 2, yaw=-self.half_angle),
            "end": Pose(self.length / 2, yaw=self.half_angle),
        }

    def mesh(self):
        m = Mesh()
        width = self.length - 1.8 * self.column_radius
        for z, d, h, f in (
            (0, 0.103, 0.075, "oxblood"),
            (0.44, 0.085, 0.06, "vermilion"),
            (0.612, 0.144, 0.082, "vermilion"),
            (0.57, 0.132, 0.012, "brass"),
        ):
            m.box((0, 0, z), (width, d, h), f, 0.007)
        count = max(2, round((width - 0.14) / 0.44))
        pitch = (width - 0.14) / count
        for j in range(count + 1):
            x = (j - count / 2) * pitch
            m.box((x, 0, 0.298), (0.062, 0.07, 0.56), "oxblood", 0.003)
            for z in (0.06, 0.385, 0.52):
                m.box(
                    (x, 0, z), (0.071, 0.081, 0.025), "brass" if z == 0.52 else "vermilion", 0.003
                )
            if j < count:
                a, b = x + pitch / 2, 0.219
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        m.tube(
                            [(a + sx * pitch / 2, 0, b), (a, 0, b + sz * 0.19)],
                            0.021,
                            "vermilion",
                            8,
                        )
        return m


@dataclass(frozen=True)
class Frieze(Railing):
    """Painted lintel, open lattice and hanging corner braces."""

    def mesh(self):
        m = Mesh()
        width = self.length - 1.8 * self.column_radius
        for z, d, h, f in (
            (-0.055, 0.14, 0.117, "indigo"),
            (-0.113, 0.151, 0.017, "gold"),
            (-0.29, 0.092, 0.054, "teal"),
            (-0.32, 0.079, 0.013, "brass"),
        ):
            m.box((0, 0, z), (width, d, h), f, 0.004)
        count = max(3, round((width - 0.11) / 0.22))
        step = (width - 0.11) / count
        for j in range(count):
            x = (j + 0.5 - count / 2) * step
            m.box((x - step / 2, 0, -0.193), (0.029, 0.051, 0.159), "indigo")
            m.box((x, 0, -0.193), (0.022, 0.046, 0.159), "teal")
            m.box((x + step / 4, 0, -0.187), (step * 0.5, 0.046, 0.021), "teal")
            m.box((x - step / 4, 0, -0.231), (step * 0.5, 0.046, 0.021), "teal")
        m.box((step * count / 2, 0, -0.193), (0.029, 0.051, 0.159), "indigo")
        for side in (-1, 1):
            end = side * width / 2
            run = min(0.48, width * 0.31)
            for j in range(3):
                d = run * (1 - j * 0.22)
                m.box((end - side * d / 2, 0, -0.35 - j * 0.061), (d, 0.11, 0.072), "teal", 0.009)
                m.box((end - side * d / 2, 0, -0.37 - j * 0.061), (d, 0.115, 0.009), "gold")
            m.tube([(end - side * run * 0.6, 0, -0.48), (end, 0, -0.67)], 0.047, "indigo")
        return m
