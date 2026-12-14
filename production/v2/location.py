"""Stereo location track for The Crystal Palace. Uses only the CC0 field recordings in field/."""

import numpy as np, json, random, subprocess as sp, math
from scipy import signal, ndimage
from scipy.io import wavfile
from pathlib import Path
from functools import lru_cache
from timing import steps
from ensemble import cuts

sr = 48000
duration = 60
n = sr * duration
T = np.arange(n, dtype="f") / sr
R = random.Random(5021)
uniform = R.uniform
rng = np.random.default_rng(33606)
bus = lambda: np.zeros((n, 2), dtype="f")


def unit(a):
    return a / max(1e-7, np.sqrt(np.mean(np.square(a))))


def env(time, pts):
    return np.interp(time, *zip(*pts)).astype("f")


def gain(pts):
    return env(T, pts)[:, None]


def scale(t, lo, high):
    if high <= lo:
        return 1.0
    k = np.clip((t - lo) / (high - lo), 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def filtersig(x, lo=40, hi=14288, order=3):
    sos = signal.butter(order, [lo, hi], btype="bandpass", fs=sr, output="sos")
    return signal.sosfilt(sos, x, axis=0).astype("f")


def put(bus, clip, at, pan=0.0, volume=1.0):
    pos = round(at * sr)
    if pos >= len(bus):
        return
    if pos < 0:
        clip = clip[-pos:]
        pos = 0
    clip = clip[: len(bus) - pos]
    if clip.ndim == 1:
        clip = clip[:, None]
    bus[pos : pos + len(clip)] += clip * (np.sqrt([1.0 - pan, 1.0 + pan]) * volume)


def shape(x, fadein=0.034, fadeout=0.031):
    y = x.copy()
    for j, d in [(1, fadein), (-1, fadeout)]:
        m = min(len(y), max(1, round(d * sr)))
        q = np.sin(np.linspace(0, math.pi * 0.5, m)).astype("f") ** 2
        y[::j][:m] *= q if y.ndim == 1 else q[:, None]
    return y


@lru_cache(3)
def field(k):
    rec = json.loads(Path("field/" + k + ".json").read_text())
    assert rec["license"] == "CC0"
    a = np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-threads",
                "1",
                "-i",
                "field/" + k + ".mp3",
                "-f",
                "f32le",
                "-ar",
                str(sr),
                "-ac",
                "2",
                "-",
            ]
        ),
        "f",
    ).reshape(-1, 2)
    return a


def take(k, start, end, lo=42, hi=16000, speed=1.0, fade=0.079):
    a = field(k)[int(start * sr) : int(end * sr)]
    if speed != 1.0:
        a = signal.resample_poly(a, 100, round(speed * 100), axis=0)
    return shape(unit(filtersig(a, lo, hi)), fade, fade)


def room(x, decay, early, wet):
    # Predelays for the pavement, glass and cast-iron bays, followed by a diffuse tail.
    y = x.copy()
    for c in [0, 1]:
        for delay, strength, across in [
            (25.2, 0.71, 0),
            (37.8, -0.48, 1),
            (51.4, 0.417, 0),
            (66, 0.332, 1),
            (107.2, -0.293, 0),
            (143.4, 0.218, 1),
        ]:
            d = round((delay + uniform(-2.3, 2.3)) * 0.001 * sr)
            y[d:, c] += x[:-d, c ^ across] * strength * early
        length = math.ceil(sr * decay * 1.19)
        t = np.arange(length, dtype="f") / sr
        imp = rng.standard_normal(length).astype("f")
        imp = filtersig(imp, 120, 6690) * np.exp(-t * (6.908 / decay)) * scale(t, 0.024, 0.085)
        imp += (
            0.642
            * filtersig(rng.standard_normal(length).astype("f"), 82, 1330)
            * np.exp(-t * (4.125 / decay))
            * scale(t, 0.057, 0.143)
        )
        imp = imp / np.linalg.norm(imp)
        source = 0.696 * x[:, c] + 0.304 * x[:, 1 - c]
        reverbed = signal.oaconvolve(source, imp)[:n]
        y[:, c] += wet * unit(reverbed) * np.std(source)
    return y


# The terraces. Trim away modern low-frequency traffic from the two British woodland recordings.
leaves = bus()
put(leaves, take("leaves", 51.1, 61.3, 268, 12300, 1.0, 0.64), -1.35, -0.28, 0.019)
put(leaves, take("leaves", 72.15, 86.45, 372, 13100, 1.0, 0.341), 49.56, 0.25, 0.015)
put(leaves, take("birds", 18.12, 22.16, 1710, 11700, 1.0, 0.345), 0.138, 0.46, 0.018)
put(leaves, take("birds", 26.8, 29.9, 1694, 13810, 0.97, 0.486), 4.789, -0.43, 0.010)
put(leaves, take("birds", 1.24, 9.55, 1391, 9520, 1.0, 0.494), 50.318, -0.491, 0.012)
put(leaves, take("birds", 33.57, 37.27, 1441, 10500, 1.0, 0.486), 55.784, 0.173, 0.007)
wind = take("leaves", 4.5, 69.0, 49, 414, 0.884)
put(leaves, wind, 0, 0.06, 0.025)
leaves *= gain(
    [
        (0, 0.812),
        (4, 1.0),
        (7.78, 0.789),
        (8.086, 0.117),
        (11, 0.068),
        (48, 0.059),
        (49.97, 0.107),
        (50.21, 0.852),
        (53, 1.0),
        (59, 0.687),
    ]
)
# The water can be heard through the far end of the nave, swells at the cut to the basin,
# then recedes behind glass. Keep reflected spray and falling jets independent.
distance = bus()
put(distance, take("fall", 0.26, 56.4, 124, 3050, 1.0, 0.43), 0.3, -0.17, 0.821)
put(distance, take("fountain", 0.2, 28.6, 143, 2500, 0.921, 0.581), 9.0, 0.11, 0.514)
put(distance, take("fountain", 0.3, 25.0, 216, 1327, 1.072, 0.76), 35.0, 0.22, 0.53)
distance = room(distance, 3.85, 0.157, 0.561)
distance *= gain(
    [
        (0, 0.0067),
        (7.62, 0.0062),
        (8.0, 0.0083),
        (15.89, 0.0097),
        (16.283, 0.0145),
        (22.85, 0.02),
        (23.23, 0.0114),
        (29.29, 0.0114),
        (29.734, 0.025),
        (35.64, 0.0265),
        (36.52, 0.0144),
        (36.84, 0.0074),
        (42.87, 0.0088),
        (43.21, 0.014),
        (49.96, 0.02),
        (50.24, 0.0063),
        (56, 0.002),
        (59.8, 0.0014),
    ]
)
close = bus()
put(close, take("fall", 19.0, 29.0, 235, 14070, 1.0, 0.178), 28.624, 0.115, 0.044)
put(close, take("fountain", 6.0, 15.4, 302, 13030, 1.0, 0.231), 28.884, -0.138, 0.0285)
close *= gain(
    [
        (0, 0),
        (29.224, 0),
        (29.501, 0.497),
        (29.779, 0.923),
        (32.52, 1.0),
        (36.285, 0.874),
        (36.49, 0.5),
        (36.828, 0),
    ]
)
water = distance + close
del close, distance
# Three sources of room tone at distinct depths, mixed below intelligibility.
walla = bus()
for t0, start, end, k, pan, rate, size in [
    (5.0, 0.6, 31.95, "murmur", -0.223, 0.983, 0.61),
    (29.68, 1.04, 27.56, "murmur", 0.352, 1.044, 0.48),
    (1.7, 2.52, 28.41, "hall", 0.314, 0.916, 0.379),
    (25.4, 2.3, 27.79, "hall", -0.485, 1.016, 0.371),
    (7.5, 9.0, 30.0, "murmur", 0.48, 1.057, 0.248),
    (22.05, 7.0, 29.9, "murmur", -0.161, 0.959, 0.361),
    (39.96, 3.0, 20.0, "murmur", 0.085, 1.062, 0.362),
    (15.76, 12.47, 17.82, "murmur", -0.612, 1.007, 0.401),
    (36.41, 8.41, 15.2, "murmur", 0.493, 0.971, 0.427),
]:
    q = take(k, start, end, 158 if k == "hall" else 109, 2489 if k == "hall" else 4290, rate, 0.682)
    q = 2.33 * np.tanh(q * 0.43)
    put(walla, q, t0, pan, size)
walla = room(walla, 3.58, 0.133, 0.577)
walla = unit(walla) * gain(
    [
        (0, 0.0023),
        (7.39, 0.0023),
        (7.886, 0.009),
        (8.14, 0.038),
        (13.89, 0.038),
        (15.8, 0.029),
        (16.19, 0.043),
        (19.9, 0.04),
        (22.8, 0.037),
        (23.01, 0.026),
        (28.94, 0.029),
        (29.55, 0.013),
        (32.0, 0.014),
        (36.21, 0.012),
        (36.754, 0.042),
        (39.2, 0.037),
        (42.82, 0.025),
        (43.38, 0.031),
        (49.57, 0.03),
        (49.958, 0.019),
        (50.378, 0.0041),
        (58, 0.0011),
    ]
)
print("Locations built", flush=True)
# Match each heel to the contact of the corresponding animated foot.
# World coordinates of the lens and its target are in metres.
lenses = {
    2: [(125.64, 4.61, 8.855, 50, -3.61, 9.46), (125.85, -4.45, 8.94, 50, 4.1, 9.1)],
    3: [(8.2, -50, 2.09, -4.7, 1, 8.6), (1.6, -44, 2.02, -2.3, -2, 9.1)],
    4: [(72, -5.3, 3.48, 58, 0, 3.75), (70, 2.1, 3.19, 57, 0, 3.76)],
    5: [(5.6, -9.5, 1.232, -1, -1, 2.1), (-1.76, -8.59, 1.054, 0.3, -0.8, 2.25)],
    6: [
        (83.93, -18.53, 8.798, 71.0, -16.94, 8.963),
        (83.82, -18.31, 8.96, 73.2, -16.476, 9.19),
        (83.54, -17.8, 9.73, 68.0, -10.71, 12.63),
        (82.43, -15.67, 11.05, 65.0, -2.48, 15.37),
        (81.91, -12.24, 12.87, 65.0, 0.17, 17.14),
    ],
    7: [(-17, -32, 10, 4, 0, 18), (-15, -19, 12, 4, 0, 10)],
}


def pose(ai, u):
    frames = np.array(lenses[ai])
    w = u * (len(frames) - 1)
    j = min(len(frames) - 2, int(w))
    row = frames[j] + (frames[j + 1] - frames[j]) * (w - j)
    along = row[3:] - row[:3]
    along /= np.linalg.norm(along)
    across = np.cross(along, (0.0, 0.0, 1.0))
    across /= np.linalg.norm(across)
    return row[:3], along, across


@lru_cache(None)
def step_sample(which, t, d0, tempo):
    q = take(
        which,
        t - d0,
        t + 0.362,
        68 if which != "silk" else 731,
        6250 if which != "silk" else 7364,
        tempo,
        0.032,
    ).mean(1)
    if which == "silk":
        return shape(unit(q), 0.136, 0.162)
    q = signal.lfilter([0.77, 0.23], [1.0], q).astype("f")
    return shape(q / max(0.0001, np.abs(q).max()), 0.032, 0.129)


clips = {
    "wood": [
        3.35,
        4.27,
        5.17,
        6.09,
        6.93,
        7.79,
        8.66,
        9.52,
        11.31,
        12.25,
        16.11,
        18.0,
        18.9,
        20.85,
        21.78,
        23.58,
        25.34,
        28.16,
        29.99,
    ],
    "heels": [0.56, 4.67, 10.29, 10.94, 11.77, 12.26, 14.25],
    "steps": [0.32, 1.17, 2.0],
    "silk": [1.36, 1.92, 2.52, 3.67, 5.25, 6.94, 8.59, 10.93, 12.19, 15.03, 17.39],
}
contactlog = []
floor = bus()
silks = bus()


def walk(p):
    k = p["shot"]
    ident = p["ident"]
    hero = p["hero"]
    a, z = cuts[k]
    if k not in lenses or p["speed"] == 0.0:
        return
    ca = np.cos(p["angle"])
    sa = np.sin(p["angle"])
    mat = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]) * p["scale"]
    with np.load(p["path"]) as ar:
        co = ar["loc"][:, 0] + ar["bind"][0]
        pos = co @ mat.T + np.array([p["x"], p["y"], p["z"]])
    gait = steps(ident)
    which = "heels" if p["female"] else "wood"
    taps = [R.choice(clips[which]) for j in range(4)]
    tempo = R.choice([0.92, 0.97, 1.0, 1.05, 1.11])
    for index, t in enumerate(gait):
        f = t / (z - a)
        viewer, aim, normal = pose(k, f)
        q = pos[min(z - a, round(t))] - viewer
        distance = np.linalg.norm(q)
        if distance > 34.0:
            continue
        ray = q / distance
        pan = np.clip((ray @ normal) * 1.11, -0.854, 0.854)
        height = np.clip((ray @ aim) * 1.87, 0.18, 1.0)
        intensity = (8.4 / (6.8 + distance)) ** 1.56 * height
        if k == 5:
            intensity *= 0.39
        if k == 6:
            intensity *= 1.0 - 0.84 * scale(f, 0.34, 0.776)
        if hero:
            intensity *= 1.186
        when = (t + a - 1) / 24.0 + min(0.079, distance / 343.0)
        which0 = which
        seconds = taps[index % 4] if R.random() > 0.274 else R.choice(clips[which0])
        clip = step_sample(which0, seconds, 0.083, tempo)
        volume = (0.27 if hero else 0.146) * intensity * uniform(0.788, 1.09)
        put(floor, clip, when - 0.083 / tempo, pan, volume)
        contactlog.append((ident, round(t + a, 3), round(when, 4), round(pan, 3), round(volume, 5)))
        if hero or distance < 14:
            put(
                floor,
                step_sample("steps", R.choice(clips["steps"]), 0.099, tempo),
                when - 0.099 / tempo,
                pan,
                volume * 0.284,
            )
            rustle = step_sample("silk", R.choice(clips["silk"]), 0.179, tempo)
            put(silks, rustle, when - 0.226, pan, volume * (0.079 if p["female"] else 0.038))


for p in json.loads(Path("blocking.json").read_text()):
    walk(p)
np.savetxt(
    "field/contacts.generated.tsv",
    np.asarray(contactlog),
    fmt=["%d", "%.3f", "%.4f", "%.3f", "%.5f"],
    delimiter="\t",
    comments="",
    header="visitor\tframe\tseconds\tpan\tamplitude",
)
print(
    "Contacts",
    len(contactlog),
    "hero",
    len([p for p in contactlog if p[0] in [30000, 30001, 60000, 60001]]),
    flush=True,
)
floor = room(floor, 3.32, 0.434, 0.778)
silks = room(silks, 1.91, 0.11, 0.22)
sound = leaves + water + walla + floor + silks
fade = gain(
    [
        (0, 0.0),
        (0.192, 0.654),
        (0.747, 1),
        (57.58, 1.0),
        (58.62, 0.726),
        (59.431, 0.206),
        (59.978, 0),
    ]
)
mix = 0.928 * np.tanh(filtersig(sound, 38, 18400, 2) * 1.58) * fade
for label, clip in [
    ("terrace", leaves),
    ("water", water),
    ("hall", walla),
    ("footfalls", floor),
    ("silk", silks),
    ("promenade", mix),
]:
    print(
        label,
        round(20 * np.log10(np.std(clip)), 2),
        round(20 * np.log10(abs(clip).max()), 2),
        "dB",
        flush=True,
    )
    wavfile.write("field/" + label + ".wav", sr, clip.astype("f"))
print("Elapsed seconds", duration)
