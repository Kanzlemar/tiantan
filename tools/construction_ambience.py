"""Original synthesized site ambience; no external samples or music."""

import wave
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

rate = 48000
duration = 24.0
rng = np.random.default_rng(1420)
noise = rng.standard_normal(int(rate * duration)).astype("float32")
wind = lfilter([0.013], [1, -0.987], noise).astype("float32")
wind /= max(0.001, np.std(wind))
audio = wind * 0.018
for j, t in enumerate(np.arange(2, 20, 0.22)):
    if rng.random() < 0.38:
        continue
    start = int((t + rng.uniform(-0.035, 0.035)) * rate)
    length = int(0.19 * rate)
    if start + length > len(audio):
        break
    x = np.arange(length) / rate
    env = np.exp(-x * (30 if t < 12 else 65))
    body = np.sin(2 * np.pi * (155 + np.sin(x * 17) * 27) * x) * env
    knock = rng.standard_normal(length) * np.exp(-x * 75)
    amplitude = 0.011 + (0.019 if j % 9 == 0 else 0)
    audio[start : start + length] += amplitude * (body + 0.2 * knock)
fade = np.minimum(1, np.arange(len(audio)) / (rate * 0.7)) * np.minimum(
    1, (len(audio) - np.arange(len(audio))) / (rate * 1.4)
)
audio = np.clip(audio * fade, -0.85, 0.85)
output = Path(__file__).resolve().parent.parent / "renders" / "timelapse_sound.wav"
output.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(output), "wb") as f:
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(rate)
    f.writeframes((audio * 32767).astype("<i2").tobytes())
