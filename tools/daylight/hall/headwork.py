"""据 I008 看向井口梁的龙井柱收头。临写柱箍花叶，手绘两种梁端的团纹。
图中可见正面保留深蓝、粉白与石绿线，背面按圆周重复。"""
from kit import *
import fresco as brush

SLEEVE = 223
BIRD = 224
DRAKE = 225


def paint():
    b = brush
    # 单元宽、半幅中梢、折肩、青绿退晕
    b.ground(420, 846, "#972522")
    for cut, high, color in [
        (0, 124, "#f1ead2"),
        (1, 148, "#163887"),
        (1, 205, "#afcaac"),
        (12, 218, "#e7e6d4"),
        (29, 236, "#358975"),
        (54, 271, "#166660"),
        (67, 295, "#edc275"),
        (73, 306, "#0e387b"),
    ]:
        d = 225 - cut * 0.45
        if cut <= 1:
            b.path(f"M0 {high+d} L210 {high} L420 {high+d} V846 H0Z", color, 1, color)
        else:
            b.path(
                f"M{cut} {high+d*.79} L210 {high} L{420-cut} {high+d*.79} V846 H{cut}Z", color, 1, color
            )
    b.path("M210 812V378", b.G3, 10)
    b.path("M211 810V381", b.G2, 4)
    for s in (-1, 1):
        with b.at(210, 0, s, 1):
            for i, sc in enumerate((0.747, 0.943, 1.019)):
                with b.at(0, 498 + 148 * i, sc, sc):
                    b.path(
                        "M1 27C11 3 27 5 50-5C17-22 4-58 26-71Q43-80 57-68Q28-67 37-45C57-12 95-48 76-72C66-89 69-101 81-108Q79-100 92-84C115-56 95-32 79-21C117-32 138-5 125 14Q105 34 99 11Q116 14 112 3C107-24 64 1 30 12Q17 18 1 27",
                        b.G3,
                        3.6,
                        b.G,
                    )
                    b.path("M20 9Q133-69 78-96M34-65Q12-51 47-27M72-11Q116-22 121 6", b.G2, 2.8)
                b.dot(0, 525 + 149 * i, 11.3, b.G, b.G3, 3)
        with b.at(210, 392, s * 0.67, 0.67):
            b.shape("M0 -85 Q51 -26 26 2 Q14 14 0 21L-3 -55Z", b.G, 2)
    b.cloud(106, 129, 0.781, -1)
    b.cloud(378, 76, 0.651, 1)
    for y, h, c in [(797, 8, b.G), (805, 17, "#e3e1bf"), (822, 16, b.M2), (838, 8, b.G2)]:
        b.box(0, y, 420, h, c)
    b.write("jingcap", 1520, 420, 846, "09·龙井柱折肩与卷草")
    for figure in (0, 1):
        w, h = 786, 528
        ground = "#204c91" if not figure else "#43a38d"
        b.ground(w, h, "#b6ac70" if not figure else "#59658c")
        for x in range(0, w, 29):
            for y in range(-20, h + 25, 29):
                with b.at(x, y, 1, 1, 90 if (x + y) % 2 == 0 else -90):
                    b.path(
                        "M-13 -13H3 Q14-13 14-2 Q14 9 5 9 Q-4 8 -2 2 Q-1 -3 5 0 M-14 -10V6Q-14 14 -4 14H11",
                        b.BB if not figure else "#332a59",
                        2.7,
                    )
        for x, d in ((283, 0), (590, 1)):
            b.dot(x, 255, 160, ground, "#d2ae66", 4)
            b.dot(x, 255, 153, ground, "#b7c289", 2)
            if not figure:
                with b.at(x + 11, 261, 1.046 * (-1 if d else 1), 1.126, -37 if d else 38):
                    b.goldenbird()
            else:
                with b.at(x - 8, 252, 1.067 * (-1 if d else 1), 1.202, 24 if d else -22):
                    b.rearing()
        for x, ww, c in [
            (0, 21, "#1d487d"),
            (21, 12, "#448f88"),
            (33, 29, "#e8dabb"),
            (62, 24, "#408b79"),
            (86, 9, "#c8ce91"),
            (95, 8, "#26506f"),
            (747, 14, "#c3c2a1"),
            (761, 25, "#124a79"),
        ]:
            b.box(x, 0, ww, h, c)
        for y0 in (0, 1):
            for y, dh, c in [
                (0, 6, b.G),
                (6, 12, b.BB),
                (18, 11, "#dde1c8"),
                (29, 29, b.M2),
                (58, 5, "#f7e8bf"),
            ]:
                b.box(0, y if y0 == 0 else h - y - dh, w, dh, c)
        b.write("jdragon" if figure else "jbird", 2360, w, h, "11·井口梁箍头团龙" if figure else "10·井口梁箍头团凤")


def neck():
    q = Mesh("龙井柱 · 折肩卷草箍头")
    z = 13.922
    q.lathe(
        (0, 0, 0),
        [(0.612, z), (0.612, z + 0.967)],
        SLEEVE,
        168,
        a=-pi / 8,
        b=2 * pi - pi / 8,
        uv=(8, 1),
    )
    for a, r, h, c in [
        (0, 0.623, 0.018, OLDGOLD),
        (0.018, 0.621, 0.029, 128),
        (0.047, 0.623, 0.023, TEAL),
        (0.071, 0.619, 0.021, 128),
        (0.092, 0.618, 0.009, OLDGOLD),
    ]:
        q.ring((0, 0, z + a), 0.595, r, h, c, 148, bev=0.002)
    q.lathe((0, 0, 0), [(0.609, z + 0.967), (0.609, z + 1.134)], 115, 152, uv=(6, 0.18))
    return q


def support(figure):
    q = Mesh("梁底箍头 · " + ("双凤" if not figure else "双龙"))
    paint = DRAKE if figure else BIRD
    # 侧立面收成圆角。饰面沿下缘转折，边棱做出压金线。
    x0 = 0.504
    x1 = 1.723
    z = 14.083
    params = []
    for u in np.linspace(0, 1, 48):
        h = 0.071 + 0.051 * sin(pi * u) ** 0.56 - 0.026 * u**2
        if u > 0.8:
            h -= 0.029 * (1.0 - cos((u - 0.8) * pi * 2.5))
        params.append([x0 + (x1 - x0) * u, z - h, u])
    for s in (-1, 1):
        y = s * 0.328
        for (x, l, u), (b, r, v) in zip(params, params[1:]):
            # 保持外侧三角面的绕向同顶点法线一致，避免掠射角被 Cycles 判为梁内侧。
            ix = 1 if s < 0 else -1
            q.face(
                [(x, y, l), (b, y, r), (b, y, 14.813), (x, y, 14.813)][::ix],
                paint,
                [(u, 0), (v, 0), (v, 1), (u, 1)][::ix],
                n=[0.0, s, 0],
            )
            if s < 0:
                q.face(
                    [(x, y, l), (x, -y, l), (b, -y, r), (b, y, r)],
                    paint,
                    [(u, 0), (u, 1), (v, 1), (v, 0)],
                )
        for d, mat, t in [
            (0.003, OLDGOLD, 0.0068),
            (0.021, 128, 0.0061),
            (0.035, TEAL, 0.0067),
            (0.714, OLDGOLD, 0.0085),
        ]:
            q.tube([(x, y, l + d if d < 0.6 else 14.79) for x, l, u in params], t, mat, 7)
    for x, d in ((0.61, 0.019), (0.657, 0.012), (0.716, 0.007), (1.698, 0.009)):
        q.box((x, 0, 14.432), (d, 0.662, 0.769), OLDGOLD if d < 0.018 else TEAL, 0.002)
    # 仅填补檐下伸出的几公分，向梁心的断面保留原彩画连续。
    q.box((x1 - 0.004, 0, z - 0.007), (0.014, 0.645, 0.032), TEAL, 0.003)
    return q


def build():
    paint()
    g = "新作 19 · 龙井柱与井口梁"
    source[g] = "I008、I007、I015。柱箍和梁下的彩绘由照片可见的折肩、卷草、双凤与团龙推绘。纹带的背侧重复为解释，非构造测绘。"
    c = neck()
    a, b = support(0), support(1)
    for u in [-1, 1]:
        for v in [-1, 1]:
            f = T(u * 3.56, v * 3.56, 5.72)
            emit(c, g, f)
            emit(a, g, f @ Rz(pi if u > 0 else 0.0))
            emit(b, g, f @ Rz(-v * pi / 2))


if __name__ == "__main__":
    build()
    export("headwork")
