"""用可见孔道、口沿和榫座控制水渍。主体的石色不用时间滤镜。
F123/F124/F126/F127 对读 S04/S05/S07。权重代表容易留下水迹的位置，不反推内部管道。
"""
import numpy as np


def flow(label, x, d, z):
    def g(dx, sz):
        return np.exp(-((dx / sz) ** 2))

    def cut(v, a, b):
        t = np.clip((v - a) / (b - a), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    base = g(d - 0.026, 0.037) * (0.56 + 0.36 * cut(z, -0.067, -0.302))
    bed = 0.59 * cut(d, 0.41, 0.247) * cut(z, -0.234, -0.3)
    if "螭首" in label:
        lip = g(z + 0.158, 0.034) * g(x, 0.073) * cut(d, 0.36, 0.453)
        trace = 0.79 * cut(d, 0.443, 0.537) * g(z + 0.156, 0.083) * g(x, 0.047)
        throat = 0.73 * cut(d, 0.496, 0.552) * cut(z, -0.080, -0.122) * g(x, 0.043)
        trail = 0.56 * g(d - 0.516, 0.033) * g(z + 0.207, 0.053) * g(x, 0.021)
    elif "凤首" in label:
        lip = g(z + 0.185, 0.025) * g(x, 0.074) * cut(d, 0.372, 0.437)
        trace = 0.56 * cut(d, 0.429, 0.513) * g(z + 0.208, 0.058) * g(x, 0.059)
        throat = 0.731 * cut(d, 0.433, 0.503) * g(z + 0.162, 0.028) * g(x, 0.042)
        trail = 0.419 * g(d - 0.49, 0.051) * g(z + 0.257, 0.036) * g(x, 0.03)
    else:
        lip = g(z + 0.214, 0.020) * g(x, 0.031) * cut(d, 0.45, 0.518)
        trace = 0.622 * g(d - 0.538, 0.021) * g(z + 0.214, 0.031) * g(x, 0.027)
        throat = 0.449 * g(d - 0.482, 0.027) * g(z + 0.248, 0.023) * g(x, 0.126)
        trail = 0.647 * cut(d, 0.478, 0.535) * cut(z, -0.192, -0.246) * g(x, 0.016)
    return np.clip(np.maximum.reduce((base, bed, lip, trace, throat, trail)), 0.0, 1.0).astype(
        np.float32
    )


def assign(objs, mat):
    done = set()
    for o in objs:
        if o.get("来源") != "rock" or o.data in done:
            continue
        m = o.data
        label = m.name
        if not any(x in label for x in ("螭首 · 连鼻", "凤首 · 冠羽", "云形 · 卷云与出水口")):
            continue
        v = np.empty(len(m.vertices) * 3, dtype=np.float32)
        m.vertices.foreach_get("co", v)
        x, y, z = v.reshape(-1, 3).T
        weight = flow(label, x, -y, z)
        assert weight.max() > 0.7 and 0.03 < (weight > 0.19).mean() < 0.50, (
            label,
            weight.max(),
            weight.mean(),
        )
        attr = m.attributes.new(name="OutletPath", domain="POINT", type="FLOAT")
        attr.data.foreach_set("value", weight)
        assert len(m.materials) == 1 and m.materials[0]["index"] == 0
        m.materials[0] = mat
        m.update()
        done.add(m)
        print("QINIAN 石口", label, len(m.vertices), round(float((weight > 0.19).mean()), 4), flush=True)
    assert len(done) == 3, len(done)
