"""Extract the seven close-up pieces at their installed scale from the film's read-only scene."""

import argparse
import base64
import gzip
import json
import sys
from collections import defaultdict
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
# The film modules use local imports. Resolve them against this checkout first.
# ruff: noqa: E402
sys.path.insert(0, str(ROOT / "src"))
from components import addresses
from joinery import SEATS

# Reference frames of the base block, three pairs of arms and the top bearing.
# In the unscaled mesh coordinates of src/tiantan.py:bracketparts(True).
SEATS_YZ = [
    (0, 0),
    (0, 0.27),
    (0, 0.27),
    (-0.426, 0.608),
    (-0.426, 0.680),
    (-0.852, 0.946),
    (-0.852, 1.018),
    (-1.372, 1.425),
]


def pack(build):
    scene = json.loads((build / "scene.json").read_text(encoding="utf-8"))
    rows = [
        (item, uid)
        for item, uid in zip(scene["items"], addresses(scene["items"]))
        if item[2] == "特写 · 平身科斗栱"
    ]
    if len(rows) != len(SEATS) or len(rows) + 1 != len(SEATS_YZ):
        raise ValueError("Expected the seven original close-up meshes")
    offsets = [0]
    for _, v, f, *_ in scene["meshes"]:
        offsets.append(offsets[-1] + v * 40 + f * 4)
    materials, pieces = {}, []
    matrix = np.array(rows[0][0][3]).reshape(3, 4)[:, :3]
    if not np.allclose(matrix, np.diag(np.diag(matrix))) or min(np.diag(matrix)) <= 0:
        raise ValueError("Review the source assembly axes")
    frames = np.array([(0, y, z) for y, z in SEATS_YZ]) * np.diag(matrix)
    with (build / "scene.bin").open("rb") as stream:
        for index, (item, uid) in enumerate(rows):
            mesh, name, _, pose = item[:4]
            if pose != rows[0][0][3]:
                raise ValueError("The close-up pieces no longer share one basis")
            _, n, k = scene["meshes"][mesh][:3]
            stream.seek(offsets[mesh])
            v = np.fromfile(stream, "<f4", n * 10).reshape(-1, 10)
            faces = np.fromfile(stream, "<i4", k).reshape(-1, 3)
            if np.ptp(v[faces, 8], axis=1).max() > 0:
                raise ValueError("Per-corner materials need a new exporter")
            positions = v[:, :3] * np.diag(matrix) - frames[index]
            normals = v[:, 3:6] / np.diag(matrix)
            normals /= np.linalg.norm(normals, axis=1)[:, None]
            uv = v[:, 6:8].astype(float)
            uv[:, 1] = 1 - uv[:, 1]
            indices = defaultdict(list)
            for face in faces:
                number = int(v[face[0], 8])
                key, color, rough, metal, *_ = scene["materials"][number]
                swatch = bytes(round(x * 255) for x in color).hex()
                materials[key] = [swatch, rough, metal]
                indices[key].extend(face.tolist())
            pieces.append(
                dict(
                    source=uid,
                    name=name,
                    cue=SEATS[index],
                    top=(frames[index + 1] - frames[index]).round(9).tolist(),
                    points=positions.round(8).tolist(),
                    normals=normals.round(7).tolist(),
                    uv=uv.round(7).tolist() if "斗栱彩绘" in indices else [],
                    faces=indices,
                )
            )
    texture = BytesIO()
    with Image.open(build / "textures/gong.png") as image:
        image = image.convert("RGB")
        image.thumbnail((768, 768), Image.Resampling.LANCZOS)
        image.save(texture, "JPEG", quality=92, subsampling=0)
    package = dict(
        version=1,
        copyright="kelaocai and the Tiantan contributors · Tiantan Project License 1.0",
        pieces=pieces,
        finishes=materials,
        paint=base64.b64encode(texture.getvalue()).decode("ascii"),
    )
    return gzip.compress(
        json.dumps(package, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode(),
        mtime=0,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", type=Path, default=ROOT / "build")
    p.add_argument("--output", type=Path, default=ROOT / "gujian" / "bracket.json.gz")
    args = p.parse_args()
    payload = pack(args.build)
    args.output.write_bytes(payload)
    print(args.output, len(payload), "bytes")
