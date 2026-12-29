"""Time in seconds. The end pose at t=15 is the *next* cycle's frame 1."""

from math import cos, pi, radians, sin

if __package__:
    from .hall import LAYERS
else:
    from hall import LAYERS


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (10 + t * (-15 + 6 * t))


def interpolate(rows, t):
    # Shape-preserving Hermite interpolation. Rest at both ends for the loop.
    def slope(i, k):
        if not 0 < i < len(rows) - 1:
            return 0.0
        a, b, c = rows[i - 1 : i + 2]
        left = (b[k] - a[k]) / (b[0] - a[0])
        right = (c[k] - b[k]) / (c[0] - b[0])
        return 0.0 if left * right <= 0 else 2 * left * right / (left + right)

    i = next((j for j in range(len(rows) - 1) if rows[j + 1][0] >= t), len(rows) - 2)
    a, b = rows[i : i + 2]
    dt = b[0] - a[0]
    u = min(1.0, max(0.0, (t - a[0]) / dt))
    return [
        a[k]
        + (b[k] - a[k]) * u * u * (3 - 2 * u)
        + dt * u * (1 - u) * ((1 - u) * slope(i, k) - u * slope(i + 1, k))
        for k in range(1, len(a))
    ]


def camera(shot, t):
    az, r, z, near, aim, lens = interpolate(shot["camera"], t)
    x, y = sin(radians(az)), -cos(radians(az))
    return (r * x, r * y, z), (near * x, near * y, aim), lens


def height(key, sector, t):
    """Lift from the top down, close from the bottom up. Each gap is nonnegative."""
    total = 0.0
    for i, layer in enumerate(LAYERS):
        # Peel open the first roof at the camera, then reveal the column rings.
        start = 4.4 - i * 0.125
        if layer.key == "lower-tiles":
            start = 2.03
        if layer.key == "lower-mortar":
            start = 2.78
        if layer.key == "lower-boards":
            start = 3.18
        span = 2.65
        if layer.key.endswith("tiles") and layer.key == key and sector >= 0:
            # Stagger individual sectors below the lift of the tier above.
            start += 0.48 * (1 - cos((sector + 0.5) * pi / 24 + 0.42))
        up = smooth((t - start) / span)
        down = smooth((t - 9.10 - i * 0.092) / 2.54)
        total += layer.lift * up * (1 - down)
        if layer.key == key:
            return total
    raise KeyError(key)


def reel(shot):
    """Sample the same Blender lens, world-space camera and layer heights for the browser."""
    count = shot["duration"] * shot["fps"]
    times = [f / shot["fps"] for f in range(count)]
    eyes = []
    for t in times:
        (x, y, z), (u, v, w), lens = camera(shot, t)
        # glTF has Y up. Keep the camera in the same basis as the mesh transforms.
        eyes.append([round(n, 6) for n in (x, z, -y, u, w, -v, lens)])
    layers, tiles = {}, {}
    for layer in LAYERS:
        key = layer.key
        layers[key] = [round(height(key, -1, t), 6) for t in times]
        if key.endswith("tiles"):
            # The three tiled surfaces peel open radially. Store offsets only on
            # frames where sectors actually differ from the parent layer.
            tiles[key] = {}
            for f, t in enumerate(times):
                delta = [round(height(key, i, t) - layers[key][f], 6) for i in range(48)]
                if any(delta):
                    tiles[key][str(f)] = delta
    return dict(fps=shot["fps"], sensor=36, eyes=eyes, layers=layers, tiles=tiles)
