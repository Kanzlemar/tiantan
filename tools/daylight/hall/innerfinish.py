"""将现场可见内檐的三层彩画落实到可替换的分段。位置以 I017、I024 反向观察。
靠墙不可见的榫卯不做构造判断。"""
from kit import *


def addpanel(q, ro, low, high, ang1, ang2, m, repeat=1, step=38):
    for i in range(step):
        u = i / step
        v = (i + 1) / step
        a = ang2 + (ang1 - ang2) * u
        b = ang2 + (ang1 - ang2) * v
        q.face(
            [pol(ro, a, low), pol(ro, b, low), pol(ro, b, high), pol(ro, a, high)],
            m,
            [(u * repeat, 0), (v * repeat, 0), (v * repeat, 1), (u * repeat, 1)],
            n=[pol(-1, a), pol(-1, b), pol(-1, b), pol(-1, a)],
        )


def unit(j, flag):
    q = Mesh("内檐 · 透雕、横枋和栱眼壁")
    a = pi / 12
    r, datum, top = [(8.822, 11.739, 15.384), (5.924, 17.441, 21.166)][j]
    # 按离柱间进深分层。近前大额枋仍由原井口梁、环枋承接。
    q.ring((0, 0, datum), r, r + 0.134, top - datum, DEEP, 34, -a, a)

    def trim(z, d, radius, mat):
        q.ring((0, 0, z), r - radius, r + 0.046, d, mat, 33, -a, a, bev=0.0041)

    trim(datum, 0.156, 0.186, INDIGO)
    trim(datum + 0.123, 0.024, 0.19, OLDGOLD)
    width = 0.455 if j == 0 else 0.411
    for i, base in enumerate([datum + 0.185, datum + 0.928, datum + 2.545]):
        paint = [PAINT_F, PAINT_D][(i + flag) % 2] if not j else [HXW, HXD][(i + flag) % 2]
        h = width + (0.094 if i == 2 else 0.0)
        addpanel(q, r - 0.017, base, base + h, -a + 0.005, a - 0.005, paint)
        for z in [base - 0.031, base + h]:
            trim(z, 0.034, 0.059, INDIGO)
            trim(z + 0.013, 0.007, 0.065, OLDGOLD)
    for zi in [datum + 0.681, datum + 1.445, datum + 3.124]:
        topz = min(top - 0.022, zi + 0.151)
        if zi < topz:
            addpanel(q, r - 0.008, zi, topz, -a, a, RUBY, 2 if j == 0 else 1)
    z = datum + 1.623
    addpanel(q, r - 0.026, z, z + 0.754, -a, a, HXP, 5 if j == 0 else 4)
    for i in range(5 if j == 0 else 4):
        pos = -a + (i + 0.5) * 2 * a / (5 if not j else 4)
        t = arcpos(r - 0.034, pos, z)
        a1 = Mesh()
        for k in range(3):
            w = 0.181 + 0.122 * k
            a1.box((0, -0.037 * k, 0.103 + k * 0.204), (0.168, 0.22 + 0.108 * k, 0.171), TEAL, 0.012)
            a1.box((0, -0.047 * k, 0.155 + k * 0.204), (w, 0.191, 0.071), INDIGO, 0.006)
            a1.box((0, -0.047 * k, 0.119 + k * 0.204), (w, 0.198, 0.009), OLDGOLD, 0.002)
            for s in [-1, 1]:
                a1.box(
                    (s * (w * 0.5 - 0.022), -0.046 * k, 0.23 + k * 0.204),
                    (0.09, 0.153, 0.087),
                    TEAL,
                    0.008,
                )
        q.add(a1, t)
    for zi in [z - 0.044, z + 0.781]:
        trim(zi, 0.08, 0.336, TEAL)
        trim(zi + 0.012, 0.012, 0.34, OLDGOLD)
    for t0 in [a - 0.027]:
        m = Mesh()
        m.box((0, 0, (top - datum) * 0.5), (0.221, 0.147, top - datum), INDIGO, 0.012)
        for x in [-0.085, -0.062, 0.062, 0.085]:
            m.box(
                (x, -0.081, (top - datum) * 0.5),
                (0.014, 0.013, top - datum),
                GOLD if abs(x) > 0.069 else JADE,
                0.003,
            )
        q.add(m, arcpos(r - 0.078, t0, datum))
    return q


def collar():
    q = Mesh("金柱 · 云龙柱头")
    q.lathe((0, 0, 0), [(0.402, 14.242), (0.402, 16.974)], CIR, 96, uv=(3, 1))
    for z, w, m in [
        (14.202, 0.067, TEAL),
        (14.261, 0.019, OLDGOLD),
        (14.286, 0.018, LIGHTBLUE),
        (16.81, 0.044, TEAL),
        (16.854, 0.018, GOLD),
    ]:
        q.ring((0, 0, z), 0.391, 0.418, w, m, 64, bev=0.004)
    return q


def inner():
    g = "新作 16 · 内檐枋饰"
    source[g] = "I015、I017、I024。金柱柱头与内檐色带依照片分层。分档、背进尺寸和金线密度由可见间距估计。"
    c = collar()
    for i, a in seq(12, 0.5):
        emit(c, g, arcpos(8.22, a))
    for j in range(2):
        pieces = [unit(j, k) for k in range(2)]
        for i, a in seq(12):
            emit(pieces[i % 2], g, Rz(a))


if __name__ == "__main__":
    inner()
    export("innerfinish")
