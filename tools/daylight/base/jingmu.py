"""祈年殿井口内的彩画木构。横向尺度在 dome.interior 中统一缩放。
R 与 z 为据仰拍影像和既有梁架配准的建模值。12 组内檐贴饰不另计为落地柱或童柱。
参考《紫禁城》2009 年第 2 期图注 11—14、微天坛仰摄、CCTV4 正面及侧近景。
"""
from geom import *
from palette import *
from carvingmesh import mirror

# 天花连成一层，分里、中、外三圈。不要按放射斗栱的数量等分每圈。
GRID = 24
BRACKET = 36
LATTICE = ((2.607, 20.804), (2.156, 21.338), (1.706, 21.794), (1.292, 22.143))


def phases(t, d=0.4, h=0.4, first=37.2):
    return multi([first, t], d, h, stop=[66, 125])


def soffit(q, x0, x1, y0, y1, z, m, uu=(0, 1), vv=(0, 1), light=1.0):
    # 在构件下表面朝地上色，沿梁长画半幅。反向与换面只切换 UV。
    q.face(
        [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)],
        m,
        [(uu[0], vv[0]), (uu[0], vv[1]), (uu[1], vv[1]), (uu[1], vv[0])],
        light=light,
    )


def beam_colors(radius):
    """井口梁底、内外两面分开。原来的朝上皮层会被金线遮住，现与底面错开 4 毫米。"""
    for i, a in seq(4, 0.5):
        start = pol(radius, a, 14.468)
        end = pol(radius, a + pi / 2, 14.468)
        q = Mesh("井口梁 %d" % (i + 1))
        L = radius * sqrt(2.0) * 0.5
        q.beam(start, end, 0.632, 0.764, TEAL, 0.017)
        tr = arcpos(L, a + pi / 4, 14.468)
        core = Mesh()
        for s in [-1, 1]:
            mat0 = ZFENG if i % 2 == 0 else ZLONG
            p, qx = -s * (L - 0.425), 0.0
            b = Mesh()
            soffit(b, min(p, qx), max(p, qx), -0.307, 0.307, -0.386, mat0, (0, 1) if p < 0 else (1, 0))
            # 侧面的主纹与底面同向，箍头朝柱端。
            for e in [-1, 1]:
                y = e * 0.3198
                b.face(
                    [(p, y, -0.352), (qx, y, -0.352), (qx, y, 0.352), (p, y, 0.352)],
                    mat0,
                    [(0, 0), (1, 0), (1, 1), (0, 1)],
                )
            # 顶面为露木承压面，在构架合龙时可见。底部原有整条遮蔽彩画的铜棱缩回边角。
            core.add(b)
        for y in [-0.313, 0.313]:
            for z, col, r in [(-0.379, ZGOLD, 0.009), (-0.362, ZWHITE, 0.007), (0.373, ZGOLD, 0.011)]:
                core.rod((-L + 0.241, y, z), (L - 0.241, y, z), r, col, 8)
        for x0 in [-L + 0.57, L - 0.57]:
            for y in [-0.312, 0.312]:
                core.box((x0, y, 0), (0.041, 0.029, 0.759), ZBLUEG, 0.004)
            core.box((x0, 0, -0.382), (0.041, 0.64, 0.024), ZGOLD, 0.005)
        q.add(core, tr)
        obj(q, group="祈年殿 · 四根井口梁", **phases(78.266 + 0.075 * i, 0.316, 0.84, 35.81 + 0.043 * i))


def arcskin(q, ri, ro, zi, zo, m, angle=tau, center=0.0, n=36, segments=4, light=1.0):
    for i in range(n):
        a = center + angle * (i / n - 0.5)
        b = center + angle * ((i + 1) / n - 0.5)
        for k in range(segments):
            l = lin(a, b, k / segments)
            r = lin(a, b, (k + 1) / segments)
            u = k / segments
            v = (k + 1) / segments
            q.face(
                [pol(ro, r, zo), pol(ro, l, zo), pol(ri, l, zi), pol(ri, r, zi)],
                m,
                [(v, 0), (u, 0), (u, 1), (v, 1)],
                light=light,
            )


def ring(q, r, z, thick, depth, c, edge=0.006):
    q.ring((0, 0, z), r, r + thick, depth, c, 180, bev=min(edge, min(thick, depth) * 0.412))


def sweep(q, z, r, b, c, n=180):
    q.torus((0, 0, z), r, b, c, n, 7)


def soffit_arch(radius):
    # 现有上架的弧梁还承担童柱。井口内侧为下收的挂檐，斜向项接四根龙井柱。
    q = Mesh("井口内衬 · 分瓣彩枋")
    ring(q, 3.733, 15.403, 2.046, 0.177, ZWOOD)
    arcskin(q, 3.66, 5.69, 15.351, 15.124, ZBARS[0], n=12, segments=14, center=pi / 12)
    for j, a in seq(12):
        # 正中交替画双凤、双龙，长柱附近以竖向彩枋接入，弧线跨过井口。
        for s in [-1, 1]:
            for k in range(9):
                a0 = a + s * (k / 9.0) * pi / 12
                a1 = a + s * ((k + 1) / 9.0) * pi / 12
                u = 1 - k / 9
                v = 1 - (k + 1) / 9
                pts = [
                    pol(4.672, a1, 15.216),
                    pol(4.672, a0, 15.216),
                    pol(3.641, a0, 15.342),
                    pol(3.641, a1, 15.342),
                ]
                if s == -1:
                    pts = pts[::-1]
                uv = [(v, 0), (u, 0), (u, 1), (v, 1)]
                q.face(pts, ZLONG if j % 2 else ZFENG, uv if s == 1 else uv[::-1])
    ring(q, 3.57, 15.269, 0.211, 0.234, ZRED)
    sweep(q, 15.26, 3.582, 0.012, ZGOLD)
    sweep(q, 15.26, 3.759, 0.012, ZGOLD)
    # 柱间的弧形彩画，多重退晕与一条朱色细枋分别建模。
    for j, a in seq(12):
        for k, (z, h) in enumerate([(15.459, 1.29), (16.978, 2.299)]):
            q.lathe(
                (0, 0, z), [(3.592, h), (3.592, 0)], ZBARS[(j + k) % 2], 19, a - pi / 12, a + pi / 12
            )
        for s in [-1, 1]:
            b = a + s * pi / 12
            tr = Rz(b)
            q.add(Mesh().box((3.846, 0.085, 17.273), (0.337, 0.227, 3.536), ZRED, 0.021), tr)
        for k, (z, r, d, c) in enumerate(
            [(15.49, 3.568, 0.147, ZRED), (16.673, 3.563, 0.33, ZRED), (16.973, 3.555, 0.032, ZGOLD)]
        ):
            q.ring((0, 0, z), r, 3.927, d, c, 18, a - pi / 12, a + pi / 12, bev=0.007)
            if k == 1:
                q.lathe(
                    (0, 0, z),
                    [(r - 0.003, 0.312), (r - 0.003, 0.012)],
                    HXRED,
                    18,
                    a - pi / 12,
                    a + pi / 12,
                )
    # 四角沿支承方向做彩绘衔接，外露梁底各有独立的贴画面。
    for i, a in seq(4, 0.5):
        b = Mesh()
        b.box((4.393, 0, 15.014), (2.442, 0.863, 0.522), ZDK, 0.013)
        b.box((4.38, 0, 14.774), (2.47, 0.884, 0.091), ZB, 0.01)
        soffit(b, 3.153, 5.576, -0.431, 0.431, 14.723, ZFENG if i % 2 else ZLONG)
        for y in [-0.432, 0.432]:
            b.box((4.38, y, 14.725), (2.47, 0.021, 0.034), ZWHITE, 0.004)
            b.box((4.38, y * 1.023, 14.762), (2.47, 0.017, 0.02), ZGOLD, 0.002)
        b.face(
            [
                (3.141, -0.43, 14.729),
                (3.141, 0.43, 14.729),
                (3.141, 0.43, 15.21),
                (3.141, -0.43, 15.21),
            ],
            ZBARS[i % 2],
        )
        q.add(b, Rz(a))
    ring(q, 3.569, 19.183, 0.449, 0.115, ZRED)
    sweep(q, 19.18, 3.573, 0.016, ZGOLD)
    obj(q, **phases(96.163, 0.378, -0.246))
    for i, a in seq(12, 0.5):
        # 贴墙的朱地流云沿径向有背木连入原支承。八处小托木，另四处与斜向彩枋对接。
        q = Mesh("井口内衬 · 朱地云纹 %02d" % (i + 1))
        foot = i % 3 != 1
        z = 15.358 if foot else 14.973
        r = 3.495
        q.box((4.441, 0, 17.16), (1.889, 0.341, 3.246), ZWOOD, 0.012)
        q.box((4.463, 0, 18.894), (1.934, 0.48, 0.267), ZRED, 0.014)
        q.cyl((r, 0, z), 0.287, 19.251 - z, ZRED, 52, bevel=0.009)
        q.lathe(
            (r, 0, 0),
            [(0.289, z + 0.033), (0.289, 18.83)],
            ZPOST,
            80,
            uv=(2.0, 2.839 if foot else 3.21),
        )
        for zz, c, t in [
            (z + 0.037, ZGOLD, 0.009),
            (z + 0.061, ZBLUEG, 0.022),
            (z + 0.102, ZB, 0.019),
            (18.773, ZWHITE, 0.013),
            (18.812, ZGOLD, 0.016),
            (18.842, ZBEAM, 0.023),
            (18.892, ZB, 0.019),
        ]:
            q.ring((r, 0, zz), 0.246, 0.302, t, c, 56)
        if foot:
            # 顺圆周伸出的扁托，月白边、石绿退晕、墨绿长槽。
            for z0, w, d, c in [
                (15.212, 0.374, 0.771, ZGOLD),
                (15.193, 0.351, 0.736, ZWHITE),
                (15.18, 0.294, 0.701, ZBLUEG),
                (15.166, 0.218, 0.651, ZJK),
                (15.151, 0.062, 0.485, ZDK),
            ]:
                q.box((r - 0.026, 0, z0), (w, d, 0.021), c, 0.006)
            q.box((r - 0.024, 0, 15.342), (0.402, 0.78, 0.263), ZBEAM, 0.031)
            # 托木两侧靠近墙面，金线沿底面收边。
            for sign in [-1, 1]:
                q.box((r - 0.024, sign * 0.386, 15.312), (0.379, 0.027, 0.197), ZDK, 0.009)
                q.box((r - 0.205, sign * 0.351, 15.301), (0.044, 0.034, 0.182), ZGOLD, 0.003)
                q.box((r - 0.22, sign * 0.307, 15.309), (0.019, 0.033, 0.207), ZWHITE, 0.003)
        else:
            for zz in [15.024, 18.037]:
                q.lathe((r, 0, zz), [(0.295, 0.006), (0.295, 0.467)], ZBARS[1], 56, uv=(2, 1))
                for dz, c in [(0, ZWHITE), (0.03, ZGOLD), (0.447, ZGOLD), (0.475, ZWHITE)]:
                    q.ring((r, 0, zz + dz), 0.254, 0.306, 0.019, c, 48)
        obj(q, Rz(a), **phases(96.336 + 0.012 * i, 0.318, -0.228))


def sweep_arm(q, r, z, l, h, d, kind=0):
    """卷杀栱。栱的左右外挑分片起弧，青底盖白边。悬出的小斗有肩部、斗腰和斗底。"""
    color = [ZB, ZBEAM, ZB][kind]
    for s in [-1, 1]:
        curve0 = [
            (0, 0.0),
            (0.14, 0.01),
            (0.21, 0.015),
            (0.239, 0.066),
            (0.278, 0.19),
            (0.33, 0.196),
            (0.364, 0.219),
            (0.404, 0.305),
            (0.421, 0.42),
            (0.458, 0.451),
            (0.473, 0.471),
            (0.496, 0.54),
            (0.5, 0.63),
        ]
        for j in range(len(curve0) - 1):
            l0, h0 = curve0[j]
            l1, h1 = curve0[j + 1]
            a0 = s * l * l0
            a1 = s * l * l1

            def X(sign, y, a):
                return (r + sign * d / 2, y, z + a * h)

            for sign in [-1, 1]:
                q.face(
                    [X(sign, a0, h0), X(sign, a1, h1), X(sign, a1, 1.0), X(sign, a0, 1.0)],
                    color,
                    light=0.899 if sign > 0 else 1.0,
                )
            for w, t, c in [(1, 0, ZWHITE), (0.781, -0.022, color)]:
                q.face([X(-w, a0, h0 + t), X(w, a0, h0 + t), X(w, a1, h1 + t), X(-w, a1, h1 + t)], c)
            q.face([X(-1, a0, 1.0), X(1, a0, 1.0), X(1, a1, 1.0), X(-1, a1, 1.0)], ZDK)
        q.face([X(-1, a1, h1), X(-1, a1, 1), X(1, a1, 1), X(1, a1, h1)], ZBEAM)
        # 昂底两边的金线压白粉。每跨各有一小斗。
        inner = [V(r - d / 2 - 0.001, s * l * w, z + h * k) for w, k in curve0]
        q.tube(inner, h * 0.037, ZGOLD, 6)
        half = min(l * 0.168, 0.122)
        y = s * l * 0.386
        for zz, deep, width, high, c in [
            (0.90, 0.80, 0.74, 0.253, ZBLUEG),
            (1.094, 1.0, 0.89, 0.129, ZWHITE),
            (1.21, 1.036, 1.0, 0.302, ZB if kind else ZBEAM),
            (1.51, 1.056, 1.074, 0.106, ZGOLD),
        ]:
            q.box(
                (r, y, z + h * (zz + high * 0.5)),
                (d * deep, width * half, high * h),
                c,
                min(0.004, h * 0.021),
            )


def tongue(q, a, b, z1, z2, width, depth, thick=True, kind=0):
    """由外向内平伸，斜口与分带半径独立。大昂下青绿阴槽，小昂在头部作白边双折。"""
    dx = a - b
    slope = (z2 - z1) / dx
    base = Mesh()
    color = ZBLUEG if thick else ZB
    side = ZBEAM if thick else ZD
    w = width
    hv = depth
    # a 是外端，对应 x=0，b 对应 x=-dx
    u = dx / cos(atan(slope))
    tr = T(a, 0, z1) @ Ry(atan(slope))
    # 斜面前沿起折：端头状如横置的浅人字。每层有实际厚度。
    def panel(length, wd, z, h, mat, off=0, fold=0.26):
        half = wd * 0.5
        cut = min(0.299 * length, fold * wd)
        pts = [(0.0, half), (0.0, -half), (-length + cut, -half), (-length, 0), (-length + cut, half)]
        for j, (x, y) in enumerate(pts):
            p, r = pts[(j + 1) % 5]
            base.face([(x + off, y, z), (p + off, r, z), (p + off, r, z + h), (x + off, y, z + h)], mat)
        for e in [0, h]:
            v = [(x + off, y, z + e) for x, y in pts]
            base.face(v if e == 0 else v[::-1], mat)

    panel(u, w, 0, hv, side)
    panel(u, w * 1.02, -0.056 * hv, 0.059 * hv, ZGOLD)
    panel(u - 0.006, w * 0.971, -0.087 * hv, 0.032 * hv, ZWHITE)
    panel(u - 0.022, w * (0.906 if thick else 0.722), -0.116 * hv, 0.031 * hv, color)
    if thick:
        # 头部各退一晕，深绿芯沿中线长收。
        panel(u - 0.055, w * 0.833, -0.15 * hv, 0.034 * hv, ZJK)
        panel(u - 0.083, w * 0.748, -0.176 * hv, 0.026 * hv, ZBLUEG)
        panel(u - 0.188, w * 0.193, -0.206 * hv, 0.031 * hv, ZDK, off=-0.054, fold=0.422)
    for j, trim in enumerate(
        ([0.062, 0.147] if not thick else [0.123, 0.206]) if kind == 3 or u < 0.39 else []
    ):
        tip = -u + min(trim, u * (0.281 if j == 0 else 0.459))
        B = min(w * 0.38, u * 0.102)
        for s in (-1, 1):
            a = V(tip, 0, -hv * 0.146)
            b = V(tip + B, s * w * 0.443, -hv * 0.146)
            if j == 0 or not thick or kind == 3:
                base.beam(a, b, hv * 0.062, hv * 0.051, ZGOLD, 0.001)
                base.beam(
                    a + V(0.006, 0, -0.004), b + V(0.006, 0, -0.004), hv * 0.064, hv * 0.048, ZWHITE
                )
    q.add(base, tr)


def outer_bracket(thick):
    q = Mesh("绿昂 · 三退金棱" if thick else "蓝昂 · 双白线")
    rows = [(3.481, 19.311), (3.196, 19.684), (2.93, 20.036), (2.666, 20.384)]
    for k, (r, z) in enumerate(rows):
        L = 2 * r * sin(pi / 36)
        # 卷拱在小斗后出头。间隔的红枋让出能从正下方看到的宽度。
        bb = Mesh()
        sweep_arm(bb, r, z, L * 0.498, 0.122, 0.092, 0)
        bb.box((r, 0, z + 0.028), (0.097, 0.073, 0.06), ZBEAM, 0.005)
        bb.box((r - 0.018, 0, z - 0.004), (0.073, 0.069, 0.016), ZJK, 0.003)
        for side in (-1, 1):
            for dz, h, w, c in [
                (0.004, 0.048, 0.071, ZBEAM),
                (0.043, 0.009, 0.077, ZWHITE),
                (0.055, 0.032, 0.088, ZB),
                (0.086, 0.009, 0.091, ZGOLD),
            ]:
                bb.box((r - 0.037, side * L * 0.188, z + dz), (0.084, w, h), c, 0.0015)
            bb.box((r - 0.071, side * L * 0.189, z + 0.032), (0.056, 0.063, 0.014), ZD, 0.002)
        for e in [-1.0, 1.0]:
            q.add(bb, Rz(e * pi / 72))
        q.box(
            (r, 0, z + 0.15), (0.113, 0.128 if thick else 0.096, 0.178), ZBEAM if thick else ZB, 0.007
        )
        width = 0.237 + 0.009 * k if thick else 0.058 + 0.002 * k
        end = r - (0.46 if thick else 0.162) if k == 3 else r - (0.283 if thick else 0.244)
        if thick:
            # 外段的暗槽和内段的双折尖并不等宽。中间各道只在接缝处起级。
            tongue(q, r + 0.202, end, z - 0.125, z + 0.103, width, 0.135, True, k)
        else:
            tongue(q, r + 0.201, end, z - 0.073, z + 0.064, width, 0.092, False, k)
        # 斗口前沿的束腰。金、蓝、石绿三层互相压叠。
        for d, t, c in [(0, 0.035, ZBEAM), (0.019, 0.012, ZD), (0.024, 0.004, ZGOLD)]:
            q.box(
                (r - 0.023, 0, z - (0.064 if thick else 0.028) - d),
                (0.032 if d == 0 else 0.022 if d < 0.02 else 0.007, width * 1.116, t),
                c,
                0.001,
            )
    return q


def brackets():
    q = Mesh("外斗栱 · 朱横枋与叠涩")
    for j, (r, z) in enumerate([(3.481, 19.311), (3.196, 19.684), (2.93, 20.036), (2.666, 20.384)]):
        ring(q, r + 0.061, z + 0.188, 0.356, 0.34, ZWOOD)
        ring(q, r - 0.157, z + 0.242, 0.254, 0.139, ZRED)
        ring(q, r - 0.163, z + 0.258, 0.023, 0.022, ZRED)
        sweep(q, z + 0.256, r - 0.16, 0.004, ZWOOD)
        ring(q, r - 0.205, z + 0.319, 0.142, 0.099, ZWOOD)
    obj(q, **phases(96.576, 0.326, -0.247))
    legs = [outer_bracket(True), outer_bracket(False)]
    for i, a in seq(BRACKET, 0.5):
        k = 0 if i % 3 == 1 else 1
        obj(legs[k], Rz(a), **phases(96.812 + 0.071 * k + 0.162 * (1 + sin(a)), 0.417, -0.391))


def grid_parts():
    theta = tau / GRID
    for j, ((ro, zo), (ri, zi)) in enumerate(zip(LATTICE, LATTICE[1:])):
        q = Mesh("格井 · 第%d圈" % (j + 1))
        material = ZG[j]
        # 格内画芯的边缘随扇形缩窄，径向边沥粉贴金。枋心留在同一层。
        tilt = atan2(zi - zo, ro - ri)
        dz = sin(tilt)
        dx = cos(tilt)
        A, B, C, D = pol(ro, 0, zo), pol(ro, theta, zo), pol(ri, theta, zi), pol(ri, 0, zi)
        q.face([A, D, C, B], ZINDIGO)
        # 不让格条盖去一半角花。
        def quad(u, v):
            f = lin(A, B, u)
            g = lin(D, C, u)
            return lin(f, g, v) - Z * 0.009

        p0 = 0.082 if j == 0 else 0.096
        q.face(
            [quad(p0, 0.075), quad(p0, 0.915), quad(1 - p0, 0.915), quad(1 - p0, 0.075)],
            material,
            [(0, 0), (0, 1), (1, 1), (1, 0)],
        )
        width = [0.098, 0.099, 0.09][j]
        # 并行金线压在绿地两边，中心收两端，交点有真实肩口。
        for a, b, wide in [(A, D, width), (A, B, width * 1.21)]:
            f = b - a
            f /= np.linalg.norm(f)
            side = norm(cross(Z, f))
            below = cross(side, f)
            q.beam(a - Z * 0.033, b - Z * 0.033, wide, 0.076, ZINDIGO, 0.003)
            q.beam(
                a - Z * 0.033 + below * 0.038,
                b - Z * 0.033 + below * 0.038,
                wide * 0.836,
                0.019,
                ZJK,
                0.003,
            )
            for sign in [-1, 1]:
                off = below * 0.045 + side * (sign * wide * 0.467) - Z * 0.033
                q.beam(a + off, b + off, 0.009, 0.011, ZGOLD, 0.002)
            q.beam(
                a + below * 0.046 - Z * 0.033 + 0.154 * wide * f,
                b + below * 0.046 - Z * 0.033 - 0.154 * wide * f,
                wide * 0.599,
                0.007,
                ZJADE,
                0.002,
            )
        # 横纵交缝上的红黄柿蒂，边缘是平面彩画。花心另有微凸的描金珠。
        t = [0.179, 0.16, 0.148][j]

        def knot(p, scale):
            x = Y
            t = scale * 0.5
            y = V(-dx, 0, dz)
            n = V(-dz, 0, -dx)
            o = p - Z * 0.055 + n * 0.064
            q.face(
                [o - x * t - y * t, o - x * t + y * t, o + x * t + y * t, o + x * t - y * t],
                ZKNOT,
                [(0, 0), (0, 1), (1, 1), (1, 0)],
            )
            q.ball(o + n * 0.005, (0.014, 0.016, 0.012), ZGOLD, 9, 5)
            q.ball(o + n * 0.012, 0.0085, ZD, 9, 5)

        knot(A, t)
        if j == 2:
            knot(D, t * 0.88)
        for i, a in seq(GRID):
            obj(q, Rz(a), **phases(97.465 + j * 0.258 + i * 0.0105, 0.353, -0.27))


def small_well():
    """青金卷纹带、上下两道穿栱，中央十二根扶镜小昂。用实体层次表现红枋后方的暗隙。"""
    q = Mesh("小井 · 青金卷纹与明镜座")
    ring(q, 0.995, 22.061, 0.337, 0.143, ZD)
    arcskin(q, 0.992, 1.299, 22.055, 22.055, ZBLUE, n=12, segments=24, center=pi / 12)
    for r, z, t, c in [
        (1.299, 22.052, 0.013, ZDK),
        (1.274, 22.048, 0.006, ZGOLD),
        (1.009, 22.051, 0.005, ZGOLD),
        (0.988, 22.058, 0.011, ZD),
        (0.982, 22.091, 0.005, ZGOLD),
        (0.976, 22.11, 0.007, ZBLUEG),
        (0.974, 22.125, 0.005, ZGOLD),
    ]:
        sweep(q, z, r, t, c, 240)
    ring(q, 0.968, 22.062, 0.088, 0.157, ZB)
    # 小井外圈藏出榫的地方退到暗部。胭脂色横枋让出昂嘴。
    ring(q, 0.941, 22.213, 0.278, 0.328, ZWOOD)
    ring(q, 0.774, 22.478, 0.319, 0.239, ZWOOD)
    for j, (r, z) in enumerate([(0.927, 22.158), (0.758, 22.341)]):
        ring(q, r - 0.092, z + 0.113, 0.142, 0.083, ZRED)
        ring(q, r - 0.094, z + 0.131, 0.033, 0.015, ZD)
        sweep(q, z + 0.115, r - 0.093, 0.004, ZGOLD)
    for r, z, w, h, m in [
        (0.669, 22.493, 0.121, 0.09, ZRED),
        (0.64, 22.555, 0.089, 0.06, ZRED),
        (0.532, 22.589, 0.154, 0.097, ZJK),
        (0.53, 22.591, 0.018, 0.088, ZGOLD),
    ]:
        ring(q, r, z, w, h, m)
    for r, z, t, c in [
        (0.666, 22.556, 0.006, ZRED),
        (0.655, 22.578, 0.005, ZINDIGO),
        (0.546, 22.588, 0.009, ZGOLD),
        (0.538, 22.605, 0.008, ZGOLD),
    ]:
        sweep(q, z, r, t, c, 216)
    q.cyl((0, 0, 22.652), 0.661, 0.084, ZINDIGO, 168)
    obj(q, **phases(98.481, 0.542, -0.341))
    arm = Mesh("小井 · 蓝昂与托镜臂")
    for k, (r, z) in enumerate([(0.915, 22.148), (0.753, 22.339)]):
        # 沿十二等分做短栱，使横向枋线连成整环。
        bb = Mesh()
        sweep_arm(bb, r, z, r * 2 * sin(pi / 24) * 0.972, 0.062, 0.058, 0)
        for sign in [-1, 1]:
            bb.box((r - 0.023, sign * r * 0.099, z + 0.036), (0.054, 0.038, 0.045), ZBEAM, 0.002)
            bb.box((r - 0.029, sign * r * 0.099, z + 0.021), (0.054, 0.041, 0.011), ZGOLD, 0.002)
        bb.box((r, 0, z + 0.043), (0.083, 0.069, 0.062), ZBEAM, 0.003)
        bb.box((r, 0, z + 0.008), (0.081, 0.054, 0.014), ZBLUEG, 0.003)
        for s in [-1, 1]:
            arm.add(bb, Rz(s * pi / 24))
        arm.box((r, 0, z + 0.067), (0.061, 0.086, 0.089), ZB, 0.004)
        arm.box((r - 0.017, 0, z + 0.04), (0.018, 0.099, 0.018), ZGOLD, 0.002)
    arm.box((0.741, 0, 22.556), (0.385, 0.108, 0.072), ZBLUEG, 0.004)
    for s in [-1, 1]:
        arm.box((0.739, s * 0.0517, 22.526), (0.384, 0.007, 0.021), ZGOLD, 0.002)
        arm.box((0.742, s * 0.048, 22.536), (0.379, 0.004, 0.008), ZINDIGO, 0.001)
    tongue(arm, 0.989, 0.793, 22.125, 22.26, 0.064, 0.071, False)
    tongue(arm, 0.838, 0.602, 22.258, 22.491, 0.049, 0.054, False)
    for r, z, w in [(0.947, 22.144, 0.093), (0.798, 22.258, 0.078), (0.74, 22.35, 0.072)]:
        for c, d, offset in [(ZB, 0.019, 0), (ZGOLD, 0.004, -0.009)]:
            arm.box((r, 0, z + offset - 0.034), (0.021 if c == ZB else 0.007, w, d), c, 0.001)
    for i, a in seq(12):
        obj(arm, Rz(a), **phases(98.558 + i * 0.009, 0.41, -0.378))
    obj(mirror(), T(0, 0, 22.647), lod=24.8, **phases(98.937, 0.827, -0.527, 38.2))
