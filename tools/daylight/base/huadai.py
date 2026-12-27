"""仰视华带匾。图样依据 2014 年祈年殿正面照片、北京日报各殿实物照及清末档案。
只用外廓最宽 4.1 m、高 4.3 m 作尺寸约束。坐标是正面观察稿格数，并非榫卯测绘图。
每块边梃分别放样。透空处没有底板，卷云间桥接，正面贴金、侧后见朱，匾心另装。
"""
from geom import *
from palette import *
from chisel import curve, pathxy
from panlong import dragonmask
from scipy.ndimage import gaussian_filter

# 图稿平面 X 向右、Z 向上，深度正向为出挑。顶端正中为 +300 左右。
EDGE = mat("华带 · 金箔迎光", "f9c866", 0.36, 0.63, "gilt", 0.032, 0.045, 11)
MIDDLE = mat("华带 · 贴金刻面", "eeb456", 0.412, 0.58, "gilt", 0.047, 0.036, 11)
VALLEY = mat("华带 · 背阴金", "b77b38", 0.48, 0.53, "gilt", 0.069, 0.022, 11)
CUT = mat("华带 · 透雕内侧", "79451e", 0.52, 0.41, "wood", 0.051, 0.014, 11)
VER = mat("华带 · 朱漆边口", "993322", 0.451, 0.076, "lacquer", 0.094, 0.021, 12)
VER2 = mat("华带 · 转角漆边", "b04a31", 0.428, 0.079, "lacquer", 0.081, 0.025, 12)
CAV = mat("华带 · 榫背", "602714", 0.62, 0.073, "wood", 0.074, 0.013, 12)
BORDER = mat("华带 · 匾芯细金棱", "fac875", 0.329, 0.67, "gilt", 0.031, 0.045, 11)


def third(x, z, d):
    return V(x, -d, z)


def xyz(q):
    x = np.asarray(q)
    return np.column_stack([x[:, 0], -x[:, 2], x[:, 1]])


def rail(q, px, r, m=MIDDLE, n=8, oval=1, bright=1):
    """不扭转的椭圆截面，长轴随木雕走向。保留两端帽与凹弯法线。"""
    p = np.array(px, dtype=float)
    p = np.column_stack([p[:, 0], -p[:, 2], p[:, 1]])
    if len(p) < 2:
        return
    t = np.gradient(p, axis=0)

    def unit(x):
        return x / np.maximum(1.0e-10, np.linalg.norm(x, axis=1, keepdims=True))

    t = unit(t)
    g = unit(np.column_stack([-t[:, 2], np.zeros(len(t)), t[:, 0]]))
    h = np.cross(t, g)
    if np.isscalar(r):
        r = np.full(len(p), r)
    elif len(r) != len(p):
        r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(r)), r)
    r = np.asarray(r)
    a = np.arange(n) * 2 * pi / n
    A = B = g[:, None, :] * np.cos(a)[None, :, None]
    D = h[:, None, :] * np.sin(a)[None, :, None]
    pos = p[:, None, :] + (A + oval * D) * r[:, None, None]
    norm = A + D / oval
    norm /= np.maximum(1.0e-8, np.linalg.norm(norm, axis=2, keepdims=True))
    poly = np.empty((len(p), n, 10), "f")
    poly[:, :, :3] = pos
    poly[:, :, 3:6] = norm
    poly[:, :, 6] = np.arange(n) / n
    poly[:, :, 7] = np.linspace(0, 1, len(p))[:, None]
    poly[:, :, 8] = m
    poly[:, :, 9] = bright * (0.93 + 0.07 * norm[:, :, 1] * -1)
    base = len(q.v) // 10
    j = np.arange(len(p) * n, dtype=np.uint32).reshape(-1, n) + base
    a = j[:-1].ravel()
    b = np.roll(j[:-1], -1, axis=1).ravel()
    f = np.stack([a, b, b + n, a, b + n, a + n], axis=-1)
    q.v.frombytes(poly.tobytes())
    q.f.frombytes(f.astype("I").tobytes())
    for i in range(1, n - 1):
        q.f.extend(
            (
                int(j[0, 0]),
                int(j[0, i + 1]),
                int(j[0, i]),
                int(j[-1, 0]),
                int(j[-1, i]),
                int(j[-1, i + 1]),
            )
        )


def stroke(q, pts, r, ma=MIDDLE, n=7, oval=1, step=2.35):
    if len(pts) < 2:
        return
    p = curve(pts, False, step)
    rail(q, p, r, ma, n, oval)


def bead(q, x, z, d, s, ma=EDGE):
    if np.isscalar(s):
        s = (s, s * 0.74, s * 0.88)
    q.ball(third(x, z, d), s, ma, 10, 7)


# 由内侧折向外侧，随形起伏，宽边、金棱、减地、朱漆厚边各有独立截面。
def mould(q, coords, depth=28, sw=1.0, closed=False, step=2.05):
    c = curve(coords, closed, step)
    if closed:
        c[-1] = c[0]
    Tn = np.gradient(c[:, :2], axis=0)
    Tn /= np.maximum(1.0e-8, np.linalg.norm(Tn, axis=1, keepdims=True))
    inward = np.column_stack([Tn[:, 1], -Tn[:, 0]])
    # 顺时针沿外廓绘制，右手为匾心。
    pos = []
    for dx, dy, m in [
        (9.0, -depth + 1, CAV),
        (3, -depth, CAV),
        (1.0, -depth + 1, VER),
        (0.1, -depth + 3, VER),
        (0, -5, VER2),
        (0.5, -2, VALLEY),
        (1.0, -0.1, EDGE),
        (2.6, 1.1, EDGE),
        (4.0, 1.45, MIDDLE),
        (6.6, 0.9, MIDDLE),
        (7.6, -0.21, VALLEY),
        (8.1, -1.9, VALLEY),
        (8.5, -depth * 0.53, CUT),
        (9.0, -depth + 1, CAV),
    ]:
        pos.append((xyz(np.column_stack([c[:, :2] + inward * (dx * sw), c[:, 2] + dy])), m))
    for j in range(len(pos) - 1):
        c1, m = pos[j]
        c2, _ = pos[j + 1]
        for i in range(len(c1) - 1):
            q.face(
                [c1[i], c1[i + 1], c2[i + 1], c2[i]],
                m,
                [(i * 0.015, 0.0), ((i + 1) * 0.015, 0.0), ((i + 1) * 0.015, 0.18), (i * 0.015, 0.18)],
            )
    if not closed:
        for i in [0, -1]:
            q.face([a[i] for a, m in (pos[:-1] if not i else pos[-1:0:-1])], VER)
    rail(q, np.column_stack([c[:, :2] + inward * sw * 5.8, c[:, 2] + 1.05]), 1.09 * sw, EDGE, 8, 0.77)


def underlip(q, spine, amount, depth=31.0, thick=12.0):
    # 槽边后的朱漆翻口。另作背托，正面金线、透孔和侧面的朱边不会共用一个平面。
    c = curve(spine, False, 1.48)
    d = np.gradient(c[:, :2], axis=0)
    d /= np.maximum(1.0e-8, np.linalg.norm(d, axis=1, keepdims=True))
    n = np.column_stack([-d[:, 1], d[:, 0]])
    t = np.linspace(0, 1, len(c))
    w = amount * (0.32 + 0.68 * np.minimum(1.0, np.minimum(t, 1.0 - t) / 0.097))
    rim = [
        (-0.59, -1.0, CAV),
        (0.65, -1.0, VER),
        (0.86, -0.93, VER),
        (0.994, -0.79, VER2),
        (1.0, -0.22, VER2),
        (0.87, -0.085, VER2),
        (0.67, 0, VER2),
        (0.21, 0, VER),
        (-0.47, -0.14, CUT),
        (-0.59, -1.0, CAV),
    ]
    layers = [
        xyz(np.c_[c[:, :2] + n * (a * w)[:, None], c[:, 2] - depth + b * thick]) for a, b, _ in rim
    ]
    for m, (_, _, ink) in enumerate(rim[:-1]):
        x, y = layers[m : m + 2]
        for i in range(len(c) - 1):
            q.face([x[i], y[i], y[i + 1], x[i + 1]], ink)
    for i in [0, -1]:
        ring = [s[i] for s in layers[:-1]]
        q.face(ring if not i else ring[::-1], VER)


def signature(q, kind):
    """封闭的外缘只约束四角。镂空云叶和九龙可独立移走。"""
    h = kind == "宇"
    # 内折斜口与顶端两翼。左右肩的云瓣不是正弦线。
    top = [
        (0, 301),
        (21, 299),
        (40, 294),
        (52, 296),
        (73, 293),
        (85, 288),
        (101, 295),
        (114, 294),
        (125, 288),
        (139, 292),
        (155, 291),
        (170, 286),
        (186, 293),
        (202, 294),
        (219, 290),
        (232, 283),
        (250, 285),
        (271, 282),
        (284, 276),
        (294, 269),
        (299, 256),
        (297, 245),
        (288, 234),
        (270, 227),
        (250, 226),
        (228, 219),
        (210, 221),
    ]
    if h:
        top = [
            (0, 308),
            (20, 305),
            (44, 293),
            (61, 295),
            (90, 289),
            (104, 298),
            (117, 296),
            (131, 286),
            (165, 287),
            (194, 300),
            (213, 297),
            (235, 282),
            (268, 279),
            (291, 270),
            (299, 252),
            (292, 241),
            (270, 236),
            (245, 235),
            (220, 230),
            (204, 230),
        ]

    def face(u, v, part):
        if part == "T":
            return 10 + (v - 212) * 0.51 - 18 * smooth((abs(u) - 209) / 90)
        if part == "B":
            return 10 + (-v - 212) * 0.55
        return 9 + (abs(u) - 133) * 0.53

    def p(x, z, part):
        return x, z, face(x, z, part)

    mould(q, [p(-x, z, "T") for x, z in top[:0:-1]] + [p(x, z, "T") for x, z in top], 33, 1.11)
    # 侧边微凸、由中间翻出一尖。下端保留两个向下的小卷足。
    side = [
        (198, 271),
        (209, 261),
        (214, 247),
        (215, 229),
        (211, 217),
        (215, 206),
        (216, 187),
        (211, 171),
        (203, 163),
        (212, 155),
        (216, 139),
        (212, 124),
        (205, 117),
        (215, 101),
        (217, 82),
        (216, 66),
        (211, 56),
        (215, 35),
        (216, 12),
        (219, 0),
        (223, -5),
        (219, -12),
        (214, -51),
        (218, -79),
        (216, -100),
        (209, -112),
        (205, -115),
        (214, -123),
        (216, -137),
        (213, -151),
        (206, -161),
        (212, -173),
        (216, -194),
        (214, -212),
        (210, -223),
        (215, -239),
        (216, -256),
        (211, -272),
        (202, -288),
        (199, -301),
        (192, -308),
        (180, -305),
        (174, -295),
        (174, -279),
        (180, -267),
    ]
    if h:
        side = [
            (198, 271),
            (214, 247),
            (213, 217),
            (205, 212),
            (213, 196),
            (207, 173),
            (200, 164),
            (210, 150),
            (209, 132),
            (201, 119),
            (210, 106),
            (218, 76),
            (222, 37),
            (223, 9),
            (221, -28),
            (216, -58),
            (209, -78),
            (200, -86),
            (212, -107),
            (209, -125),
            (202, -134),
            (212, -155),
            (215, -177),
            (210, -194),
            (215, -218),
            (209, -248),
            (202, -265),
            (194, -272),
            (192, -297),
            (187, -312),
            (180, -316),
            (171, -310),
            (166, -296),
            (168, -265),
            (176, -251),
        ]
    for s in [-1, 1]:
        pts = [p(x * s, z, "S") for x, z in side]
        mould(q, pts if s == 1 else pts[::-1], 32, 1.12)
        if h:
            underlip(q, pts if s == 1 else pts[::-1], 8.2, 26.0, 13.0)
        # 红边回转处为双层卷叶，并与下匾榫接。
        zbot = -282 if h else -276
        stroke(
            q,
            [
                (s * x, z + (zbot + 276), d)
                for x, z, d in [
                    (172, -255, 33),
                    (186, -270, 37),
                    (193, -290, 37),
                    (183, -299, 40),
                    (180, -286, 42),
                    (185, -284, 42),
                ]
            ],
            [7, 8, 6, 5, 3, 1],
            MIDDLE,
            10,
            1.4,
        )
        for dz in [-1, 1]:
            faceT = "T" if dz == 1 else "B"
            for e, r, matr in [(0, 5, VALLEY), (1, 3.8, MIDDLE), (4, 1.7, EDGE)]:
                stroke(
                    q,
                    [
                        (s * (133 + u * 67), dz * (210 + u * 57), 10 + 36 * u + e)
                        for u in [0, 0.29, 0.71, 1]
                    ],
                    r,
                    matr,
                    8,
                )
    lower = [
        (0, -294),
        (10, -291),
        (20, -291),
        (31, -286),
        (40, -287),
        (48, -285),
        (56, -279),
        (70, -287),
        (86, -288),
        (99, -282),
        (112, -289),
        (123, -289),
        (130, -281),
        (142, -283),
        (155, -279),
        (165, -274),
        (178, -274),
        (190, -267),
        (201, -260),
    ]
    if h:
        lower = [
            (0, -292),
            (13, -290),
            (25, -283),
            (34, -276),
            (51, -274),
            (61, -278),
            (71, -277),
            (82, -270),
            (95, -271),
            (109, -277),
            (121, -278),
            (137, -272),
            (149, -271),
            (159, -275),
            (176, -276),
            (191, -272),
            (205, -279),
        ]
        # 托口外缘的连弧承接两端脚尖。贴金折线之下另有一层背口。
        chain = [p(x, z, "B") for x, z in lower[:0:-1]] + [p(-x, z, "B") for x, z in lower]
        underlip(q, chain, 4.0, 24.0, 11.0)
        for sign in [-1, 1]:

            def scroll(pts, sizes, tone):
                stroke(q, [(sign * x, z, d) for x, z, d in pts], sizes, tone, 8, 0.87)

            scroll(
                [
                    (200, 107, 35),
                    (209, 79, 44),
                    (210, 39, 39),
                    (216, 15, 45),
                    (211, -8, 52),
                    (213, -34, 45),
                    (206, -66, 37),
                    (198, -83, 34),
                ],
                [4, 8, 6, 5, 6.5, 5.1, 5.9, 1.8],
                MIDDLE,
            )
            for x, z, d, flip in [
                (205, 66, 49, 1),
                (211, 20, 46, -1),
                (209, -21, 52, 1),
                (201, -56, 43, -1),
            ]:
                guide = [
                    (-9, -22),
                    (2, -16),
                    (8, -5),
                    (6, 6),
                    (0, 11),
                    (-6, 9),
                    (-9, 2),
                    (-3, -2),
                    (0, 0),
                ]
                scroll(
                    [(x + u, z + flip * v, d + j * 0.83) for j, (u, v) in enumerate(guide)],
                    [2.6, 4.3, 4.4, 4.2, 3.2, 2.9, 2.4, 1.7, 0.5],
                    EDGE,
                )

    mould(q, [p(x, z, "B") for x, z in lower[:0:-1]] + [p(-x, z, "B") for x, z in lower], 31, 1.09)
    for s in [-1, 1]:
        # 里口三道线，分别作为承托、描金和暗榫。
        for x, z, d, w, c in [
            (135, 212, 1, 8, CAV),
            (136, 213, 6, 4.1, VALLEY),
            (135, 212, 10, 2.2, BORDER),
            (132, 209, 8, 1.0, EDGE),
        ]:
            q.box((0, -d, z * s), (2 * x + 1, 2 * w, w * 1.65), c, min(1.21, w * 0.31))
            q.box((s * x, -d, 0), (w * 1.65, 2 * w, 2 * z + 1), c, min(1.01, w * 0.34))
        stroke(
            q,
            [
                (s * x, z, d)
                for x, z, d in [
                    (191, 272, 38),
                    (223, 265, 36),
                    (249, 253, 32),
                    (278, 261, 31),
                    (282, 267, 26),
                ]
            ],
            [3, 6, 5, 3, 0.4],
            VALLEY,
            9,
            1.22,
        )
        stroke(
            q,
            [
                (s * x, z, d)
                for x, z, d in [
                    (198, 211, 37),
                    (210, 233, 37),
                    (235, 239, 30),
                    (261, 238, 28),
                    (270, 246, 33),
                    (262, 252, 31),
                ]
            ],
            [2.8, 6, 5.2, 4.92, 3.3, 0.5],
            MIDDLE,
            10,
            1.18,
        )
        stroke(
            q,
            [
                (s * x, z, d)
                for x, z, d in [
                    (213, 278, 41),
                    (223, 266, 44),
                    (222, 251, 41),
                    (209, 252, 42),
                    (213, 260, 42),
                    (216, 258, 44),
                ]
            ],
            [5, 4.8, 5, 3, 2, 0.42],
            EDGE,
        )


def filigree(q, kind):
    """穿插卷云分三层。桥接枝爬到金棱，两侧云头轮换方向，留透空见檐下。"""
    h = kind == "宇"

    def pt(edge, u, v, l=0):
        # 长向距离 u，横向进深 v。斜角逐渐收窄。
        if edge == 0:
            return u, 211 + v, 10 + 0.51 * v + l
        if edge == 1:
            return u, -211 - v, 10 + 0.55 * v + l
        s = 1 if edge == 2 else -1
        return s * (134 + v), u, 10 + 0.53 * v + l

    def stroke2(edge, u, v, sd, rev, scale, phase):
        def line(coords, r, matr, offset, oval=1.22, step=2):
            data = [
                pt(
                    edge,
                    u + sd * x * scale,
                    v + rev * y * scale,
                    offset + 2.47 * sin((x + y) * 0.21 + phase),
                )
                for x, y in coords
            ]
            stroke(q, data, np.array(r) * scale, matr, 7, oval, step)

        # 前后边穿叶云，凹槽不铺一张实心地子
        line([(-21, 8), (-14, 6), (-1, 1), (10, -1), (21, -10)], [4, 8, 7, 7, 3.1], CUT, -12, 1.66)
        line(
            [(-21, 10), (-8, 7), (1, -6), (11, -8), (20, -5), (22, 0), (15, 5), (10, 3)],
            [2.7, 4.5, 3.7, 5.21, 4.1, 3.2, 3.57, 0.64],
            VALLEY,
            -3,
            1.54,
        )
        line(
            [(-20, 7), (-6, 4), (1, -6), (11, -8), (19, -4), (17, 1), (12, 3)],
            [1.0, 1.95, 2.1, 2.23, 1.96, 2.44, 0.36],
            EDGE,
            1,
            0.94,
        )
        line(
            [(-18, 8), (-13, 2), (-17, -4), (-15, -11), (-9, -12), (-6, -7), (-10, -6)],
            [3.1, 4.12, 2.72, 4.28, 3.14, 1.77, 0.31],
            MIDDLE,
            1.7,
        )
        line(
            [(-15, 10), (-9, 8), (1, 11), (7, 8), (3, 2), (-2, 2), (-3, 5)],
            [1.06, 3.32, 3.98, 4.74, 3.76, 2.44, 0.32],
            MIDDLE,
            3,
            1.03,
        )
        line([(-10, 7), (1, 10), (5, 7), (1, 4)], [0.66, 1.93, 1.67, 0.67], EDGE, 6.3)

    for edge in range(4):
        # 两层枝叶都有木根通至侧面。顺随弧线补刀，避免边带呈等宽管状。
        for k in range(3):
            span0 = [129.0, 150.0, 179.0][k] if edge < 2 else [208.0, 222.0, 247.0][k]
            for j in range(17 if edge > 1 else 13):
                n2 = 17 if edge > 1 else 13
                u = (j + 0.5) * 2 * span0 / n2 - span0
                v = (10 + k * 19 if edge == 1 else 12 + k * 23) + 2.3 * sin(j * 1.08 + edge * 0.7)
                s = (-1) ** (k + j)
                pts = [
                    pt(edge, u + s * x, v + z, (4 if k != 1 else 6) + 4.47 * cos(x * 0.09 + j))
                    for x, z in [(-17, 2), (-12, 8), (-6, 7), (-3, 0), (1, -4), (10, -5), (15, -9)]
                ]
                stroke(q, pts, [0.73, 2.67, 3.33, 3.75, 3.55, 2.67, 0.41], MIDDLE, 7, 1.26, 2)
                stroke(
                    q,
                    [(x, z, d + 2.14) for x, z, d in pts],
                    [0.28, 1.24, 1.44, 1.32, 1.0, 0.96, 0.22],
                    EDGE,
                    6,
                    0.85,
                )
        n = [10, 9, 13, 13][edge]
        wd = [182, 175, 244, 244][edge]
        # 边框的三列云彼此错开，边沿依附木棱。
        for k in range(3):
            span0 = [135.0, 160.0, 182.0][k] if edge < 2 else [214.0, 233.0, 257.0][k]
            w = span0 * 2 / n
            offset = (k % 2) * 0.14
            for i in range(n):
                d = (i + 0.5 + offset) * w - span0
                v = 14 + 23.8 * k + 1.87 * cos(i * 1.976 + k)
                if edge == 0:
                    v += k * 2.34
                if edge == 1:
                    v += k * (2.1 - abs(d) * 0.042)
                    if h:
                        v -= 2.8 * k
                j = i + 3 * k + edge
                stroke2(edge, d, v, -1 if j % 3 == 2 else 1, -1 if j % 2 else 1, w / 38.8, j * 2.17)
        count = [11, 10, 14, 14][edge]
        for j in range(count):
            u = j / (count - 1) * 2 - 1
            d = 71 if edge != 1 else 63
            b = [134, 134, 211, 211][edge]
            e = [186, 185, 258, 258][edge]
            p = [
                pt(
                    edge,
                    u * lin(b, e, s) + sin(6.27 * s + 2.4 * j) * 6,
                    3 + s * d,
                    -9.5 + sin(s * pi) * 2,
                )
                for s in np.linspace(0, 1, 8)
            ]
            stroke(q, p, [4.6, 6.6, 4.34, 6.2, 5.7, 4.9, 6.6, 4.75], VALLEY, 6, 1.46)
            stroke(
                q, [(x, z, v + 4) for x, z, v in p], [1, 2.9, 2.4, 2.5, 2, 1.2, 2, 1], MIDDLE, 7, 1.2
            )
    for s in (-1, 1):
        # 挑出的两翼折回。圆叶填折缝，藏起横截面。
        for j in range(3):
            stroke2(0, s * (223 + 21 * j), 50 + 6 * sin(j), s, 1, 0.885, 1.41 * j)
        for j in range(2):
            stroke2(0, s * (248 + 23 * j), 42 + 5 * j, -s, s, 1.09 if not j else 0.83, 3.01)
            stroke2(2 if s == 1 else 3, -266, 58 + j * 4, -1, s, 0.77, j)
        for u in (-210, 210):
            for j in range(3):
                coords = [
                    (
                        s * (142 + j * 14 + v * 8),
                        u * (1 + 0.06 * j) + v * (1 if u > 0 else -1) * 19,
                        12 + 8 * j + 8 * v,
                    )
                    for v in [0, 0.25, 0.5, 1]
                ]
                stroke(q, coords, 3.5, MIDDLE, 8, 1.65)


def _dragon(label, spine, sz, pose=0, flip=1):
    """每条龙单列为一件，颌、鬃、角、鼻与须为实体。脊列和甲片随弯曲的身段走。"""
    q = Mesh("九龙 · " + label)
    p = curve(spine, False, 1.01)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]
    L = d[-1]
    d /= L
    tang = np.gradient(p[:, :2], axis=0)
    tang /= np.maximum(1.0e-8, np.linalg.norm(tang, axis=1, keepdims=True))
    norm = np.column_stack([-tang[:, 1], tang[:, 0]]) * flip
    width = (
        sz * (6.27 + 1.23 * np.cos(d * 10.4 + 0.26) + 0.42 * np.sin(d * 18.0)) * (1 - d**3.9) + 0.39
    )
    for j in [0, 1]:
        delta = np.c_[np.zeros(len(d)), np.zeros(len(d)), np.sin(d * 13.1) * 2.31]
        delta[:, 2] -= 3.93 * j
        rail(
            q,
            (p + delta)[::2],
            width[::2] * (1 - 0.196 * j),
            MIDDLE if not j else VALLEY,
            12,
            1.03 if not j else 0.94,
        )

    def pf(i, w=0, t=0, dep=0):
        i = max(0, min(len(d) - 1, i))
        pos = p[i, :2] + sz * (w * norm[i] + t * tang[i])
        return [*pos, p[i, 2] + 2.31 * sin(d[i] * 13.1) + dep * sz]

    ns = max(7, int(L / (4.88 * sz)))
    for j in range(2, ns - 1):
        i = int((j + 0.37) / ns * len(d))
        r = width[i] / sz
        # 层层叠压的鳞列。前后两排半鳞错落。
        for k in [-1, 0, 1]:
            y = 1.0 - abs(k) * 0.22
            rh = r * 0.275
            a0 = k * r * 0.51
            coords = []
            for u in [0, 0.25, 0.5, 0.75, 1]:
                h = a0 + rh * (2 * u - 1)
                coords.append(
                    pf(i, h, 2.23 * sin(pi * u) - abs(k) * 2.12, sqrt(max(0, r * r - h * h)) + 0.21)
                )
            rail(q, coords, [0.27 * sz, 0.66 * sz, 0.86 * sz, 0.65 * sz, 0.22 * sz], EDGE, 6)
        if j % 2 == 1:
            rail(
                q,
                [pf(i, r * 0.66, -1, 1.0), pf(i, r + 1, 1, 3), pf(i, r + 3, 4, 2), pf(i, r + 4, 7, 0)],
                [2.2 * sz, 2.45 * sz, 1.83 * sz, 0.21 * sz],
                EDGE,
                7,
            )
    # 四处暗接头藏在龙身后，连接镂空的卷叶。
    for u in [0.097, 0.234, 0.466, 0.683]:
        i = int(u * len(p))
        x, z, v = pf(i)
        sink = 8 + 0.46 * max(0, max(abs(x) - 134, abs(z) - 211))
        if v > sink + 3:
            q.rod(third(x, z, sink - 6), third(x, z, v), 3.76 * sz, VALLEY, 8, r1=3.14 * sz)
    # 连续的背筋与阴线
    for side, base in [(1, EDGE), (-1, MIDDLE)]:
        pts = [
            pf(i, side * 0.823 * width[i] / sz, 0, width[i] * 0.56 / sz)
            for i in range(5, len(p) - 2, 3)
        ]
        rail(q, pts, 1.19 * sz, base, 6)
    for j in range(-2, 3):
        i = len(p) - 9
        rail(
            q,
            [
                pf(i, 0.5 * j, -7, 0),
                pf(i, j * 1.8, -1, 2),
                pf(i, j * 3.1, 5, 0.6),
                pf(i, j * 3.42, 9 + j, 1),
            ],
            np.array([2.0, 2.75, 1.96, 0.22]) * sz,
            EDGE if j % 2 == 0 else MIDDLE,
        )
    for u, s in [(0.108, 1), (0.244, -1), (0.572, 1), (0.681, -1)]:
        i = int(u * len(p))

        def foot(k, r, l=0):
            return pf(i, s * k * 0.79, r, l)

        stroke(
            q,
            [foot(2, -2, 0), foot(11, -8, 3), foot(18, -5, 4), foot(18, 3, 4), foot(21, 8, 5)],
            np.array([3.52, 3.7, 3.48, 2.79, 2.22]) * sz,
            MIDDLE,
            8,
        )
        stroke(
            q,
            [foot(9, -6, 6), foot(14, -6, 8), foot(17, 1, 7)],
            np.array([0.45, 1.6, 0.64]) * sz,
            EDGE,
            6,
        )
        for k in range(5):
            a = (k - 2) * 0.777
            stroke(
                q,
                [
                    foot(20, 7, 5),
                    foot(21 + 4 * sin(a), 9 + 3 * cos(a), 6),
                    foot(22 + 9 * sin(a), 9 + 7 * cos(a), 4),
                    foot(22 + 9 * sin(a), 10 + 6 * cos(a), 1),
                ],
                np.array([1.18, 1.39, 1.12, 0.19]) * sz,
                EDGE,
                6,
                1.0,
                2.01,
            )
    x, z, d0 = spine[0]
    # 原盘龙头的阴刻、角须随朝向向中央倾斜。
    sculpt = Mesh()
    sculpt.add(dragonmask(), S(84 * sz, 112 * sz, 108 * sz))
    va = np.frombuffer(sculpt.v, dtype="f").reshape(-1, 10)
    for source, target in [(TYPEGOLD, EDGE), (BRASS, MIDDLE), (DARKGOLD, CUT), (OLDGOLD, VALLEY)]:
        va[va[:, 8] == source, 8] = target
    q.add(sculpt, T(x, -d0 - 5, z) @ Ry(radians(pose)) @ Rz(flip * 0.08))
    return q


def dragons(other=False):
    top = [
        (0, 248, 59),
        (0, 266, 52),
        (-24, 273, 50),
        (-40, 262, 48),
        (-26, 246, 47),
        (-1, 236, 41),
        (27, 244, 42),
        (39, 263, 47),
        (19, 270, 49),
        (5, 260, 43),
        (3, 246, 36),
    ]
    yield _dragon("01 · 额心正龙", top, 0.924, -1)
    for i, s in enumerate([-1, 1]):

        def gen(n, name, data, sz, turn):
            p = [(x * s, z + (7.6 if n == 2 else 0), d) for x, z, d in data]
            return _dragon(
                "%02d · %s" % (n + i, name + (" · 左" if i == 0 else " · 右")), p, sz, turn * s, s
            )

        yield gen(
            2,
            "额边",
            [
                (75, 252, 46),
                (95, 265, 48),
                (122, 266, 49),
                (142, 252, 38),
                (125, 238, 34),
                (97, 235, 31),
                (81, 243, 29),
                (66, 242, 27),
                (51, 232, 24),
                (80, 226, 21),
                (129, 227, 23),
                (170, 250, 41),
                (181, 260, 49),
            ],
            0.763,
            77,
        )
        yield gen(
            4,
            "上缘",
            [
                (171, 96, 47),
                (175, 122, 47),
                (159, 156, 38),
                (159, 189, 36),
                (180, 196, 49),
                (191, 166, 52),
                (187, 130, 44),
                (197, 100, 53),
                (192, 67, 50),
                (165, 45, 39),
                (152, 20, 31),
                (160, 3, 27),
            ],
            0.792,
            12,
        )
        yield gen(
            6,
            "下缘",
            [
                (170, -98, 46),
                (180, -129, 49),
                (187, -164, 50),
                (180, -199, 47),
                (161, -194, 36),
                (157, -161, 35),
                (164, -129, 31),
                (157, -93, 33),
                (167, -67, 43),
                (189, -37, 51),
                (188, -16, 42),
                (177, 0, 39),
            ],
            0.789,
            161,
        )
        yield gen(
            8,
            "下托",
            [
                (62, -238, 42),
                (86, -251, 49),
                (111, -250, 45),
                (129, -236, 38),
                (118, -228, 29),
                (94, -231, 30),
                (104, -242, 35),
                (135, -254, 50),
                (151, -246, 44),
                (160, -230, 34),
            ],
            0.721,
            116,
        )


def gilt_occlusion(items):
    """在局部雕版上预计算浅层遮蔽。对每个表面取向外的三个样本，金线会把影子留在背面的云叶上。"""
    vs = [np.frombuffer(m.v, "f").reshape(-1, 10) for m in items]
    all_v = np.concatenate(vs)
    p = all_v[:, :3]
    normals = all_v[:, 3:6]
    cell = 0.013
    lower = p.min(0) - 0.116
    q = (p - lower) / cell
    grid = np.zeros(np.ceil(q.max(0) + 10).astype("i"), "f")
    # 按面密度作饱和，避免高细分区被当成一块实木。
    grid[tuple(np.rint(q).astype("i").T)] = 1.0
    from scipy.ndimage import map_coordinates

    blur = gaussian_filter(grid, 1.28)
    oc = 0.0
    for dist, width in [(1.34, 0.55), (2.72, 0.31), (5.4, 0.14)]:
        sample = map_coordinates(blur, (q + normals * dist).T, order=1, mode="constant")
        oc += sample * width
    effect = np.clip(1.059 - 0.501 * oc, 0.699, 1.032)
    offset = 0
    for a in vs:
        a[:, 9] *= effect[offset : offset + len(a)]
        offset += len(a)


@lru_cache(None)
def frame(kind="殿"):
    q = Mesh("华带 · 随形折边与云脚")
    signature(q, kind)
    f = Mesh("华带 · 三层穿云与叶枝")
    filigree(f, kind)
    # 下托中心凸起的火珠，龙身随两侧弯折。卷尾接到下缘的木桥。
    b = Mesh("下托 · 云火与金珠")
    for j in range(7):
        sgn = -1 if j % 2 else 1
        a = pi * j / 6

        def uv(x, z, d):
            return (x * cos(a) - z * sin(a), -245 + x * sin(a) + z * cos(a), d)

        stroke(
            b,
            [uv(8, 0, 52), uv(14, 4, 55), uv(17, 5, 54), uv(22, -2, 49), uv(29, -2, 43)],
            [3.5, 4.2, 3.4, 2.23, 0.47],
            MIDDLE,
            8,
        )
    bead(b, 0, -244, 55, (10.5, 10.2, 10.5), EDGE)
    for s in [-1, 1]:
        stroke(
            b,
            [
                (x * s, z, d)
                for x, z, d in [(14, -243, 51), (35, -250, 53), (48, -246, 49), (65, -234, 43)]
            ],
            [1.9, 5, 4.2, 2.5],
            MIDDLE,
            9,
        )
    if kind == "宇":
        # 照片的托口正中另垂一珠，凸缘留窄亮边，不沿用正殿的下沿曲线。
        for rr, dd, line, ink in [
            (24.0, 44.0, 4.0, VALLEY),
            (22.0, 52.0, 3.0, EDGE),
            (16.0, 55.0, 2.0, MIDDLE),
        ]:
            angle = np.linspace(0, 2 * pi, 89)
            rail(
                b,
                np.c_[rr * np.cos(angle), -276 + rr * 0.688 * np.sin(angle), np.full(len(angle), dd)],
                line,
                ink,
                10,
                0.94,
            )
        b.ball(third(0, -276, 52), (18.3, 9.1, 12.9), MIDDLE, 48, 22)
    a = [q, f, b, *sorted(dragons(kind == "宇"), key=lambda v: v.name)]
    # 不让模型单位制与片中单位混用。两殿的匾心长宽比与轮廓分开控制。
    pos = [np.frombuffer(s.v, "f").reshape(-1, 10)[:, :3] for s in a]
    if kind == "宇":
        # 皇穹宇匾板近方。以蓝板为参照看两侧轮廓，肩部更宽，托口的高度大于额首。
        # 分别控制顶和底，雕面的深度单独换算，板心相对于外廓略向上移。
        from scipy.interpolate import PchipInterpolator

        side = PchipInterpolator([0, 134, 211, 233, 280, 300, 332], [0, 138, 222, 242, 283, 300, 328])
        vertical = PchipInterpolator(
            [-330, -316, -288, -260, -211, 0, 211, 250, 288, 317, 341],
            [-320, -300, -261, -220, -142, 0, 142, 171, 201, 225, 244],
        )
        for idx, v in enumerate(pos):
            x, z = v[:, 0], v[:, 2]
            ns = np.frombuffer(a[idx].v, "f").reshape(-1, 10)[:, 3:6]
            ns[:, 0] /= side(abs(x), 1)
            ns[:, 2] /= vertical(z, 1)
            x[:] = np.sign(x) * side(abs(x))
            z[:] = vertical(z)
    minimum = np.min([x.min(0) for x in pos], axis=0)
    maximum = np.max([x.max(0) for x in pos], axis=0)
    w, h = (4.10, 4.30) if kind == "殿" else (2.183, 1.856)
    sx = w / (maximum[0] - minimum[0])
    sz = h / (maximum[2] - minimum[2])
    sy = 0.00583 if kind == "殿" else 0.00338
    tr = S(sx, sy, sz) @ T(-0.5 * (maximum[0] + minimum[0]), 0, -0.5 * (maximum[2] + minimum[2]))
    pieces = []
    for mesh in a:
        base = Mesh(mesh.name).add(mesh, tr)
        v = np.frombuffer(base.v, "f").reshape(-1, 10)[:, 3:6]
        v /= np.maximum(1.0e-7, np.linalg.norm(v, axis=1, keepdims=True))
        pieces.append(base)
    gilt_occlusion(pieces)
    cx, cy, cz = tr[:3, 3]
    W, H = (267.0 * sx, 421.0 * sz) if kind == "殿" else (275.0 * sx, 283.0 * sz)
    return pieces, (W, H, cx, cz, sy)


def mount_qinian(pose):
    # 匾心保留素面，只制作木框与透雕。
    parts, (w, h, x, z, ds) = frame()
    life = multi([61.92, 105.7], 0.84, 0.0, 0, -0.219, stop=[66, 125])
    for v in parts:
        obj(v, pose, **life)
    board = Mesh("华带匾 · 祈年殿")
    board.box((x, 0.026, z), (w, 0.136, h), PLAQUE, 0.009)
    fixture = Mesh("祈年殿 · 匾背托木")
    for sx in [-1, 1]:
        fixture.box((0.728 * sx, 0.137, z + 0.106), (0.145, 0.159, 2.751), VER, 0.016)
        for sz in [-1, 1]:
            fixture.box(
                (0.728 * sx, 1.147, z + 0.202 + 0.973 * sz), (0.105, 2.166, 0.123), INDIGO, 0.012
            )
            fixture.box((0.728 * sx, 0.203, z + 0.202 + 0.973 * sz), (0.196, 0.091, 0.207), CAV, 0.024)
    obj(fixture, pose, **life)
    obj(board, pose, **life)
