"""Sampling and resume checks shared by Blender and the offline encoder."""

import hashlib
from itertools import pairwise
from pathlib import Path

# Both profiles cover the same 20.8 seconds of construction. Hold the
# finished hall for the remaining 3.2 seconds of the 24-second sound bed.
KEYS = (
    69,
    69.2,
    69.4,
    69.6,
    69.8,
    70,
    70.3,
    70.6,
    70.9,
    71.2,
    71.5,
    71.8,
    72.1,
    72.4,
    72.7,
    73,
    73.3,
    73.6,
    73.8,
    74.5,
    75.5,
    76.5,
    77.5,
    78.5,
    79.5,
    80.5,
    81.5,
    82.5,
    83.5,
    84,
    84.8,
    85.5,
    86.3,
    87,
    87.7,
    88.3,
    88.9,
    89.5,
    90.1,
    90.7,
    91.3,
    91.9,
    92.5,
    93.2,
    94,
    95,
    96,
    98,
    100,
    103,
    107,
    111,
    120,
)
FINAL_HOLD = 3.2


def sampling(density):
    steps = [round(a + (b - a) * i / density, 6) for a, b in pairwise(KEYS) for i in range(density)]
    return steps + [KEYS[-1]], 0.4 / density


def source_frame(clocks, clock):
    # The film cuts back in time at frame 3001. Do not bisect an unsorted list.
    return min(range(len(clocks)), key=lambda pos: abs(clocks[pos] - clock)) + 1


def receipt(image: Path, signature: str) -> str:
    # Bind a state to its index and its contents as well as its source scene.
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    return f"{signature} {image.name} {digest}\n"


def verified(image, signature, *, legacy=False):
    stamp = image.with_suffix(".sha256")
    if not image.is_file() or not stamp.is_file():
        return False
    expected = signature if legacy else receipt(image, signature)
    return stamp.read_bytes() == expected.encode("ascii")
