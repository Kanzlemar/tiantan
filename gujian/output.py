"""Write a self-contained project into an empty or Gujian-managed directory."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .assembly import Assembly
from .viewer import standalone


def text(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write_outputs(folder, outputs):
    folder.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink():
        raise ValueError("Choose an output directory that is not a symlink")
    marker = folder / ".gujian"
    if any(folder.iterdir()) and (
        not marker.is_file() or marker.is_symlink() or marker.read_bytes() != b"gujian:1\n"
    ):
        raise ValueError(f"Output directory is not empty or managed by Gujian: {folder}")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        for name, data in {".gujian": b"gujian:1\n", **outputs}.items():
            target = folder / name
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise ValueError(f"Unsafe output: {target}")
            (Path(temp) / name).write_bytes(data)
        for file in Path(temp).iterdir():
            file.replace(folder / file.name)


def save(building: Assembly, folder: Path | str, *, animate: bool = False) -> Path:
    """Write the manifest, model and offline viewer. Return the path to the viewer."""
    folder = Path(folder)
    glb = building.glb(animate=animate)
    write_outputs(
        folder,
        {
            "assembly.glb": glb,
            "assembly.json": text(building.manifest()).encode(),
            "index.html": standalone(building.name, glb).encode(),
        },
    )
    return folder / "index.html"
