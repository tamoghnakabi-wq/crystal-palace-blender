from rehouse import *
import json
from ensemble import cuts

firsts = [p[0] for p in cuts.values()]
lasts = [p[1] for p in cuts.values()]


def mark(ob, begin, end, viewport=True, render=True):
    if begin == 1 and end == 1440:
        return
    bag = action(ob, "Cut • " + ob.name)
    frames = np.array([begin - 1.0, begin - 0.475, end + 0.426, end + 0.52])
    states = np.array([1.0, 0.0, 0.0, 1.0])
    if render:
        curve(bag, "hide_render", 0, frames, states, True)
    if viewport:
        curve(bag, "hide_viewport", 0, frames, states, True)


def fit_hair(ob):
    """Pin the updo above the collar, including in the upward-looking poses."""
    me = ob.data
    group = ob.vertex_groups.get("Chignon")
    if group is None:
        return 0
    # Chignon also drives the bonnet ribbons. Only move the hair itself.
    bun, locks = set(), set()
    for face in me.polygons:
        name = me.materials[face.material_index].name
        if name.startswith("Wardrobe | hair"):
            bun.update(face.vertices)
        elif name.startswith("Wardrobe | locks:"):
            locks.update(face.vertices)
    count = 0
    for i in bun | locks:
        v = me.vertices[i]
        x, y, z = v.co
        if i in bun and any(g.group == group.index and g.weight > 0.5 for g in v.groups):
            # Lift the base by 36 mm, tapering towards the brim.
            delta = V((0, 0, 0.026 - 0.22 * (z - 1.617)))
        elif i in locks and y > 0.057 and z < 1.685:
            # Tuck braid and ponytail ends inside the bun without moving the hairline.
            t = min(1.0, (y - 0.057) / 0.042) * min(1.0, (1.685 - z) / 0.045)
            delta = V((-0.45 * x, -0.62 * (y - 0.057), 0.80 * (1.644 - z))) * t
        else:
            continue
        v.co += delta
        if me.shape_keys:
            for key in me.shape_keys.key_blocks:
                key.data[i].co += delta
        count += 1
    me.update()
    return count


def applyperformance(rig, p):
    with np.load(p["path"]) as t:
        loc = t["loc"]
        q = t["quat"]
        names = t["bones"]
    N = len(loc)
    # Omit unused control channels, absolute world rotations and translations about the bind pivots.
    skip = {14, 15, 20, 21}
    if p["prop"] not in ("study", "read", "bag"):
        skip.add(35)
    # Both dresses and coats have vertices weighted to Vent.L and Vent.R.
    if not p["female"]:
        skip |= {30, 31, 34, 36, 38}
    bag = action(rig, "SOMA • " + rig.name)
    nt = 0
    for j, name in enumerate(names):
        if j in skip:
            continue
        base = 'pose.bones["' + str(name) + '"].'
        step = p["step"]
        if j in (7, 8, 9, 37) and p["detail"] > 1:
            step = 1 if p["detail"] == 3 else 2
        # The facial controls are independent bones. Use the head's sample times
        # at every distance so the eyes, jaw and lids travel with the face.
        indices = np.r_[np.arange(0, N - 1, step), N - 1]
        time0 = indices.astype("f") + p["a"]
        for key, vals in [("location", loc[indices, j]), ("rotation_quaternion", q[indices, j])]:
            tol = 1.0e-6 if p["detail"] >= 2 else 2.0e-5
            if np.max(np.abs(vals - vals[0])) < tol:
                setattr(rig.pose.bones[str(name)], key, vals[0])
                continue
            for k, column in enumerate(vals.T):
                curve(bag, base + key, k, time0, column)
                nt += len(indices)
    return nt


def deploy(s, groups=None, sample=0):
    clock = time.time()
    people = [
        v
        for v in json.loads((here / "blocking.json").read_text())
        if not groups or v["shot"] in groups
    ]
    if sample:
        people = people[:sample]
    wanted = set(p["costume"] + " • " + str(p["detail"]) for p in people)
    with D.libraries.load(str(here / "Atelier.blend"), link=False) as (source, dest):
        dest.objects = [a for a in source.objects if a in wanted]
    templates = {o.name: o for o in dest.objects}
    assert len(templates) == len(wanted), wanted - set(templates)
    print("Wardrobe loaded", len(templates), len(people), round(time.time() - clock, 2), flush=True)
    company = collection("17  •  The evening promenade")
    rig = make_rig(company, people[0]["path"])
    colls = {}
    fitted = set()
    nkeys = 0
    for i, p in enumerate(people):
        shot = p["shot"]
        if shot not in colls:
            colls[shot] = collection("Reel %02d • Guests" % shot, company)
        col = colls[shot]
        k = p["ident"]
        r = rig.copy()
        r.name = "SOMA %05d • %s" % (k, p["kind"])
        col.objects.link(r)
        path = here / "wardrobe" / ("personal_%d.npz" % k)
        if path.is_file():
            ob = mesh(path, "Actor", col)
        else:
            ob = templates[p["costume"] + " • " + str(p["detail"])].copy()
            col.objects.link(ob)
        ob.name = "Visitor %05d • %s" % (k, p["costume"])
        if p["female"] and ob.data not in fitted:
            fit_hair(ob)
            fitted.add(ob.data)
        attach(ob, r)
        r.location = (p["x"], p["y"], p["z"])
        r.rotation_euler.z = p["angle"]
        r.scale = (p["scale"],) * 3
        r["Shot"] = shot
        r["Guide"] = p["kind"]
        r["Motion"] = "NVIDIA MotionBricks SOMA / solved contacts / 24 fps"
        r["Interval"] = "%d–%d" % (p["a"], p["b"])
        nkeys += applyperformance(r, p)
        mark(ob, p["a"], p["b"])
        # No deformation blur on distant silhouettes. Their motion is still sampled in every frame.
        if p["detail"] <= 1:
            ob.cycles.use_deform_motion = False
        else:
            ob.cycles.motion_steps = 1
        if i % 55 == 1:
            print("Rig", i + 1, nkeys, round(time.time() - clock, 2), flush=True)
    D.batch_remove(list(templates.values()) + [rig])
    b.context.view_layer.update()
    for obj in [o for o in company.all_objects if o.type == "ARMATURE"]:
        obj.hide_set(True)
    print(
        "Visitors",
        len(people),
        "•",
        nkeys,
        "keyframe points",
        round(time.time() - clock, 2),
        flush=True,
    )
    return colls


def select(s, shot):
    for c in D.collections:
        if c.name.startswith("Reel "):
            n = int(c.name[5:7])
            c.hide_render = n != shot
            c.hide_viewport = n != shot


def visibility(s, f):
    s.frame_set(f)
    allpeople = [ob for ob in D.objects if ob.name.startswith("Visitor ") and not ob.hide_render]
    print("On camera", f, len(allpeople), set(o.parent.get("Shot") for o in allpeople), flush=True)


def loadcompany(s, shots=None):
    clock = time.time()
    with D.libraries.load(str(here / "Company.blend"), link=False) as (src, dest):
        dest.collections = [
            k
            for k in src.collections
            if (
                (not shots and k.startswith("17  "))
                or (shots and k.startswith("Reel ") and int(k[5:7]) in shots)
            )
        ]
    for c in dest.collections:
        s.collection.children.link(c)
    for o in [o for o in D.objects if o.type == "ARMATURE"]:
        o.hide_set(True)
    print(
        "Cast from library",
        len(dest.collections),
        "sections /",
        len(D.actions),
        "actions",
        round(time.time() - clock, 3),
        flush=True,
    )
