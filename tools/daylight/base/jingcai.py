"""祈年殿内檐与格井纹样。按微天坛、CCTV4 正仰与局部近景重画，图案皆可在 SVG 中继续校改。
不读照片，不将实景透视烘进彩画。枋心画半面，构件两端对称接合；格井相邻两边的缝线由三维木条承担。
"""
from math import sin, cos, pi
from pathlib import Path
import numpy as np, cv2
from resvg_py import svg_to_bytes
from frieze import box, at, dot, out, shape, path, ground, dragon, phoenix, serpent, head, claw, flower
from textures import ROOT, save

B = "#20489a"
D = "#192f74"
B2 = "#336abe"
B3 = "#5f8ab7"
G = "#e7ab4e"
Y = "#ffd687"
L = "#b87633"
C = "#893b18"
T = "#287b5f"
S = "#449779"
H = "#78bf9f"
E = "#a2c89a"
M = "#175447"
W = "#f1e2b6"
R = "#af3221"
A = "#d54b2d"
P = "#346b56"
K = "#132d44"
INK = "#141d4d"


def finish(key, w, h, title):
    directory = ROOT / "drawing" / "藻井彩样"
    directory.mkdir(exist_ok=True)
    data = (
        "".join(out).replace(
            'stroke-linecap="round">', 'stroke-linecap="round"><title>' + title + "</title>"
        )
        + "</svg>"
    )
    (directory / (title + ".svg")).write_text(data, encoding="utf8")
    # 等幅高清采样，按着色器的实际 UV 比例压入方图集。
    scale = 2688 / min(w, h)
    if max(w, h) * scale > 6784:
        scale = 6784 / max(w, h)
    data = svg_to_bytes(svg_string=data, width=round(w * scale), height=round(h * scale))
    im = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    im = cv2.cvtColor(cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    # 老木上的色层略有渗化。随机序列局限于本图，不影响工程其余彩样。
    seed = sum((j + 1) * ord(c) for j, c in enumerate(key))
    rng = np.random.default_rng(seed)
    pigment = np.ones((1024, 1024), "f")
    for r, w0 in [(6, 0.019), (22, 0.021), (66, 0.013), (177, 0.013), (485, 0.011), (1024, 0.016)]:
        pigment += (
            cv2.resize(
                rng.standard_normal((r, r)).astype("f"), (1024, 1024), interpolation=cv2.INTER_CUBIC
            )
            * w0
        )
    roller = cv2.resize(
        rng.standard_normal((71, 4)).astype("f"), (1024, 1024), interpolation=cv2.INTER_CUBIC
    )
    pigment += roller * 0.008
    save(key, im * pigment[:, :, None])


def fire(col=R):
    """火焰与卷端。交点及岔角用同一卷笔，不把十字花结当成铆钉。"""
    shape(
        "M0 1 C8 0 17 -9 18 -22 C17 -37 3 -33 8 -54 Q-6 -49 -5 -31 Q-19 -36 -20 -22 Q-21 -8 0 1",
        col,
        3.2,
        W,
    )
    path(
        "M-7 -5 C-3 -17 14 -8 12 -21 C11 -32 1 -28 5 -17 C2 -14 -7 -22 -1 -29 M-11 -16 C-18 -24 -9 -28 -6 -20",
        Y,
        2.6,
    )
    path("M-7 -10 L-3 -11", G, 2.0)


def corner():
    # 一节红、黄如意头接一节蓝白退晕。
    shape("M-6 -8L91 -8Q41 -3 37 19Q28 9 23 16L18 22Q8 40 -8 86Z", L, 2.0, W)
    for c, w in [(D, 10), (B2, 6), (W, 2.0)]:
        path("M8 61 Q10 20 34 14 L61 8", c, w)
    with at(16, 16, 0.73, 0.73, 132):
        fire(A)
    with at(38, 8, 0.32, 0.45, 83):
        fire("#304881")
    with at(9, 37, 0.32, 0.45, 180):
        fire("#304881")
    path("M-2 9 Q1 4 6 2 Q-2 0 2 -2", G, 3.2)


def medallion():
    # 画内的一条龙首居上，四足横探，腹身下盘。中央小圆与两侧卷身分别落线。
    pts = [
        (2, -56),
        (4, -38),
        (-24, -31),
        (-48, -31),
        (-61, -44),
        (-65, -27),
        (-48, -9),
        (-10, -10),
        (25, -12),
        (44, -6),
        (49, 5),
        (39, 13),
        (13, 11),
        (4, 25),
        (9, 39),
        (26, 45),
        (42, 39),
        (54, 24),
        (42, 12),
    ]
    local = [(v[0], v[1]) for v in pts]
    serpent(local, 0.589)
    for c, w in [(L, 11), (G, 8), (Y, 1.88)]:
        path(
            "M-52 26 C-49 44 -15 55 -9 38 Q-2 18 -19 14 C-49 13 -51 7 -37 3 Q-13 -5 2 10 Q15 21 29 11",
            c,
            w,
        )
    for a in [-1, 1]:
        with at(0, 0, a, 1):
            for p in [
                "M10 -35 Q36 -33 40 -48 T57 -52",
                "M27 20 C54 30 62 18 64 5 Q75 14 67 27",
                "M42 -32 Q49 -50 67 -42 L73 -42",
                "M-6 33 Q-4 56 19 59 Q32 69 39 54",
            ]:
                path(p, L, 5)
                path(p, G, 3.7)
                path(p, Y, 1)
            with at(43, -41, 0.411, 0.408, -12):
                claw(0, 0, 0.82, 4)
            with at(42, 30, 0.478, 0.451, 21):
                claw(0, 0, 0.91, 19)
            for i in range(5):
                with at(0, -48, 1.0, 1.0, -28 + i * 12):
                    shape("M5 0 Q16 -3 25 -18 Q19 -1 35 -12 Q28 8 10 6 Z", G, 1.15, L)
    with at(1, -49, 0.678, 0.65, 91):
        head(0, 0, 0.902)
    for j in range(3):
        with at(1, -39, 1.0, 1.0, j * 12):
            path("M0 0 Q-10 -9 -16 1 Q-1 -3 -3 15", Y, 1.18)
    for x, y, a in [(1, 62, 1), (-64, 0, -1), (58, -22, -1), (-19, -63, 1), (21, 58, 1)]:
        with at(x, y, 0.53 * a, 0.53):
            path(
                "M-19 9 Q-17 -1 -12 3 C-16 -12 3 -11 4 0 C18 -9 24 8 8 8 L-4 11 Q13 1 1 1 Q-6 -5 -19 9",
                G,
                2.42,
            )


def grid():
    """画芯中间大、里外两圈略小，以实体格条遮出边界。"""
    for i in range(3):
        ground(256, 256, ["#396843", "#406743", "#3c7554"][i])
        for v, c in [
            (3, M),
            (7, T),
            (11, P),
            (13, "#609661"),
            (17, "#bf9851"),
            (19, "#97ae6b"),
            (21, ["#8ea778", "#9baf81", "#9db284"][i]),
        ]:
            box(v, v, 256 - v * 2, 256 - v * 2, c)
        for k in range(4):
            with at(128, 128, a=90 * k):
                with at(-100, -100, 1.00):
                    corner()
        for r, c in [
            (85, L),
            (82, Y),
            (80.2, "#9d7127"),
            (78.0, [D, "#163e9a", "#27488c"][i]),
            (74.8, ["#233979", "#223b8c", "#273d80"][i]),
        ]:
            dot(128, 128, r, c)
        with at(128, 129, 0.947 if i != 2 else 0.941, 0.957):
            medallion()
        finish("zgrid" + str(i), 256, 256, ["外圈天花 · 蓝地团龙", "二圈天花 · 蓝地团龙", "里圈天花 · 蓝地团龙"][i])


def knot():
    # 十二点与三、六、九点位置出一对卷头，交口围黄花和蓝心。
    ground(264, 264, S)
    for a in [0, 90, 180, 270]:
        with at(132, 132, a=a):
            for y, c in [(46, T), (21, M), (12, B), (2, W), (-3, E)]:
                shape(
                    "M-51 -15 H51 V"
                    + str(-57 - y)
                    + " L0 "
                    + str(-73 - y)
                    + " H-1 L-51 "
                    + str(-57 - y)
                    + "Z",
                    c,
                    0,
                )
            shape(
                "M-43 -47 Q-36 -66 -27 -61 Q-16 -80 0 -67 Q21 -80 26 -63 Q36 -65 43 -47 Q33 -23 0 -26 Q-33 -21 -43 -47",
                L,
                2.7,
                W,
            )
            for j in [-1, 1]:
                with at(0, -27, j * 0.738, 0.686, 0):
                    shape(
                        "M1 -3 Q12 -19 28 -18 C51 -19 45 -32 37 -32 C36 -57 16 -47 22 -36 C0 -46 -9 -30 7 -20 Q0 -3 1 -3",
                        A,
                        3.3,
                        Y,
                    )
                    path(
                        "M7 -15 C1 -26 12 -39 17 -29 C18 -22 12 -22 12 -25 M31 -37 C34 -26 26 -22 27 -31",
                        Y,
                        2.47,
                    )
                with at(55 * j, -55, 0.63 * j, 0.63, 0):
                    shape(
                        "M-32 5 L-39 -28 L-8 -18 Q5 -24 8 1 Q36 0 31 22 Q34 42 12 33 Q-1 34 -2 17 Q-29 30 -29 15Z",
                        R,
                        3.0,
                        W,
                    )
                    path(
                        "M-19 -13 Q-8 -14 -9 1 Q-14 14 -23 5 Q-25 0 -21 0 M1 7 C13 5 24 20 16 22 L9 15 M-2 2 Q4 18 -9 19",
                        Y,
                        3,
                    )
                    with at(-27, -39, 0.694, 0.847, -19):
                        fire(G)
            shape("M-27 0 L-42 -21 L-27 -23 L0 -39 L26 -24 L41 -22 L31 0Z", D, 1.0, B)
    for r, c in [(34, C), (32, L), (30, G)]:
        dot(132, 132, r, c)
    with at(132, 132):
        for j in range(12):
            with at(a=j * 30):
                shape("M-2 -8 L-6 -19 Q-9 -32 0 -32 Q11 -32 6 -19 L2 -7Z", G, 1.4, L)
                path("M0 -12 L0 -27", Y, 1.24)
    for r, c in [(12, L), (10, B), (8, D), (3.3, W)]:
        dot(132, 132, r, c)
    finish("zknot", 264, 264, "十字交点 · 红黄卷叶蓝花心")


def inner_band():
    """正仰展开后 30 度一对回转的描金形。轮廓按 CCTV4 00:05 上段，缺笔处作对称补线。"""
    ground(548, 244, "#1c3983")
    for d, c in [(3, "#18234d"), (6, "#927144"), (8, "#354576"), (13, "#243981"), (20, "#213b96")]:
        box(0, d, 548, 244 - d * 2, c)
    # 金线外缘小起伏不同于连续西番莲卷草。
    for s in [-1, 1]:
        with at(274, 0, s, 1):
            main = "M6 184 C24 177 28 171 40 179 Q56 180 64 166 Q60 150 78 151 C85 132 101 143 103 154 Q130 142 139 126 C120 116 135 91 153 102 Q165 85 142 77 Q138 63 122 68 Q108 55 92 69 Q75 66 73 78 C48 89 45 62 70 52 Q76 33 94 45 C106 26 119 43 121 52 Q132 35 143 55 C165 30 183 53 178 69 Q202 47 211 75 Q226 67 231 85 Q253 85 244 102 Q225 99 220 92 Q214 111 188 87 Q181 97 169 104 Q182 120 162 131 C172 147 150 161 139 152 Q147 166 168 165 C184 139 202 159 196 169 Q213 151 229 164 C238 147 253 160 240 176 Q219 199 195 180 Q165 196 130 175 C112 177 103 194 90 179 Q72 193 59 190 Q38 204 26 191 L13 194Z"
            shape(main, G, 2.1, "#ae7132")
            for d in [
                "M23 184 Q53 194 62 173 Q81 166 91 178 Q110 172 124 160 Q157 161 155 145 Q171 134 157 115 C180 84 180 79 155 76 Q136 56 107 62 C86 43 65 80 80 67",
                "M117 58 Q188 75 160 60 Q179 45 191 70 Q204 58 209 82 Q216 77 223 90",
                "M62 60 Q81 38 91 50 M160 172 Q181 172 188 161 Q209 178 234 169",
                "M102 151 Q88 169 77 157 M219 89 Q222 99 203 90 M132 119 C151 93 157 125 144 117",
            ]:
                path(d, Y, 3)
            for x, y, r in [
                (88, 161, 7.1),
                (112, 56, 6.2),
                (35, 187, 5.0),
                (156, 136, 7.6),
                (213, 173, 7.7),
                (187, 75, 6.4),
            ]:
                dot(x, y, r, G, L, 1.23)
                path(f"M{x-r+2} {y} q4 -7 10 0 q-4 8 -7 2", Y, 1.78)
    for d in [
        "M255 41 Q273 57 293 41 Q284 54 294 62 Q308 79 281 74 C285 95 247 89 254 71 Q241 72 249 60Z",
        "M0 186 Q15 182 23 177 Q9 174 12 162 Q19 152 4 144 L0 140Z",
        "M548 186 Q533 182 525 177 Q539 174 536 162 Q529 152 544 144 L548 140Z",
    ]:
        shape(d, G, 1.3, L)
    dot(274, 66, 7, G, Y, 2.7)
    finish("zring", 548, 244, "小井 · 石青地对卷金纹")


def flying():
    # 井口枋心的双凤朝着一朵红花。与外檐彩枋不同，尾羽不盘回，沿纵向展开。
    for j in range(7):
        y = j * 11 - 32
        with at(-19, 4, 1.0, 1.0, 0):
            line = f"M-8 {j-3} C-41 {y} -61 {y-27} -85 {y-4} S-144 {y+4} -151 {y-9} C-144 {y+12} -126 {y+13} -102 {y+1}"
            path(line, L, 5.24)
            path(line, Y, 2.6)
            with at(-149, y - 8, 0.423, 0.42, -43):
                shape("M-16 1 Q-20 -14 -5 -14 Q10 -15 16 2 Q0 14 -16 1", G, 2, Y)
                dot(-4, -3, 5, "#387a58", Y, 1.8)
    shape("M-43 -4 Q-23 -22 17 -16 Q47 -11 48 10 C22 30 -22 13 -43 -4Z", G, 2, L)
    for k in range(6):
        with at(22, 6, 0.91, 1.13, k * 6 - 36):
            shape("M0 4 C-52 -39 -91 -18 -95 -57 Q-62 -31 -27 -44 C-7 -35 -4 -28 0 4Z", G, 1.7, L)
            path("M-4 -2 Q-40 -40 -75 -41", Y, 1.6)
    for j in range(2):
        x = 14 + j * 14
        path(f"M{x} 8 q22 13 47 13 q23 -2 22 11 l-6 -4 M{x+66} 24 l2 8 M{x+66} 26 l15 -5", G, 3.0)
    for c, w in [(L, 16), (G, 13.7), (Y, 3.3)]:
        path("M20 7 C45 3 66 -12 59 -30 C55 -45 65 -49 83 -45", c, w)
    shape("M65 -46 Q71 -61 88 -51 L110 -44 L89 -44 Q75 -33 65 -46", G, 1.3, L)
    dot(81, -49, 3.2, D, W, 1.0)
    for k in range(5):
        with at(68, -47, a=k * 8 - 14):
            path("M3 0 Q-6 -8 -20 -6 Q-44 -1 -43 -14", Y, 2.3)
            dot(-42, -13, 2.3, G)
    for x, y in [(-5, 4), (2, 8), (-14, 4), (8, 6), (-6, 13)]:
        path(f"M{x-4} {y-3} q4 7 8 1", L, 1.47)


def edgezig(x, left, c):
    with at(x, 0, left, 1):
        shape("M0 0 H662 V256 H0 L-31 196 L2 129 L-31 66Z", c, 0)


def beam(feng):
    # 各画半幅，全梁横竖交替用双凤 / 双龙枋心。
    w = 1200
    h = 256
    c = S if feng else B
    d = B if feng else S
    ground(w, h, M)
    for x, col, lw in [
        (0, B, 92),
        (92, W, 9),
        (101, T, 9),
        (110, H, 13),
        (123, W, 5),
        (128, D, 113),
        (241, W, 7),
        (248, G, 9),
        (257, T, 19),
    ]:
        box(x, 0, lw, 256, col)
    with at(61, 108 if not feng else 128, 0.614, 0.568, -90):
        if feng:
            flying()
        else:
            dragon()
    for j in [0, 1]:
        with at(0, 128, -1 if j else 1, -1 if j else 1):
            if j:
                out.append('<g transform="translate(-365 0)">')
            for v in [0, 1]:
                x = 150 + v * 54
                shape(f"M{x} -117 H{x+36} V-5 L{x+18} 8 L{x} -5Z", T, 3.1, W)
                with at(x + 17, -56, 0.62, 0.72):
                    fire(G)
                flower(x + 17, -13, 11)
            if j:
                out.append("</g>")
    for i, g in enumerate([D, H, W, D, W, M, H, d]):
        edgezig(268 + [0, 6, 13, 21, 43, 50, 58, 69][i], 1, g)
    with at(479, 126, 1.033 if feng else 0.67, 1.03, -84 if feng else -77):
        if feng:
            dragon()
        else:
            flying()
    for k in range(4):
        x, y = [(367, 38), (579, 41), (364, 196), (571, 214)][k]
        with at(x, y, 0.413, 0.416, k * 90):
            fire(A)
        flower(x + (11 if k % 2 == 0 else -21), y + 12, 8.75, G)
    # 圭首倚角，重叠的蓝、月白、石绿退晕线。
    for i, g in enumerate([D, H, E, W, D, W, S, T, c]):
        edgezig(640 + [0, 9, 18, 27, 34, 54, 60, 71, 86][i], 1, g)
    for y in (1, -1):
        with at(0, 0 if y > 0 else h, 1, y):
            for j, s in enumerate([K, D, H, W, S, G]):
                box(712, [0, 4, 9, 13, 18, 24][j], 488, [5, 6, 5, 5, 6, 2][j], s)
    with at(960, 137, 1.286 if feng else 1.74, 1.291 if feng else 1.098):
        if feng:
            flying()
        else:
            dragon()
    for x, y, s, j in [
        (752, 58, 0.361, 1),
        (823, 203, 0.38, -1),
        (1124, 179, 0.44, 1),
        (1138, 71, 0.43, -1),
    ]:
        with at(x, y, s * j, s, -41):
            fire(R)
        dot(x + 19, y, 6, R, Y, 2)
        dot(x + 28, y + 7, 3.44, Y)
    with at(1200, 128):
        for j in range(4):
            with at(a=j * 90):
                shape("M0 -6 C-31 -29 -9 -46 -1 -45 Q24 -41 0 -6Z", A, 2.8, W)
                path("M0 -15 Q-12 -30 -1 -34 Q9 -30 2 -25", Y, 2.8)
        dot(0, 0, 14, G, Y, 3)
    finish("zfeng" if feng else "zlong", w, h, "井口梁 · 双凤半幅" if feng else "井口梁 · 双龙半幅")


def keyfret():
    # 柱头两间的箍头。镜像描画后不把折角挤进圆柱。
    for j in [0, 1]:
        ground(560, 258, B)
        for flip in [1, -1]:
            with at(0 if flip == 1 else 560, 0, flip, 1):
                for x, w, col in [
                    (0, 17, D),
                    (17, 19, E),
                    (36, 13, W),
                    (49, 8, T),
                    (57, 33, B),
                    (90, 8, W),
                    (98, 8, S),
                    (106, 74, M),
                    (173, 3, W),
                ]:
                    box(x, 0, w, 258, col)
                for t in [32, 95, 160, 225]:
                    with at(117, t):
                        shape("M0 -26H37L57 0L37 25H0Z", D, 3.0, W)
                        with at(27, 11, 0.512, 0.559):
                            fire(G)
                for e, c in [
                    (184, INK),
                    (193, W),
                    (202, S),
                    (211, D),
                    (221, H),
                    (228, W),
                    (239, T if not j else B),
                ]:
                    shape(f"M{e} 0 H281 V258 H{e} l-28 -65 l28 -64 l-28 -65 Z", c, 0)
        with at(280, 109 if not j else 129, 0.688 if not j else 0.827, 0.716, -87):
            if j:
                dragon()
            else:
                flying()
        finish("zang" + str(j), 560, 258, "弧梁 · 翎羽" if not j else "弧梁 · 云龙")


def redcolumn():
    ground(520, 562, "#bd3b2b")
    for i in range(4):
        for j in range(-1, 4):
            with at(12 + j * (520 / 3) + (i % 2) * 86, 71 + i * 140, 1.042, 1.09, -18 + (i % 3) * 11):
                for c, w in [(W, 7.27), ("#c78e4c", 2.82)]:
                    path(
                        "M-53 14 C-44 7 -52 -2 -34 -3 Q-23 -28 -4 -12 Q2 -29 21 -24 Q30 -22 31 -14 Q48 -16 48 -5 Q62 9 43 12 L29 11 Q20 25 3 13 Q-12 24 -17 13 L-28 14 Q-49 24 -61 14Z",
                        c,
                        w,
                        ("#5c9072" if (j + i) % 3 else "#51769c") if c == W else "none",
                    )
                    path(
                        "M-45 10 Q-34 7 -31 2 C-22 -14 -7 -7 -10 5 Q-15 12 -21 3 Q-26 18 -6 9 C8 -2 -9 -15 11 -18 Q26 -21 25 -8 L12 -9 Q35 -1 45 -7 Q48 -1 41 3 C22 4 19 14 8 8 M26 5 Q19 1 17 6 Q17 11 22 6",
                        c,
                        w * 0.74,
                    )
                dot(2, -1, 4.1, Y)
                path("M-28 -15 L-33 -22 M44 17 L52 20", Y, 1.85)
    finish("zpost", 520, 562, "井内贴饰 · 朱地五色流云")


def build():
    grid()
    knot()
    inner_band()
    beam(True)
    beam(False)
    keyfret()
    redcolumn()


if __name__ == "__main__":
    build()
