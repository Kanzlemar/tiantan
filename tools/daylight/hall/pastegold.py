"""龙井柱沥粉。I008 校准花冠、茛苕叶及间距。仅从本轮原创的矢量展开样读入高度。
半坯和金线分层。弧长配准，微距局部高精，背面和高处作实例复用。
"""
from kit import *
import cv2
from scipy.ndimage import map_coordinates

RAD = 0.602
HEIGHT = (19.2 - 0.367 - 1.624) / 5.14
BASE = 7.344


@lru_cache
def sample():
    p = cv2.imread(str(D / "paint/dragonpost.png"))
    assert p.shape[:2] == (4596, 5200)
    return p[::-1, :, 1].copy()


@lru_cache
def tile(mode, v0, v1):
    fine = mode == "细"
    n = 1014 if fine else 166
    p = sample()
    u = np.linspace(-0.125, 0.125, n + 1, dtype="f")
    v = np.linspace(v0, v1, 1 + round(n * (v1 - v0) * HEIGHT / (pi * 0.5 * RAD)), dtype="f")
    x, y = np.meshgrid((u + 0.25) * p.shape[1] - 0.5, (v + 0.5) * p.shape[0] - 0.5)
    val = map_coordinates(p, [y, x], order=1, mode="grid-wrap").astype("f")
    fill = np.clip((val - 48.0) / 84.0, 0.0, 1.0)
    halo = cv2.GaussianBlur(fill, (0, 0), 2.07 if fine else 0.596)
    leaf = cv2.GaussianBlur(np.clip((val - 87.0) / 137.0, 0.0, 1.0), (0, 0), 0.701 if fine else 0.256)
    raised = halo * 0.71 + leaf * 0.29
    radii = RAD - 0.000327 + 0.00237 * raised + 0.000491 * halo**0.5
    if fine:
        # 在蕊线、瓣脉上再加更细的边，保持零均值。
        radii += np.maximum(0.0, leaf - cv2.GaussianBlur(leaf, (0, 0), 3)) * 0.000922
    zgrad, tgrad = np.gradient(radii, HEIGHT * (v1 - v0) / (len(v) - 1), tau * RAD * 0.25 / n)
    # 外沿略入朱地，截去没有沥粉的部分。
    touched = raised > 0.115
    idx = np.arange(touched.size, dtype="u4").reshape(touched.shape)
    t = idx[:-1, :-1][touched[:-1, :-1] | touched[:-1, 1:] | touched[1:, 1:] | touched[1:, :-1]]
    w = len(u)
    ix = np.stack([t, t + 1, t + w, t + w, t + 1, t + w + 1], axis=-1).ravel()
    keep = np.zeros(touched.size, dtype=bool)
    keep[ix] = True
    point = np.cumsum(keep, dtype="u4") - 1
    j, i = np.where(keep.reshape(touched.shape))
    uv = u[i]
    z = v[j]
    a = uv * tau
    ca = np.cos(a)
    sa = np.sin(a)
    r = radii[j, i]
    mat = np.empty((len(j), 10), np.float32)
    mat[:, :3] = np.c_[ca * r, sa * r, HEIGHT * z]
    grad = np.c_[ca + sa * tgrad[j, i], sa - ca * tgrad[j, i], -zgrad[j, i]]
    mat[:, 3:6] = grad / np.linalg.norm(grad, axis=1)[:, None]
    mat[:, 6] = uv + 0.25
    mat[:, 7] = z + 0.5
    mat[:, 8] = FOIL
    mat[:, 9] = 0.908 + 0.10 * raised[j, i]
    assert np.isfinite(mat).all()
    m = Mesh("缠枝西番莲 · " + mode + "描")
    m.v.frombytes(mat.tobytes())
    m.f.frombytes(point[ix].tobytes())
    return m


def paste():
    for j, (x, y) in enumerate([(3.56, 3.56), (-3.56, 3.56), (-3.56, -3.56), (3.56, -3.56)]):
        group = "新作 12 · 龙井柱 %02d · 沥粉贴金" % (j + 1)
        source[group] = "I008 龙井柱上端。缠枝与花瓣对画，鳞叶、后侧重复、线宽线高作建模估计。几何与柱底朱漆分件。"
        for k in range(4):
            for n in range(11):
                v = 0.5 * n
                lo = -0.25 if n else 0.0
                hi = 0.25 if n < 10 else 0.042
                tag = "细" if j == 1 and k == 0 and n == 1 else "常"
                m = tile(tag, lo, hi)
                emit(
                    m,
                    group,
                    T(x, y, BASE + HEIGHT * v) @ Rz((1.25 + k * 0.5 + (n % 2 == 0) * 0.0) * pi),
                    s="柱%02d · 第%02d周次 · %d面" % (j + 1, n + 1, k + 1),
                )


if __name__ == "__main__":
    paste()
    export("pastegold")
