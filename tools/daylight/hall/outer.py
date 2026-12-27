"""下檐上凤下龙，隔间交替。额枋朝外曲面分稿，三珠板、圆椽退晕在不同深度。"""
from kit import *

g = "新作 02 · 下檐和玺"
source[g] = "E117 正面与 C77 明间手稿、C03 次间、C07 柱头、U00 金线局部。明间上下作凤、龙，左右交替。"


def frame(idx):
    q = Mesh("明间 · 凤龙和玺" if idx == 0 else "次间 · 龙凤和玺")
    r = 12.27
    h = 11.61
    b = 9.846
    half = pi / 12
    q.ring((0, 0, b), r - 0.54, r, 1.687, TEAL, 55, -half, half)
    for k, (z, top) in enumerate([(b + 0.034, b + 0.58), (b + 0.90, b + 1.524)]):
        ma = PAINT_D if k == idx else PAINT_F
        q.lathe((0, 0, 0), [(r + 0.031, z), (r + 0.031, top)], ma, 88, -half + 0.0336, half - 0.0336)
        q.lathe((0, 0, 0), [(r - 0.544, top), (r - 0.544, z)], ma, 46, -half, half)
        for v in [z, top]:
            q.ring((0, 0, v - 0.012), r - 0.041, r + 0.052, 0.024, INDIGO, 66, -half, half, 0.005)
            q.torus((0, 0, v), r + 0.05, 0.008, OLDGOLD, 56, 5, -half, half)
    q.ring((0, 0, b + 0.583), r - 0.03, r + 0.031, 0.303, DEEP, 53, -half, half, 0.016)
    q.lathe(
        (0, 0, 0),
        [(r + 0.045, b + 0.592), (r + 0.045, b + 0.879)],
        RUBY,
        90,
        -half + 0.032,
        half - 0.032,
        uv=(3, 1),
    )
    for z, d, m in [
        (b + 0.585, 0.025, OLDGOLD),
        (b + 0.888, 0.023, OLDGOLD),
        (b + 0.044, 0.041, INDIGO),
        (b + 0.008, 0.029, RED),
    ]:
        q.ring((0, 0, z - 0.011), r - 0.25, r + 0.045, d, m, 66, -half, half, 0.004)
    for z, w, c in [
        (h - 0.216, 0.199, INDIGO),
        (h - 0.268, 0.047, JADE),
        (h - 0.057, 0.022, OLDGOLD),
        (h - 0.035, 0.094, CIN),
    ]:
        q.ring((0, 0, z), r - 0.61, r + 0.184, w, c, 65, -half, half, 0.008)
    q.lathe(
        (0, 0, 0), [(r + 0.195, h - 0.213), (r + 0.195, h - 0.008)], HXR, 52, -half, half, uv=(9, 1)
    )
    q.lathe(
        (0, 0, 0), [(r - 0.167, h + 0.039), (r - 0.167, h + 0.881)], HXP, 98, -half, half, uv=(7, 1)
    )
    q.ring((0, 0, h + 0.06), r - 0.31, r - 0.17, 0.86, DEEP, 64, -half, half)
    return q


def capital():
    q = Mesh("檐柱 · 柱头团龙与出榫")
    q.lathe((0, 0, 0), [(0.409, 0.0), (0.41, 1.53)], TEAL, 96)
    q.lathe((0, 0, 0), [(0.417, 0.006), (0.417, 1.512)], CIR, 96, -pi * 0.5 - 0.842, -pi * 0.5 + 0.842)
    for z, r, w, m in [
        (0, 0.417, 0.013, OLDGOLD),
        (0.033, 0.416, 0.009, BRASS),
        (1.496, 0.416, 0.015, TEAL),
    ]:
        rond(q, r, z, w, m, 64, 6)
    for x in [-0.387, 0.387]:
        q.box((x, -0.196, 0.738), (0.13, 0.202, 1.49), INDIGO, 0.008)
        q.box((x, -0.305, 0.738), (0.093, 0.021, 1.48), JADE, 0.005)
        q.box((x, -0.318, 0.738), (0.033, 0.015, 1.469), LIGHTBLUE, 0.003)
    q.box((0, -0.189, 0.735), (0.184, 0.698, 0.229), TEAL, 0.008)
    for y, d, w, h, mt in [
        (-0.542, 0.018, 0.186, 0.229, TYPEGOLD),
        (-0.552, 0.009, 0.148, 0.196, INDIGO),
        (-0.562, 0.01, 0.118, 0.152, TEAL),
        (-0.571, 0.009, 0.034, 0.103, BRASS),
    ]:
        q.box((0, y, 0.735), (w, d, h), mt, 0.003)
    return q


def rafters(r, h):
    q = Mesh("圆椽 · 石青地寿字")
    q.rod((0, 0.074, 0), (0, -0.01, 0), 0.088, TEAL, 32)
    q.rod((0, -0.01, 0), (0, -0.021, 0), 0.082, INDIGO, 32)
    disk(q, (0, -0.0214, 0), 0.081, SEAL, 44)
    return q


def paintall():
    arr = [frame(0), frame(1)]
    cap = capital()
    for i, a in seq(12):
        emit(arr[i % 2], g, Rz(a - pi / 2))
        emit(cap, g, arcpos(12.1, a + pi / 12, 9.846))
    for j, d in enumerate(ROOFS):
        r, ri, h, h1, p, n, rib = d
        gc = "新作 03 · " + "下中上"[j] + "檐椽头"
        source[gc] = "C07 局部蓝地寿纹圆椽，C15 飞椽对照。此处不改原有方飞椽端。"
        cap = rafters(r, h)
        for i, a in seq(240, 0.5):
            emit(cap, gc, arcpos(r - 0.414, a, 5.72 + h - 0.56))


if __name__ == "__main__":
    paintall()
    export("outer")
