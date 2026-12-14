import numpy as np, json
from pathlib import Path


def steps(ident):
    a = np.load("performances/s%02d_%d.npz" % (ident // 10000, ident))
    c = a["contacts"]
    onset = []
    for j in range(2):
        u = np.clip(1.054 * c[:, j * 2] + 0.25 * c[:, j * 2 + 1], 0, 1)
        p = np.where((u[:-1] < 0.55) & (u[1:] >= 0.55))[0]
        foot = 24 + 4 * j
        for k in p:
            if len(onset) and np.min(np.abs(k - np.array(onset))) < 5:
                continue
            k = k + np.clip((0.55 - u[k]) / (u[k + 1] - u[k]), 0, 1)
            onset.append(float(k))
    return sorted(onset)


if __name__ == "__main__":
    for i in [30000, 30001, 60000, 60001, 60006, 40003]:
        print(i, np.round(steps(i), 2))
