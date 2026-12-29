"""Write review data independently from the portable viewer and any movie files."""

from __future__ import annotations

import base64
from dataclasses import asdict
from importlib.resources import files
from pathlib import Path

from .quality import review
from .storage import encode, write


def _logo():
    checkout = Path(__file__).resolve().parents[2] / "docs/explore/quanxu_logo.png"
    src = checkout if checkout.is_file() else files("gujian.web").joinpath("quanxu_logo.png")
    return base64.b64encode(src.read_bytes())


class Report:
    def __init__(self, root, shot, showcase, *, portable=False):
        self.root = root
        self.shot = shot
        self.showcase = showcase
        self.portable = portable
        self.samples = {}
        self.errors = []
        self.movies = []
        self.repairs = []
        self.stage = None

    def snapshot(self, state):
        warnings, motion, seam = review(self.samples, self.shot)
        rows = [
            dict(sample.stats, change=motion.get(n)) for n, sample in sorted(self.samples.items())
        ]
        production = None
        if not self.portable:
            production = {
                key: sum(row["origin"] == key for row in rows)
                for key in ("cached", "imported", "rendered")
            }
            production["seconds"] = round(
                sum(row["seconds"] for row in rows if row["origin"] == "rendered"), 3
            )
            production["latest"] = next(reversed(self.samples), None)
        return dict(
            version=1,
            state=state,
            stage=self.stage,
            shot=asdict(self.shot),
            showcase=self.showcase,
            frames=rows,
            errors=self.errors,
            warnings=warnings,
            seam=seam,
            repairs=self.repairs,
            movies=self.movies,
            production=production,
            cameraFrames=sum("hits" in row for row in rows),
            referenceFrames=sum("comparison" in row for row in rows),
        )

    def publish(self, state, *, update=False):
        result = self.snapshot(state)
        write(self.root / "report.json", encode(result))
        # Both JSON and JS are local. Never insert an unescaped title or part ID into markup.
        data = dict(
            result,
            crops={str(n): s.detail for n, s in self.samples.items() if s.detail},
            referenceThumbs={str(n): s.reference for n, s in self.samples.items() if s.reference},
            thumbs={str(n): s.thumbnail for n, s in self.samples.items()}
            if self.portable
            else None,
        )
        content = encode(data).replace(b"<", b"\\u003c")
        if not self.portable:
            write(self.root / "progress.js", b"window.progress(" + content + b");\n")
        if not update:
            template = files(__package__).joinpath("review.html").read_bytes()
            page = template.replace(b"__BRAND__", _logo()).replace(b"__REPORT__", content)
            write(self.root / "index.html", page)
            if state != "rendering":
                print((self.root / "index.html").resolve().as_uri())
                print(
                    f"{len(self.samples)}/{self.shot.frames} frames, "
                    f"{len(self.errors)} errors, {len(result['warnings'])} warnings"
                )
        return result
