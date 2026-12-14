"""Phoenix palms. Young fronds stand up and older growth bends under its own weight."""

from horticulture import *


@lru_cache(None)
def blades():
    th = []
    for k, (a, b1) in enumerate(
        [
            ("183226", "42502c"),
            ("1f3a20", "4c672a"),
            ("293c24", "627531"),
            ("313920", "78813c"),
            ("242e19", "66632d"),
            ("3b331e", "987237"),
            ("262e1b", "6e6733"),
            ("52472b", "989557"),
        ]
    ):
        m, t, bs = basic("Botany | Phoenix leaflet %02d" % k)
        p = node(t, "NewGeometry").outputs["Position"]
        n = noise(t, p, 2.06, 2.91)
        c = shade(t, a, b1, ramps(t, n, 0.195, 0.773))
        o = node(t, "ObjectInfo").outputs["Random"]
        c = mult(t, c, val(t, o, 0.37, 0.823))
        plug(t, bs, "Base Color", c)
        plug(t, bs, "Specular IOR Level", 0.343)
        plug(t, bs, "Roughness", val(t, n, 0.289, 0.343))
        plug(t, bs, "Sheen Weight", 0.069)
        plug(t, bs, "Emission Color", c)
        plug(t, bs, "Emission Strength", 0.16)
        trans = shader(t, "BsdfTranslucent", mult(t, c, (1.59, 1.447, 1.068, 1.0)))
        mix = shader(t, "MixShader", 0.237, bs.outputs[0], trans)
        plug(t, get(t, "OUTPUT_MATERIAL"), 0, mix)
        layout(t)
        th.append(m)
    m, t, bs = basic("Palm • weathered bark")
    p = node(t, "TexCoord").outputs["Object"]
    n = noise(t, p, 4.7, 3.0)
    p = vm(t, "MULTIPLY", p, (1.13, 1.13, 0.706))
    im = sample(t, "../palm_bark_Diffuse.jpg", p, limit=2048)
    im.projection = "BOX"
    im.projection_blend = 0.33
    c = mult(t, im.outputs[0], (0.72, 0.673, 0.605, 1.0))
    c = mult(t, c, val(t, n, 0.931, 0.551))
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Roughness", 0.733)
    plug(t, bs, "Normal", bump(t, im.outputs[0], 0.675, 0.043))
    plug(t, bs, "Emission Color", c)
    plug(t, bs, "Emission Strength", 0.082)
    layout(t)
    return th, m


def leafhead(seed):
    rng = np.random.default_rng(75186 + seed * 137)
    u = rng.uniform
    fronds, bark = blades()
    g = Geo()
    nfr = int(u(31, 39))
    up = vec((0, 0, 1))
    for k in range(nfr):
        a = k * 2.399962 + u(-0.36, 0.36)
        birth = min(1.0, max(0.0, (k + u(-0.15, 0.13)) / (nfr - 1)))
        d = vec([cos(a), sin(a), 0])
        e = vec([-sin(a), cos(a), 0])
        length = (4.7 + 0.573 * sin(birth * pi * 1.62) - 1.58 * birth**5) * u(0.886, 1.123)
        source = (birth - 0.59) * 0.619
        rake = u(0.39, 0.70) + 0.958 * birth
        total = u(1.69, 2.28) * (1 - birth**2.2 * 0.88)
        t = np.linspace(0, 1.0, 28)[:, None]
        theta = rake - total * (t * 0.48 + 0.52 * t**2)
        side = u(-0.268, 0.26)
        tangent = unit(d * np.cos(theta) + np.sin(theta) * up + side * t * e)
        rt = np.cumsum(tangent * (length / 27.0), axis=0)
        rt -= rt[0]
        rt += up * source
        rad = (0.050 - t[:, 0] * 0.046) * (1 - 0.37 * birth**3)
        g.curve(fronds[6] if k >= 4 else fronds[5], rt, rad, 5, 0.825)
        # A spiral of young sheaths around the crown.
        g.beam(bark, d * 0.098 + up * (source - 0.286), rt[2], 0.097, 7, 0.063)
        # Winged leaflets. Each blade folds about its central rib.
        mcount = int(u(38, 52) * length / 4.76)
        t = np.linspace(0.117, 0.999, mcount)
        for sign in [-1, 1]:
            s = np.clip(t + u(-0.008, 0.008, mcount), 0, 1)
            index = s * 27
            idx = np.clip(index.astype(int), 0, 26)
            frac = (index - idx)[:, None]
            along = unit(tangent[idx] * (1 - frac) + tangent[idx + 1] * frac)
            base = rt[idx] * (1 - frac) + rt[idx + 1] * frac
            lateral = sign * unit(np.cross(up, along))
            # Profile and twist vary along a rachis, including a spray of drooping tips.
            size = (
                (np.sin(pi * s**0.824) ** 0.46 + 0.085)
                * u(0.66, 0.99, mcount)
                * (0.93 - 0.29 * birth**3)
            )
            rise = u(0.14, 0.42, mcount) + 0.264 * birth - 0.219 * s
            flank = unit(lateral + along * (0.424 + 0.32 * s[:, None]) + up * rise[:, None])
            bend = u(0.457, 1.36, mcount) * (0.78 - 0.41 * birth + 0.433 * s)
            v = np.linspace(0, 1, 5)[None, :, None]
            tip = unit(
                flank[:, None, :] * (1 - v)
                + v
                * (flank[:, None, :] * 0.56 - up * bend[:, None, None] + 0.22 * along[:, None, :])
            )
            centre = np.cumsum(tip, 1) * (size[:, None, None] / 4)
            centre = centre - centre[:, :1] + base[:, None, :]
            width = (
                u(0.023, 0.037, mcount)[:, None, None]
                * vec([0.77, 1.0, 0.758, 0.482, 0.009])[None, :, None]
            )
            edge = unit(along[:, None, :] - tip * (tip * along[:, None, :]).sum(-1, keepdims=True))
            normal = unit(np.cross(tip, edge)) * sign
            verts = np.stack(
                (centre - width * edge, centre + normal * (width * 0.208), centre + width * edge), 2
            )
            fs = strips(3, 5, False)[None] + np.arange(mcount)[:, None, None] * 15
            j = 5 if k < 2 and seed % 2 == 1 else 4 if k < 3 else int(u(0.0, 3.452) + 0.47 * birth)
            g.add(fronds[j], verts, fs, True)
    for i in range(38):
        t = i * 2.4
        k = vec([cos(t), sin(t), 0])
        g.beam(
            bark,
            0.119 * k - up * (0.61 - i * 0.0082),
            0.253 * k + up * u(-0.51, -0.22),
            u(0.057, 0.086),
            6,
            0.029,
        )
    # Fine dry panicles below the canopy.
    for j in range(seed % 4 + 2):
        theta = j * 2.4 + seed
        d = vec([cos(theta), sin(theta), 0])
        c = d * u(0.48, 0.832) - up * u(0.222, 0.34)
        g.curve(fronds[5], [-up * 0.132, c * 0.55 + up * 0.15, c], [0.032, 0.023, 0.014])
        for k in range(17):
            ang = k * 2.4
            q = c + vec([0.147 * cos(ang), 0.147 * sin(ang), -u(0.281, 0.65)])
            g.beam(fronds[5], c, q, 0.004, 4, 0.002)
            for t in [0.42, 0.66, 0.83, 0.995]:
                v = c * (1 - t) + q * t
                g.ball(fronds[7], *v, 0.011, 5, h=0.024)
    return g.mesh("Phoenix • crown %02d" % seed)


def trunk(seed):
    r = np.random.default_rng(688 + seed)
    u = r.uniform
    leaf, bark = blades()
    h = [5.46, 6.88, 7.67, 8.56, 6.146, 7.985][seed]
    lean = u(-0.534, 0.53, 2)
    amount = u(0.155, 0.204)

    def axis(he):
        v = he / h
        return np.stack(
            [
                v * (0.46 + 0.54 * v) * lean[0] + 0.085 * np.sin(v * 4.0),
                v * (0.736 + 0.264 * v) * lean[1] + 0.051 * np.sin(v * 3.2),
                he,
            ],
            -1,
        )

    def radius(he):
        return (
            amount
            + 0.041 * np.exp(-(((he - h + 0.6) / 0.626) ** 2))
            + 0.091 * np.exp(-(((he - 1.1) / 0.898) ** 2))
            + 0.014 * np.sin(he * 1.637)
        )

    g = Geo()
    height = []
    current = 1.052
    while current < h:
        delta = u(0.087, 0.135)
        height.extend(
            [(current, 0.962), (current + delta * 0.226, 1.056), (current + delta * 0.84, 1.037)]
        )
        current += delta
    z = np.array(height)[:, 0]
    a = unitring(22)
    ang = a[None, :] + z[:, None] * 0.266
    rad = (radius(z) * np.array(height)[:, 1])[:, None] * (
        1.0 + 0.027 * np.sin(a[None, :] * 6.0 + z[:, None] * 9.36)
    )
    verts = axis(z)[:, None, :] + np.stack(
        [np.cos(ang) * rad, np.sin(ang) * rad, 0.016 * np.sin(ang * 4.2 + z[:, None] * 4.1)], -1
    )
    g.rows(bark, verts)
    n = 0
    while (he := 1.09 + n * 0.0252) < h - 0.105:
        # Overlapping dried bases of previous leaves, broader near the head.
        d0 = n * 2.399963
        d = vec([cos(d0), sin(d0), 0])
        e = vec([-sin(d0), cos(d0), 0])
        rad = radius(he)
        p = axis(he) + d * rad
        w = u(0.054, 0.087)
        ext = 0.041 + 0.155 * np.clip((he - h + 1.51) / 1.34, 0, 1)
        zup = vec([0, 0, 1])
        row = []
        for z, width, l in [
            (-0.131, 0.079, -0.048),
            (-0.043, 1.0, 0.004),
            (0.011, 0.863, 0.015),
            (0.056, 0.672, ext),
            (0.054, 0.59, ext - 0.047),
        ]:
            row.append(
                [
                    p + e * w * width * t + d * (l - 0.015 * t * t) + zup * (z + 0.023 * t * t)
                    for t in [-1, 0, 1]
                ]
            )
        g.rows(bark, row, False, False)
        n += 1
    return g.mesh("Phoenix • bole %02d" % seed), axis(h)


def surround(earth, stone):
    g = Geo()
    g.lathe(
        stone,
        0,
        0,
        0,
        [
            (0.001, 0.991),
            (0.014, 1.016),
            (0.052, 1.059),
            (0.173, 1.063),
            (0.19, 1.04),
            (0.204, 0.989),
            (0.212, 0.91),
            (0.234, 0.899),
            (0.308, 0.927),
            (0.346, 0.921),
            (0.41, 0.926),
            (0.788, 1.044),
            (0.803, 1.053),
            (0.847, 1.082),
            (0.878, 1.064),
            (0.913, 1.071),
            (0.94, 1.084),
            (0.99, 1.102),
            (1.011, 1.163),
            (1.096, 1.163),
            (1.144, 1.122),
            (1.148, 0.996),
            (1.125, 0.94),
            (1.043, 0.936),
        ],
        64,
    )
    g.lathe(
        stone,
        0,
        0,
        0,
        [(0.321, 0.91), (0.355, 0.95), (0.413, 0.964), (0.783, 1.072), (0.817, 1.048)],
        160,
        32,
        0.021,
    )
    g.lathe(earth, 0, 0, 0, [(1.052, 0.948), (1.091, 0.924), (1.124, 0.658), (1.121, 0.01)], 44)
    for q in unitring(48):
        g.ball(stone, 1.084 * cos(q), 1.084 * sin(q), 0.907, 0.028, 6, h=0.039)
    g.lathe(
        "Patinated bronze",
        0,
        0,
        0.221,
        [(0, 0.94), (0.008, 0.966), (0.028, 0.966), (0.037, 0.937)],
        64,
    )
    g.lathe(
        "Patinated bronze",
        0,
        0,
        0.837,
        [(0, 1.076), (0.009, 1.092), (0.023, 1.092), (0.03, 1.077)],
        64,
    )
    return g.mesh("Palm • stone tubs")


def understory(seed):
    r = random.Random(seed * 911 + 183)
    u = r.uniform
    fern = cuttings("fern_02")
    shrub = cuttings("shrub_03")
    c = Bouquet()
    for i in range(13):
        theta = 2.399 * i + seed
        w = u(0.941, 1.36)
        tilt = u(0.098, 0.661) * (1 if i < 8 else 0.142)
        d = u(0.688, 0.828) if i < 8 else u(0.329, 0.71)
        c.plant(
            r.choice(fern),
            [d * cos(theta), d * sin(theta), 1.075],
            w,
            theta + u(-0.4, 0.42),
            u(0.443, 0.856),
            tilt,
        )
    for i in range(5):
        a = i * 2.4 - seed
        c.plant(
            r.choice(shrub),
            [0.21 * cos(a), 0.21 * sin(a), 1.086],
            u(0.341, 0.656),
            a,
            u(0.767, 1.23),
            u(0.064, 0.44),
        )
    return c.mesh("Palm • sword ferns %02d" % seed)


def palmhouse(s, inside, earth, stone):
    start = time.time()
    rng = random.Random(5362)
    body = [trunk(k) for k in range(6)]
    crowns = [leafhead(k) for k in range(6)]
    tubs = surround(earth, stone)
    under = [understory(i) for i in range(4)]
    remove = []
    for o in list(D.objects):
        if not o.name.startswith("Date palm"):
            continue
        remove.append(o)
        p = vec(o.location)
        a = o.rotation_euler.z
        sz = o.scale[0]
        if p[2] > 7.0 and abs(p[1]) == 23.0:
            p[2] = 7.467
        k = rng.randrange(6)
        if p[2] > 7.0 and k == 3:
            k = 4
        tr, head = body[k]
        place(inside, tubs, p, a, sz)
        place(inside, rng.choice(under), p, a, sz)
        place(inside, tr, p, a, sz)
        at = p + (zrot(a) @ head) * sz
        cr = place(inside, crowns[k], at, a, sz)
        if abs(p[0]) < 134 and p[1] < 38:
            phase = rng.uniform(0, tau)
            for j in range(0, 1480, 29):
                t = j / 24
                cr.rotation_euler.x = 0.0027 * sin(phase + t * 1.35) + 0.0018 * sin(
                    1.29 * t + 0.034 * p[0]
                )
                cr.rotation_euler.y = 0.0022 * cos(phase + t * 1.81) + 0.0013 * sin(
                    t * 1.411 + 0.051 * p[1]
                )
                cr.keyframe_insert("rotation_euler", frame=j)
    D.batch_remove(remove)
    print("Palms", len(remove), "time", round(time.time() - start, 3), flush=True)
