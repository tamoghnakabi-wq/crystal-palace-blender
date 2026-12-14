"""Character skin, corneas, fabric and facial animation fixes applied after appending a reel."""

from lumiere import *


def express(o, ident):
    # The armature supplies jaw, lid closure, focus and neck/head motion.
    # Local shape keys add a cheek lift, raised brow and asymmetric lip corners.
    if o.data.users > 1:
        o.data = o.data.copy()
    base = o.shape_key_add(name="Rest", from_mix=False)
    v = np.empty((len(base.data), 3), np.float32)
    base.data.foreach_get("co", v.ravel())
    x, y, z = v.T
    a = np.abs(x)
    fac = np.clip((-y - 0.071) / 0.045, 0.0, 1.0)

    def new(key, d, frames):
        item = o.shape_key_add(name=key, from_mix=False)
        item.data.foreach_set("co", np.ascontiguousarray(v + d, "f").ravel())
        for f, u in frames:
            item.value = u
            item.keyframe_insert(data_path="value", frame=f)

    sgn = 1 if ident % 2 else -1

    def spot(x0, z0, w, h):
        return np.exp(-(((a - x0) / w) ** 2) - ((z - z0) / h) ** 2) * fac

    side = 0.90 + 0.10 * np.tanh(x * sgn * 120.0)
    corner = spot(0.0235, 1.601, 0.016, 0.0175) * side
    cheek = spot(0.033, 1.628, 0.019, 0.021)
    smile = np.stack(
        (
            np.sign(x) * corner * 0.0036,
            corner * 0.0029 - 0.0018 * cheek,
            0.0083 * corner + 0.0028 * cheek,
        ),
        axis=-1,
    )
    brow = (
        spot(0.03, 1.688, 0.021, 0.014)
        * np.clip((z - 1.669) * 110.0, 0, 1)
        * (0.873 - 0.264 * sgn * np.tanh(x * 90))
    )
    surprise = np.stack([brow * np.sign(x) * -0.0007, brow * -0.0012, brow * 0.0049], -1)
    if ident == 60000:
        frames = [
            (877, 0.22),
            (886, 0.51),
            (900, 0.73),
            (908, 0.53),
            (922, 0.95),
            (934, 0.72),
            (961, 0.29),
            (984, 0.18),
            (1032, 0.04),
        ]
        brows = [
            (877, 0.09),
            (889, 0.78),
            (901, 0.13),
            (917, 0.17),
            (925, 0.65),
            (937, 0.28),
            (948, 0.05),
        ]
    if ident == 60001:
        frames = [
            (877, 0.13),
            (890, 0.16),
            (898, 0.58),
            (904, 0.69),
            (916, 0.35),
            (927, 0.8),
            (940, 0.47),
            (965, 0.23),
        ]
        brows = [
            (877, 0),
            (886, 0.16),
            (896, 0.63),
            (904, 0.35),
            (915, 0.03),
            (930, 0.54),
            (938, 0.24),
        ]
    if ident == 30000:
        frames = [
            (385, 0.12),
            (438, 0.07),
            (455, 0.45),
            (487, 0.75),
            (504, 0.5),
            (529, 0.41),
            (552, 0.33),
        ]
        brows = [
            (385, 0.11),
            (445, 0.24),
            (458, 0.84),
            (468, 0.16),
            (485, 0.03),
            (501, 0.46),
            (520, 0.02),
        ]
    if ident == 30001:
        frames = [
            (385, 0.10),
            (446, 0.25),
            (460, 0.49),
            (471, 0.39),
            (479, 0.73),
            (499, 0.89),
            (519, 0.68),
            (542, 0.55),
        ]
        brows = [(385, 0.12), (451, 0.09), (467, 0.83), (478, 0.31), (493, 0.36), (508, 0.05)]
    new("Smile • cheek and corner", smile, frames)
    new("Brow • attention", surprise, brows)


def faces(s):
    for m in list(D.materials):
        if not m.name.startswith("Wardrobe | "):
            continue
        key = m.name.split("| ")[1].split(".")[0]
        t = m.node_tree
        bs = get(t, "BSDF_PRINCIPLED")
        source = bs.inputs["Base Color"].links
        if key.startswith("iris:"):
            tex = get(t, "TEX_IMAGE")
            if "bluegreen" in key or "deepblue" in key:
                tex.image = D.images.load(
                    str(here / "atelier/eyes/materials/brown_eye.png"), check_existing=True
                )
            c = mult(t, tex.outputs[0], (0.634, 0.638, 0.606, 1.0))
            plug(t, bs, "Emission Color", c)
            plug(t, bs, "Emission Strength", 0.025)
            plug(t, bs, "Base Color", c)
            plug(t, bs, "Roughness", 0.133)
            plug(t, bs, "Specular IOR Level", 0.389)
            plug(t, bs, "Coat Weight", 0.154)
            plug(t, bs, "Coat Roughness", 0.116)
        elif key.startswith("skin:"):
            tint = source[0].from_socket
            p = node(t, "TexCoord").outputs["UV"]
            g = noise(t, p, 330.0, 2.16)
            age = noise(t, p, 71.22, 4.0)
            n = noise(t, p, 1838.0, 2.81)
            a = calc(t, "ADD", val(t, g, 0.216, 0.745), product(t, age, 0.286))
            c = mult(t, tint, a)
            c = mult(t, c, val(t, ao(t, 0.036), 0.489, 0.511))
            plug(t, bs, "Base Color", c)
            plug(t, bs, "Emission Color", c)
            plug(t, bs, "Emission Strength", 0.103)
            plug(t, bs, "Roughness", val(t, g, 0.236, 0.327))
            plug(t, bs, "Specular IOR Level", 0.356)
            plug(t, bs, "Subsurface Weight", 0.109)
            plug(t, bs, "Subsurface Scale", 0.009)
            plug(t, bs, "Normal", bump(t, n, 0.209, 0.00035, bump(t, g, 0.13, 0.00057)))
        elif key.startswith(
            (
                "dress",
                "coat",
                "linen",
                "hat",
                "lapel",
                "straw",
                "brocade",
                "trim",
                "tie",
                "worsted",
                "glove",
                "lace",
            )
        ):
            # Soft falloff at the recesses in a folded sleeve or at a lapel.
            c = source[0].from_socket if source else tuple(bs.inputs["Base Color"].default_value)
            c = mult(t, c, val(t, ao(t, 0.129), 0.717, 0.283))
            plug(t, bs, "Base Color", c)
            plug(t, bs, "Emission Color", c)
            plug(t, bs, "Emission Strength", 0.060)
            if key.startswith(("glove", "linen", "lace")):
                plug(t, bs, "Base Color", mult(t, c, (0.827, 0.857, 0.899, 1.0)))
            if key.startswith(("hat", "coat")):
                plug(t, bs, "Sheen Weight", 0.125)
        elif key.startswith(("hair", "locks")):
            plug(t, bs, "Roughness", 0.468)
            plug(t, bs, "Specular IOR Level", 0.304)
            plug(t, bs, "Emission Strength", 0.079)
        else:
            continue
        layout(t)
    for o in list(D.objects):
        if o.name.startswith(("Visitor 60000", "Visitor 60001", "Visitor 30000", "Visitor 30001")):
            express(o, int(o.name[8:13]))
            dress_movement(o, int(o.name[8:13]))


def dress_movement(o, ident):
    # Integrate a pair of damped cloth modes driven by the recorded pelvis and knees.
    # A second pair follows them lower down the skirt. Use the same field for ruffles and facings.
    keys = o.data.shape_keys.key_blocks
    base = keys[0]
    v = np.empty((len(base.data), 3), np.float32)
    base.data.foreach_get("co", v.ravel())
    x, y, z = v.T
    female = ident in [60000, 30001]
    with np.load("performances/s%02d_%d.npz" % (ident // 10000, ident)) as ar:
        q = ar["loc"] + ar["bind"]
        n = len(q)
    with np.load("wardrobe/personal_%d.npz" % ident) as ar:
        mt = ar["labels"][ar["materials"]]
        triangles = ar["faces"]
        outfit = np.zeros(len(v))
        # Exclude sleeves, hands, bags and legwear using the bone binding.
        bone = ar["indices"][np.arange(len(v)), np.argmax(ar["weights"], axis=1)]
        outfit[
            np.unique(
                triangles[
                    np.array(
                        [
                            name.startswith(("dress", "lace", "trim"))
                            if female
                            else name.startswith(("coat", "edging"))
                            for name in mt
                        ]
                    )
                ]
            )
        ] = 1.0
        outfit *= np.isin(bone, [1, 30, 31, 34] if female else [0, 32, 33, 22, 26])
        gloves = np.zeros(len(v))
        gloves[np.unique(triangles[mt == "glove"])] = 1.0
    if female:
        # Bring the floor line just above the woodwork and gently plump the gloves.
        lift = 0.027 if ident == 30001 else 0.022
        uv = np.clip((1.044 - z) / 0.913, 0.0, 1.0) ** 1.75
        offset = lift * uv * outfit
        no = np.empty_like(v)
        o.data.vertices.foreach_get("normal", no.ravel())
        shape = gloves * np.clip((np.abs(x) - 0.736) * 15.0, 0.0, 1.0)
        displace = no * (shape * 0.00172)[:, None]
        displace[:, 2] += offset
        for k in keys:
            k.data.foreach_set(
                "co",
                np.ascontiguousarray(
                    v + displace if k == base else np.array([p.co[:] for p in k.data]) + displace,
                    "f",
                ).ravel(),
            )
    u = np.clip((1.069 - z) / (0.964 if female else 0.413), 0.0, 1.0) * outfit
    theta = np.arctan2(x, -y)
    h = np.clip(np.sqrt(x * x + y * y), 0.075, 0.68)
    # Pelvic landing and out-of-phase knee thrusts.
    speed = np.gradient(q[:, 0], axis=0)
    accel = np.gradient(speed, axis=0) * 576
    xforce = np.clip(-accel[:, 0] * 0.246, -1.0, 1.0)
    yforce = np.clip(-accel[:, 2] * 0.213, -1.0, 1.0)
    swing = np.clip((q[:, 27, 1] - q[:, 23, 1]) * 2.7, -1.0, 1.0)
    samples = np.stack([xforce, yforce, swing], 1)

    def response(signal, freq, damp):
        # Four integration substeps per film frame.
        vel = np.zeros(signal.shape[1])
        p = signal[0].copy()
        out = []
        for f in list(signal[:18][::-1]) + list(signal):
            for _ in range(4):
                vel += ((f - p) * (freq**2) - 2 * damp * freq * vel) / 96.0
                p += vel / 96.0
            out.append(p.copy())
        return np.array(out[-len(signal) :])

    high = response(samples, 15.71, 0.55)
    low = response(high, 9.82, 0.495)
    start = 877 if ident >= 60000 else 385
    for j, name in enumerate(["Side drift", "Lift", "Step", "Follow", "Flutter", "Turn"]):
        data = high[:, j % 3] if j < 3 else low[:, j % 3]
        top = j < 3
        amount = u**1.62 if not top else 3.4 * u * (1 - u) + 0.113 * u
        amp = (0.0104 if top else 0.0176) if female else (0.0064 if top else 0.0099)
        # The same moving folds continue across each tier of lace.
        if j % 3 == 0:
            ripple = 0.35 * np.cos(7 * theta + 5 * u) + 0.24 * np.sin(13 * theta + u)
            dis = np.stack(
                (1 + ripple, np.cos(theta * 3 + u) * 0.34, 0.377 * np.sin(theta) + 0.16 * ripple),
                -1,
            )
        elif j % 3 == 1:
            ripple = 0.43 * np.cos(11 * theta - 3.3 * u) + 0.279 * np.sin(6 * theta - u)
            dis = np.stack(
                [
                    np.sin(theta) * ripple,
                    -np.cos(theta) * ripple,
                    0.61 + 0.37 * np.sin(5 * theta + 7 * u),
                ],
                -1,
            )
        else:
            ripple = 0.537 * np.sin(5 * theta + np.sin(theta * 2) + 4 * u) + 0.267 * np.cos(
                13 * theta + 1.34 * u
            )
            dis = np.stack(
                (
                    0.41 * y / h + 0.57 * np.sin(theta) * ripple,
                    -0.771 * x / h - 0.54 * np.cos(theta) * ripple,
                    0.42 * ripple + 0.216 * x / h,
                ),
                -1,
            )
        key = o.shape_key_add(name="Fabric • " + name, from_mix=False)
        key.slider_min = -1.0
        basis = np.empty_like(v)
        base.data.foreach_get("co", basis.ravel())
        key.data.foreach_set(
            "co", np.ascontiguousarray(basis + dis * (amount * amp)[:, None], "f").ravel()
        )
        for k, a in enumerate(data):
            key.value = float(max(-1, min(1, a)))
            key.keyframe_insert(data_path="value", frame=start + k)
