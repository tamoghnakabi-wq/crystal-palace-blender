from ensemble import *
import numpy as np
from retarget import make_animation
from performance import person, perform
from atelier import Tailor
import hashlib, itertools


def create(p):
    sample = person(
        p["ident"],
        p["female"],
        p["kind"],
        speed=p["speed"] / p["scale"],
        side=p["side"],
        period=p["period"],
    )
    if p.get("offset") is not None:
        sample["offset"] = p["offset"]
    if p["look"] is not None:
        sample["gaze"] = p["look"]
    if p["shot"] == 6 and p["hero"]:
        if p["kind"] == "stroll":
            sample.update(phase=0.87, gaze=1.23, offset=17)
        if p["kind"] == "poise":
            sample.update(phase=3.839, gaze=1.19, offset=5)
    raw = perform(sample, p["b"] - p["a"] + 1)
    export = make_animation(sample, raw)
    assert np.all(np.isfinite(export["loc"])) and np.all(np.isfinite(export["quat"]))
    return export


def signature(p):
    key = {
        k: p[k]
        for k in [
            "ident",
            "a",
            "b",
            "speed",
            "scale",
            "kind",
            "female",
            "side",
            "offset",
            "look",
            "period",
        ]
    }
    if p["ident"] in (60000, 60001, 30000, 30001):
        key["blocking"] = "conversation-2"
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16]


def bake(cast):
    start = time.monotonic()
    for k, p in enumerate(sorted(cast, key=lambda p: (not p["hero"], -p["detail"], p["shot"]))):
        dest = Path(p["path"])
        tag = signature(p)
        if dest.exists() and np.load(dest)["tag"].item() == tag:
            continue
        d = create(p)
        temp = dest.with_suffix(".stage.npz")
        np.savez(temp, **d, tag=tag)
        temp.replace(dest)
        if k % 8 == 0:
            print(
                "Baked",
                p["shot"],
                k + 1,
                "/",
                len(cast),
                "elapsed %.2f" % (time.monotonic() - start),
                flush=True,
            )
    print("All clips done %.2f" % (time.monotonic() - start), flush=True)


def costumes(cast):
    clothes = {p["costume"]: p for p in cast}
    for c, p in sorted(clothes.items()):
        tag = p["prop"]
        style = "rest" if tag == "seat" else tag
        t = Tailor(p["appearance"], p["female"], 2, style).make()
        print(c, t.emit("wardrobe/" + c + ".npz"), flush=True)


if __name__ == "__main__":
    cast = allactors()
    if "motion" in sys.argv:
        bake(cast)
    if "wardrobe" in sys.argv:
        costumes(cast)
