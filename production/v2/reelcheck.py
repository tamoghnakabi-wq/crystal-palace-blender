"""Check one native Cycles sequence for all frames and local exposure jumps."""

from ensemble import cuts
import sys, numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import median_filter

for name in sys.argv[1:]:
    s = int(name)
    a, b = cuts[s]
    l = []
    for i in range(a, b + 1):
        f = Path("frames/shot%04d.jpg" % i)
        if not f.is_file():
            break
        with Image.open(f) as im:
            assert im.size == (3840, 2160)
            im.draft("L", (480, 270))
            l.append(np.array(im.convert("L"), dtype=np.float32))
    if len(l) < 4:
        continue
    g = np.stack(l)
    print("Reel", s, "exposed", len(g), "of", b - a + 1, "last", a + len(l) - 1)
    tone = g.mean(axis=(1, 2))
    d = np.abs(np.diff(g, axis=0))
    change = d.mean((1, 2))
    residual = change / (0.001 + median_filter(change, 9, mode="reflect"))
    blocks = g.reshape(len(g), 9, 30, 16, 30).mean((2, 4))
    pred = 0.5 * (blocks[2:] + blocks[:-2])
    blink = np.abs(blocks[1:-1] - pred).max((1, 2))
    peaks = lambda v: (a + 1 + np.argsort(v)[-3:]).tolist()
    print(
        "Luma min/max",
        np.percentile(tone, [0, 100]).round(2),
        "mean interframe difference min/med/max",
        np.percentile(change, [0, 50, 100]).round(2),
    )
    print(
        "Largest adjacent luma change",
        round(float(np.abs(np.diff(tone)).max()), 2),
        "at",
        peaks(abs(np.diff(tone)))[-1],
    )
    print(
        "Largest single block residuals",
        peaks(blink),
        np.sort(blink)[-3:].round(2),
        "interframe change vs median",
        peaks(residual),
        np.sort(residual)[-3:].round(2),
    )
    print(
        "Check possible stalls or jumps",
        a + 1 + np.nonzero((residual < 0.43) | (residual > 1.85) | (change < 0.06))[0],
    )
    np.savetxt(
        "tests/reel%02d.tsv" % s,
        np.c_[
            np.arange(a, a + len(g)), tone, np.r_[0, change], np.r_[1, residual], np.r_[0, blink, 0]
        ],
        fmt="%.5f",
        header="frame luma delta delta_vs_med9 patch_residual",
    )
