"""三层琉璃屋面。几何面、瓦厚、搭口、勾头、滴水和钉帽各有独立剖面。
推算瓦距仅用于控制视觉密度。E125、E171、F120、Y16。严禁当作测绘值。
"""
from tilework import *
from design import trim

# 分层近距拟合值按十二开间就近归整。模型中能随时更换瓦距，不固化为史实。
FILES = (288, 252, 180)
COURSES = (21, 22, 36)
GAP_END = 0.027
sheets = {}


def surface(j, u):
    ro, ri, h0, h1, p, n, rib = ROOFS[j]
    r = ro + (ri - ro) * u
    z = 5.72 + h0 + (h1 - h0) * (0.39 * u + 0.61 * np.maximum(0.0, u) ** p)
    if j == 2:
        t = np.clip((5.55 - r) / 4.15, 0, 1)
        z -= 0.591 * t * t * (3.0 - 2.0 * t)
    return r, z + trim(j, u)


def section(j, x):
    r, z = surface(j, x)
    a, b = surface(j, x + 0.0001)
    y, h = surface(j, x - 0.0001)
    up = np.arctan2(b - h, y - a)
    return r, z, np.cos(up), np.sin(up)


def skin(q, j, row, kind, phase=0, light=1.0):
    # 纵向先做瓦头的磨圆与底边，接着抬高上片，压住下片。各片可拆。
    n = FILES[j]
    m = COURSES[j]
    pitch = tau / n
    step = 1.0 / m
    k = kind == "筒"
    L = 18 if k else 16
    svals = [-0.025, -0.019, -0.004, 0.019, 0.067, 0.13, 0.46, 0.81, 0.981, 1.024, 1.064]
    top = [0.001, 0.012, 0.019, 0.021, 0.017, 0.009, 0.004, 0.001, -0.004, -0.009, -0.012]
    if row == 0:
        svals[:3] = [-0.117, -0.103, -0.066] if k else [-0.071, -0.059, -0.041]
        top[:4] = [0.003, 0.006, 0.008, 0.009]
    if row == m - 1:
        svals[-2:] = [0.994, 1.0]
        top[-2:] = [-0.004, -0.004]
    t, h = np.meshgrid(np.linspace(-1, 1, L + 1), np.array(svals))
    x = (row + h) * step
    rr, z, cs, ss = section(j, x)
    w = rr * pitch
    hh = np.array(top)[:, None] * np.minimum(1.0, w / 0.24)

    def local(bottom):
        if k:
            phi = t * 1.515
            radius = 0.263 * w + hh * 0.33 - 0.013 * bottom * np.minimum(1.0, w / 0.16)
            dx = radius * np.sin(phi)
            dz = radius * np.cos(phi) + 0.008 + hh - 0.006 * bottom
        else:
            dx = t * 0.5019 * w
            dz = (-0.102 + 0.142 * t * t) * w + hh - 0.021 * bottom
        localr = rr + dz * ss
        a = phase + np.arctan2(dx, localr)
        if not k:
            a = phase + t * pitch * 0.50061
        return np.stack([localr * np.sin(a), -localr * np.cos(a), z + dz * cs], axis=-1)

    v = local(0.0)
    v1 = local(1.0)
    v0 = len(q.v) // 10
    vol(q, v, BLITE if k else BLUE)
    vol(q, v1[::-1], BSH)
    for aa, bb in [(v1[0], v[0]), (v[-1], v1[-1]), (v[:, -1], v1[:, -1]), (v1[:, 0], v[:, 0])]:
        vol(q, np.stack([aa, bb]), BLUE if k else BSH)
    verts = np.frombuffer(q.v, "f").reshape(-1, 10)
    verts[v0:, 9] *= light * (0.979 + (0.015 if k else 0.019) * sin((j + row) * 1.748))


def coverage(j):
    n = FILES[j]
    num = COURSES[j]
    pitch = tau / n
    label = "下中上"[j]
    g = "新作 08 · " + label + "檐 · 仰覆琉璃"
    source[g] = "E125、E171、F120 瓦垄与搭接。模型檐口取 %d 垄作视觉近似，非实测。板瓦上覆筒瓦。" % n
    if j == 2:
        source[g] += "Y16 记述近顶数垄合为一板。这里选每五垄一板。"
    cutoff = num if j != 2 else num - 7
    for kind in ["板", "筒"]:
        q = Mesh(label + "檐 · " + kind + "瓦逐排")
        ranges = []
        for a in range(cutoff):
            v0 = len(q.v) // 10
            skin(q, j, a, kind)
            ranges.append([v0, len(q.v) // 10])
        sheets[q.name] = dict(type=kind, rows=ranges)
        for i, a in seq(n, 0 if kind == "筒" else 0.5):
            name = label + "檐 · " + kind + "瓦 · 第%03d垄" % (i + 1)
            emit(q, g, Rz(a), s=name, b=0.926 + 0.089 * rng.random())
    if cutoff < num:
        # 近顶板，五条瓦垄下方连成一个烧制底胎，保留表面起伏。
        topg = g + " · 合垄"
        source[topg] = "Y16。示意五垄合为琉璃板，起止半径、分界线与工序按模型估算。"
        for row in range(cutoff, num):
            q = Mesh("近顶琉璃板 · 第%02d排" % (row + 1))
            for k in range(5):
                skin(q, j, row, "板", (k + 0.5) * pitch, 0.95)
                skin(q, j, row, "筒", k * pitch, 1)
            lower = np.linspace(row / num, (row + 1) / num, 5)
            r, z = surface(2, lower)
            ang = -pi / 2 + 0.001
            pr = list(zip(r, z - 0.014))
            pr += list(zip(r[::-1], z[::-1] - 0.084))
            pr.append(pr[0])
            q.lathe((0, 0, 0), pr, BSH, 40, ang, ang + 5 * pitch - 0.002, end=True)
            for i, a in seq(n // 5):
                emit(q, topg, Rz(a), s=q.name + " · 第%02d片" % (i + 1), b=0.917 + 0.089 * rng.random())
    r, h = surface(j, 0)
    step = r * pitch
    # 筒口外圆和瓦当同轴。勾头立面与相邻滴水的最低点错开。
    q = roll(r + 0.041, h + 0.001, step * 0.263)
    v = scallop(r + 0.048, h + 0.002, step)
    gc = "新作 09 · " + label + "檐 · 瓦当和滴水"
    source[gc] = "E171、F120、C15、E125。勾头为圆盘，滴水为叠弧收尖。龙纹轮廓为手绘推定。"
    for i, a in seq(n):
        emit(q, gc, Rz(a), s=label + "檐 · 勾头%03d" % (i + 1), b=0.93 + 0.093 * rng.random())
        emit(
            v, gc, Rz(a + pitch * 0.5), s=label + "檐 · 滴水%03d" % (i + 1), b=0.931 + 0.085 * rng.random()
        )


def generate():
    medallion.top = medallion()
    pendants.top = pendants()
    for j in range(3):
        coverage(j)
    (D / "tiles.json").write_text(json.dumps(sheets, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    generate()
    export("roof")
