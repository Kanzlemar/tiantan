"""Parametric parts in metres. Geometry generation runs outside Blender."""
import sys
from pathlib import Path

W = Path(__file__).resolve().parent
import os

sys.path.insert(0, str(Path(os.environ["TT_STAGE"]) / "base/src"))
from geom import *
from palette import *
from scipy.interpolate import CubicSpline, PchipInterpolator
from chisel import curve

WORK = Path(os.environ["TT_STAGE"])
D = WORK / "parts"
RUBY = 201
CIR = 202
SEAL = 203
TR = 204
PAINT_F = 205
PAINT_D = 206
GSTONE = 207
GLAZE2 = 208
FOIL2 = 209
from design import ROOFS, RINGS, BOARD, FASCIA, LIPS

store = []
objs = []
source = {}


def emit(mesh, group, tf=I, s=None, b=1.0, memo=None):
    if mesh.idx < 0:
        mesh.idx = len(store)
        store.append(mesh)
    a = [mesh.idx, s or mesh.name, group, M12(tf), None, None, None, float(b)]
    if memo:
        a.append(memo)
    objs.append(a)
    return mesh


def export(label):
    info = {"meshes": [], "items": objs, "sources": source}
    path = D / (label + ".bin")
    with path.with_suffix(".partial").open("wb") as f:
        for m in store:
            assert len(m.v) % 10 == 0 and len(m.f) % 3 == 0 and len(m.v) > 0 and len(m.f) > 0, m.name
            info["meshes"].append([m.name, len(m.v) // 10, len(m.f)])
            f.write(m.v)
            f.write(m.f)
    path.with_suffix(".partial").replace(path)
    (D / (label + ".json")).write_text(json.dumps(info, ensure_ascii=False, separators=(",", ":")))
    print(
        label,
        len(store),
        "meshes",
        len(objs),
        "instances",
        sum(i[2] // 3 for i in info["meshes"]),
        "tri.",
        round(path.stat().st_size / 1048576, 2),
        "MB",
        flush=True,
    )


def knots(v, n=64):
    a = V(v)
    d = np.cumsum([0] + np.linalg.norm(np.diff(a, axis=0), axis=1).tolist())
    return CubicSpline(d, a)(np.linspace(0, d[-1], n))


def line(m, fn, xy, width, ma, n=32, s=7, b=1.0):
    p = knots(xy, n)
    rr = (
        np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(width)), width)
        if isinstance(width, (list, tuple))
        else width
    )
    m.tube([fn(*v) for v in p], rr, ma, s, b)


def vol(q, v, ma=ST, period=False, uv=None):
    """网格面片，v[row,col,xyz]，弧面依据切向量产生逐顶点法线。"""
    v = V(v)
    h, w, c = v.shape
    slope = (np.roll(v, -1, axis=1) - np.roll(v, 1, axis=1)) if period else np.gradient(v, axis=1)
    n = np.cross(slope, np.gradient(v, axis=0))
    n /= np.maximum(1e-10, np.linalg.norm(n, axis=2, keepdims=True))
    y, x = np.mgrid[0:h, 0:w]
    a = np.empty((h, w, 10), np.float32)
    a[:, :, :3] = v
    a[:, :, 3:6] = n
    if uv is None:
        a[:, :, 6] = x / (w - 1)
        a[:, :, 7] = y / (h - 1)
    else:
        a[:, :, 6], a[:, :, 7] = uv
    a[:, :, 8] = ma
    a[:, :, 9] = 1.0
    ids = np.arange(h * w, dtype=np.uint32).reshape(h, w) + len(q.v) // 10
    ll = ids[:-1, :]
    rr = np.roll(ll, -1, axis=1)
    if not period:
        ll = ll[:, :-1]
        rr = rr[:, :-1]
    vec = np.stack([ll, rr, rr + w, ll, rr + w, ll + w], axis=-1)
    q.v.frombytes(a.tobytes())
    q.f.frombytes(vec.astype(np.uint32).tobytes())


def rond(q, r, z, rad, m, N=156, n=8):
    q.torus((0, 0, z), r, rad, m, N, n)


def disk(m, ctr, r, mat, N=36, angle=0):
    # 局部 -Y 向外，纹样上端朝天。
    o = V(ctr)
    p = lambda a: V(cos(a), 0, sin(a))
    u = lambda v: (0.5 + 0.5 * v[0], 0.5 + 0.5 * v[2])
    for _, a, b in span(N, angle, angle + tau):
        va = p(a)
        vb = p(b)
        m.face([o, o + r * va, o + r * vb], mat, [(0.5, 0.5), u(va), u(vb)])


def hatch(q, x, y, z, wx, h, colors, mode=0):
    for j, (v, m) in enumerate(colors):
        for f in (-1, 1):
            q.box((x + f * (wx / 2 - v / 2), y, z), (v, 0.014, h), m, 0.003)
            q.box((x, y, z + f * (h / 2 - v / 2)), (wx - v, 0.016, v), m, 0.003)
        wx -= 2 * v
        h -= 2 * v
        y -= 0.002
