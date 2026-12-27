"""龙凤明镜细刀稿。宽度沿各条中线量取，错鳞顺着脊线收紧，翎羽另作两面。
线条的绝对位置从校正后的 1080 格正仰稿取，宽度、刀深和遮住的部位为造型推演。
"""
from chisel import curve, pathxy, CubicSpline, np, cos, sin, pi


def axis(points, widths):
    P = curve(np.c_[pathxy(points), widths], step=0.85)
    s = np.r_[0, np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1).cumsum()]
    spline = CubicSpline(s / s[-1], P)

    def F(t, v=0.0):
        a = spline(t)
        T = spline(t, 1)[:2]
        T /= np.linalg.norm(T)
        return a[:2] + a[2] * v * np.array([-T[1], T[0]])

    return spline, F


def clouds(d, x, y, rx, ry, a, hand, tail, hi):
    # 外瓣随位置有偏压和大、小转势。将如意尖做得略厚，卷心保留独立的平地。
    seed = sin(x * 0.793 + y * 0.105)
    angle = a + 0.074 * seed

    def warp(q):
        X, Y = q[:, 0] * rx * hand, q[:, 1] * ry
        return np.c_[x + X * cos(angle) - Y * sin(angle), y + X * sin(angle) + Y * cos(angle)]

    z = hi * (1.12 + seed * 0.086)
    R = min(rx, ry)
    if tail is not None:
        p = pathxy([(x, y), *tail])
        w = np.linspace(0.57, 0.138, len(p)) ** 0.91 * R
        d.pen(p, w, 3.9, z * 0.798, tone=-0.046)
        _, f = axis(p, w)
        for sign in [-1, 1]:
            d.pen(
                [f(t, sign * 0.62) for t in (0.15, 0.457, 0.811, 0.989)],
                [0.41, 2.7, 1.56, 0.22],
                z * 0.566,
                z * 0.909,
                tone=0.06,
            )
        d.pen(
            [f(t, 0.061) for t in (0.12, 0.326, 0.529, 0.728, 0.932, 1.0)],
            [0.56, 1.953, 2.82, 2.14, 1.36, 0.35],
            z * 0.62,
            z * 0.985,
            tone=0.034,
        )
    t = np.linspace(0, 2 * pi, 80, endpoint=False)
    r = (
        1.0
        + 0.063 * np.sin(5 * t + a * 2.14)
        + 0.045 * np.cos(3 * t + seed * 1.56)
        + 0.022 * np.sin(7 * t + seed * 3.8)
    )
    outline = warp(np.c_[r * np.cos(t), r * np.sin(t)])
    d.relief(outline, 4, z * 0.879, r=R * 0.576, smooth=False, tone=-0.046)
    t = np.linspace(-0.76, pi * 3.594, 47)
    r = 0.85 - 0.06 * t + 0.0093 * np.sin(t * 5 + seed)
    q = warp(np.c_[r * np.sin(t) + 0.055 + 0.056 * seed, r * np.cos(t) - 0.039])
    width = R * (0.137 + 0.024 * np.cos(t * 1.827 + seed))
    width[:3] *= [0.11, 0.58, 0.862]
    d.pen(q, width, z * 0.61, z * 1.027, tone=0.049)
    v = warp(np.c_[(r - 0.161) * np.sin(t) + 0.055 + 0.056 * seed, (r - 0.161) * np.cos(t) - 0.039])
    d.incise(v[4:-4], R * 0.039, 1.84, 0.074)
    C = warp(np.array([[0.02 + seed * 0.046, -0.084]]))[0]
    d.drop(*C, rx * 0.226, ry * 0.19, z * 0.614, z * 1.13, angle, tone=0.059)
    for i in range(3):
        a0 = i * 2.094 + seed
        a = np.array([a0 - 0.51, a0 - 0.204, a0 + 0.179, a0 + 0.387])
        d.pen(
            warp(np.c_[np.cos(a), np.sin(a)] * np.array([0.83, 0.988, 0.994, 0.82])[:, None]),
            [0.51, R * 0.093, R * 0.11, 0.42],
            z * 0.47,
            z * 0.855,
            tone=0.048,
        )


def coat(d, pts, widths, n, m, phase=0, lo=-0.84, hi=0.84, depth=1.0):
    # 弧线在脊背和腹侧作非等距分配。左右两尖与下一排鳞片咬合，不让鳞缘变成一串独立凸粒。
    L, F = axis(pts, widths)
    for i in range(n):
        for j in range(m):
            f = (j + 0.5) / m
            u = (i + 0.281 + ((j + phase) % 2) * 0.493) / n
            if u > 0.997:
                continue
            seed = sin(i * 13.858 + j * 4.537 + phase)
            u += (0.063 * seed + sin(j * 0.53 + u * 3.328) * 0.136) / n
            if u > 0.997:
                continue
            v = lo + (hi - lo) * (f + 0.04 * sin((f - 0.5) * 2.0 * pi))
            ds = (hi - lo) / m * (1.0 + 0.25 * cos((f - 0.5) * pi * 2))
            w = L(u)[2] * ds
            strength = depth * (0.868 + 0.109 * cos(j * 1.172 + i * 0.285)) * (0.987 - 0.22 * abs(v))
            r = min(2.51, max(1.04, w * 0.142))
            # 两旁减薄，略略收尖。
            def line(steps):
                return [
                    F(u + (x - 0.235 + 0.029 * seed) / n, v + (y + 0.036 * seed * x) * ds)
                    for x, y in steps
                ]

            p = line(
                [
                    (-0.21, -0.615),
                    (0.167, -0.53),
                    (0.47, -0.384),
                    (0.716, 0.037),
                    (0.457, 0.407),
                    (0.069, 0.556),
                    (-0.204, 0.608),
                ]
            )
            d.incise(
                p,
                [0.22, r * 0.62, r * 0.943, r * 1.061, r, r * 0.631, 0.21],
                2.49 * strength,
                0.092 * strength,
            )
            p = line([(-0.13, -0.531), (0.23, -0.37), (0.511, 0.014), (0.231, 0.375), (-0.16, 0.538)])
            d.line(p, [0.17, r, r * 1.34, r, 0.23], 1.83 * strength, 0.032)
            if (i + j) % 4 != 1 and w > 8.0:
                d.line(
                    line([(-0.298, 0.019), (-0.085, -0.151), (0.08, -0.124), (0.214, 0.048)]),
                    [0.31, r * 0.522, r * 0.571, 0.23],
                    1.336 * strength,
                    0.031,
                )
            if w > 12.0 and (i + j * 3) % 5 != 2:
                d.incise(
                    line([(0.394, -0.286), (0.48, -0.053), (0.241, 0.27)]),
                    [0.16, 0.663, 0.23],
                    0.663 * strength,
                    0.021,
                )


def tail_feathers(d, p, w, j):
    # 凤尾每干随形分出数根小羽，小羽尖端倒转。邻羽错开，避免同一刀样平移。
    _, F = axis(p, w)
    number = [4, 5, 9, 8, 7, 5, 4][j]
    for i in range(number):
        t = (i + 0.4) / number * 0.812 + 0.142
        sign = 1 if j == 0 else -1
        if (i + j) % 5 == 3:
            sign = -sign
        w0 = (1.0 + 0.188 * sin(3.17 * i + j)) * [0.92, 1.0, 1.05, 1.048, 1.13, 0.789, 0.812][j]
        s = 0.86 / number
        points = [
            F(t - 0.586 * s, 0.051 * sign),
            F(t - 0.197 * s, sign * w0 * 0.999),
            F(t + 0.152 * s, sign * w0 * 1.41),
            F(t + 0.531 * s, sign * w0 * 1.395),
            F(t + 0.697 * s, sign * 0.967),
        ]
        n = 6.87 + 1.267 * cos(t * 13.51 + 6.47 * j)
        d.pen(
            points,
            [n * 0.645, n * 1.04, n * 0.804, n * 0.583, 0.512],
            9.76,
            23.57 + j * 0.791,
            tone=-0.019,
        )
        d.pen(points[1:], [0.33, n * 0.483, n * 0.247, 0.416], 19.9, 26.3 + j * 0.683, tone=0.054)
        d.incise(
            [
                F(t - 0.157 * s, sign * 0.304),
                F(t + 0.174 * s, sign * 0.865),
                F(t + 0.374 * s, sign * 0.937),
            ],
            [0.29, 1.361, 0.18],
            1.762,
            0.062,
        )
    for sign in [-1, 1]:
        d.incise(
            [F(t, sign * (0.273 + 0.083 * sin(t * 10 + j))) for t in np.linspace(0.079, 0.935, 21)],
            np.linspace(1.41, 0.568, 21),
            1.732,
            0.053,
        )


def wing(d, p, side, j):
    _, F = axis(p, [11.0, 11.0, 8.7, 1.4])
    # 切开外羽叉口，羽管向外收小。翼尖与次级飞羽保持厚薄差。
    s = -1 if side else 1
    if j in (0, 2, 5, 8, 11, 14):
        pts = [F(k, 0.21 * s) for k in (0.18, 0.393, 0.681, 0.863, 0.987)]
        d.incise(pts, [0.53, 2.1, 2.36, 1.65, 0.42], 2.74, 0.087)
        edge = [F(k, 0.468 * s) for k in (0.216, 0.428, 0.647, 0.837, 0.97)]
        d.line(edge, [0.28, 1.86, 2.16, 1.49, 0.317], 1.762, 0.036)
    if j % 2 == 0:
        for i in range(7):
            t = 0.239 + i * 0.096 + 0.02 * sin(j + i)
            length = 0.045 + 0.018 * sin(i * 3.191 + j)
            d.incise(
                [F(t, 0.033), F(t + 0.517 * length, 0.369 * s), F(t + length, 0.673 * s)],
                [0.302, 0.836, 0.13],
                0.949,
                0.057,
            )
    if j in (0, 1, 4, 8):
        d.drop(*F(0.862, -0.202 * s), 4.89, 2.07, 31, 39.4, 0.716 if side == 0 else -0.692, tone=-0.076)


def shoulder(d):
    d.pen("319 801 359 787 390 766 427 726 471 690", [37, 34, 28, 28, 17], 18, 51)
    d.pen("265 745 232 723 186 702 111 669", [32, 33, 21, 9], 24, 46)
    for sgn in [-1, 1]:
        for j in range(6):
            x = (309 if sgn < 0 else 362) + sgn * (j * 16.52)
            y = 785 - j * 13.6
            for i in range(3):
                p = [
                    (x + 3 * sgn, y + 11 * i),
                    (x + sgn * 16, y - 4 + 13 * i),
                    (x + sgn * 27, y - 22 + 17 * i),
                ]
                d.pen(p, [8.55, 10.0 - 0.45 * j, 1.26], 31.0, 52.66 - j * 0.716, tone=0.009)
                d.pen(p, [0.41, 1.892, 0.32], 47 - j * 0.683, 54.36 - j * 0.71, tone=0.036)


def neck(d):
    for j in range(7):
        dx = j - 3
        p = [
            (380 + 6.4 * dx, 618 - 2.7 * dx),
            (365 + 8.4 * dx, 645),
            (338 + 9 * dx, 675),
            (313 + 9.77 * dx, 716 + 4 * sin(j)),
            (322 + 10.1 * dx, 759 - 6.2 * abs(dx)),
        ]
        d.incise(p, [0.387, 1.75, 2.01, 1.919, 0.283], 2.34, 0.087)
        d.line([(x + 3.9, y + 0.617) for x, y in p], [0.327, 1.072, 2.514, 1.812, 0.32], 1.89, 0.048)
    for k in (1, -1):
        for i in range(4):
            x = 386 + k * (22 + i * 3.1)
            y = 587 + i * 12.7
            p = [(x, y), (x + 12 * k, y + 5.4), (x + 26 * k, y + 0.36), (x + 39 * k, y + 2.8)]
            d.pen(p, [6.3, 5, 3, 0.67], 33, 51.2 + 2.1 * i, tone=0.027)
            d.pen(p, [1.76, 1.56, 1.31, 0.47], 45.0, 53.0 + 1.87 * i, tone=0.08)


def whisker(d):
    # 交叉处一根上挑、一根下落，龙口两端不完全对称。
    for p, width in [
        (
            "443 365 413 367 369 338 337 332 295 357 297 381 331 380 346 368",
            [3.1, 3.83, 3.6, 2.857, 2.38, 1.875, 1.65, 0.43],
        ),
        (
            "533 382 561 378 593 346 635 326 676 336 695 358 688 375 669 377",
            [3.192, 3.751, 2.67, 2.61, 2.241, 2.06, 1.61, 0.42],
        ),
        ("430 396 405 416 385 422 354 415 342 397 350 393", [4.887, 4.122, 3.515, 3.088, 2.44, 0.318]),
        ("543 402 586 419 610 410 627 392 620 374", [4.393, 4.626, 3.452, 2.813, 0.412]),
    ]:
        d.pen(p, width, 61, 81.367, tone=0.021)
    for j in range(5):
        for sgn in [-1, 1]:
            x = 489 + sgn * (10.2 + j * 8.3)
            points = [
                (x + sgn * 5, 421.36),
                (x + sgn * 11.43, 436),
                (x + sgn * 2.41, 455 - j * 4.0),
                (x + sgn * (7 + j * 3.32), 474 - j * 6.0),
            ]
            d.pen(points, [2.539, 3.886, 2.467, 0.336], 60.134, 80.632 + 2.171 * cos(j), tone=0.037)


def eyes(d, x, y, s):
    # 眼裂向鬓脚一侧收尖。内眦厚，眼白收在眼睑下。
    d.drop(x + 2 * s, y + 1.88, 28, 19, 70, 89, -0.337 * s)
    p = [
        (x - 19 * s, y + 3),
        (x - 6 * s, y - 7),
        (x + 6 * s, y - 9.5),
        (x + 19 * s, y - 11),
        (x + 12 * s, y + 4.7),
        (x - 2 * s, y + 10),
        (x - 19 * s, y + 3),
    ]
    d.incise(p, [1.79, 3.57, 3.99, 1.853, 3.235, 3.043, 1.91], 6.12, 0.261)
    d.drop(x - 3 * s, y + 1.74, 9.3, 8.86, 84, 92, -0.267 * s, tone=-0.17)
    d.drop(x - 5 * s, y + 3.36, 4.95, 5.92, 88, 94, -0.113 * s, tone=-0.379)
    d.drop(x - 7 * s, y + 1.47, 1.12, 1.57, 94, 95, tone=0.107)
    d.pen(
        [
            (x - 18 * s, y + 5),
            (x + 1 * s, y + 15),
            (x + 15 * s, y + 8),
            (x + 25 * s, y - 6),
            (x + 39 * s, y - 9),
        ],
        [1.17, 4.8, 3.17, 2.97, 0.61],
        79,
        92,
        tone=0.03,
    )
    for j in range(4):
        p = [
            (x + s * (4 + j * 6.6), y - 20 + j),
            (x + s * (9 + j * 7.1), y - 29 + j),
            (x + s * (17 + j * 6), y - 36 - j * 2),
            (x + s * (18.42 + j * 6.632), y - 46 - j * 1.625),
        ]
        d.pen(p, [6, 6.3, 4.57, 0.58], 61, 76.8 + j * 0.844)
        d.pen(p, [0.76, 1.78, 1.3, 0.211], 75, 78 + j * 0.98, tone=0.031)


def horn(d):
    for p, w in [
        ("454 293 431 226 417 164 410 125", [14, 22.7, 17, 6.52]),
        ("526 297 544 239 574 201 608 188", [16, 19, 15, 4.3]),
    ]:
        _, F = axis(p, w)
        for t in [0.164, 0.271, 0.428, 0.566]:
            d.incise(
                [F(t - 0.039, -0.7), F(t, -0.083), F(t - 0.037, 0.76)],
                [0.28, 1.712, 0.39],
                1.916,
                0.075,
            )
            d.line(
                [F(t - 0.059, -0.651), F(t - 0.019, 0.047), F(t - 0.052, 0.756)],
                [0.22, 2.21, 0.227],
                1.388,
                0.063,
            )
        for k in [-1, 1]:
            d.line(
                [F(t, 0.531 * k) for t in [0.221, 0.333, 0.489, 0.698, 0.819, 0.941]],
                [0.21, 1.328, 1.37, 1.57, 0.89, 0.19],
                0.832,
                0.037,
            )
    for i, s in enumerate([-1, 1]):
        for j in range(6):
            x = 487 + s * (50 + j * 4.14)
            p = [
                (x, 324 + j * 4),
                (x + s * (26.6 + j * 0.78), 310 + j * 4.4),
                (x + s * (29 + j * 1.8), 276 + j * 6.5),
                (x + s * (37 + j * 2.4), 261 + j * 9.2),
            ]
            d.pen(p, [3.641, 5.69, 3.98, 0.481], 41, 64.36 - j * 0.413)
            d.pen(p, [1.716, 1.66, 1.531, 0.344], 59, 66.34 - j * 0.543, tone=0.019)


def back(d):
    # 宽背至尾梢另起一条细分鳍。留出腹下光面，足爪压在鳞面上。
    for pts, w, n, side in [
        ("591 161 661 203 706 249 730 291", [12, 15, 15, 9], 13, -1),
        (
            "759 524 841 567 882 628 889 711 858 778 787 826 702 855",
            [15, 16, 15, 18, 13, 14, 9],
            31,
            -1,
        ),
        ("676 887 666 951 649 991 615 1026 543 1046", [15, 13, 9, 9, 4], 16, -1),
    ]:
        _, F = axis(pts, w)
        for i in range(n):
            t = (i + 0.251) / n
            h = 1.331 + 0.329 * sin(i * 4.91)
            p = [
                F(t, -0.41 * side),
                F(t + 0.213 / n, 0.69 * side),
                F(t + 0.94 / n, side * h),
                F(t + 1.39 / n, side * h * 0.91),
            ]
            d.pen(p, [7.121, 7.587, 4.513, 0.417], 16.0, 36.0 + 2.139 * sin(i * 2.31))
            d.pen(p, [1.57, 2.202, 1.9, 0.462], 31, 38.61 + 2.0 * sin(i * 2.31), tone=0.052)
        d.pen([F(t, 0.443 * side) for t in np.linspace(0.031, 0.954, 22)], 2.506, 33, 39.1, tone=0.077)


def belly(d):
    # 两颊下方体积渐厚，腹甲围绕躯体逐行改变角度。
    coat(
        d,
        "502 197 563 181 622 209 679 250 697 290 671 347 636 376",
        [34, 42, 44, 41, 39, 39, 27],
        18,
        6,
        1,
        -0.868,
        0.691,
        0.881,
    )
    coat(
        d,
        "632 379 608 416 614 450 645 485 697 508 764 541",
        [35, 42, 44, 44, 52, 51],
        14,
        6,
        0,
        -0.817,
        0.513,
        0.824,
    )
    coat(
        d,
        "766 544 831 596 850 665 844 717 803 773 731 807 667 839",
        [54, 53, 54, 52, 49, 47, 34],
        21,
        6,
        1,
        -0.869,
        0.811,
        0.942,
    )
    coat(
        d,
        "660 842 636 907 619 971 578 1007 521 1019",
        [34, 30, 28, 21, 14],
        14,
        5,
        1,
        -0.791,
        0.794,
        0.884,
    )
    for p, w in [
        ("490 444 506 487 565 539 610 565 714 585", [1.6, 2.32, 2.19, 1.94, 0.443]),
        ("721 587 777 610 804 658 794 727 743 774 680 800", [0.658, 2.216, 2.66, 2.42, 1.41, 0.376]),
    ]:
        d.incise(p, w, 1.94, 0.071)
        d.line(pathxy(p) + np.asarray([2.0, -3.0]), np.array(w) * 0.814, 1.476, 0.059)
    for j in range(7):
        y = 483 + j * 11.1
        p = [(535 + j * 8, y - 8), (578 + j * 8.53, y + 3), (603 + j * 7.98, y - 4.99)]
        d.line(p, [0.28, 1.418, 0.4], 1.128, 0.017)
    for k, (x, y) in enumerate([(415, 882), (475, 807), (513, 810), (566, 857), (594, 902)]):
        d.pen(
            [(479, 927), ((x + 484) * 0.5 - 5, (y + 945) * 0.5), (x, y)],
            [6.87, 6.84, 0.51],
            24,
            39.07,
            tone=0.041,
        )


def talons(d):
    for x, y, tilt in [(306, 366, 0.46), (923, 468, 0.167), (671, 718, -0.154), (764, 899, -0.574)]:
        for i in range(-2, 3):
            v = (i + 2) * 0.214 + 0.12
            r = 10.4 + 4.394 * cos(i * 1.917)
            a = 0.713 * i + tilt
            T = np.array([cos(a), sin(a)])
            N = np.array([-T[1], T[0]])
            A = np.array([x, y]) + T * r
            d.incise(
                [A - 6.8 * N - 3.4 * T, A, A + 7.4 * N - 3.8 * T], [0.32, 1.48, 0.27], 1.758, 0.087
            )
            d.line(
                [A - 6.57 * N - 5.61 * T, A - 3.91 * T, A + 6.86 * N - 5.43 * T],
                [0.18, 1.625, 0.344],
                1.767,
                0.061,
            )
    for p, w in [
        ("325 391 338 405 364 424", [17, 20, 25]),
        ("882 456 901 460 914 470", [14, 17, 13]),
        ("730 862 778 843 822 835", [15, 16, 14]),
        ("649 750 639 733 671 718", [14, 10, 14]),
    ]:
        coat(d, p, w, 4, 2, 1, -0.807, 0.722, 0.621)


def ground_relief(h, scale):
    """修圆刀脚，细处让手工髹饰的起伏改变法线。只对贴金层做，不把影像颜色混入雕深。"""
    import cv2

    rng = np.random.default_rng(1217)

    def wave(period):
        a, b = h.shape
        texture = rng.standard_normal(
            (round(a / (period * scale)), round(b / (period * scale)))
        ).astype("f")
        return cv2.resize(texture, (b, a), interpolation=cv2.INTER_CUBIC)

    yy, xx = np.mgrid[: h.shape[0], : h.shape[1]].astype("f")
    # 亚像素的棱角变化在同一坐标上重复生效，不随时间变动。
    d = cv2.remap(
        h,
        xx + scale * (0.098 * wave(3.9) + 0.227 * wave(12.6)),
        yy + scale * (0.098 * wave(3.4) + 0.257 * wave(12.0)),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return np.maximum(
        0.0, d + 0.196 * wave(10.83) + 0.073 * wave(3.83) + 0.022 * wave(1.85) + 0.282 * wave(34.3)
    )


def shadow_sample(h, out, scale=2, sz=1024):
    """依据雕版高度沿三个面光源的方向求各点的可见比例，供 Metal 殿内摄影使用。
    标记层只编码阴影，与彩画页分离。雕深改变后随 longfeng.py 一起重建。
    """
    import cv2

    xx = (np.arange(sz, dtype="f") + 0.5) * (2 / sz) - 1
    x, y = np.meshgrid(xx, xx)
    f = cv2.remap(
        h,
        scale * (514.0 + 520.0 * x),
        scale * (570.0 + 508.0 * y),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    r = x * x + y * y
    # 以面板实际宽度为分母，离板法向高度换为格距。
    height = np.where(r > 1.0, -640, (0.69 * f / 520 + 0.017 * (1 - r)) * (sz * 0.5 / 0.898)).astype(
        "f"
    )

    def visible(px, py, pz, spread):
        angle = np.arctan2(-py, -px)
        elev = -pz / np.hypot(px, py)
        pic = np.zeros_like(height)
        for i in range(8):
            az = angle + spread * (i - 3.5) / 3.5
            co, si = np.cos(az), np.sin(az)
            slope = np.zeros_like(height)
            for step in (
                1.41,
                2.07,
                3.01,
                4.54,
                6,
                8.0,
                10.3,
                13.14,
                17.7,
                22.8,
                29.2,
                36.1,
                44.0,
                54.2,
                66.0,
                81.0,
                99.0,
                121.0,
                149.0,
                177.0,
                223.0,
                287.0,
            ):
                if step > 125 and elev > 0.88:
                    break
                mat = np.array([[1, 0, co * step], [0, 1, si * step]], np.float32)
                hh = cv2.warpAffine(
                    height,
                    mat,
                    (sz, sz),
                    flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                    borderValue=-640,
                )
                np.maximum(slope, (hh - height - 0.81) / step, out=slope)
            u = np.clip(0.5 + (elev - slope) / (2 * spread * (1.0 + elev * elev)), 0, 1)
            pic += u * u * (3 - 2 * u)
        return cv2.GaussianBlur(pic * 0.125, (5, 5), 0.792)

    rgb = np.stack(
        [
            visible(-0.48, 0.53, -0.796, 0.25),
            visible(0.794, -0.344, -0.417, 0.208),
            visible(0.052, 0.972, -0.151, 0.172),
        ],
        axis=2,
    )
    result = np.empty((sz, sz, 4), np.uint8)
    result[:, :, :3] = np.rint(np.clip(1.055 * np.power(rgb, 1 / 2.4) - 0.055, 0, 1) * 255).astype(
        np.uint8
    )
    result[:, :, 3] = 255
    out.write_bytes(result[::-1].tobytes())
