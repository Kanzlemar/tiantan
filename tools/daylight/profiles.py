"""Art-directed settings for the four equal-exposure comparisons."""

STEPS = {"A": "Baseline", "M": "Surfaces", "L": "Lighting", "B": "Combined"}


def finishes(shot):
    return dict(glaze=0.93, gilt=0.62 if shot in ("crown", "band") else 0.91, stone=0.91, paint=0.63)


def lights(shot, preset):
    if not preset.get("interior"):
        return dict(dome=dict(amount=0.46, sky_power=0.85, camera_amount=0.051, clouds=0.32))
    beam = {
        "门窗透光 · 南": 2.64,
        "门窗透光 · 北": 1.59,
        "漫射 · 梁架": 1.83,
        "反射 · 井口": 2.7,
        "反射 · 明镜": 2.66,
        "漫射 · 明镜": 1.66,
    }
    if shot == "mirror":
        beam.update({"反弹光 00": 2.38, "反弹光 01": 1.87})
    if shot in ("shaft", "ceiling", "detail"):
        beam.update(
            {"门窗透光 · 南": 3.88, "门窗透光 · 北": 1.33, "漫射 · 梁架": 2.61, "反射 · 井口": 3.74, "漫射 · 明镜": 2.47}
        )
    if shot in ("window", "inside"):
        beam.update({"反弹光 03": 2.47, "反弹光 04": 1.27, "反弹光 05": 2.08, "反弹光 06": 1.91})
    return dict(beam=beam)
