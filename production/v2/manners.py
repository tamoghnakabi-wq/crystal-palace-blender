"""Fit the actress's gloves around a period folding fan with animated finger tension."""

from arcade import *
from theatre import mark


def manners(s, fan=True):
    ob = next((q for q in D.objects if q.name.startswith("Visitor 60000")), None)
    if not ob:
        return
    with np.load("wardrobe/personal_60000.npz") as ar:
        gloves = np.unique(ar["faces"][ar["labels"][ar["materials"]] == "glove"])
    keys = ob.data.shape_keys.key_blocks
    v0 = np.empty((len(ob.data.vertices), 3), np.float32)
    keys[0].data.foreach_get("co", v0.ravel())
    n = np.empty_like(v0)
    ob.data.vertices.foreach_get("normal", n.ravel())
    add = np.zeros_like(v0)
    relax = add.copy()
    with np.load("performances/s06_60000.npz") as ar:
        wrists = ar["bind"]
    for side, index in [(1, 13), (-1, 19)]:
        g = gloves[v0[gloves, 0] * side > 0.706]
        p = v0[g] - wrists[index]
        x = p[:, 0] * side
        y = p[:, 1]
        z = p[:, 2]

        def ramp(a, low, hi):
            t = np.clip((a - low) / (hi - low), 0.0, 1.0)
            return t * t * (3.0 - 2.0 * t)

        # Bend the separate phalanges progressively around the grip. Keep the thumb free.
        rad = 0.082 + 0.0056 * np.sin(63 * y)
        finger = ramp(x, 0.076, 0.116)
        u = ramp(x, 0.068, 0.123)
        knuckle = ramp(x, 0.059, 0.101)
        tip = ramp(-z, 0.012, 0.061)
        # Index, middle, ring and little finger have individually different resting angles.
        k = np.interp(
            y,
            [-0.032, -0.02, -0.012, 0.005, 0.015, 0.029, 0.041],
            [0.47, 0.39, 0.66, 0.82, 1.17, 1.26, 1.48],
        )

        def closing(amount):
            ang = (
                amount
                * (0.28 + 0.846 * k)
                * (knuckle * 0.372 + tip * 0.51 + 0.083)
                * ramp(x, 0.066, 0.107)
            )
            r = x - rad
            dz = z + 0.003
            xx = np.cos(ang) * r + np.sin(ang) * dz + rad
            zz = -np.sin(ang) * r + np.cos(ang) * dz - 0.003
            d = np.stack([(xx - x) * side, (-y * 0.257 + 0.0013 * np.sin(120 * y)) * u, zz - z], 1)
            # Smooth compression where the leather touches a neighbouring finger.
            d += n[g] * (0.00196 * ramp(x, 0.052, 0.096))[:, None]
            d[:, 1] += 0.0026 * knuckle * tip * (1.0 if side > 0 else -1.0)
            if side < 0:
                d[:, 2] -= 0.0042 * knuckle
                d[:, 0] -= 0.0079 * knuckle
            else:
                d[:, 0] -= 0.0043 * knuckle
                d[:, 2] -= 0.0029 * knuckle
            return d

        amt = 0.496 if side == 1 else 0.79
        add[g] = closing(amt)
        relax[g] = closing(amt + (0.182 if side > 0 else -0.118)) - add[g]
    for key in keys:
        v = np.empty_like(v0)
        key.data.foreach_get("co", v.ravel())
        key.data.foreach_set("co", np.ascontiguousarray(v + add, "f").ravel())
    tension = ob.shape_key_add(name="Gloves • adjust grip", from_mix=False)
    tension.data.foreach_set("co", np.ascontiguousarray(v0 + add + relax, "f").ravel())
    for f, w in [
        (877, 0.28),
        (884, 0.07),
        (895, 0.68),
        (902, 0.94),
        (911, 0.43),
        (921, 0.18),
        (928, 0.87),
        (936, 0.34),
        (952, 0.51),
        (1000, 0.21),
        (1032, 0.35),
    ]:
        tension.value = w
        tension.keyframe_insert("value", frame=f)
    if not fan:
        return
    # Painted silk, beech guard sticks, horn rivet, pierced and gilt trim.
    g = Geo()
    a = -0.1042
    z = -0.0327
    for j in range(11):
        w = (j - 5) / 5
        start = (a + 0.0078 * w, -0.071, z - 0.004 * w)
        end = (a + 0.02783 * w, 0.194, z + 0.0157 * w)
        middle = vec(start) + (vec(end) - vec(start)) * 0.432
        g.beam(mahogany, start, end, 0.0029, 7)
        g.beam(ivory if j % 3 == 0 else bronze, middle, end, 0.0041, 7, 0.0062)
        for u, ma in [(0.795, brass), (0.921, ivory), (0.96, brass)]:
            pos = vec(start) + (vec(end) - vec(start)) * u
            g.ball(ma, *pos, 0.0069, 7, d=0.0026)
        g.ball(mahogany, *end, 0.0058, 7)
    for sign in (-1.0, 1.0):
        x = a + sign * 0.01
        g.beam(
            bronze,
            (x, -0.074, z - sign * 0.004),
            (a + sign * 0.029, 0.196, z + sign * 0.015),
            0.0043,
            7,
            0.0059,
        )
        for y in [-0.067, -0.056, -0.048, 0.073, 0.127, 0.179]:
            g.ball(
                brass,
                a + sign * (0.01 + (y + 0.07) * 0.065),
                y,
                z + (0.078 * y + 0.001) * sign,
                0.0053,
                7,
            )
    g.beam(brass, (a - 0.017, -0.067, z + 0.006), (a + 0.017, -0.067, z - 0.006), 0.003, 8)
    g.curve(
        brass,
        [(a - 0.005, -0.067 - 0.014 * cos(q), z + 0.013 * sin(q)) for q in np.linspace(0, tau, 17)],
        0.00134,
        6,
    )
    fanobj = g.flush(ob.users_collection[0], "Fan • carved guards and gilt silk")
    fanobj.data.transform(Matrix.Translation(wrists[19]))
    fanobj.parent = ob.parent
    group = fanobj.vertex_groups.new(name="RightHand")
    group.add(list(range(len(fanobj.data.vertices))), 1.0, "REPLACE")
    mod = fanobj.modifiers.new("SOMA • wrist", "ARMATURE")
    mod.object = ob.parent
    fanobj.cycles.use_deform_motion = True
    fanobj.cycles.motion_steps = 1
    mark(fanobj, 877, 1032)
