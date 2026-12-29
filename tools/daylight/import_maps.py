"""Optionally add the 12 CC0 maps used by the surface model. No network I/O.

Input: four 2K-JPG archives (or the extracted JPEGs) and two loose wood
maps. File names and SHA-256 values are in maps.json. Never unpacks paths
from an archive and never writes to the source directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, parse_qs
import zipfile


def catalogue():
    return json.loads(Path(__file__).with_name("maps.json").read_text(encoding="utf-8"))


def verified(file, spec):
    data = file.read(spec["bytes"] + 1)
    if len(data) != spec["bytes"] or hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("Unexpected file or revision: " + spec["providerFile"])
    return data


def from_package(source, record, name, spec):
    leaf = Path(urlsplit(spec["providerFile"]).path).name
    for file in (source / leaf, source / record["id"] / leaf, source / record["id"] / name):
        if file.is_file():
            with file.open("rb") as f:
                return verified(f, spec)
    if "archive" in record:
        (zipname,) = parse_qs(urlsplit(record["archive"]).query)["file"]
        if (source / zipname).is_file():
            with zipfile.ZipFile(source / zipname) as archive, archive.open(leaf) as f:
                return verified(f, spec)
    raise FileNotFoundError(f"Missing {leaf}. See {record['origin']}")


def check_maps(folder):
    for key, record in catalogue().items():
        path = folder / key
        if json.loads((path / "source.json").read_text(encoding="utf-8")) != record:
            raise ValueError(f"Unrecognised sources for {key}")
        for name, spec in record["files"].items():
            with (path / name).open("rb") as f:
                verified(f, spec)


def install(stage, source):
    if not (stage / "stage.json").is_file():
        raise FileNotFoundError("Run build.py first.")
    if (stage / "maps").exists():
        raise FileExistsError("A maps directory already exists. Use a fresh stage to change maps.")
    with TemporaryDirectory(dir=stage, prefix=".maps-") as work:
        staging = Path(work) / "maps"
        for key, record in catalogue().items():
            path = staging / key
            path.mkdir(parents=True)
            for name, spec in record["files"].items():
                data = from_package(source, record, name, spec)
                (path / name).write_bytes(data)
            (path / "source.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        check_maps(staging)
        staging.rename(stage / "maps")
    print("Verified:", stage / "maps")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    install(args.stage.expanduser(), args.source.expanduser())
