"""手工放样，单位 mm。在隐式曲面上并料、提棱、下凿，最后用双网格取等值面。
x 是横向，p 是出挑方向，z 向上。无贴片或图像转深度。
"""
from kit import *
from scipy import ndimage as ndi


class Block:
    def __init__(self, step=1.85, low=(-190, -99, -389), high=(190, 645, 108)):
        self.unit = step
        self.low = np.array(low, dtype="f")
        self.axes = [np.arange(a, b + step, step, dtype="f") for a, b in zip(low, high)]
        self.d = np.full([len(v) for v in self.axes], 75.0, np.float32)

    def section(self, mn, mx):
        ix = tuple(
            slice(max(0, int((a - y) / self.unit)), min(n, int((b - y) / self.unit) + 2))
            for a, b, n, y in zip(mn, mx, self.d.shape, self.low)
        )
        return (
            self.d[ix],
            self.axes[0][ix[0]][:, None, None],
            self.axes[1][ix[1]][None, :, None],
            self.axes[2][ix[2]][None, None, :],
        )

    @staticmethod
    def mix(dst, sd, k, dig):
        # 多项式平滑布尔，抹去交线锐边，但保留刀口转折。
        if dig:
            if k:
                h = np.maximum(0, 1.0 - np.abs(dst + sd) / k)
            np.maximum(dst, -sd, out=dst)
            if k:
                dst += 0.25 * k * h * h
        else:
            if k:
                h = np.maximum(0, 1.0 - np.abs(dst - sd) / k)
            np.minimum(dst, sd, out=dst)
            if k:
                dst -= 0.25 * k * h * h

    def body(self, pts, k=14, dig=False):
        # 出挑、半宽、中心高、半高、超椭圆阶数
        a = np.array(pts)
        rad = max(v[1] for v in pts)
        m = k + 6
        v, x, p, z = self.section(
            [-rad - m, a[0, 0] - m, min(v[2] - v[3] for v in pts) - m],
            [rad + m, a[-1, 0] + m, max(v[2] + v[3] for v in pts) + m],
        )
        b = PchipInterpolator(a[:, 0], a[:, 1:])(np.clip(p, a[0, 0], a[-1, 0])).astype("f")
        w, h, d, ex = [b[:, :, :, i] for i in range(4)]
        sd = ((np.abs(x / w) ** ex + np.abs((z - h) / d) ** ex) ** (1.0 / ex) - 1.0) * np.minimum(w, d)
        np.maximum(sd, np.maximum(a[0, 0] - p, p - a[-1, 0]), out=sd)
        self.mix(v, sd, k, dig)

    def ball(self, o, rad, k=6.0, dig=False):
        c = np.array(o, dtype="f")
        r = np.array(rad, dtype="f") * np.ones(3, dtype="f")
        h = r * (1.0 + (2.0 + k) / r.min())
        v, x, p, z = self.section(c - h, c + h)
        sd = (
            np.sqrt(((x - c[0]) / r[0]) ** 2 + ((p - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2) - 1
        ) * r.min()
        self.mix(v, sd, k, dig)

    def stroke(self, pts, radius, k=4.0, dig=False, stretch=(1, 1, 1), cnt=22):
        # 椭圆扫掠，直线半径可变。两段间连续，避免球珠痕。
        pts = np.array(pts, dtype="f")
        if np.ndim(radius) == 0:
            radius = [radius] * len(pts)
        rad = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(radius)), radius)
        n = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        count = min(cnt, max(len(pts), int(n / 10)))
        if len(pts) > 2:
            spine = knots(pts, count)
        else:
            spine = pts
        rr = np.interp(np.linspace(0, 1, len(spine)), np.linspace(0, 1, len(pts)), rad)
        sc = np.array(stretch, dtype="f")
        a0 = spine.min(axis=0) - (rad.max() + k + 12) * sc
        a1 = spine.max(axis=0) + (rad.max() + k + 12) * sc
        # 局部擦写，避免重复磨蚀同一段的接缝。
        out, _, _, _ = self.section(a0, a1)
        if not out.size:
            return
        raw = out.copy()
        out.fill(100.0)
        for start, end, r0, r1 in zip(spine, spine[1:], rr, rr[1:]):
            pad = sc * (max(r0, r1) + k + 4)
            sd, x, y, z = self.section(np.minimum(start, end) - pad, np.maximum(start, end) + pad)
            x = (x - start[0]) / sc[0]
            y = (y - start[1]) / sc[1]
            z = (z - start[2]) / sc[2]
            d = (end - start) / sc
            alpha = np.clip((x * d[0] + y * d[1] + z * d[2]) / max(np.dot(d, d), 1.0e-6), 0, 1)
            f = (
                np.sqrt((x - alpha * d[0]) ** 2 + (y - alpha * d[1]) ** 2 + (z - alpha * d[2]) ** 2)
                - r0
                - alpha * (r1 - r0)
            ) * sc.min()
            np.minimum(sd, f, out=sd)
        self.mix(raw, out, k, dig)
        out[:] = raw

    def finish(self, q, ma=ST, sigma=0.68):
        d = self.d
        if sigma:
            ndi.gaussian_filter(d, sigma, output=d)
        cuts = d < 0
        assert not any(np.take(cuts, [0, -1], axis=i).any() for i in range(3)), "造型越界"
        # 仅保留和主体相连的体积。
        labels, k = ndi.label(cuts)
        if k > 1:
            counts = np.bincount(labels.ravel())
            keep = 1 + np.argmax(counts[1:])
            print("网格微屑", k - 1, counts[1:].sum() - counts[keep], flush=True)
            rem = cuts & (labels != keep)
            d[rem] = self.unit
            cuts[rem] = False
        del labels
        a = cuts[:-1, :-1, :-1]
        valid = np.zeros_like(a)
        from itertools import product

        for i, j, k in product([0, 1], repeat=3):
            valid |= cuts[i : i + a.shape[0], j : j + a.shape[1], k : k + a.shape[2]] ^ a
        ix = np.full(cuts.shape, -1, dtype="i")
        u = np.argwhere(valid).astype("i")
        ix[tuple(u.T)] = np.arange(len(u), dtype="i")
        del valid
        points = np.zeros_like(u, dtype="f")
        n = np.zeros(len(u), dtype="f")
        faces = []
        eye = np.eye(3, dtype="i")
        for j in range(3):
            p0, p1, p2 = eye[j], eye[(j + 1) % 3], eye[(j + 2) % 3]
            keys = np.argwhere(np.diff(cuts, axis=j)).astype("i")
            l = d[tuple(keys.T)]
            r = d[tuple((keys + p0).T)]
            point = (keys + p0 * (l / (l - r))[:, None]).astype("f")
            inds = []
            for offset in [0, p1, p1 + p2, p2]:
                ids = ix[tuple((keys - offset).T)]
                assert np.min(ids) >= 0
                inds.append(ids)
                points[ids] += point
                n[ids] += 1
            fc = np.stack(inds, axis=1)
            # 正负取向与 x,p,z 到 x,-p,z 的镜像合并。
            fc[l < 0] = fc[l < 0, ::-1]
            faces.append(fc[:, [0, 1, 2, 0, 2, 3]])
        xyz = points / n[:, None]
        mat = np.zeros((len(u), 10), dtype="f")
        mat[:, :3] = (self.low + xyz * self.unit) * [0.001, -0.001, 0.001]
        grads = []
        for j in range(3):
            grads.append(ndi.map_coordinates(np.gradient(d, axis=j), xyz.T, order=1, mode="nearest"))
        normals = np.stack(grads, axis=1)
        normals /= np.maximum(0.000001, np.linalg.norm(normals, axis=1)[:, None])
        mat[:, 3:6] = normals * [1, -1, 1]
        mat[:, 6:8] = mat[:, [1, 2]]
        mat[:, 8] = ma
        mat[:, 9] = 1.0
        tris = np.concatenate(faces, axis=0).astype("I") + len(q.v) // 10
        q.v.frombytes(mat.tobytes())
        q.f.frombytes(tris.astype("I").tobytes())
        return q
