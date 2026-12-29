"""按 E125、E171、F120 所见将柱头科和平身科分件，檐下沿圆周复用。
厚度、后尾与暗榫不是测绘，依线脚、遮挡和承接关系校形。
"""
from kit import *

# 各层高度见 design.py
ED = OLDGOLD


def rim(m, path, r=0.0054, col=ED, n=6):
    m.tube(path, r, col, n)


def block(m, w, d, h, ma, wide=False):
    # 方斗有下部斜面、束槽和较宽的斗口，一根一根的细线贴着外棱。
    z = [0.0, h * 0.135, h * 0.416, h * 0.55, h * 0.599, h * 0.942, h]
    factor = [0.68, 0.741, 0.939, 0.946, 1.0, 1.0, 0.964]
    arr = np.array(
        [
            [(a * w * s * 0.5, b * d * s * 0.5, e) for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
            for e, s in zip(z, factor)
        ]
    )
    for a, b in zip(arr, arr[1:]):
        for j in range(4):
            m.face([a[j - 1], a[j], b[j], b[j - 1]], ma)
    m.face(arr[-1], ma)
    m.face(arr[0, ::-1], ma)
    for i in [0, 5]:
        ring = arr[i]
        rim(m, np.vstack([ring, ring[0]]), 0.00547 if wide else 0.00457)
    for j in range(2):
        rim(m, arr[:, j], 0.00481)
    if w < 0.24:
        m.rod((0, -d * 0.454, h * 0.66), (0, -d * 0.507, h * 0.66), w * 0.064, NAVY, 9)
    else:
        m.box((0, -d * 0.502, h * 0.727), (w * 0.72, 0.0091, h * 0.174), NAVY, 0.0031)
        m.box((0, -d * 0.512, h * 0.726), (w * 0.61, 0.008, h * 0.061), BRASS, 0.001)
    return m


def crossarm(m, width, d, h, ma):
    # 由厚实的腹部向梢端卷杀。正反面成型后再描边。
    xs = np.linspace(-1, 1, 45)
    bottom = np.asarray(
        [
            np.interp(
                abs(v),
                [0, 0.33, 0.54, 0.68, 0.76, 0.818, 0.866, 0.901, 0.935, 0.968, 1.0],
                [0.008, 0.006, 0.018, 0.061, 0.125, 0.197, 0.317, 0.496, 0.699, 0.724, 0.733],
            )
            for v in xs
        ]
    )
    top = np.interp(np.abs(xs), [0, 0.735, 0.788, 0.855, 1.0], [0.881, 0.88, 0.909, 0.995, 0.995])
    y = d / 2
    for s in [-1, 1]:
        p = np.stack([xs * width * 0.5, xs * 0 + s * y, bottom * h], axis=1)
        q = np.stack([xs * width * 0.5, xs * 0 + s * y, top * h], axis=1)
        vol(m, np.stack([p, q])[:, ::(-s)], ma)
        rim(m, p, 0.0062)
        rim(m, q[::2], 0.0055)
        for idx in [0, -1]:
            rim(m, [p[idx], q[idx]], 0.0059)
    v = np.array([0.0, -d, 0.0])
    vol(m, np.stack([q + v, q]), ma)
    vol(m, np.stack([p, p + v]), ma)
    for k in [0, -1]:
        a, b = p[k], q[k]
        m.face([b, a, a + v, b + v][:: 1 if k else -1], ma)
        rim(m, [a, a + v], 0.0055)
    return m


def advance(m, a, b, w, h, c, f=0):
    # 按径向出跳，梁端单独做边线和浅榫口。
    p = V(*a)
    t = V(*b)
    m.beam(a, b, w, h, c, 0.009)
    axis = t - p
    axis /= np.linalg.norm(axis)
    vz = norm(cross(axis, X))
    for s in [-1, 1]:
        low = s * X * (w * 0.5 - 0.001) - vz * (h * 0.5 - 0.002)
        hi = s * X * (w * 0.5 - 0.001) + vz * (h * 0.5 - 0.002)
        rim(m, [p + low, t + low], 0.00554)
        rim(m, [p + hi, t + hi], 0.00512)
        rim(m, [t + low, t + hi], 0.00547)
    for i in [1, -1]:
        rim(m, [t - X * w * 0.5 + i * vz * h * 0.5, t + X * w * 0.5 + i * vz * h * 0.5], 0.00557)
    if f:
        m.beam(p - vz * (h * 0.5), t - vz * (h * 0.5), 0.017, 0.009, NAVY, 0.002)
        m.box((0, b[1] - 0.006, b[2]), (0.012, 0.0091, h * 0.613), NAVY, 0.0019)


def peak(m, r, z0, w, h):
    # 柱头外挑处为宽绿山尖，居中留一点金饰。
    p = np.array([(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.702), (0, h), (-w / 2, h * 0.702)])
    a = np.array([[x, -r, z0 + z] for x, z in p])
    b = a + [0, 0.419, 0]
    m.face(list(a), TEAL)
    m.face(list(b[::-1]), TEAL)
    for i in range(5):
        m.face([a[i - 1], b[i - 1], b[i], a[i]], TEAL)
    rim(m, np.vstack([a, a[0]]), 0.0087)
    for i in [0, 1, 2, 4]:
        rim(m, [a[i], b[i]], 0.0067)
    m.box((0, -r - 0.005, z0 + h * 0.471), (0.041, 0.012, 0.086), GOLD, 0.003)
    for i in [-1, 1]:
        rim(
            m,
            [
                (i * 0.017, -r - 0.013, z0 + h * 0.338),
                (i * 0.017, -r - 0.014, z0 + h * 0.528),
                (0, -r - 0.012, z0 + h * 0.613),
            ],
            0.0046,
            BRASS,
        )
    rim(
        m,
        [
            (-w * 0.51, -r - 0.005, z0 + h * 0.015),
            (0, -r - 0.004, z0 + h * 0.096),
            (w * 0.51, -r - 0.005, z0 + h * 0.015),
        ],
        0.00983,
    )


def cutset(j, post, turn):
    rad, base, zz, count = RINGS[j]
    end = ROOFS[j][0] - LIPS[j]
    run = end - rad
    rise = zz - base - 0.012
    factor = [0.511, 0.763, 1.166][j]
    rise /= factor
    span0 = tau / count * rad
    k = 1.0 if j == 0 else 0.943 if j == 1 else 0.878
    blue, green = INDIGO, TEAL
    coat = green if post else [blue, green][turn % 2]
    mate = blue if coat == green else green
    jumpcount = 5 if j == 0 else 4
    q = Mesh("坐斗与正心栱")
    m = block(Mesh(), 0.432 * k if post else 0.343 * k, 0.338 * k, rise * 0.125, coat, post)
    q.add(m, T(0, -0.051, 0.004))
    q.add(crossarm(Mesh(), span0 * 0.718, 0.167 * k, 0.157 * k, mate), T(0, -0.041, rise * 0.089))
    q.box((0, 0.065, rise * 0.188), (0.27 if post else 0.136, 0.688, rise * 0.136), coat, 0.008)
    out = [q]
    last = 0.036
    for i in range(jumpcount):
        t = (i + 1.0) / jumpcount
        r = 0.044 + (run - 0.106) * t
        z = rise * (0.106 + 0.736 * (i + 1) / jumpcount)
        ma = mate if i % 2 else coat
        mi = coat if i % 2 else mate
        m = Mesh("外拽 · 第%d跳 · 翘昂与栱" % (i + 1))
        aheight = 0.142 * k if j == 0 else 0.147 * k
        sd = (rad + r) * tau / count
        w = 0.317 * k if post else 0.119 * k
        armw = 0.859 * sd if not post else 0.846 * sd
        advance(
            m,
            (0, -last + 0.201, z - 0.068),
            (0, -r - 0.101, z - 0.059),
            w,
            aheight,
            coat,
            f=post or i == jumpcount - 1,
        )
        m.add(crossarm(Mesh(), armw, 0.145 * k, 0.143 * k, ma), T(0, -r, z - 0.058))
        for s in [-1, 1]:
            x = s * (armw * 0.455 - 0.041 * k)
            m.add(block(Mesh(), 0.178 * k, 0.154 * k, 0.101 * k, mi), T(x, -r, z + 0.059 * k))
        if i < jumpcount - 1:
            m.add(block(Mesh(), w + 0.067, 0.18 * k, 0.107 * k, mi), T(0, -r, z + 0.033 * k))
        if post and i < jumpcount - 1:
            m.box((0, -r - 0.057, z + 0.02), (0.363 * k, 0.168 * k, 0.079 * k), INDIGO, 0.008)
        last = r
        out.append(m)
    m = Mesh("柱头 · 山尖梁头" if post else "平身科 · 撑头木")
    h = rise * 0.912
    if post:
        advance(
            m,
            (0, -run + 0.753, h - 0.068),
            (0, -run - 0.15, h - 0.066),
            0.348 * k,
            0.247 * k,
            TEAL,
            True,
        )
        peak(m, run + 0.266, h - 0.11, 0.361 * k, 0.401 * k)
    else:
        advance(
            m, (0, -run + 0.541, h + 0.017), (0, -run - 0.146, h + 0.017), 0.111 * k, 0.204 * k, coat, 1
        )
        m.box((0, -run - 0.153, h + 0.016), (0.055, 0.005, 0.139 * k), ma, 0.003)
    out.append(m)
    return out


def ring(j):
    rad, h, zz, count = RINGS[j]
    ro = ROOFS[j][0]
    end = ro - LIPS[j]
    q = Mesh("挑檐檩 · 绘饰及连材")
    for z, w, d, ma in [
        (zz - 0.091, 0.054, 0.325, TEAL),
        (zz - 0.052, 0.071, 0.367, INDIGO),
        (zz + 0.012, 0.045, 0.359, TEAL),
        (zz + 0.044, 0.187, 0.329, DEEP),
    ]:
        q.ring((0, 0, z + 5.72), end - d, end + 0.034, w, ma, 288, bev=0.006)
    for y in [-0.091, 0.044, 0.226]:
        rond(q, end + 0.026, 5.72 + zz + y, 0.008, GOLD, 288, 6)
    for i in range(12):
        a = i * tau / 12 - pi / 2
        # 檩下双龙枋心，柱头之间独立分段。
        q.lathe(
            (0, 0, 0),
            [(end + 0.047, zz + 5.72 + 0.042), (end + 0.047, zz + 5.72 + 0.227)],
            210,
            42,
            a - pi / 12,
            a + pi / 12,
        )
    # 宽度随半径收分，栱端可承在本层而不悬于下一层。
    for i in range(5 if j == 0 else 4):
        fraction = (i + 1.0) / (5 if j == 0 else 4)
        z = (zz - h - 0.012) * (0.106 + 0.736 * fraction) + 5.72 + h + 0.086
        r = rad + 0.044 + (end - rad - 0.106) * fraction
        q.ring(
            (0, 0, z + 0.125 * [0.511, 0.763, 1.166][j]),
            r - 0.07,
            r + 0.03,
            0.046,
            DEEP,
            232,
            bev=0.005,
        )
    # 斗口后方的挡板，长边闭合。
    q.ring((0, 0, 5.72 + h + 0.093), rad - 0.456, rad - 0.16, 0.893, INDIGO, 192)
    return q


def bracket():
    for j, (rad, h, zz, n) in enumerate(RINGS):
        label = "下中上"[j]
        base = "新作 11 · " + label + "檐 · "
        cut = [cutset(j, True, 0), cutset(j, False, 0), cutset(j, False, 1)]
        gg = base + "挑檐檩"
        source[gg] = "E125 与 F120。檩、垫板、额枋逐层排开。遮挡处按建模连续性作近似。"
        emit(ring(j), gg)
        for i, a in seq(n):
            post = i % (n // 12) == 0
            which = 0 if post else 1 + (i % (n // 12) + j) % 2
            g = base + ("柱头科" if post else "平身科")
            source[g] = "F120、E171、E125。根据可见开间排位。内侧、昂后尾及隐蔽接头非实测。"
            mat = arcpos(rad, a - pi * 0.5 + pi / 12, 5.72 + h + 0.086)
            for q in cut[which]:
                emit(
                    q,
                    g,
                    mat @ S(1.0, 1.0, [0.511, 0.763, 1.166][j]),
                    s=label + "檐%02d · " % (i + 1) + q.name,
                    b=0.979 + 0.038 * rng.random(),
                )


if __name__ == "__main__":
    bracket()
    export("bracket")
