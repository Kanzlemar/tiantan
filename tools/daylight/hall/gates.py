"""按正面三开间与九间槛窗配置。每间四扇，上方三幅横披。格心、抹头、包角与铜环分件。"""
from kit import *
from doorcraft import carved

grp = "新作 04 · 南向五抹隔扇"
south = "新作 04 · 正中门扇"
win = "新作 04 · 三抹槛窗"
for s in [grp, win, south]:
    source[s] = "E117 明间正面及 C03 格眼。格心按实拍格眼，裙板、绦环据王贵祥说明补刻双面如意云。P06 校核面页分布，钉位和云头曲线为推绘。"


def endpoint(curve, steps):
    return np.array([curve(i / steps) for i in range(steps + 1)])


@lru_cache(None)
def flower(w, h, short=False):
    q = Mesh("格心")
    n = round(w / 0.137)
    r = round(h / 0.148)
    dx = w / n
    dz = h / r
    zbot = -h * 0.5
    # 每一点为相连六条短棂，按小格对角布置金钉。
    for i in range(n + 1):
        x = i * dx - w * 0.5
        q.box((x, 0, 0), (0.022, 0.046, h), DEEP, 0.001)
        if i == n:
            continue
        for j in range(r):
            z = zbot + j * dz
            for sign in (-1, 1):
                u = V(x + dx * 0.5, 0, z + dz * 0.5)
                a = V(x, 0.003 * sign, z + (0.5 - 0.5 * sign) * dz)
                b = V(x + dx, 0.003 * sign, z + (0.5 + 0.5 * sign) * dz)
                q.beam(a, b, 0.026, 0.031, RED)
                q.rod(a - Y * 0.018, b - Y * 0.018, 0.0036, CIN, 5)
                for p in (a, b):
                    q.ball(0.69 * p + 0.31 * u, (0.018, 0.014, 0.0145), DEEP, 6, 4)
            for p in [u, V(x, -0.003, z)]:
                q.rod(p - Y * 0.017, p - Y * 0.032, 0.013, OLDGOLD, 8, 0.0093)
            q.ball(u - Y * 0.03, (0.008, 0.004, 0.008), TYPEGOLD, 7, 4)
    for s in [-1, 1]:
        q.box((s * w / 2, 0, 0), (0.033, 0.061, h + 0.014), RED, 0.004)
        q.box((0, 0, s * h / 2), (w, 0.061, 0.038), RED, 0.004)
    # 将夹纱置于棂木中缝，内外两侧皆能读出六方格眼。I024 反向透光。
    q.screen(0, 0.002, -h * 0.5, w, h, ICE)
    return q


def gild(q, x, y, z, w, h, s=0.19):
    hatch(q, x, y, z, w, h, [(0.014, DARK), (0.014, BRASS), (0.021, DEEP), (0.016, RED)])
    # 连续金边压圆角，四隅的宽边在竖梃与横抹上分叉收头。
    for vx in (-1, 1):
        for vz in (-1, 1):
            a = x + vx * (w / 2 - 0.052)
            b = z + vz * (h / 2 - 0.052)
            for t in [0, 1]:
                length = s if not t else s * 0.896
                q.box(
                    (
                        a - vx * t * (length * 0.5 - 0.023),
                        y - 0.014,
                        b - vz * (1 - t) * (length * 0.5 - 0.023),
                    ),
                    (length if t else 0.053, 0.012, 0.053 if t else length),
                    GOLD,
                    0.004,
                )
                q.rod((a, y - 0.02, b), (a, y - 0.029, b), 0.012, BRASS, 9)
        if h > 0.84:
            for side in [vx]:
                a = x + side * (w / 2 - 0.052)
                q.box((a, y - 0.011, z), (0.056, 0.016, 0.377), BRASS, 0.006)
                for e in (-1, 1):
                    q.ball((a, y - 0.012, z + 0.179 * e), (0.032, 0.01, 0.049), GOLD, 10, 5)


def transom(w):
    q = Mesh("三格横披 · 额下")
    q.box((0, 0, 4.074), (w, 0.313, 0.128), RED, 0.012)
    q.box((0, 0, 3.304), (w, 0.312, 0.136), DEEP, 0.011)
    for i in [-1, 0, 1]:
        u = i * w / 3
        v = w / 3 - 0.027
        for s in [-1, 1]:
            q.box((u + s * (v / 2 - 0.028), 0, 3.685), (0.083, 0.2, 0.695), RED, 0.004)
            q.box((u, 0, 3.686 + s * 0.272), (v, 0.223, 0.102), RED, 0.004)
        wi = v - 0.155
        hi = 0.534
        q.add(flower(wi - 0.096, hi - 0.096, True), T(u, -0.067, 3.686))
        gild(q, u, -0.099, 3.686, wi, hi, 0.179)
    return q


def leaf(w, door, side, handle):
    q = Mesh("五抹隔扇 · 单扇" if door else "三抹槛窗 · 单扇")
    low = 0.164 if door else 1.414
    for x in (-1, 1):
        q.box((x * (w * 0.5 - 0.054), 0, (low + 3.248) * 0.5), (0.108, 0.197, 3.248 - low), RED, 0.008)
        q.box(
            (x * (w * 0.5 - 0.057), -0.106, (low + 3.248) * 0.5), (0.04, 0.024, 3.248 - low), CIN, 0.005
        )
        q.box(
            (x * (w * 0.5 - 0.102), -0.099, (low + 3.248) * 0.5),
            (0.024, 0.022, 3.248 - low),
            DEEP,
            0.004,
        )
    for z in [0.204, 0.373, 1.173, 1.426, 3.19] if door else [1.446, 1.652, 3.19]:
        q.box((0, 0, z), (w - 0.063, 0.194, 0.086), RED, 0.005)
        q.box((0, -0.093, z - 0.016), (w - 0.093, 0.018, 0.025), DEEP, 0.003)
        q.box((0, -0.099, z + 0.023), (w - 0.124, 0.017, 0.011), OLDGOLD, 0.003)
    z1 = 1.49 if door else 1.704
    wx = w - 0.211
    h = 3.139 - z1
    z = z1 + h * 0.5
    q.add(flower(wx - 0.094, h - 0.089), T(0, -0.055, z))
    gild(q, 0, -0.095, z, wx, h, 0.209)
    if not door:
        q.box((0, 0, 1.554), (w - 0.12, 0.158, 0.148), RED, 0.006)
        return q
    q.box((0, 0, 0.788), (w - 0.147, 0.16, 1.212), DEEP, 0.011)
    for z, hh in [(0.286, 0.098), (0.772, 0.709), (1.295, 0.133)]:
        q.box((0, -0.081, z), (w - 0.221, 0.052, hh), RED, 0.01)
        if hh > 0.41:
            q.box((0, -0.109, z), (w - 0.322, 0.045, hh - 0.111), CIN, 0.008)
            hatch(q, 0, -0.132, z, w - 0.251, hh, [(0.024, DEEP), (0.009, OLDGOLD), (0.032, RED)])
        else:
            q.box((0, -0.102, z), (w - 0.286, 0.036, hh - 0.041), CIN, 0.003)
    q.add(carved(w), I)
    if handle:
        x = side * (w * 0.5 - 0.116)
        q.box((x, -0.134, 1.28), (0.196, 0.042, 0.223), BRASS, 0.011)
        for j, a in seq(8):
            pos = V(x + 0.105 * cos(a), -0.166, 1.28 + 0.105 * sin(a))
            q.ball(pos, (0.044, 0.017, 0.043), OLDGOLD, 10, 7)
            q.ball(pos - 0.012 * Y, (0.031, 0.015, 0.028), BRASS, 9, 6)
        q.rod((x, -0.167, 1.28), (x, -0.224, 1.28), 0.089, BRASS, 27, 0.056)
        q.rod((x, -0.221, 1.28), (x, -0.25, 1.28), 0.033, OLDGOLD, 15)
        q.add(Mesh().torus((0, 0, 0), 0.096, 0.014, BRASS, 48, 9), T(x, -0.242, 1.195) @ Rx(pi / 2))
    else:
        for z in [1.255, 0.293, 2.73]:
            for s in [-1, 1]:
                q.box((s * (w * 0.5 - 0.049), -0.119, z), (0.081, 0.018, 0.091), GOLD, 0.004)
    return q


def body():
    w = 2 * 12.1 * sin(pi / 12) - 0.512
    tr = transom(w)
    frame = Mesh("槛框 · 朱漆")
    for sign in (-1, 1):
        frame.box((sign * w * 0.5, 0, 1.99), (0.166, 0.302, 4.072), RED, 0.012)
        frame.box((sign * w * 0.5, -0.15, 2.113), (0.077, 0.02, 3.91), DEEP, 0.004)
    frame.box((0, 0, 0.094), (w + 0.07, 0.336, 0.188), DEEP, 0.012)
    frame.box((0, -0.132, 0.164), (w, 0.112, 0.052), OLDGOLD, 0.007)
    wall = Mesh("槛墙 · 蓝琉璃条砖")
    wall.box((0, 0.02, 0.77), (w, 0.582, 1.253), BSH, 0.009)
    for k in range(8):
        nl = 11 - (k & 1)
        for j in range(nl):
            b = 0.217 + 0.141 * k
            wall.box(
                ((j + 0.5) * w / nl - w * 0.5, -0.253, b),
                (w / nl - 0.009, 0.108, 0.136),
                BLUE,
                0.004,
                light=0.641 + 0.201 * rng.random(),
            )
    for z, h, mt, l in [
        (0.17, 0.156, BSH, 0.671),
        (1.283, 0.065, BSH, 0.637),
        (1.342, 0.088, BLUE, 0.739),
        (1.401, 0.054, BLITE, 0.755),
    ]:
        wall.box((0, 0, z), (w, l, h), mt, 0.008)
    df = [leaf(w / 4 - 0.011, True, 1 if j == 1 else -1, j in (1, 2)) for j in range(4)]
    wf = leaf(w / 4 - 0.011, False, 1, False)
    for i, a in seq(12):
        door = i in (11, 0, 1)
        gr = grp if door else win
        tf = arcpos(12.1 * cos(pi / 12), a - pi / 2, 5.72)
        emit(frame, gr, tf)
        emit(tr, gr, tf)
        if not door:
            emit(wall, gr, tf)
        for j in range(4):
            x = w * (j / 4 - 0.375)
            title = f"第{i+1:02d}间 · 第{j+1}扇"
            pose = tf @ T(x, 0, 0)
            if door and j in [1, 2]:
                sign = 1 if j == 1 else -1
                pivot = w * 0.125 - 0.019
                pose = pose @ T(-sign * pivot, 0, 0) @ Rz(sign * radians(89.5)) @ T(sign * pivot, 0, 0)
            emit(df[j] if door else wf, south if door and j in [1, 2] else gr, pose, title)


if __name__ == "__main__":
    body()
    export("gates")
