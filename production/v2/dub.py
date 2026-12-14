"""Stereo print master. Use only the environmental recordings and Foley stems."""

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

sr = 48000
n = 60 * sr
t = np.arange(n, dtype="f") / sr


def stem(name):
    r, x = wavfile.read("field/" + name + ".wav")
    assert r == sr and x.shape == (n, 2)
    return x


def filt(x, hz, order=2, kind="low"):
    return sosfiltfilt(butter(order, hz, fs=sr, btype=kind, output="sos"), x, axis=0).astype("f")


def line(points):
    return np.interp(t, *zip(*points)).astype("f")[:, None]


def focus(x, amp):
    mid = x.mean(1, keepdims=True)
    return mid + (x - mid) * amp


def duck(x, knee):
    blocks = np.sqrt((x.reshape(-1, 480, 2) ** 2).mean((1, 2)))
    env = gaussian_filter1d(maximum_filter1d(blocks, 6), 3)
    v = np.maximum(env / knee, 1.0) ** -0.53
    return x * np.interp(t, np.arange(len(blocks)) * 0.01 + 0.005, v).astype("f")[:, None]


def repair(a, start, stop, shift):
    # Crossfade a small amount of adjacent room tone across a transient.
    i = round(sr * start)
    j = round(sr * stop)
    d = round(sr * shift)
    w = np.sin(np.linspace(0, np.pi, j - i))[:, None] ** 2
    w = np.minimum(1.0, w * 2.96)
    a[i:j] += (a[i + d : j + d] - a[i:j]) * w


def air():
    x = stem("terrace")
    repair(x, 55.754, 56.032, -0.67)
    repair(x, 57.938, 58.431, -1.63)
    lo = filt(x, 1276, 3)
    hi = duck(x - lo, 0.019)
    a = line(
        [
            (0, 0.89),
            (2.86, 0.82),
            (5.21, 0.68),
            (7.91, 0.51),
            (8.2, 0.37),
            (49.83, 0.37),
            (50.42, 0.76),
            (53.08, 0.68),
            (57.13, 0.479),
            (59.94, 0.38),
        ]
    )
    return focus(lo * 1.126 + hi * a, 1.06)


def basin():
    x = stem("water")
    # The nearby spill has more body and less strident splash than the distant stream.
    close = line([(0, 0), (29.26, 0), (29.61, 0.97), (32.49, 1.0), (35.95, 0.92), (36.75, 0)])
    x += (0.37 * filt(x, 911) - 0.38 * (x - filt(x, 3440))) * close
    x *= 1 - 0.10 * close
    return focus(x, 0.96 + 0.17 * close)


def crowd():
    x = stem("hall")
    x = duck(x, 0.066)
    return focus(x, 1.068) * line(
        [
            (0, 0.85),
            (8, 0.91),
            (13.8, 0.95),
            (16, 0.867),
            (23, 0.874),
            (27, 1.01),
            (29.85, 0.92),
            (36.65, 0.95),
            (39.26, 0.823),
            (42.77, 0.91),
            (45, 0.874),
            (49.83, 0.85),
        ]
    )


def floor():
    x = stem("footfalls")
    x = x - 0.23 * filt(x, 139) + 0.17 * filt(x, (880, 3526), kind="bandpass")
    x = duck(x, 0.060)
    x *= line(
        [
            (0, 0.845),
            (12, 0.865),
            (16, 0.968),
            (22, 0.972),
            (23.28, 0.916),
            (36.48, 0.91),
            (37.32, 0.77),
            (39.53, 0.73),
            (41.08, 0.882),
            (43.12, 0.867),
            (50, 0.773),
        ]
    )
    return x + 0.30 * filt(stem("silk"), 5880)


# Combine in linear amplitude and apply extremely gentle peak saturation.
composite = air() + basin() + crowd() + floor()
tail = line(
    [
        (0, 0.0),
        (0.245, 0.731),
        (0.788, 1.0),
        (57.69, 1.0),
        (58.58, 0.76),
        (59.04, 0.469),
        (59.58, 0.13),
        (59.94, 0.0),
    ]
)
composite = filt(composite, [39, 18400], 2, "bandpass") * tail
out = (0.95 * np.tanh(composite * 1.76)).astype("f")
print("Peak / rms dB", 20 * np.log10(np.array([np.max(abs(out)), np.std(out)])))
wavfile.write("field/print.wav", sr, out)
