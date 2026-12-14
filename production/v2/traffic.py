from ensemble import *
import numpy as np
import itertools
from collections import defaultdict
from functools import lru_cache


def trace(p, real=True):
    # Track the actual trajectory in the horizontal floor plane in metres.
    if real and os.path.exists(p["path"]):
        with np.load(p["path"]) as data:
            v = data["loc"][:, 0, :2].astype(float) * p["scale"]
    else:
        k = p["b"] - p["a"] + 1
        v = np.column_stack([np.zeros(k), -p["speed"] * (np.arange(k) - k // 2) / 24])
    a = p["angle"]
    M = np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
    return np.array([p["x"], p["y"]]) + v @ M


def radius(p):
    return (0.472 if p["female"] else 0.346) * p["scale"] + (0.029 if p["speed"] else 0.0)


def level(p):
    if p["shot"] in [1, 8]:
        return "lower" if p["z"] < -1.0 else "upper"
    if p["z"] < 2:
        return "nave"
    return (
        "balcony"
        if abs(p["y"]) > 14.0 and (p["shot"] in (6, 2, 4, 5) or p["x"] > 24.11)
        else "loggia"
    )


@lru_cache(None)
def obstacles(floor):
    circles = []
    boxes = []

    def o(x, y, r):
        circles.append((x, y, r))

    def box(x, y, w, h):
        boxes.append((x, y, w * 0.5, h * 0.5))

    if floor == "nave":
        o(0.0, 0.0, 7.698)
        for side in (-1, 1):
            for y in [-32.7, -21.9, -11.1]:
                box(side * 10.15, y, 0.705, 2.91)
            for y in [-58.0, -43.0, -28.0, -13.0, 13.0, 28.0, 43.0]:
                o(side * 13.0, y, 1.58)
                box(side * 13.0, y + 7.5, 2.41, 2.41)
            for y in [
                -60.0,
                -52.5,
                -45.0,
                -37.5,
                -30.0,
                -22.5,
                -15.0,
                15.0,
                22.5,
                30.0,
                37.5,
                45.0,
            ]:
                o(side * 21.0, y, 0.411)
            for sign in [-1, 1]:
                for x in [32, 71, 110]:
                    box(x * sign, 8.14 * side, 2.91, 0.69)
                for x in np.arange(29.0, 149.0, 15):
                    o(x * sign, 10.1 * side, 1.45)
                    box((x + 7) * sign, 10.1 * side, 1.632, 1.632)
                    for a in [-1, 1]:
                        o(x * sign + a * 2.25, 10.1 * side, 0.624)
            for x in [59.0, 119.0]:
                box(x * side, 0.0, 3.395, 3.395)
    if floor == "balcony":
        box(0, 0, 457.0, 30.53)
        for side in [-1, 1]:
            for x in np.arange(21.0, 148.0, 216 / 29):
                o(x, 15 * side, 0.448)
            for x in np.arange(29, 143, 10):
                for a in [-1, 1]:
                    o(x + a * 2.24, 16.3 * side, 0.55)
            for x in np.arange(39, 150, 20):
                o(x, 23.0 * side, 0.94)
            for x in np.arange(32.25, 135.0, 15):
                o(x, 14.95 * side, 0.523)
    if floor == "loggia":
        box(0, 0, 41.75, 145.0)
        for side in [-1, 1]:
            for y in [-57.0, -42.0, -27.0, -12.0, 3.0, 18.0]:
                o(23.0 * side, y, 0.93)
            for y in np.arange(-63.75, 0, 7.5):
                o(20.83 * side, y, 0.632)
    if floor in ("upper", "lower"):
        base = 0.0 if floor == "upper" else -34.0
        for side in [-1, 1]:
            for x in np.arange(31, 200, 22):
                box(x * side, -76 + base, 19.3, 12.23)
            for x in (15.0, 28.0, 61.0, 94.0, 127.0, 160.0, 193.0):
                o(x * side, base - 85, 0.379)
            if floor == "upper":
                for x in (46, 90, 134, 178):
                    box(x * side, -76, 3.114, 3.114)
            box(side * 140.5, base - 92.86, 251.0, 4.97)
        if floor == "upper":
            box(0.0, -50.0, 501.0, 37.2)
            box(0.0, -94.0, 29.6, 6.34)
        else:
            box(0.0, -94.0, 31.0, 13.33)
            box(0.0, -129.0, 29.6, 8.42)
    return np.array(circles), np.array(boxes)


def arrange(actors, actual=True, verbose=True):
    # Use bounding envelopes along all animated paths. Companions are offset as a unit.
    families = defaultdict(list)
    routes = {}
    for p in actors:
        families[p.get("family", p["ident"])].append(p)
        routes[p["ident"]] = trace(p, actual)
    order = sorted(
        families.values(),
        key=lambda a: (
            0
            if a[0]["prop"] in ("seat", "read")
            else 1
            if a[0]["hero"]
            else 2
            if len(a) > 1
            else 3,
            -a[0]["detail"],
            -a[0]["speed"],
        ),
    )
    accepted = []
    dropped = []
    changes = []
    total = 0
    indices = [(0.0, 0.0)]
    for i in range(1, 32):
        dist = i * 0.122
        n = round(2 * pi * i * 0.768)
        indices.extend((cos(a) * dist, sin(a) * dist) for a in np.arange(n) * tau / n + 0.482 * i)
    shifts = np.asarray(indices)

    def test(group):
        p0 = group[0]
        floor = level(p0)
        if p0["prop"] in ("seat", "read"):
            return (0.0, 0.0)
        checks = []
        for p in group:
            pos = routes[p["ident"]]
            s = radius(p)
            obstacles0 = obstacles(floor)
            lo = pos.min(0) - 4.65
            hi = pos.max(0) + 4.65
            C, B = obstacles0
            if len(C) > 0:
                C = C[((C[:, :2] + C[:, 2:] >= lo) & (C[:, :2] - C[:, 2:] <= hi)).all(1)]
                if len(C):
                    checks.append((0, pos[::3, None, :] - C[:, :2], (s + C[:, 2] + 0.02) ** 2))
            if len(B) > 0:
                B = B[((B[:, :2] + B[:, 2:] >= lo) & (B[:, :2] - B[:, 2:] <= hi)).all(1)]
                if len(B):
                    checks.append((1, pos[::3, None, :] - B[:, :2], (B[:, 2:], s + 0.014)))
            for q in accepted:
                if abs(p["z"] - q["z"]) > 0.88:
                    continue
                other = routes[q["ident"]]
                if np.any(other.min(0) > hi) or np.any(other.max(0) < lo):
                    continue
                checks.append((2, (pos - other)[::2], (s + radius(q) + 0.035) ** 2))
        for i in range(0, len(shifts), 64):
            testshift = shifts[i : i + 64]
            good = np.ones(len(testshift), bool)
            for kind, delta, r in checks:
                a = np.flatnonzero(good)
                tmp = delta[None, :, :] + (
                    testshift[a, None] if kind == 2 else testshift[a, None, None]
                )
                if kind == 1:
                    bad = (np.abs(tmp) < (r[0] + r[1])).all(-1)
                else:
                    bad = (tmp**2).sum(-1) < r
                good[a] &= ~bad.reshape(len(a), -1).any(1)
                if not good.any():
                    break
            if good.any():
                return testshift[np.argmax(good)]

    for g in order:
        v = test(g)
        if v is None:
            dropped.extend(g)
            continue
        size = np.linalg.norm(v)
        if size > 0.015:
            changes.append(
                (g[0]["ident"], len(g), round(float(size), 3), g[0]["kind"], bool(g[0]["hero"]))
            )
        for p in g:
            p["x"] += v[0]
            p["y"] += v[1]
            routes[p["ident"]] += v
            accepted.append(p)
    tight = []
    for i, p in enumerate(accepted):
        for q in accepted[:i]:
            if abs(p["z"] - q["z"]) > 0.8 or abs(p["x"] - q["x"]) > 15 or abs(p["y"] - q["y"]) > 15:
                continue
            d = np.linalg.norm(routes[p["ident"]] - routes[q["ident"]], axis=-1)
            if d.min() < radius(p) + radius(q) - 0.014:
                tight.append((p["ident"], q["ident"], round(float(d.min()), 2)))
    if verbose:
        print(
            "Shot",
            actors[0]["shot"],
            len(accepted),
            "accepted;",
            len(changes),
            "changes, dropped",
            len(dropped),
            "hero",
            [j for j in changes if j[-1]],
            "largest",
            sorted(changes, key=lambda x: -x[2])[:2],
            "tight",
            tight[:7],
            flush=True,
        )
    return accepted


def layout():
    actors = []
    for k in range(1, 9):
        actors.extend(arrange(Director(k).block()))
    Path("blocking.generated.json").write_text(json.dumps(actors, indent=1, default=float))


if __name__ == "__main__":
    layout()
