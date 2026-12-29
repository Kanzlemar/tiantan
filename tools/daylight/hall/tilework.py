"""瓦当与滴水。按 E171 的圆当、镂起双线、流苏状滴水起伏重新制坯。"""
from reliefwork import *
from billows import puff
from scipy import ndimage as ndi


def medallion():
    # 自绘行龙和火珠。只在圆盘内拉起浮凸，釉口另起圆沿。
    c = Carver(244, 244, 3)
    o = Mark(c, 122, 122)
    c.select("口沿 · 沿心线")
    c0 = np.linspace(0, tau, 85)
    for r in (98, 111):
        o.pen(np.c_[r * np.cos(c0), r * np.sin(c0)], 3.6, 0.0, 5.44)
    c.select("团龙 · 盘身与升爪")
    serpent(
        o,
        [
            (-28, -38),
            (-50, -20),
            (-64, 4),
            (-50, 19),
            (-10, 8),
            (28, -12),
            (62, -3),
            (61, 22),
            (37, 49),
            (17, 67),
            (-7, 65),
            (-31, 46),
            (-51, 38),
            (-68, 51),
        ],
        12.6,
        1.13,
        8.73,
        0.372,
    )
    head(o, -19, -47, 0.964, -0.24)
    for x, y, s, a, f in [
        (-48, 14, 0.45, 1.63, 1),
        (-23, 13, 0.524, 1.14, -1),
        (38, 42, 0.54, 2.89, 1),
        (33, -8, 0.644, -1.21, 1),
    ]:
        claw(o, x, y, s, a, f)
    gem(o, 39, -44, 0.889)
    c.select("流云 · 行气")
    for x, y, r, a in [
        (-75, -35, 10.0, 1.0),
        (75, 5, 8.0, -1.3),
        (-35, 68, 9.14, -1.7),
        (-14, -78, 8.0, 0.82),
    ]:
        puff(o, x, y, r, a=a)
    for j in range(7):
        p = o.loc(0, 0, 0.63, 0.42 + j * tau / 7.0)
        p.pen(
            [(0, 119), (12, 118), (25, 125), (33, 122), (47, 109)], [2.1, 5.0, 4.4, 2.8, 0.4], 2.23, 7.0
        )
    savepaths(c, "11·琉璃圆当")
    return ndi.gaussian_filter(c.top, 0.96 * c.sc)


def roll(d, z, r):
    """不把矩形贴在圆面上。中心用极坐标网格，逆时针方向取向 -Y。"""
    q = Mesh("筒瓦 · 团龙瓦当与瓦钉")
    q.rod((0, -d + 0.18, z), (0, -d - 0.033, z), r * 0.944, BLUE, 63, r1=r)
    q.rod((0, -d - 0.032, z), (0, -d - 0.043, z), r * 0.998, BLITE, 64, r1=r * 0.987)
    for u, v, w, m in [
        (1.0, 0.0336, 0.0031, BSH),
        (0.971, 0.043, 0.0041, BLITE),
        (0.828, 0.0441, 0.00221, GLAZE2),
    ]:
        q.add(Mesh().torus((0, 0, 0), r * u, w, m, 62, 7), T(0, -d - v, z) @ Rx(pi / 2))
    sc = medallion.top
    # 折算后盘心纹饰起伏约 1 厘米。
    t, rr = np.meshgrid(np.linspace(0, -tau, 248, endpoint=False), np.linspace(0.00014, r * 0.98, 61))
    xx = np.cos(t) * rr
    zz = np.sin(t) * rr
    field = ndi.map_coordinates(sc, (366 - 350 * zz / r, 366 + 350 * xx / r), order=1, mode="nearest")
    vv = np.stack([xx, -d - 0.0433 - 0.00104 * field + 0.0018 * (rr / r) ** 2, zz + z], axis=-1)
    vol(q, vv, BLUE, True)
    # 独立圆帽和釉座，前段落在筒瓦茬口上。
    h = z + r * 0.965
    q.lathe(
        (0, -d + 0.033, 0),
        [
            (0.0331, h - 0.029),
            (0.0376, h - 0.009),
            (0.037, h + 0.0004),
            (0.028, h + 0.0091),
            (0.0275, h + 0.017),
            (0.024, h + 0.022),
        ],
        BLITE,
        24,
        smoothp=True,
    )
    q.lathe(
        (0, -d + 0.033, 0),
        [
            (0.0292, h + 0.009),
            (0.0301, h + 0.012),
            (0.0267, h + 0.045),
            (0.024, h + 0.05),
            (0.016, h + 0.055),
            (0.006, h + 0.057),
            (0, h + 0.0574),
        ],
        BRASS,
        28,
        smoothp=True,
    )
    return q


def pendants():
    c = Carver(400, 200, 3)
    o = Mark(c)
    c.select("滴水中线 · 双勾、流云")
    for sign in (1, -1):
        p = o.loc(201, 91, 1.0, 0, sign)
        p.pen(
            [(1, 21), (25, 24), (45, 9), (73, 5), (101, 13), (127, 6), (140, -11)],
            [6.0, 9.0, 10.0, 8.0, 6.0, 7.0, 3.4],
            1.0,
            9.83,
        )
        p.cut([(2, 14), (22, 17), (46, 2), (71, -2), (100, 6), (130, -2)], 2.37, 4.21)
        p.pen(
            [(11, 45), (41, 37), (57, 24), (68, 28), (81, 25), (97, 18)],
            [3.0, 9.0, 6.0, 9.0, 8.0, 0.7],
            1.06,
            9.43,
        )
        p.pen(
            [(32, -12), (67, -14), (80, -8), (100, -8), (120, -22)],
            [0.9, 6.0, 4.0, 7.0, 2.12],
            1.0,
            9.09,
        )
        p.pen([(44, 3), (26, 11), (9, 35), (5, 47), (-2, 60)], [1.13, 5.0, 7.0, 7.0, 1.63], 0.81, 9.93)
        puff(p, 18, -1, 15.67, 1, 0.03, 1.22)
    o.dot(201, 74, 8.5, 12.0, 3.32)
    savepaths(c, "12·勾头下滴水")
    return ndi.gaussian_filter(c.top, 3.04)


def scallop(r, h, w):
    q = Mesh("板瓦 · 弧面滴水")
    # 檐面有厚度，瓦唇与板瓦连成一个浅槽。下边左右各有三折，向中间收尖。
    def bounds(x):
        u = np.abs(x)
        zup = -0.106 + 0.100 * u**2.2
        bottom = PchipInterpolator(
            [0, 0.026, 0.084, 0.212, 0.344, 0.41, 0.49, 0.578, 0.612, 0.737, 0.80, 0.864, 0.94, 1.0],
            [
                -0.476,
                -0.449,
                -0.429,
                -0.401,
                -0.392,
                -0.361,
                -0.341,
                -0.335,
                -0.317,
                -0.294,
                -0.238,
                -0.22,
                -0.147,
                -0.05,
            ],
        )(u)
        return zup, bottom

    x, v = np.meshgrid(np.linspace(-1, 1, 121), np.linspace(0, 1, 46))
    z1, z0 = bounds(x)
    z = z0 + (z1 - z0) * v
    height = ndi.map_coordinates(
        pendants.top, (np.clip(-1200 * z, 0, 599), np.clip(600 + x * 556, 0, 1198)), order=1
    )
    fade = np.clip(v * 12, 0, 1) * np.clip((1 - v) * 10, 0, 1) * np.clip((1 - np.abs(x)) * 11, 0, 1)
    xx = x * w * 0.463
    zz = z * w + h
    y = -r - 0.012 + z * 0.031
    vv = np.stack([xx, y - height * 0.00085 * fade, zz], axis=-1)
    vol(q, vv, BLUE)
    back = np.stack([xx, y + 0.056, zz], axis=-1)
    vol(q, back[:, ::-1], GLAZE2)
    for a, b in [
        (vv[0], back[0]),
        (back[-1], vv[-1]),
        (vv[::-1, -1], back[::-1, -1]),
        (vv[:, 0], back[:, 0]),
    ]:
        vol(q, np.stack([a, b], axis=0), BSH)
    for sel, zoff, dy, t in [
        (0, 0, 0.000, 0.0054),
        (0, 0.013, -0.003, 0.00235),
        (-1, 0, 0.000, 0.006),
        (-1, -0.009, -0.0003, 0.00256),
    ]:
        q.tube(vv[sel, ::3] + [0, dy, zoff], t, BLITE, 8)
    return q
