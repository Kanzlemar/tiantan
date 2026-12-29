"""I017 I024 案衣的几何纹、足下金属包角，以及前排器物的轮廓。"""
from kit import *

CHEST = 213
HILITE = 214
BR = 215
AZURE = 216
SILK = 220
THREAD = 221
PATINA = 222


def fabric(w, h):
    q = Mesh("深蓝案衣 · 金线团纹")

    def pt(s, t, offset=0):
        return V(w * s, -0.007 * sin(s * 49) - 0.003 * cos(91 * s) - 0.002 * t + offset, h * t)

    cols = 84
    for j in range(cols):
        a = j / cols - 0.5
        b = (j + 1) / cols - 0.5
        q.face([pt(a, 0), pt(b, 0), pt(b, 1), pt(a, 1)], SILK, [(a, 0), (b, 0), (b, h), (a, h)])
    for t in [0.022, 0.702, 0.765, 0.942, 0.984]:
        q.tube(
            [pt(s, t, -0.003) for s in np.linspace(-0.5, 0.5, 70)],
            0.0032 if t < 0.8 else 0.0046,
            THREAD,
            6,
        )
    for i in range(2):
        count = max(2, round(w / 0.239))
        for j in range(count):
            x = (j + 0.5) / count - 0.5
            for g in range(2):
                t = 0.85 if i else (0.219 if g else 0.551)
                if g and i:
                    continue
                r = 0.048 if i else 0.072
                for k in (-1, 1):
                    curve = [
                        pt(
                            x + (0.021 / w if i else 0.045 / w) * cos(u) * k,
                            t + 0.012 * sin(6 * u) + r / h * sin(u) * 0.871,
                            -0.0047,
                        )
                        for u in np.linspace(-pi * 0.55, pi * 0.55, 17)
                    ]
                    q.tube(curve, 0.00386, THREAD, 6)
                for k in range(6):
                    t0 = pi * k / 3
                    q.tube(
                        [
                            pt(
                                x + (0.012 + 0.026 * a) * cos(t0 + 0.65 * a) / w,
                                t + (0.018 + 0.031 * a) * sin(t0 + 0.65 * a) / h,
                                -0.0057,
                            )
                            for a in np.linspace(0.04, 0.92, 6)
                        ],
                        0.00335,
                        THREAD,
                        5,
                    )
                q.ball(pt(x, t, -0.005), (0.0129, 0.003, 0.016), THREAD, 9, 5)
            if i:
                a = x + 0.106 / w
                q.tube(
                    [
                        pt(a, 0.767, -0.004),
                        pt(a + 0.025 / w, 0.851, -0.004),
                        pt(a, 0.943, -0.004),
                        pt(a - 0.024 / w, 0.851, -0.004),
                        pt(a, 0.767, -0.004),
                    ],
                    0.0031,
                    THREAD,
                    6,
                )
    return q


def stand():
    q = Mesh("前列三足几 · 足与托唇")
    for i, a in seq(3, 0.25):
        pts = [
            pol(r, a, z)
            for r, z in (
                (0.177, 0.009),
                (0.154, 0.016),
                (0.153, 0.066),
                (0.168, 0.097),
                (0.147, 0.14),
                (0.124, 0.178),
                (0.15, 0.192),
            )
        ]
        q.tube(knots(pts, 28), [0.022 - 0.006 * sin(j * 0.21) for j in range(28)], PATINA, 8)
        q.ball(pol(0.17, a, 0.021), (0.037, 0.031, 0.016), PATINA, 9, 5)
    q.lathe(
        (0, 0, 0),
        [
            (0.0, 0.143),
            (0.143, 0.143),
            (0.159, 0.167),
            (0.148, 0.189),
            (0.18, 0.197),
            (0.184, 0.216),
            (0.0, 0.223),
        ],
        PATINA,
        32,
    )
    q.torus((0, 0, 0.187), 0.154, 0.005, BR, 32, 6)
    return q


def front():
    q = Mesh("香炉与成对立器 · 轮廓研究")
    for j in [-1, 0, 1]:
        x = j * 0.506
        base = T(x, 0, 0)
        q.add(stand(), base)
        if j == 0:
            q.lathe(
                (x, 0, 0.222),
                [
                    (0, 0),
                    (0.083, 0.01),
                    (0.109, 0.067),
                    (0.148, 0.111),
                    (0.154, 0.175),
                    (0.13, 0.228),
                    (0.069, 0.245),
                    (0.072, 0.283),
                    (0.108, 0.316),
                    (0.105, 0.326),
                    (0.065, 0.318),
                    (0.056, 0.27),
                ],
                BR,
                42,
                smoothp=True,
            )
            for i, a in seq(3, 0.5):
                q.rod(pol(0.109, a, 0.223), pol(0.096, a, 0.317), 0.015, BR, 10, 0.022)
            for u in [-1, 1]:
                q.tube(
                    [
                        (u * 0.12, 0, 0.379),
                        (u * 0.194, 0, 0.415),
                        (u * 0.221, 0, 0.519),
                        (u * 0.191, 0, 0.546),
                        (u * 0.089, 0, 0.483),
                    ],
                    0.016,
                    BR,
                    9,
                )
            for i in [-2, -1, 0, 1, 2]:
                top = (i * 0.046, 0.016 * cos(i * 4), 0.823 - 0.019 * abs(i))
                q.rod((i * 0.018, 0, 0.509), top, 0.0067, HILITE, 7)
                q.ball(top, (0.011, 0.011, 0.023), THREAD, 9, 6)
        else:
            q.lathe(
                (x, 0, 0.221),
                [
                    (0, 0),
                    (0.11, 0),
                    (0.12, 0.041),
                    (0.096, 0.059),
                    (0.07, 0.115),
                    (0.126, 0.163),
                    (0.103, 0.195),
                    (0.084, 0.202),
                    (0.085, 0.501),
                    (0.09, 0.519),
                    (0.051, 0.55),
                    (0.017, 0.589),
                    (0, 0.592),
                ],
                BR,
                32,
                smoothp=True,
            )
            for i, a in seq(12):
                p = V(x, 0, 0.428)
                q.rod(p + pol(0.085, a), p + pol(0.085, a, 0.311), 0.0051, THREAD, 6)
            for r, z in ((0.113, 0.266), (0.125, 0.372), (0.092, 0.419), (0.094, 0.722)):
                q.torus((x, 0, z), r, 0.0042, THREAD, 28, 6)
    return q


def foot(q, x):
    q.box((x, -0.232, 0.116), (0.184, 0.179, 0.212), BR, 0.0055)
    for h in [0.021, 0.209]:
        q.box((x, -0.232, h), (0.19, 0.185, 0.014), OLDGOLD, 0.0031)
    for a in [-1, 1]:
        q.box((x + a * 0.082, -0.321, 0.116), (0.018, 0.012, 0.2), OLDGOLD, 0.002)


def carved_stone(q, x):
    for i in range(5):
        y = 1.155 - (4.5 - i) * 0.284
        z = 0.167 * (i + 1)
        q.box((x, y, z * 0.5 + 0.006), (0.316, 0.30, z + 0.014), ST2, 0.005)
        q.box((x, y - 0.098, z + 0.006), (0.347, 0.129, 0.036), ST, 0.004)
        for s in [-1, 1]:
            q.tube(
                [
                    (x + 0.089 * s + 0.03 * s * cos(r), y - 0.153, z - 0.074 + 0.029 * sin(r))
                    for r in np.linspace(0.46, pi * 1.6, 12)
                ],
                0.0084,
                ST,
                6,
            )
        q.ball((x, y - 0.152, z - 0.082), (0.042, 0.011, 0.025), ST, 12, 6)


def cover(width, hi):
    q = Mesh("配位 · 深色织物")
    q.add(fabric(width, hi), T(0, -0.406, 0.01))
    for sign in (-1, 1):
        q.add(fabric(0.799, hi), T(sign * 0.5 * width, 0, 0.01) @ Rz(sign * pi / 2))
    return q
