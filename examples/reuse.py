"""Reuse two complete close-up bracket sets in an independent timber bay.

After installing the package, run python examples/reuse.py path/to/new-output.
"""

import argparse
from pathlib import Path

from gujian import Assembly, Beam, Column, Footing, HallBracket, Joint, Pose, save


def bay_with_hall_brackets(span=3.6):
    frame = Assembly("Two bracket sets · 一间木构")
    for side, x in (("left", -span / 2), ("right", span / 2)):
        frame.add(f"{side}-base", Footing(), Pose(x=x))
        frame.attach(f"{side}-post", Column(), f"{side}-base")
        HallBracket(scale=0.48).install(frame, parent=f"{side}-post", prefix=f"{side}-")
    frame.add(
        "tie",
        Beam(span),
        joints=(
            Joint("left-cross-3", "top", "start"),
            Joint("right-cross-3", "top", "end"),
        ),
    )
    return frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(save(bay_with_hall_brackets(), args.out, animate=True).resolve().as_uri())
