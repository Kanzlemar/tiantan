"""按李乾朗《帝王的国度》图 11—14 与实物正仰照片，区分上架及其内部的小木作。
梁高、弧径、暗层进深均为视觉估值。小木作在光绪重建后表现，早期构造只作远观的连续体。"""
from geom import *
from palette import *
import jingmu


def phases(t, d=0.4, h=0.4, first=37.2):
    return multi([first, t], d, h, stop=[66, 125])


def table(q, z0, z1, r0, r1, a, b=0, ma=PANEL, repeat=(1, 1)):
    u, v = repeat
    q.face(
        [pol(r0, a, z0), pol(r0, b, z0), pol(r1, b, z1), pol(r1, a, z1)],
        ma,
        [(0, 0), (u, 0), (u, v), (0, v)],
    )


def band(q, r, z, th, m, dr=0.081, n=144):
    q.ring((0, 0, z), r - dr, r, th, m, n, bev=min(0.0067, th * 0.19))


def rim(q, ri, ro, z, ma, n=36, sections=4, h2=0):
    for i, a, b in span(n):
        for k in range(sections):
            t = lin(a, b, k / sections)
            v = lin(a, b, (k + 1) / sections)
            q.face(
                [pol(ro, v, z), pol(ro, t, z), pol(ri, t, z + h2), pol(ri, v, z + h2)],
                ma,
                [
                    ((k + 1) / sections, 0),
                    (k / sections, 0),
                    (k / sections, 1),
                    ((k + 1) / sections, 1),
                ],
            )


def bandarc(q, z, h, r1, r2, angle, m, faces=18, inner=0, tiles=1):
    q.ring((0, 0, z), r1, r2, h, m, faces, -angle / 2, angle / 2, bev=min(0.012, h * 0.222))
    if inner:
        q.lathe(
            (0, 0, z),
            [(r1 - 0.0017, h * 0.96), (r1 - 0.0017, h * 0.04)],
            inner,
            faces,
            -angle / 2,
            angle / 2,
            uv=(tiles, 1),
        )


def frame_above(radius):
    # 四根长柱间先架井口梁。承接的弧梁跨过四角，圆周等分十二，四长八短。
    jingmu.beam_colors(radius)
    for i, a in seq(4, 0.5):
        q = Mesh("弧形大梁 %d" % (i + 1))
        for z, h, d, m, fig in [
            (14.833, 0.066, 0.36, CIN, None),
            (14.886, 0.059, 0.395, GOLD, None),
            (14.939, 0.561, 0.367, INDIGO, HUAC),
            (15.477, 0.049, 0.375, TYPEGOLD, None),
            (15.523, 0.091, 0.388, TEAL, None),
        ]:
            bandarc(q, z, h, radius - d, radius + d, pi / 2, m, 48, fig, 3)
            if fig:
                q.lathe(
                    (0, 0, z),
                    [(radius + d + 0.002, 0.014), (radius + d + 0.002, h - 0.014)],
                    fig,
                    48,
                    -pi / 4,
                    pi / 4,
                    uv=(3, 1),
                )
        # 弧梁下皮在仰望时露出井口梁外缘。彩带和两道贴金细棱在同一圆心。
        jingmu.arcskin(
            q, radius - 0.36, radius + 0.36, 14.829, 14.829, ZBARS[0], pi / 2, n=3, segments=16
        )
        for r in (radius - 0.34, radius + 0.34):
            q.torus((0, 0, 14.825), r, 0.008, ZGOLD, 48, 7, -pi / 4, pi / 4)
        obj(
            q,
            Rz(a + pi / 4),
            group="祈年殿 · 四根弧形梁",
            **phases(78.852 + 0.114 * i, 0.314, 0.71, 36.112 + 0.044 * i),
        )
    n = 0
    for i, a in seq(12, 0.5):
        if i % 3 == 1:
            continue
        n += 1
        q = Mesh("童柱 %02d" % n)
        q.cyl((0, 0, 15.598), 0.311, 3.594, RED, 48, bevel=0.011)
        for z, h, c in [
            (15.595, 0.106, GOLD),
            (15.695, 0.113, TEAL),
            (15.803, 0.024, TYPEGOLD),
            (18.226, 0.029, GOLD),
            (18.251, 0.152, INDIGO),
            (18.399, 0.049, GOLD),
        ]:
            q.ring((0, 0, z), 0.292, 0.326, h, c, 36)
        obj(
            q,
            arcpos(radius, a),
            group="祈年殿 · 八根童柱",
            **phases(79.541 + 0.082 * (n - 1), 0.315, 0.845, 36.44 + 0.039 * n),
        )
    assert n == 8
    for i, a in seq(12):
        q = Mesh("龙井上枋")
        for z, h, d, m, tx in [
            (18.37, 0.095, 0.386, TEAL, None),
            (18.46, 0.034, 0.381, TYPEGOLD, None),
            (18.488, 0.477, 0.369, INDIGO, HUAB),
            (18.958, 0.053, 0.382, GOLD, None),
            (19.0, 0.161, 0.399, TEAL, None),
        ]:
            bandarc(q, z, h, radius - d, radius + d, pi / 6, m, 13, tx)
        obj(q, Rz(a), group="祈年殿 · 内圈上枋", **phases(80.397 + 0.025 * i, 0.32, 0.622, 36.823 + 0.01 * i))


def coffer():
    # 外间、中间与方井周缘。中间的格井是一间五格、进深两格，共 120 井。
    for j, (ro, ri, z0, z1, count) in enumerate(
        [
            (11.9, 8.135, 5.943, 6.093, 60),
            (8.35, 4.994, 11.433, 11.719, 60),
            (7.376, 4.966, 17.682, 17.977, 48),
        ]
    ):
        q = Mesh(["外檐井格", "中层格井 · 两进", "内层井格"][j])
        a = tau / count
        for k in range(2):
            r0, r1 = lin(ro, ri, k / 2), lin(ro, ri, (k + 1) / 2)
            h0, h1 = lin(z0, z1, k / 2), lin(z0, z1, (k + 1) / 2)
            table(q, h0, h1, r0, r1, a, ma=FLOW)
            for v, z in [(0.064, -0.058), (0.026, -0.109)]:
                q.beam(pol(r0, 0, h0 + z), pol(r0, a, h0 + z), v, v * 1.15, RED if v > 0.044 else GOLD)
        q.beam(pol(ro, 0, z0 - 0.034), pol(ri, 0, z1 - 0.034), 0.061, 0.106, TEAL)
        q.beam(pol(ro, 0, z0 - 0.092), pol(ri, 0, z1 - 0.092), 0.022, 0.023, GOLD)
        for i, az in seq(count):
            obj(q, Rz(az), **phases(95.851 + j * 0.227 + 0.115 * abs(cos(az)), 0.314, -0.241))
        q = Mesh("环枋金线")
        for z, c, s in [(z1 - 0.04, TEAL, 0.095), (z1 - 0.126, GOLD, 0.039), (z1 - 0.153, RED, 0.041)]:
            q.torus((0, 0, z), ri, s, c, 144, 8)
        obj(q, **phases(95.911 + j * 0.226, 0.312, -0.199))


def interior():
    with place(group="祈年殿 · 藻井"):
        coffer()
        with place(S(0.898, 0.898, 1)):
            jingmu.soffit_arch(3.56 * sqrt(2.0))
            jingmu.brackets()
            jingmu.grid_parts()
            jingmu.small_well()
