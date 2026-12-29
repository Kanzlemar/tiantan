"""外檐实拍图 E117、C03、C77 和花鸟局部 U00 的结构参照。在平面内自行拟笔，匹配弧长。"""
from paints import *


def goldenbird():
    # 在蓝绿枋心，凤面向中心。摆羽和轴翎以曲线独立收笔。
    for k in range(5):
        with at(-42, -2, s=1.0, v=1.0, a=(k - 2) * 6):
            d = f"M-2 17 Q-36 {26+3*k} -61 {46+4*k} C-90 {69+2*k} -128 {49-k*3} -117 {21-k*4} Q-111 {-6-4*k} -94 {-5-6*k} C-74 {-7-4*k} -82 {14-5*k} -96 {11-2*k} Q-102 {22-k} -87 10"
            path(d, G3, 4.6)
            path(d, G, 3.04)
            path(d, G2, 0.81)
            with at(-104, 34 + k, 1, 1, 27):
                shape("M-10 4 Q-9 -7 8 -12 Q14 -1 8 3 Q1 6 -10 4", G, 1)
                dot(5, -4, 2.9, M2)
    for j in range(9):
        with at(-12, 7, 1.0 - j * 0.044, 1.0 - j * 0.016, -5 + j * 4):
            shape("M 4 0 C-46 -54 -112 -101 -137 -35 C-121 -59 -83 -63 -57 -20 Q-22 17 4 0", G, 1.4)
            path("M-9 5 Q -59 -63 -116 -51", G2, 0.94)
    for j in range(2):
        with at(-26, 19, 1, 1, 5 + j * 13):
            path("M 0 0 Q-23 19 -36 13 L-68 28", G, 4.32)
            for i in range(3):
                path("M -64 26 Q-74 27 -81 " + str(19 + i * 7), G, 2.34)
    shape("M-62 14 Q-22 -17 6 -5 Q40 14 46 -19 L52 -18 Q42 23 17 28 Q0 37 -37 16 Z", G, 1.9)
    for j in range(5):
        for i in range(6):
            with at(-32 + i * 9 + j * 2, 7 + j * 3, a=12):
                path("M-4 -2 Q0 5 5 -1", G3, 1.16)
    for c, wi in [(G3, 20), (G, 17), (G2, 3)]:
        path("M 8 17 C37 3 6 -30 35 -47 Q44 -52 57 -49", c, wi)
    for i in range(3):
        path("M 35 -43 Q 26 -33 " + str(28 + i * 3) + " -22 Q39 1 13 23", G3, 1.23)
    for j in range(4):
        with at(47, -51, a=14 * j - 19):
            path("M-1 2 C-32 -37 -32 1 -68 -24 Q -85 -37 -93 -31", G, 2.8)
            dot(-87, -29, 2.5, G2)
    shape("M 34 -50 Q42 -63 58 -59 L77 -46 L61 -46 L52 -43 L32 -39Z", G, 1.21)
    dot(54, -52, 3.18, DARK, W, 1.15)
    path("M 55 -47 L73 -47 M48 -43 Q48 -31 62 -32 Q 72 -31 60 -24", G3, 1.86)
    # 下垂一翅。宽根与狭窄羽尖在羽轴两侧分开。
    for i in range(12):
        t = i / 11
        with at(-3 + 21 * t, 16, 1 - 0.46 * t, 1 - 0.32 * t, a=29.0 - t * 51):
            shape("M0 0 Q -9 12 3 33 Q10 45 7 60 Q 19 44 13 21 Q 12 5 0 0", G, 1.4)
            path("M2 4 Q11 24 9 44", G2, 1)


def rearing():
    serpent(
        [
            (-32, -25),
            (-62, -52),
            (-93, -22),
            (-85, 16),
            (-48, 29),
            (3, 6),
            (38, -41),
            (86, -40),
            (96, -3),
            (74, 39),
            (43, 42),
            (24, 18),
            (36, 5),
            (72, 21),
            (112, 32),
            (121, 4),
        ],
        1.17,
    )
    for x, y, s, a in [
        (-57, -50, 0.82, -23),
        (-76, 14, 0.94, 74),
        (66, -38, 0.93, 174),
        (89, -24, 0.94, -29),
    ]:
        claw(x, y, s, a)
    head(-33, -20, 0.957, 39)
    path(
        "M117 19 Q102 -4 120 -17 Q136 -27 123 -43 Q145 -31 132 -16 Q113 -5 126 13 M119 19 Q89 2 110 -16",
        G,
        3.0,
    )


def frame(d):
    # 1012 高 256 的原版调整成 1584×216，补对合箍头，拆开双线和三退晕。
    w, h = 1584, 216
    main = B if d else M
    far = M if d else B
    ground(w, h, main)
    for u, t in [(0, BB), (5, M2 if d else B), (9, W), (12, far), (18, main)]:
        box(0, u, w, h - 2 * u, t)
    for flip in [1, -1]:
        with at(0 if flip == 1 else w, 0, flip, 1):
            for x, k in [(14, M2), (125, B)]:
                box(x, 1, 33, 214, k, W, 1)
                for y in [19, 79, 147, 200]:
                    flower(x + 16, y, 12)
                for y in [44, 111, 171]:
                    for j in [0, 90, 180, 270]:
                        with at(x + 16, y, 0.65, 0.9, j):
                            path("M-2 1 Q-19 -14 4 -17 Q-4 -7 -2 1", G, 1.8)
            for k, c in enumerate([M2, BB, W, far]):
                x = 47 + k * 2
                box(x, 0, 78 - 4 * k, h, c)
            for y in [56, 160]:
                dot(86, y, 36, main, G, 1.5)
                with at(86, y, 0.257, 0.362, -72):
                    dragon() if (d == (y == 56)) else phoenix()
            for y in [36, 108, 180]:
                with at(166, y, 1, 0.88):
                    for p, col in [(0, W), (4, BB), (9, M), (12, far)]:
                        shape(f"M0 {-33+p}H102 L{123-p} 0 L102 {33-p} H0 Z", col, 0)
                    flower(54, 0, 16)
                    for j in (-1, 1):
                        with at(58, 0, j, 1):
                            path("M8 0 Q19 -15 30 -7 Q36 8 22 6 Q 16 4 23 -1", G, 2.8)
            for dx, c in [(0, M3), (8, W), (12, BB), (26, main), (31, W), (39, far)]:
                x = 283 + dx
                shape(f"M{x} 0 H795 V216 H{x} l-33 -52 l33 -56 l-33 -54 Z", c, 0)
            with at(393, 110, 0.707, 0.612, -91):
                if d:
                    phoenix()
                else:
                    dragon()
            for j, c in [(0, BB), (8, M3), (12, W), (19, B), (27, W), (32, M2), (39, BB), (44, main)]:
                x = 482 + j
                shape(f"M{x} 8 H800 V208 H{x} l-34 -48 l34 -52 l-34 -52 Z", c, 0)
            if d:
                with at(636, 116, -0.865, 0.883):
                    rearing()
                for u, v in [(560, 42), (683, 44), (629, 174), (733, 174), (559, 163), (752, 68)]:
                    cloud(u, v, 0.46)
            else:
                with at(674, 111, 0.908, 0.862):
                    goldenbird()
                for u, v in [(578, 51), (608, 154), (672, 48), (730, 175), (558, 125)]:
                    cloud(u, v, 0.47)
    if d:
        flaming(792, 98, 0.92)
    else:
        lotus(792, 63, "#9a3340", 1.07)
    for s in [-1, 1]:
        cloud(792 + s * 24, 166, 0.71, s)
    write("twindragon" if d else "phoenix", 5910, w, h, "06·升降双龙大枋" if d else "05·绿地双凤大枋")


if __name__ == "__main__":
    frame(0)
    frame(1)
