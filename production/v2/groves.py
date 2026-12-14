"""Woodland, pollarded trees, clipped yews and the park horizon."""

from horticulture import *


@lru_cache(None)
def forestry():
    mats = []
    for j, (a, b1) in enumerate(
        [
            ("22301c", "627238"),
            ("232d22", "616d37"),
            ("2c361a", "76803f"),
            ("303623", "837040"),
            ("242c1d", "5b6233"),
            ("352d21", "7b5c35"),
            ("142a26", "405c43"),
            ("1a301d", "658135"),
        ]
    ):
        m, t, bs = basic("Sydenham • foliage %d" % j)
        p = node(t, "NewGeometry").outputs["Position"]
        rnd = node(t, "ObjectInfo").outputs["Random"]
        n = noise(t, p, 0.615 if j < 6 else 2.41, 3.4)
        c = shade(t, a, b1, ramps(t, n, 0.242, 0.717))
        c = mult(t, c, val(t, rnd, 0.571, 0.659))
        plug(t, bs, "Base Color", c)
        plug(t, bs, "Emission Color", c)
        plug(t, bs, "Emission Strength", 0.11)
        plug(t, bs, "Roughness", 0.584)
        plug(t, bs, "Specular IOR Level", 0.247)
        layout(t)
        mats.append(m)
    wood = mineral("Oak bark", "231c14", "615040", 0.741, 3.843)
    return mats, wood


def foliage(g, ma, p, d, seed, slant=0.25):
    # Forked sprays of leaves about the tip twig. Deliberately break the silhouette on every side.
    m = len(p)
    u = seed.uniform
    t = u(0.0, tau, m)
    a = unit(np.stack([np.cos(t), np.sin(t), u(-0.83, 0.792, m) + slant], -1))
    b = unit(np.cross(a, unit(seed.normal(size=(m, 3)))))
    z = unit(np.cross(a, b))
    span = d[:, None]
    p = p - 0.31 * a * span
    v = p[:, None, :] + span[:, None, :] * (
        vec([[-0.71, 0, 0], [0.127, 0.61, 0.05], [1.03, 0.0, -0.23], [0.061, -0.57, 0.08]])[None]
        @ np.stack([a, b, z], 1)
    )
    g.add(ma, v, np.arange(4 * m).reshape(m, 4))


def oak(index, detail=1, street=False):
    r = np.random.default_rng(8932 + index + detail * 628 + 128 * street)
    u = r.uniform
    mat, bark = forestry()
    g = Geo()
    height = u(9.7, 14.62)
    spread = u(0.816, 1.121)
    if street:
        height = u(9.0, 11.3)
        spread = u(0.68, 0.812)
    n = 16 if detail else 12
    up = vec([0, 0, 1])
    # Tapering trunk and forks, followed by three orders of increasingly fine branches.
    p = vec([0, 0, -0.31])
    lean = u(-1.2, 1.2, 2)
    trunk = []
    for j in range(9):
        v = j / 8.0
        q = vec(
            [
                v * lean[0] + 0.176 * sin(v * 8.0),
                v * lean[1] - 0.153 * sin(v * 9.0),
                height * (v * 0.866 - 0.022),
            ]
        )
        trunk.append(q)
    g.curve(bark, trunk, [0.428, 0.34, 0.281, 0.246, 0.183, 0.168, 0.122, 0.092, 0.031], 10)
    count = 33 if detail else 21
    accents = [0, 2, 1, 4, 0, 3, 2, 1, 4, 5][index % 10]
    for j in range(count):
        f = (j + 0.44) / count
        a = j * 2.4 + u(-0.325, 0.32)
        d = vec([cos(a), sin(a), 0])
        e = vec([-sin(a), cos(a), 0])
        start = trunk[int(2 + f * 5.7)]
        reach = spread * height * (0.138 + 0.242 * sin(pi * (0.31 + f * 0.68))) * u(0.791, 1.276)
        dest = start + d * reach
        dest[2] = height * (0.54 + f * 0.419 + u(-0.068, 0.077))
        root = start * 0.61 + dest * 0.39 + e * u(-0.515, 0.449)
        root[2] -= 0.271
        lift = dest - 0.161 * d * reach - up * u(0.452, 0.833)
        g.curve(
            bark,
            [start, root, lift, dest],
            [0.138 * (1 - f * 0.573), 0.117 * (1 - f * 0.7), 0.067, 0.031],
            5,
        )
        n = 6 if detail else 4
        for k in range(n):
            phi = k * 2.399 + a
            tip = (
                dest
                + vec([1.369 * cos(phi), 1.369 * sin(phi), u(-0.962, 1.32)])
                * u(0.41, 1.489)
                * spread
            )
            size = u(0.836, 1.633) if detail else u(1.143, 1.632)
            g.beam(bark, lift, tip, 0.034, 4, 0.011)
            nleaf = r.integers(89, 156) if detail else r.integers(52, 98)
            axis = unit(r.normal(0, 1, (nleaf, 3)))
            field = axis * size * u(0.03, 1.124, (nleaf, 1)) ** 0.38
            field[:, 2] *= u(0.612, 1.029)
            field[:, :2] *= spread
            reach = field + tip
            sizes = u(0.072, 0.238, nleaf) if detail else u(0.151, 0.397, nleaf)
            m0 = mat[accents if r.random() > 0.315 else r.integers(0, 5)]
            foliage(g, m0, reach, sizes, r)
            if detail:
                points = tip + 0.845 * field + 0.042 * axis
                foliage(g, m0, points, u(0.125, 0.218, nleaf), r)
                if k % 2 == 1:
                    for q in range(3):
                        g.beam(bark, tip, points[q], 0.012, 4, 0.005)
    return g.mesh(("Lime tree " if street else "British oak ") + str(index))


def park(s):
    start = time.time()
    col = D.collections["06  •  Sydenham Hill"]
    trees = [oak(k, 1) for k in (0, 1, 2, 6)]
    low = [oak(k, 0) for k in (0, 1, 3, 4, 6, 8)]
    rng = random.Random(1467)
    u = rng.uniform
    obsolete = []
    for ob in list(D.objects):
        if ob.name.startswith("English oak"):
            x, y, z = ob.location
            sz = ob.scale[0]
            if ob.hide_render or y < 0:
                obsolete.append(ob)
                continue
            if abs(x) > 318 and abs(y) > 177:
                obsolete.append(ob)
                continue
            ob.data = rng.choice(trees if 35.0 < y < 132 and abs(x) < 127 else low)
            ob.name = "British oaks"
            scl = sz * u(0.79, 1.04)
            ob.scale = (scl, scl, scl)
        elif ob.name.startswith("English countryside"):
            obsolete.append(ob)
    D.batch_remove(obsolete)
    # More open lower canopy behind the main transept, with distant London visible between trunks.
    for j, x in enumerate(np.arange(-198.0, 198.0, 7.9)):
        y = u(74.0, 116.0)
        h = u(0.882, 1.887)
        if abs(x) <= 41:
            h *= 0.867
        place(
            col,
            rng.choice(trees if abs(x) < 99 else low),
            (x + u(-2.7, 3.2), y, -7.91),
            u(0, tau),
            h,
            "Woodland fringe",
        )
    print("Woodland", len(col.objects), round(time.time() - start, 3), flush=True)


def yew(index):
    r = np.random.default_rng(901 + index)
    u = r.uniform
    g = Geo()
    mat, bark = forestry()
    # Upright clipped yew, broad bay, or a spreading shrub.
    style = index % 3
    height = [2.845, 2.573, 1.189][style] * u(0.91, 1.131)
    bottom = [0.228, 0.89, 0.10][style]
    g.beam(bark, [0, 0, 0.03], [0, 0, height * 0.766], 0.096, 8, 0.032)
    n = 4981 if style != 2 else 2843
    a = u(0, tau, n)
    v = u(0, 1, n)
    k = 1.0 - np.abs(v - 0.465) * 0.29
    shape = [
        (0.24 + 0.464 * (1 - v) ** 0.741) * np.sin(pi * v) ** 0.177,
        0.86 * np.sin(pi * v) ** 0.467,
        0.73 * np.sin(pi * v) ** 0.423,
    ][style]
    radius = (
        shape
        * (1.0 + 0.036 * np.sin(a * 11.0) + 0.02 * np.sin(a * 23.0 + v * 106.0))
        * u(0.76, 1.068, n)
    )
    p = np.stack([np.cos(a) * radius, np.sin(a) * radius, bottom + v * (height - bottom)], 1)
    for i, ma in enumerate([6 if style != 2 else 7, 0 if style != 1 else 3]):
        ix = slice(0, int(n * 0.75)) if i == 0 else slice(int(n * 0.75), n)
        foliage(g, mat[ma], p[ix], u(0.035, 0.092, len(p[ix])), r, 0.514)
    if style == 1:
        for a in unitring(10):
            g.beam(bark, [0, 0, 0.89], [0.53 * cos(a), 0.53 * sin(a), 1.683], 0.039, 5, 0.021)
    return g.mesh("Clipped bay • %d" % index)


def groundwork():
    for name, image, scale, color in [
        ("Fine gravel", "gravel_floor_02", 0.217, (0.703, 0.652, 0.572, 1.0)),
        ("Lawn", "leafy_grass", 0.213, (0.555, 0.653, 0.679, 1.0)),
    ]:
        t, out = blank(name)
        p = node(t, "NewGeometry").outputs["Position"]
        v = vm(t, "MULTIPLY", p, (scale, scale, scale))
        q = noise(t, p, 0.152, 3.152)
        grain = noise(t, p, 1.521, 2.21)
        base = diffusemap(t, "resources/" + image + "_Diffuse.jpg", v)
        alt = diffusemap(
            t,
            "resources/" + image + "_Diffuse.jpg",
            vm(t, "MULTIPLY", p, (scale * 0.31, scale * 0.31, scale)),
        )
        c = mult(t, shade(t, base, alt, 0.334), color)
        c = mult(t, c, val(t, q, 0.72, 0.627))
        c = mult(t, c, val(t, grain, 0.341, 0.836))
        c = mult(t, c, val(t, ao(t, 1.43), 0.727, 0.273))
        n = bump(t, base, 0.513, 0.0527, bump(t, grain, 0.292, 0.0775))
        if name == "Fine gravel":
            # Lighter stone dust where the path has been polished by passing shoes.
            alt = diffusemap(t, "resources/flower_scattered_gravel_Diffuse.jpg", v)
            wear = ramps(t, q, 0.381, 0.784)
            c = shade(t, c, mult(t, alt, (0.557, 0.529, 0.538, 1.0)), product(t, wear, 0.347))
        bs = bsdf(t, c, val(t, q, 0.292, 0.612), 0.0, 0.19, n, 0.064)
        finish(t, out, bs)


def parterre(garden, earth):
    start = time.time()
    groundwork()
    rnd = random.Random(15693)
    u = rnd.uniform
    shrubs = [yew(i) for i in range(6)]
    baytrees = [oak(k, False, True) for k in [2, 4, 7]]
    hedge = Bouquet()
    plant0 = cuttings("shrub_01")[0]
    hedge.plant(plant0, [0, 0, 0], 4.766, 0.0, 0.556)
    hedge0 = hedge.mesh("Boxwood edging • 16 ft")
    # The hedge is seen at 100 to 225m. Simplify only the secondary twigs.
    temp = place(garden, hedge0)
    b.context.view_layer.objects.active = temp
    mod = temp.modifiers.new("Distant clipping", "DECIMATE")
    mod.ratio = 0.247
    b.ops.object.modifier_apply(modifier=mod.name)
    hedge0 = temp.data
    D.objects.remove(temp, do_unlink=True)
    beds = []
    for j in range(4):
        c = Bouquet()
        flowers = cuttings("flower_gazania")
        blue = cuttings("flower_heliophila")
        for i in range(23):
            x = (i - 11) * 0.211
            c.plant(
                rnd.choice(flowers[:4]),
                [x, u(-0.216, 0.216), 0.23],
                u(0.413, 0.734),
                u(0, tau),
                u(0.262, 0.594),
                u(-0.41, 0.48),
            )
        for i in range(10):
            c.plant(
                rnd.choice(cuttings("shrub_03")),
                [(i - 4.5) * 0.459, u(-0.143, 0.143), 0.092],
                u(0.42, 0.816),
                u(0, tau),
                u(0.27, 0.529),
            )
        if j % 2 == 0:
            c.plant(blue[-1], [u(-0.71, 0.71), 0.0, 0.17], 2.361, u(0, tau), 0.653)
        beds.append(c.mesh("Geranium and gazania border"))
    g = Geo()
    for side in (-1, 1):
        for j in range(10):
            x = side * (31 + j * 22)
            for y, z in [(-76.0, 0.0), (-110.0, -4.14)]:
                for d in (-1, 1):
                    g.box(earth, x, y + d * 4.98, z + 0.091, 18.74, 1.093, 0.148)
                    g.box(
                        "Fine carved limestone", x, y + d * 5.665, z + 0.129, 18.916, 0.139, 0.231
                    )
                    for k in range(4):
                        xx = x - 7.062 + k * 4.71
                        place(
                            garden,
                            hedge0,
                            (xx, y + d * 4.384, z + 0.088),
                            0.0 if (k + j) % 2 else pi,
                            (1.0, 1.614, u(0.949, 1.164)),
                        )
                        place(
                            garden,
                            rnd.choice(beds),
                            (xx, y + d * 4.997, z + 0.012),
                            0.0 if rnd.random() > 0.5 else pi,
                            (1.0, 1.27, u(0.963, 1.141)),
                        )
                for dx in (-8.23, 8.23):
                    g.box(
                        "Fine carved limestone", x + dx * 1.134, y, z + 0.146, 0.14, 11.214, 0.227
                    )
                    for sign in (-1, 1):
                        v = 0 if j % 3 in (0, 2) and y == -110.0 else 1
                        place(
                            garden,
                            shrubs[v + rnd.choice([0, 3])],
                            (x + dx, y + sign * 3.126, z + 0.084),
                            u(-pi, pi),
                            u(0.817, 1.236),
                        )
                # A small circular knot garden at the centre of alternate beds.
                if j % 2 == 0 or y == -110:
                    g.lathe(
                        "Fine carved limestone",
                        x,
                        y,
                        z,
                        [(0.076, 2.062), (0.194, 2.061), (0.21, 1.966), (0.091, 1.942)],
                        38,
                    )
                    g.lathe(earth, x, y, z, [(0.143, 1.933), (0.169, 1.839), (0.21, 0.001)], 36)
                    for k in range(11):
                        a = k * tau / 11
                        place(
                            garden,
                            shrubs[2 if k % 3 else 5],
                            (x + 1.416 * cos(a), y + 1.416 * sin(a), z + 0.144),
                            a,
                            u(0.573, 0.772),
                        )
                    if j % 3 != 1:
                        place(
                            garden,
                            rnd.choice(baytrees),
                            (x, y, z + 0.187),
                            u(0, tau),
                            u(0.363, 0.542),
                        )
                    else:
                        place(
                            garden,
                            rnd.choice(shrubs[:2]),
                            (x, y, z + 0.19),
                            u(0, tau),
                            u(1.138, 1.301),
                        )
                else:
                    for d in (-1, 1):
                        place(
                            garden,
                            rnd.choice(baytrees),
                            (x + 4.87 * d, y, z + 0.08),
                            u(0, tau),
                            u(0.363, 0.436),
                        )
    g.flush(garden, "Parterre • curbs and planting beds")
    close_trees = [oak(k, True, True) for k in (1, 4, 6)]
    # Trees in the near foreground lend scale and parallax to the establishing camera.
    for sign in (-1, 1):
        for k in range(11):
            x = sign * (39 + k * 19)
            place(
                garden,
                rnd.choice(close_trees),
                (x + u(-3, 3), u(-146, -137), -7.93),
                u(-pi, pi),
                u(0.848, 1.284),
            )
    print("Parterres", len(garden.objects), round(time.time() - start, 2), flush=True)
