"""Assemble the completed northern precinct, with an undecorated plaque field."""
from works import hall, qigu, site, world
from geom import place, T, Rx, OBJECTS, MESHES, MATS, save
from tiantan import H
from huadai import mount_qinian


def keep(row):
    _, name, group, matrix, life, *_ = row
    if not any(a <= 118 < b for a, b in life):
        return False
    if group.startswith("坛域 · 古柏"):
        return abs(matrix[3]) < 200 and 65 < matrix[7] < 205 and name in ("古柏", "松")
    if group == "祈年殿 · 匾额":
        return False
    if group.endswith(("檐 · 光绪板瓦", "檐 · 光绪筒瓦", "檐 · 瓦胎", "檐 · 光绪斗栱")):
        return False
    return group.startswith("祈年殿") or group in (
        "祈谷坛 · 砖城与配殿",
        "祈谷坛 · 炉与灯罩",
        "祈谷坛 · 上成",
        "祈谷坛 · 中成",
        "祈谷坛 · 下成",
    )


def main():
    hall()
    qigu()
    site()
    world()
    with place(T(0, 0, H), group="祈年殿 · 华带研究"):
        mount_qinian(T(0, -9.545, 17.120) @ Rx(-0.044))
    # Keep the vertex buffers only once. Motion data does not enter this still study.
    kept = [row for row in OBJECTS if keep(row)]
    original = sorted({row[0] for row in kept})
    index = {old: new for new, old in enumerate(original)}
    for row in kept:
        row[0] = index[row[0]]
        row[5] = []
    OBJECTS[:] = kept
    MESHES[:] = [MESHES[n] for n in original]
    if MATS[110][4] != "zgrid0" or MATS[132][4] != "gilt":
        raise ValueError("Unexpected material order. Rebuild the base in a new directory.")
    save([])


if __name__ == "__main__":
    main()
