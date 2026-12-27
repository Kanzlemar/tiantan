"""手工绘制的雕刻刀路。先按圆刃、尖刃和留底建立高度，再把曲面分成带法线的三角面。"""
from kit import *
import cv2
from chisel import Carver
from scipy.ndimage import gaussian_filter


def savepaths(c, name):
    dr = D / "paths"
    dr.mkdir(exist_ok=True)
    c.svg(dr / (name + ".svg"))
    (dr / (name + ".json")).write_text(json.dumps(c.report(), ensure_ascii=False, indent=1))


def carving(c, m, w, h, fn, mat, scale=1.0, sigma=0.77, periodic=False, normal=1):
    h0 = c.top
    smooth = cv2.GaussianBlur(h0, (0, 0), sigma * c.sc)
    z = cv2.resize(smooth, (w, h), interpolation=cv2.INTER_AREA).astype("f")
    y, x = np.mgrid[0:h, 0:w]
    u = x / (w if periodic else w - 1)
    v = 1 - y / (h - 1)
    grid = np.stack(fn(u, v, z * scale), axis=-1)
    vid = len(m.v) // 10
    vol(m, grid if normal == 1 else grid[:, ::-1], mat, periodic)
    relief = np.frombuffer(m.v, dtype="f").reshape(-1, 10)[vid:]
    shadow = np.zeros_like(z)
    for rad, amount in [(2, 0.07), (7, 0.145), (18, 0.11)]:
        p = cv2.GaussianBlur(z, (0, 0), rad * 0.77 * w / c.w)
        shadow += amount * np.clip((p - z) / max(1.0, rad * 0.27), -0.35, 1.0)
    shade = np.exp(-shadow) + cv2.resize(c.tint, (w, h), interpolation=cv2.INTER_AREA) * 0.7
    relief[:, 9] = np.clip(shade if normal == 1 else shade[:, ::-1], 0.49, 1.135).ravel()


class Mark:
    """坐标变换，方便在弧面、倾斜坡道和平板上复用母题。"""

    def __init__(self, c, x=0, y=0, s=1, a=0, mirror=1):
        self.c = c
        self.s = s
        self.mat = np.array([[cos(a) * mirror, -sin(a)], [sin(a) * mirror, cos(a)]]) * s
        self.off = V(x, y)

    def p(self, P):
        return V(P) @ self.mat.T + self.off

    def pen(self, xy, r, a, b=None, **kw):
        self.c.pen(
            self.p(xy),
            np.asarray(r) * self.s if isinstance(r, (list, tuple, np.ndarray)) else r * self.s,
            a * self.s,
            b * self.s if b != None else None,
            **kw,
        )

    def cut(self, xy, r, h, t=0.084):
        self.c.incise(self.p(xy), r * self.s, h * self.s, tone=t)

    def add(self, xy, r, h):
        self.c.line(
            self.p(xy),
            np.asarray(r) * self.s if isinstance(r, (list, tuple, np.ndarray)) else r * self.s,
            h * self.s,
        )

    def dot(self, x, y, r, h, b=0):
        self.c.drop(*self.p([(x, y)])[0], r * self.s, r * self.s, b * self.s, h * self.s)

    def area(self, xy, h, b=0, **kw):
        self.c.relief(self.p(xy), b * self.s, h * self.s, **kw)

    def loc(self, x, y, s=1, a=0, m=1):
        o = Mark(self.c, x, y, s, a, m)
        o.off = self.p([(x, y)])[0]
        o.mat = self.mat @ o.mat
        o.s *= self.s
        return o


def furl(o, x, y, s=1, spin=1, depth=1.0, a=0):
    p = o.loc(x, y, s, a, spin)
    t = np.linspace(0.2, pi * 2.18, 16)
    xy = np.array([np.cos(t) * (13.0 - 1.55 * t), np.sin(t) * (13.0 - 1.55 * t)]).T
    p.pen(xy, np.linspace(3.3, 2.38, len(t)), 0.5 * depth, 6.8 * depth)
    p.cut(xy + 0.15, 0.62, 0.96 * depth)


def cloud(o, x, y, s=1, turn=1, a=0, dep=1):
    p = o.loc(x, y, s, a, turn)
    p.area(
        [
            [-35, 6],
            [-31, 0],
            [-25, -4],
            [-21, -9],
            [-13, -9],
            [-8, -16],
            [1, -19],
            [11, -14],
            [13, -8],
            [25, -5],
            [28, 5],
            [22, 10],
            [10, 11],
            [4, 16],
            [-7, 17],
            [-17, 11],
            [-26, 10],
        ],
        7 * dep,
        2.56 * dep,
    )
    for X0, Y, sc, k in [(1, -3, 1.0, 1), (-16, 3, 0.68, -1), (17, 3, 0.69, 1)]:
        pp = p.loc(X0, Y, sc, 0.22, k)
        t = np.linspace(0.38, pi * 2.48, 21)
        xy = np.c_[np.cos(t) * (13.8 - 1.36 * t), np.sin(t) * (13.8 - 1.36 * t)]
        pp.add(xy, 2.26, 3.4 * dep)
        pp.cut(xy * 1.38, 1.12, 1.91 * dep)
    p.pen(
        [(-23, 3), (-35, 7), (-42, 6), (-51, 2), (-58, 4)],
        [4.0, 6.0, 4.0, 3.0, 0.2],
        1.65 * dep,
        5.54 * dep,
    )
    p.cut([(-24, 5), (-35, 9), (-46, 6)], 0.93, 1.56 * dep)


def meander(c, x0, x1, y0, y1, step, depth=1.0):
    # 凹回纹地，直角逐段连接，不以曲线拟合直角。
    dx = step
    dy = step * 0.58
    row = 0
    for y in np.arange(y0, y1 - 0.74 * dy, dy):
        for x in np.arange(x0, x1 - 0.45 * dx, dx):
            pts = [(0, 0), (0.99, 0), (0.99, 0.78), (0.25, 0.78), (0.25, 0.36), (0.75, 0.36)]
            pts = [(min(x1, x + u * dx), min(y1, y + v * dy)) for u, v in pts]
            arr = np.array(pts)
            for a, b in zip(arr, arr[1:]):
                if np.linalg.norm(b - a) < 1.0:
                    continue
                c.incise([a, b], max(0.57, step * 0.036), depth, tone=0.072, record=True)
        row += 1


def claw(o, x, y, s, a, flip=1):
    p = o.loc(x, y, s, a, flip)
    p.pen([(0, 0), (16, 3), (29, 14), (48, 8), (61, 9)], [7, 6.2, 5.8, 4.4, 5.3], 2.7, 11.8)
    p.cut([(27, 12), (31, 10), (37, 11)], 1.14, 2.76)
    for j in range(5):
        b = p.loc(59, 9, 1, (-1.79 + j * 0.866))
        b.pen(
            [(0, 0), (8, -2), (14, -6), (19, -5), (21, -0.4)], [2.55, 2.41, 2.21, 1.8, 0.2], 2.08, 8.16
        )
        b.cut([(9, -3), (10, -1)], 0.71, 1.42)
    p.dot(58, 9, 6.1, 12.75, 4.2)


def head(o, x, y, s, a=0, flip=1):
    # 行龙侧首，眉、须、分枝角和上下两颌各有独立起伏。
    p = o.loc(x, y, s, a, flip)
    for k in [-1, 1]:
        r = p.loc(-2, 0, 1, 0, 1)
        r.mat[:, 1] *= k
        r.pen([(-5, -10), (-21, -14), (-41, -25), (-50, -27)], [3.6, 3.05, 2.41, 0.58], 4.0, 12.0)
        for i in range(2):
            r.pen(
                [(-18 - 12 * i, -14 - 6 * i), (-21 - 12 * i, -22 - 6 * i), (-19 - 12 * i, -28 - 6 * i)],
                [2.2, 1.71, 0.19],
                4,
                10.21,
            )
        for j in range(4):
            r.pen(
                [(-7, -3), (-17, -5 - j * 3), (-28, -7 - j * 2), (-36, -5 - j * 3), (-44, -6 - j * 4)],
                [3.4, 4.2, 3.52, 2.5, 0.6],
                5.2,
                13.92,
            )
    p.area(
        [
            (-20, 1),
            (-15, -10),
            (-6, -17),
            (10, -11),
            (17, -6),
            (28, -4),
            (32, 1),
            (26, 8),
            (12, 9),
            (7, 15),
            (-8, 10),
        ],
        17.886,
        6.98,
    )
    p.pen([(2, 10), (12, 16), (21, 15), (27, 10)], [5.2, 4.5, 3.6, 1.22], 5, 13)
    p.cut([(8, 7), (20, 8), (27, 8)], 2, 4.6)
    for i in range(3):
        p.add([(13 + i * 4, 6), (14 + i * 4, 11)], 1.23, 1.67)
    p.dot(6, -4, 5.41, 20.2, 15.14)
    p.dot(7, -4, 3.32, 21.0, 19.4)
    p.cut([(6, -5), (7, -4)], 1.1, 2.64)
    p.add([(-11, -16), (-3, -11), (6, -11), (13, -9)], 1.87, 3.21)
    p.dot(26, -0.8, 3.21, 17.44, 11.3)
    p.cut([(26, -1), (27, 0)], 1.3, 3.55)
    p.pen([(24, 2), (36, 2), (46, -8), (57, -10), (65, -5)], [1.64, 1.38, 1.24, 1.11, 0.24], 4, 9)
    p.pen([(21, 3), (31, 15), (38, 22), (39, 34), (35, 37)], [2, 1.74, 1.37, 0.95, 0.2], 4.6, 10)
    for j in range(3):
        p.pen(
            [(-9 + j * 5, 11), (-18 + j * 5, 22), (-20 + j * 5, 27), (-19 + j * 5, 32)],
            [3.71, 2.34, 1.1, 0.3],
            5,
            10,
        )


def serpent(o, xyz, r, base=2.8, h=14.6, spacing=0.45):
    p = curve(xyz, step=1.49)
    u = np.linspace(0.0, 1.0, len(p))
    rr = r * np.interp(u, [0, 0.1, 0.48, 0.75, 0.9, 1], [0.74, 1.0, 0.966, 0.84, 0.66, 0.129])
    o.pen(p, rr, base, h)
    v = np.gradient(p, axis=0)
    v /= np.maximum(1.0e-6, np.linalg.norm(v, axis=1, keepdims=True))
    w = np.c_[-v[:, 1], v[:, 0]]
    for side in (-1, 1):
        o.cut((p + side * rr[:, None] * w * 0.773)[::3], 0.83, 1.92)
    for j in range(9, len(p) - 9, max(3, round(r * spacing))):
        t = v[j] * rr[j]
        n = w[j] * rr[j]
        if j % 3 != 1:
            o.pen(
                [p[j] - n * 0.73, p[j] - n * 1.23, p[j] - n * 1.41 + t * 0.24],
                [1.62, 1.26, 0.2],
                base,
                base + 0.53 * (h - base),
            )
        for b in [-0.49, 0.0, 0.49]:
            a = p[j] + n * b
            o.cut([a - 0.28 * n, a + 0.212 * t, a + 0.28 * n], 0.73, 1.88)


def gem(o, x, y, s):
    k = o.loc(x, y, s)
    for j in range(6):
        p = k.loc(0, 0, 1, j * tau / 6)
        p.pen([(0, 10), (-6, 15), (0, 20), (3, 26)], [2.1, 2.5, 1.7, 0.3], 2.1, 6.2)
    k.dot(0, 0, 11, 14, 1.2)
    k.add([(0, -6), (2, -5), (5, -2)], 1.1, 0.9)
