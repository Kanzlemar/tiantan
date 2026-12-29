"""Single writer, atomic publication, no writes to an unrecognised output tree."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


def digest(data: bytes):
    return hashlib.sha256(data).hexdigest()


def sha(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True).encode()


def safe(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Unsafe file destination: {path}")
    return path


def folder(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError(f"Unsafe output directory: {path}")
    path.mkdir(parents=True, exist_ok=True)
    return path


def write(path: Path, data: bytes):
    safe(path)
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    name = Path(tmp.name)
    try:
        with tmp:
            tmp.write(data)
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def read(path: Path):
    data = json.loads(safe(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected an object in {path}")
    return data


MARKER = ".gujian-render.json"


@contextmanager
def workspace(path: Path, kind: str, identity: dict):
    path = folder(path)
    marker = safe(path / MARKER)
    spec = encode(dict(format=1, kind=kind, **identity))
    if not marker.exists():
        if any(path.iterdir()):
            raise ValueError(f"Use an empty directory. Unmanaged files in {path}")
        with marker.open("xb") as f:
            f.write(spec)
    with marker.open("r+b") as f:
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError(f"Output is busy: {path}") from exc
        if f.read() != spec:
            raise ValueError(f"Inputs or job settings changed. Use a new directory: {path}")
        yield path
