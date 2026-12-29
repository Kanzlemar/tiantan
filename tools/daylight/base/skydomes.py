"""Generate only the full-sphere environments. The film's raster cache is unused."""
import cv2
from sky import NAMES, dome
from textures import OUT


def write_sky(name):
    folder = OUT / "skies"
    folder.mkdir(exist_ok=True)
    frame = dome(NAMES.index(name))
    if not cv2.imwrite(str(folder / (name + ".hdr")), frame[:, :, ::-1]):
        raise OSError("Could not write the sky " + name)


if __name__ == "__main__":
    for name in NAMES:
        write_sky(name)
