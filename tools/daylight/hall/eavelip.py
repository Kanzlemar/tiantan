"""按 F120、E171 和 E125 梳理檐口的遮挡顺序。"""
from kit import *

NUM = (336, 300, 216)


def fascia(ro, z, tint):
    q = Mesh("大连檐与小连檐 · 朱漆带")
    for r1, r2, h, d, ma in [
        (-0.304, 0.006, -0.198, 0.201, tint),
        (-0.269, 0.007, -0.192, 0.009, tint),
        (-0.282, 0.006, -0.248, 0.055, tint),
        (-0.238, -0.041, -0.285, 0.051, DEEP),
        (-0.81, -0.065, -0.287, 0.196, RED),
        (-0.419, -0.059, -0.157, 0.064, CIN),
        (-0.362, -0.063, -0.108, 0.038, DEEP),
        (-0.517, -0.156, -0.425, 0.165, DEEP),
        (-0.556, -0.26, -0.477, 0.064, CIN),
        (-0.69, -0.278, -0.501, 0.033, RED),
    ]:
        q.ring((0, 0, z + h), ro + r1, ro + r2, d, ma, 494, bev=0.008)
    for r, h, t, c in [
        (-0.062, -0.283, 0.006, CIN),
        (-0.067, -0.148, 0.007, RED),
        (-0.276, -0.486, 0.007, DEEP),
    ]:
        rond(q, ro + r, z + h, t, c, 576, 6)
    return q


def section_square(green):
    m = TEAL if green else INDIGO
    q = Mesh("方飞椽 · 金万字")
    # F120 第 988 列起的飞椽端面，四个方向各先折向左，再平行抵达方框。
    # 四条斜接金线同心旋转，交接区错开 0.1 mm，避免金色同面闪烁。
    q.beam((0, 0.021, 0), (0, 1.79, 0.194), 0.154, 0.162, TEAL, 0.004)
    q.box((0, 0.013, 0), (0.157, 0.046, 0.166), m, 0.0036)
    q.box((0, -0.011, 0), (0.151, 0.007, 0.153), TYPEGOLD, 0.0017)
    q.box((0, -0.015, 0), (0.132, 0.008, 0.134), 94, 0.0016)
    q.box((0, -0.0207, 0), (0.0122, 0.0042, 0.0122), TYPEGOLD, 0.00035)
    for j in range(4):
        p = Mesh()
        p.box((0.0192, -0.0206, 0), (0.0275, 0.0042, 0.0116), TYPEGOLD, 0.00032)
        p.box((0.0333, -0.0205, 0.0169), (0.0116, 0.0041, 0.0453), TYPEGOLD, 0.00038)
        p.box((0.054, -0.02059, 0.03365), (0.0331, 0.0041, 0.0118), TYPEGOLD, 0.00032)
        q.add(p, Ry(j * pi / 2))
    for j in range(2):
        for f in (-1, 1):
            q.beam(
                (f * 0.07, 0.061, -0.077 + j * 0.15),
                (f * 0.07, 1.19, 0.046 + j * 0.15),
                0.011,
                0.009,
                NAVY,
                0.001,
            )
    for y, sz in [(0.23, 0.036), (0.468, 0.024)]:
        q.rod((0, y, -0.073 + 0.108 * y), (0, y, -0.091 + 0.108 * y), sz, OLDGOLD, 19)
    return q


def section_round(variant):
    q = Mesh("圆檐椽 · 蓝绿退晕与金顶")
    width = 0.076 if variant != 2 else 0.077
    base = INDIGO if variant == 0 else TEAL
    q.rod((0, 0.03, 0), (0, 1.96, 0.503), width, base, 19)
    for y, z, r, m in [
        (0.04, -0.011, width + 0.002, base),
        (-0.011, -0.024, 0.075, base),
        (-0.024, -0.033, 0.065, JADE if variant else INDIGO),
        (-0.033, -0.041, 0.054, LIGHTBLUE if variant == 0 else LIME),
        (-0.041, -0.046, 0.0465, PALE),
        (-0.046, -0.049, 0.0267, TYPEGOLD),
    ]:
        q.rod((0, y, 0), (0, z, 0), r, m, 32)
    q.ball((0, -0.049, 0), (0.025, 0.008, 0.025), BRASS, 20, 8)
    return q


def build():
    fly = [section_square(True), section_square(False)]
    cap = [section_round(0), section_round(1)]
    for j in range(3):
        ro, _, h, *_ = ROOFS[j]
        z = 5.72 + h
        g = "新作 10 · " + "下中上"[j] + "檐 · 连檐与飞椽"
        source[g] = "E171、F120、E125 比对圆椽端面蓝绿相间的退晕与方头金万字。C07 可见另一寿字图样，另存备查。排列取模型视觉拟合。"
        emit(fascia(ro, z, 226 + j), g)
        for i, a in seq(NUM[j], 0.5):
            emit(fly[i % 2], g, arcpos(ro - 0.049, a, z - 0.338), b=0.958 + 0.04 * rng.random())
            emit(cap[i % 2], g, arcpos(ro - 0.342, a, z - 0.59), b=0.965 + 0.04 * rng.random())
        # 较暗的檐内，遮挡原望板的切面。留足椽子的进深。
        q = Mesh("衬板 · 椽缝")
        q.lathe((0, 0, 0), [(ro - 1.896, z - 0.121), (ro - 0.286, z - 0.521)], DEEP, 576)
        emit(q, g)


if __name__ == "__main__":
    build()
    export("eavelip")
