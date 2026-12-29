"""Image checks shared by new renders, previous receipts and standalone inspection."""

from __future__ import annotations

import base64
from collections import defaultdict
from dataclasses import dataclass
from io import BytesIO
from statistics import median

from PIL import Image, ImageChops, ImageStat

from .storage import digest


@dataclass
class Sample:
    stats: dict
    pixels: Image.Image
    thumbnail: str = ""
    original: Image.Image | None = None
    reference: str = ""
    detail: tuple[str, str] | None = None


def _encoded(image, kind, **options):
    stream = BytesIO()
    image.save(stream, kind, **options)
    return base64.b64encode(stream.getvalue()).decode("ascii")


def measure(image, record, *, embed=False):
    image.thumbnail((480, 320), Image.Resampling.LANCZOS)
    rgb = image.convert("RGB")
    thumbnail = _encoded(rgb, "JPEG", quality=78) if embed else ""
    rgb.thumbnail((160, 120), Image.Resampling.BOX)
    luma = rgb.convert("L")
    hist = luma.histogram()
    area = luma.width * luma.height
    r, g, b = rgb.split()
    pink = ImageChops.subtract(ImageChops.darker(r, b), g)
    stats = dict(
        record,
        light=round(ImageStat.Stat(luma).mean[0], 2),
        rgb=[round(x, 2) for x in ImageStat.Stat(rgb).mean],
        dark=round(sum(hist[:9]) / area, 4),
        bright=round(sum(hist[-8:]) / area, 4),
        magenta=round(sum(pink.histogram()[156:]) / area, 4),
    )
    return Sample(stats, rgb, thumbnail)


def png(data: bytes, shot, record, *, embed=False, retain=False):
    # Check the actual IHDR. Pillow can silently decode a 16-bit RGB image to 8 bits.
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("format")
    if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
        raise ValueError("corrupt")
    if data[24:26] != b"\x08\x02":
        raise ValueError("depth")
    if (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")) != (
        shot.width,
        shot.height,
    ):
        raise ValueError("size")
    checksum = digest(data)
    if record.get("sha256", checksum) != checksum or record.get("size", len(data)) != len(data):
        raise ValueError("checksum")
    try:
        with Image.open(BytesIO(data)) as im:
            im.verify()
        with Image.open(BytesIO(data)) as im:
            im.load()
            original = im.copy() if retain else None
            sample = measure(im, dict(record, size=len(data), sha256=checksum), embed=embed)
            sample.original = original
            return sample
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("corrupt") from exc


def difference(a, b):
    diff = ImageChops.difference(a.pixels, b.pixels)
    return round(sum(ImageStat.Stat(diff).mean) / 3, 2)


def compare(sample, reference, tolerance):
    """Retain lossless patches at the largest change, which JPEG can hide completely."""
    delta = ImageChops.difference(sample.original, reference.original)
    channels = delta.split()
    maximum = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
    stats = ImageStat.Stat(delta)
    sample.stats["comparison"] = dict(
        maximum=maximum.getextrema()[1],
        mean=round(sum(stats.mean) / 3, 7),
        pixels=sum(maximum.histogram()[tolerance + 1 :]),
        tolerance=tolerance,
        sha256=reference.stats["sha256"],
    )
    sample.reference = reference.thumbnail if sample.thumbnail != reference.thumbnail else ""
    result = sample.stats["comparison"]
    if result["pixels"]:
        w, h = maximum.size
        index = maximum.tobytes().index(result["maximum"])
        x, y = index % w, index // w
        left, top = max(0, min(w - 192, x - 96)), max(0, min(h - 108, y - 54))
        box = (left, top, min(w, left + 192), min(h, top + 108))
        result.update(peak=[x, y], box=box)
        sample.detail = (
            _encoded(sample.original.crop(box), "PNG"),
            _encoded(reference.original.crop(box), "PNG"),
        )


def batch_shifts(samples):
    """Compare batches at their boundaries, not whole scenes with different lighting."""
    groups = defaultdict(list)
    for n, frame in sorted(samples.items()):
        if n - 1 not in samples:
            continue
        left, right = samples[n - 1].stats, frame.stats
        a, b = left.get("job"), right.get("job")
        if not a or not b or a == b:
            continue
        sign = 1 if a < b else -1
        delta = [sign * (y - x) for x, y in zip(left["rgb"], right["rgb"], strict=True)]
        groups[tuple(sorted((a, b)))].append((n, sign, delta))
    for edges in groups.values():
        # A single change of shift has no controls for natural motion or a lighting cue.
        if len(edges) < 4 or len({sign for _, sign, _ in edges}) < 2:
            continue
        channels = list(zip(*(delta for _, _, delta in edges), strict=True))
        values = max(channels, key=lambda ch: abs(median(ch)))
        bias = median(values)
        if abs(bias) >= 6 and sum(x * bias > 0 for x in values) >= 0.8 * len(values):
            yield dict(
                frame=edges[0][0], code="batchTint", value=round(bias, 2), boundaries=len(edges)
            )


def review(samples, shot):
    """Report suspicious evidence. Sparse previews never compare distant moments as neighbours."""
    warnings = []
    motion = {}
    jumps = {}
    repeats = 0
    for n in sorted(samples):
        sample = samples[n]
        s = sample.stats
        if s.get("comparison", {}).get("pixels"):
            warnings.append(dict(frame=n, code="delta", value=s["comparison"]["maximum"]))
        for key, limit in (("dark", 0.97), ("bright", 0.97), ("magenta", 0.015)):
            if s[key] >= limit:
                warnings.append(dict(frame=n, code=key, value=s[key]))
        for hit in s.get("hits", []):
            warnings.append(dict(frame=n, code=hit["kind"], value=hit["object"]))
        if n - 1 not in samples:
            repeats = 0
            continue
        previous = samples[n - 1]
        motion[n] = difference(previous, sample)
        change = s["light"] - previous.stats["light"]
        jumps[n] = change
        if abs(change) > 32:
            warnings.append(dict(frame=n, code="exposure", value=round(change, 2)))
        if motion[n] > 65:
            warnings.append(dict(frame=n, code="cut", value=motion[n]))
        repeats = repeats + 1 if motion[n] < 0.06 else 0
        if repeats == max(2, shot.fps // 2):
            warnings.append(dict(frame=n - repeats, code="hold"))
        if (
            s.get("job")
            and previous.stats.get("job")
            and s["job"] != previous.stats["job"]
            and abs(change) > 10
        ):
            warnings.append(dict(frame=n, code="batch", value=round(change, 2)))

    # A short excursion that returns to the previous exposure can be missed by a cut detector.
    for n, delta in jumps.items():
        if n + 1 in jumps and abs(delta) > 12 and abs(delta + jumps[n + 1]) < abs(delta) * 0.35:
            warnings.append(dict(frame=n, code="flash", value=round(delta, 2)))

    seam = None
    if shot.loop and shot.frames > 1 and len(samples) == shot.frames:
        seam = difference(samples[shot.frames], samples[1])
        edges = [d for n, d in motion.items() if n <= 4 or n > shot.frames - 3]
        if seam > max(8, 4 * median(edges)):
            warnings.append(dict(frame=1, code="loop", value=seam))
    warnings.extend(batch_shifts(samples))
    return warnings, motion, seam
