"""Check the actual skinned boot surfaces of the four closest visitors, by frame."""

from pathlib import Path
import numpy as np, json
from scipy.spatial.transform import Rotation

roles = json.loads(Path("blocking.json").read_text())
for role in roles:
    n = role["ident"]
    if n not in {30000, 30001, 60000, 60001}:
        continue
    m = np.load(role["path"])
    d = np.load("wardrobe/personal_%d.npz" % n)
    ids = np.unique(d["faces"][np.char.startswith(d["labels"][d["materials"]], "boot")])
    ids = ids[ids >= 0]
    v = d["vertices"][ids] @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]).T
    ix = d["indices"][ids]
    weight = d["weights"][ids]
    loc, b, q = m["loc"], m["bind"], m["quat"]
    u = np.zeros((len(loc), len(ids), 3))
    for j in np.unique(ix):
        w = (weight * (ix == j)).sum(1)
        mask = w > 0
        if not mask.any():
            continue
        R = Rotation.from_quat(q[:, j][:, [1, 2, 3, 0]]).as_matrix()
        pts = (loc[:, j] + b[j])[:, None, :] + (v[mask] - b[j]) @ R.transpose(0, 2, 1)
        u[:, mask] += pts * w[mask][None, :, None]
    u *= role["scale"] * 1e3
    out = []
    holds = []
    for side in (-1, 1):
        foot = u[:, v[:, 0] * side > 0]
        low = foot[:, :, 2].min(axis=1)
        out.append(low)
        planted = (low < 2.99) & (np.abs(np.gradient(low)) < 1.0)
        stable = np.nonzero(planted[:-1] & planted[1:])[0]
        soles = foot[:, foot[0, :, 2].argsort()[:10], :]
        sc = foot.mean(axis=1)
        slip = np.linalg.norm(np.diff(sc, axis=0)[stable, :2], axis=1)
        holds.extend(slip)
    z = np.minimum(*out)
    print(
        n,
        "min, middle, 95%, max (mm from stage)",
        np.percentile(z, [0, 50, 95, 100]).round(2),
        "stable step frames",
        len(holds),
        "median shoe travel during plant (mm/frame)",
        round(np.median(holds), 2),
    )
    np.savetxt(
        "tests/shoe%d.tsv" % n,
        np.array([np.arange(role["a"], role["b"] + 1), *out, z]).T,
        fmt="%.3f",
        header="frame right_mm left_mm lowest_mm",
    )
