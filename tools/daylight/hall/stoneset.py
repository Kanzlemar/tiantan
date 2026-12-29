"""殿心铺地。I006 I014 I017 I024 显示环形扇面、外围错缝方料和晕散的反射。
九道环采用《天坛》介绍材料第9页，具体进深、分块与磨损分布按照片估计。
保留中心圆石天然纹理，不贴龙凤雕刻图案。"""
from kit import *
import random, math

rn = random.Random(231)
PAV = 217
CORE = 218
JOINT = 219
Z0 = 5.72
R0 = 0.672
R1 = 4.796
R2 = 11.77


def tile(q, f, nx, ny, w, h, albedo=1.0):
    # 块面边缘轻磨圆，随机的微小高低只影响反光。底缝由灰色基层承接。
    x, y = f(0.5, 0.5)
    polish = 0.45 + 0.46 * math.exp(-((x / 2.49) ** 2 + ((y + 2.579) / 6.3) ** 2))
    tilt, ty = rn.uniform(-0.00061, 0.00066), rn.uniform(-0.0007, 0.0009)
    height = 0.0281 + rn.uniform(-0.00077, 0.0016)
    hollow = rn.uniform(0.00034, 0.0014) * polish

    def axis(d, n):
        b = min(0.175, 0.0075 / max(d, 0.013))
        return np.r_[0, b * 0.363, np.linspace(b, 1 - b, n + 1), 1 - b * 0.29, 1.0]

    aa = axis(w, nx)
    bb = axis(h, ny)
    data = []
    for a in aa:
        row = []
        for b in bb:
            px, py = f(a, b)
            edge = max(0.0, 1.0 - max(0.0, min(a * w, (1 - a) * w, b * h, (1 - b) * h)) / 0.0075)
            falloff = math.sin(pi * a) ** 2 * math.sin(pi * b) ** 2
            z = height + tilt * (a - 0.5) + ty * (b - 0.5) - 0.00292 * edge**2 - hollow * falloff
            row.append((px, py, z))
        data.append(row)
    t = np.array(data)
    du, dv = np.gradient(t, axis=(0, 1))
    normal = np.cross(du, dv)
    normal /= np.maximum(np.linalg.norm(normal, axis=2)[:, :, None], 1.0e-16)
    reversed = normal[len(aa) // 2, len(bb) // 2, 2] < 0
    if reversed:
        normal *= -1
    for i in range(len(aa) - 1):
        for j in range(len(bb) - 1):
            v = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if reversed:
                v = v[::-1]
            coords = [t[x, y] for x, y in v]
            q.face(
                coords,
                PAV,
                uv=[(x * 0.39, y * 0.39) for x, y, z in coords],
                n=[normal[x, y] for x, y in v],
                light=albedo,
            )


def radial():
    q = Mesh("殿心圆石 · 天然石理与磨光边缘")
    q.cyl((0, 0, 0.005), R2, 0.017, JOINT, 256)
    q.cyl((0, 0, 0.011), R0, 0.017, CORE, 200, bevel=0.0025)
    q.torus((0, 0, 0.024), R0 + 0.003, 0.00217, JOINT, 192, 6)
    emit(q, "新作 18 · 殿心铺地", T(0, 0, Z0))
    for i in range(9):
        q = Mesh("扇面 · 第%02d重" % (i + 1))
        a = R0 + 0.005 + (R1 - R0) * i / 9
        b = R0 + (R1 - R0) * (i + 1) / 9 - 0.001
        n = max(10, round((a + b) * pi / 0.637))
        for k, start, end in span(n, pi * 0.333 * (i % 3), pi * 0.333 * (i % 3) + tau):

            def project(u, v):
                rad = lin(a, b, u)
                phi = lin(start + 0.00271 / rad, end - 0.00247 / rad, v)
                return rad * cos(phi), rad * sin(phi)

            tile(q, project, 3, 6, b - a, (b + a) * pi / n, rn.uniform(0.824, 1.159))
        emit(q, "新作 18 · 殿心铺地", T(0, 0, Z0))


def outside():
    # 矩形石料的边界沿内圆和外壁裁切。
    for i in range(2):
        q = Mesh("扇面外铺地 · 南北交错 " + str(i + 1))
        sign = 1 if i == 0 else -1
        w = 0.845
        h = 0.594
        for j in range(-20, 20):
            lo = max(j * h + 0.0026, -R2 + 0.002)
            hi = min(j * h + h - 0.0024, R2 - 0.003)
            if hi <= lo:
                continue
            for k in range(15):
                a = w * k - (j % 2) * 0.5 * w + 0.0024
                b = a + w - 0.0049
                if a > R2:
                    continue
                r1 = R1 + 0.003
                r2 = R2 - 0.001

                def edges(y):
                    return max(
                        0.0 if (j % 2) else 0.0027, a, math.sqrt(max(0.0, r1 * r1 - y * y))
                    ), min(b, math.sqrt(max(0.0, r2 * r2 - y * y)))

                intervals = [lo, hi]
                for r in (r1, r2):
                    for x in [max(0.001, a), b]:
                        if x > r:
                            continue
                        y = math.sqrt(max(0.0, r * r - x * x))
                        intervals.extend(t for t in [y, -y] if lo + 0.00001 < t < hi - 0.00001)
                intervals.sort()
                tone = rn.uniform(0.868, 1.12)
                for y0, y1 in zip(intervals, intervals[1:]):
                    x0, x1 = edges((y0 + y1) * 0.5)
                    if y1 - y0 < 0.006 or x1 - x0 < 0.012:
                        continue

                    def project(u, v):
                        y = lin(y0 + 0.00006, y1 - 0.00006, v)
                        ll, rr = edges(y)
                        return sign * lin(ll, max(ll + 0.0001, rr), u), y

                    tile(q, project, 3, 5 if x0 > a + 0.01 else 3, x1 - x0, y1 - y0, tone)
        emit(q, "新作 18 · 殿心铺地", T(0, 0, Z0))


if __name__ == "__main__":
    source["新作 18 · 殿心铺地"] = "I006 I014 I017 I024。《天坛》材料第9页给出扇形九重，殿心圆石另据北京日报。其余分缝、块宽和表面凹度为视觉估计。"
    radial()
    outside()
    export("stoneset")
