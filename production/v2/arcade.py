"""Gallery arcade, cabinetmaking and period gas fittings in real-world units."""

from horticulture import *

bronze = "Patinated bronze"
brass = "Brushed brass"
mahogany = "Panelled mahogany"
iron = "Prussian blue"
dark = "Wrought iron"
verdigris = "Verdigris"
ivory = "Ivory enamel"
opal = "Opaline gas mantle"


@lru_cache(None)
def script():
    path = "/System/Library/Fonts/Supplemental/"
    return D.fonts.load(path + "Georgia Bold.ttf", check_existing=True)


@lru_cache(None)
def lettering(title, w, h, ma):
    curve = D.curves.new("Sign lettering", "FONT")
    curve.body = title
    curve.font = script()
    curve.align_x = curve.align_y = "CENTER"
    curve.resolution_u = 3
    curve.space_character = 1.125
    curve.size = 1.0
    curve.extrude = 0.0016
    ob = object3("Typesetter", b.context.scene.collection, curve)
    dep = b.context.evaluated_depsgraph_get()
    me = D.meshes.new_from_object(ob.evaluated_get(dep), depsgraph=dep)
    me.name = "Gilt capitals • " + title
    sx, sy, sz = ob.dimensions
    k = min(w / (sx + 0.001), h / (sy + 0.001))
    me.transform(Matrix.Diagonal((k, k, k, 1.0)))
    me.materials.append(D.materials[ma])
    D.objects.remove(ob, do_unlink=True)
    D.curves.remove(curve)
    return me


def legend(col, msg, loc, width, height, spin=0, ma="Gold leaf"):
    me = lettering(msg, width, height, ma)
    label = place(col, me, loc, spin)
    label.rotation_euler.x = pi / 2
    return label


def plate_material():
    m, t, bs = basic("Gold leaf")
    plug(t, bs, "Base Color", "f5d795")
    plug(t, bs, "Metallic", 0.421)
    plug(t, bs, "Roughness", 0.301)
    plug(t, bs, "Emission Color", "f5c68d")
    plug(t, bs, "Emission Strength", 0.366)
    m, t, bs = basic("Window • cylinder glass")
    p = node(t, "NewGeometry").outputs["Position"]
    relief = bump(t, noise(t, p, 1.655, 3.1), 0.439, 0.015)
    c = shade(t, "5a7178", "bac3bf", noise(t, p, 2.612, 2.8))
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Metallic", 0.842)
    plug(t, bs, "Normal", relief)
    plug(t, bs, "Roughness", 0.113)
    fr = node(t, "Fresnel")
    plug(t, fr, 0, 1.418)
    tr = shader(t, "BsdfTransparent", (0.932, 0.964, 0.983, 1.0))
    out = get(t, "OUTPUT_MATERIAL")
    mix = shader(t, "MixShader", val(t, fr.outputs[0], 0.55, 0.117), tr, bs.outputs[0])
    plug(t, out, 0, mix)
    layout(t)
    m, t, bs = basic("Lacquered bottle green")
    p = node(t, "NewGeometry").outputs["Position"]
    c = shade(t, "111e21", "294038", noise(t, p, 2.067, 3.7))
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Roughness", 0.235)
    plug(t, bs, "Metallic", 0.122)
    plug(t, bs, "Coat Weight", 0.18)
    plug(t, bs, "Coat Roughness", 0.228)
    layout(t)
    for k, (c0, bright) in enumerate(
        [("482320", "c16735"), ("123332", "6c8757"), ("362921", "d39952"), ("2f2829", "985631")]
    ):
        ma, t, bs = basic("Pleated velvet • %d" % k)
        # Hand-gathered wall fabric and warm uplight behind each exhibit.
        p = node(t, "TexCoord").outputs["Object"]
        x = part(t, p, 0)
        z = part(t, p, 2)
        a = calc(t, "COSINE", val(t, x, 51.72, 0.51))
        a = val(t, a, 0.12, 0.821)
        centre = calc(
            t,
            "ADD",
            product(t, x, x),
            calc(t, "POWER", calc(t, "ABSOLUTE", val(t, z, 0.365, -1.0)), 2.0),
        )
        light = calc(t, "EXPONENT", val(t, centre, -2.262, 0.0))
        c = shade(t, c0, bright, light)
        c = mult(t, c, a)
        plug(t, bs, "Base Color", c)
        plug(t, bs, "Emission Color", c)
        plug(t, bs, "Emission Strength", val(t, light, 1.11, 0.187))
        plug(t, bs, "Roughness", 0.742)
        plug(t, bs, "Normal", bump(t, a, 0.298, 0.01))
        layout(t)


def artifact(name):
    m, t, bs = basic("Collection • " + name)
    root = "resources/" + name + "/textures/" + name
    c = diffusemap(t, root + "_diff_1k.jpg")
    arm = diffusemap(t, root + "_arm_1k.jpg", nc=True)
    nor = diffusemap(t, root + "_nor_gl_1k.jpg", nc=True)
    c = mult(t, c, val(t, part(t, arm, 0), 0.58, 0.41))
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Emission Color", c)
    plug(t, bs, "Emission Strength", 0.332)
    plug(t, bs, "Metallic", part(t, arm, 2))
    plug(t, bs, "Roughness", part(t, arm, 1))
    n = node(t, "NormalMap")
    plug(t, n, "Strength", 0.778)
    plug(t, n, "Color", nor)
    plug(t, bs, "Normal", n.outputs[0])
    plug(t, bs, "Coat Weight", 0.214)
    layout(t)
    v, f, uv, trans, ma = next(gltfdata(name))
    v[:, 2] -= v[:, 2].min()
    return arraymesh("Cased goods • " + name, v / v[:, 2].max(), f, m, uv[f])


def frame(g, x, y, z, w, h, thick, deep, ma):
    for s0 in (-1, 1):
        g.box(ma, x + s0 * w * 0.5, y, z, thick, deep, h + thick)
        g.box(ma, x, y, z + s0 * h * 0.5, w, deep, thick)


def sconce(g, x, y, z, scale=1.0):
    q = scale

    def loc(t, u=0.0):
        return (x + u, y - 0.352 * q, z + q * t)

    g.box(bronze, x, y, z, 0.154 * q, 0.074 * q, 0.419 * q)
    g.beam(brass, (x, y, z - 0.12 * q), loc(-0.16), 0.029 * q, 7)
    g.beam(iron, (x, y, z + 0.064 * q), loc(0.027), 0.022 * q, 7)
    g.curve(
        brass,
        [
            (x, y, z - 0.157 * q),
            (x, y - 0.063 * q, z - 0.263 * q),
            (x, y - 0.225 * q, z - 0.264 * q),
            loc(-0.171),
            loc(0.06),
        ],
        0.019 * q,
        6,
    )
    g.lathe(
        bronze,
        *loc(0),
        vec(
            [
                (-0.177, 0.03),
                (-0.16, 0.078),
                (-0.117, 0.058),
                (-0.05, 0.041),
                (0.02, 0.053),
                (0.065, 0.139),
                (0.083, 0.147),
                (0.092, 0.116),
            ]
        )
        * q,
        16,
    )
    g.lathe(
        opal,
        *loc(0),
        vec(
            [
                (0.075, 0.06),
                (0.1, 0.093),
                (0.143, 0.124),
                (0.193, 0.128),
                (0.224, 0.119),
                (0.287, 0.079),
                (0.343, 0.074),
                (0.374, 0.089),
                (0.392, 0.082),
                (0.389, 0.001),
            ]
        )
        * q,
        16,
        6,
        0.051,
    )
    g.lathe(
        brass,
        *loc(0),
        vec([(0.388, 0.094), (0.399, 0.094), (0.403, 0.072), (0.452, 0.009)]) * q,
        12,
    )


def cabinet(which):
    g = Geo()
    # Centre on a bay. Front of the showcase points to local -Y.
    curtain = "Pleated velvet • %d" % (which % 4)
    enamel = "Lacquered bottle green"
    g.box(curtain, 0, -0.012, 1.972, 1.974, 0.043, 3.176)
    g.box(mahogany, 0, -0.314, 0.32, 1.969, 0.629, 0.634)
    frame(g, 0, -0.616, 0.324, 1.727, 0.392, 0.047, 0.096, bronze)
    frame(g, 0, -0.665, 0.325, 1.639, 0.307, 0.019, 0.013, brass)
    for z0, h0, w0, ma in [
        (0.069, 0.114, 2.032, mahogany),
        (0.589, 0.093, 2.054, mahogany),
        (0.66, 0.064, 2.03, bronze),
        (0.699, 0.012, 1.994, brass),
        (3.337, 0.17, 2.023, mahogany),
        (3.43, 0.029, 2.012, brass),
        (3.478, 0.093, 2.072, bronze),
        (3.553, 0.071, 2.127, mahogany),
    ]:
        g.box(ma, 0, -0.301, z0, w0, 0.691, h0)
    for s0 in (-1.0, 1.0):
        for a in [-0.612, -0.067]:
            g.lathe(
                mahogany,
                s0 * 0.915,
                a,
                0,
                [
                    (0.65, 0.085),
                    (0.735, 0.103),
                    (0.8, 0.084),
                    (0.821, 0.053),
                    (3.14, 0.048),
                    (3.214, 0.103),
                    (3.288, 0.097),
                ],
                12,
            )
            for z in [0.816, 3.109, 3.143]:
                g.lathe(brass, s0 * 0.915, a, z, [(0.0, 0.062), (0.032, 0.064)], 10)
        g.box("Window • cylinder glass", s0 * 0.928, -0.341, 2.003, 0.005, 0.519, 2.526)
    g.box("Window • cylinder glass", 0, -0.611, 1.992, 1.822, 0.004, 2.603)
    for z0 in [1.905]:
        g.box(mahogany, 0, -0.296, z0, 1.846, 0.573, 0.062)
        g.box(brass, 0, -0.598, z0, 1.828, 0.037, 0.035)
    for x0 in [-0.453, 0.453] if which % 2 else [0.0]:
        for z in [0.737, 1.984]:
            g.box(bronze, x0, -0.339, z, 0.616, 0.395, 0.042)
            g.box(ivory, x0, -0.55, z + 0.044, 0.177, 0.007, 0.071)
    g.box(enamel, 0, -0.663, 3.333, 1.746, 0.036, 0.192)
    frame(g, 0, -0.69, 3.333, 1.69, 0.145, 0.015, 0.022, brass)
    # Ornamental fanlight.
    for q in range(11):
        a = pi * q / 10
        g.beam(
            brass, (0, -0.056, 3.577), (0.976 * cos(a), -0.056, 3.628 + 0.992 * sin(a)), 0.018, 6
        )
    for radius in [0.467, 1.012]:
        g.curve(
            bronze,
            [(radius * cos(a), -0.056, 3.63 + radius * sin(a)) for a in np.linspace(0, pi, 23)],
            0.043,
            6,
        )
    g.box(opal, 0, -0.314, 3.24, 1.49, 0.066, 0.019)
    return g.mesh("Arcade • display cabinet %d" % which)


def doorway(oak=False):
    g = Geo()
    green = "Lacquered bottle green" if not oak else mahogany
    g.box(green, 0, 0, 1.823, 2.118, 0.124, 3.62)
    for side in (-1, 1):
        x0 = 0.504 * side
        g.box(mahogany, x0, -0.087, 1.81, 0.964, 0.092, 3.6)
        for z, h in [(0.62, 0.86), (2.307, 2.11)]:
            g.box(green, x0, -0.142, z, 0.788, 0.062, h)
            frame(g, x0, -0.182, z, 0.808, h, 0.046, 0.074, bronze)
            frame(g, x0, -0.189, z, 0.728, h - 0.122, 0.017, 0.071, brass)
            if z > 2:
                g.box("Window • cylinder glass", x0, -0.193, z, 0.747, 0.018, h - 0.103)
                for dx in [-0.121, 0.121]:
                    g.box(mahogany, x0 + dx, -0.228, z, 0.029, 0.055, h - 0.083)
                for j in range(4):
                    g.box(mahogany, x0, -0.23, 1.68 + 0.4 * j, 0.739, 0.05, 0.026)
        g.box(bronze, side * 0.09, -0.182, 1.162, 0.091, 0.043, 0.36)
        g.beam(brass, (side * 0.091, -0.262, 1.053), (side * 0.091, -0.262, 1.283), 0.018)
        g.ball(brass, side * 0.091, -0.219, 1.056, 0.042, 7)
        g.ball(brass, side * 0.091, -0.219, 1.285, 0.042, 7)
    g.box(bronze, 0, -0.117, 3.529, 2.12, 0.227, 0.156)
    for a in np.linspace(0.0, pi, 12):
        g.beam(brass, (0, -0.104, 3.653), (1.055 * cos(a), -0.104, 3.71 + 1.054 * sin(a)), 0.018, 6)
    g.curve(
        bronze,
        [(1.061 * cos(a), -0.11, 3.71 + 1.068 * sin(a)) for a in np.linspace(0, pi, 23)],
        0.046,
        7,
    )
    return g.mesh("Panelled doors • " + green)


def pilasters():
    g = Geo()
    # Shallow mouldings on the first floor and a pierced canopy over the shopfronts.
    for z, wd, h, material in [
        (7.501, 0.263, 0.124, mahogany),
        (7.613, 0.197, 0.13, bronze),
        (7.714, 0.158, 0.03, brass),
        (7.832, 0.133, 0.036, mahogany),
        (9.768, 0.157, 0.082, mahogany),
        (9.872, 0.186, 0.088, brass),
        (9.971, 0.225, 0.148, iron),
        (10.068, 0.264, 0.068, ivory),
    ]:
        g.box(material, 0, -wd / 2, z, 7.529, wd, h)
    for x in [-2.5, 0, 2.5]:
        frame(g, x, -0.144, 8.785, 2.211, 2.108, 0.097, 0.139, mahogany)
        frame(g, x, -0.213, 8.785, 2.119, 1.964, 0.033, 0.022, brass)
        frame(g, x, -0.143, 8.798, 1.956, 1.827, 0.061, 0.079, bronze)
        for j in [-1, 1]:
            xx = x + j * 1.113
            g.lathe(
                mahogany,
                xx,
                -0.108,
                7.719,
                [
                    (0, 0.081),
                    (0.071, 0.085),
                    (0.12, 0.06),
                    (0.179, 0.06),
                    (0.211, 0.081),
                    (0.25, 0.067),
                    (1.583, 0.061),
                    (1.867, 0.065),
                    (1.917, 0.078),
                    (2.081, 0.086),
                ],
                10,
            )
            for z in [7.943, 9.583]:
                g.lathe(brass, xx, -0.108, z, [(-0.023, 0.071), (0, 0.074), (0.032, 0.071)], 10)
        for u in [-1, 1]:
            for v in [-1, 1]:
                p = x + 0.869 * u
                h0 = 8.798 + 0.795 * v
                g.ball(brass, p, -0.178, h0, 0.04, 6, d=0.023)
    for dx in [-3.737, 3.737]:
        g.box(mahogany, dx, -0.142, 8.773, 0.219, 0.216, 2.495)
        g.box(bronze, dx, -0.26, 8.773, 0.105, 0.03, 2.148)
    sconce(g, 1.249, -0.284, 9.252, 0.991)
    return g.mesh("Mahogany • recessed panels")


def signal(w=4.94):
    g = Geo()
    enamel = "Lacquered bottle green"
    # Brackets, punched nail heads, painted iron and raised gilding.
    g.box(mahogany, 0, 0.015, 0, w + 0.065, 0.11, 0.733)
    g.box(enamel, 0, -0.041, 0, w, 0.038, 0.663)
    frame(g, 0, -0.083, 0, w - 0.061, 0.636, 0.052, 0.064, bronze)
    frame(g, 0, -0.118, 0, w - 0.168, 0.539, 0.021, 0.019, brass)
    for k in [-1.0, 1.0]:
        x = (w * 0.5 - 0.184) * k
        g.ball(brass, x, -0.078, 0, 0.06, 7)
        g.ball("Gold leaf", x, -0.111, 0, 0.039, 7)
        for sign in [-1.0, 1.0]:
            g.ball("Gold leaf", x, -0.122, sign * 0.231, 0.012, 6)
        g.box(bronze, (w * 0.5 - 0.32) * k, 0.168, 0.03, 0.112, 0.275, 0.716)
    return g.mesh("Signboard • royal green")


def arcade(s):
    start = time.time()
    plate_material()
    col = collection("18  •  The exhibition courts")
    cases = [cabinet(i) for i in range(4)]
    doors = [doorway(i) for i in (False, True)]
    objects = [artifact(k) for k in ("brass_pot_01", "antique_ceramic_vase_01", "brass_vase_02")]
    panels = pilasters()
    boards = signal()
    labels = [
        "PICTURE GALLERY",
        "THE GREEK COURT",
        "FINE ARTS",
        "THE ITALIAN COURT",
        "REFRESHMENTS",
        "THE ROMAN COURT",
        "THE EGYPTIAN COURT",
        "THE ALHAMBRA",
    ]
    rnd = random.Random(912)
    u = rnd.uniform
    g = Geo()
    for dx in [-1.25, 1.25]:
        sconce(g, dx, -0.052, 3.647, 0.918)
    for k in [-1, 1]:
        x = k * 3.675
        g.box(iron, x, -0.058, 2.903, 0.121, 0.134, 5.78)
        g.box(brass, x, -0.124, 2.903, 0.027, 0.026, 5.78)
        g.box(mahogany, x * 0.691, -0.025, 5.529, 2.344, 0.137, 0.279)
        g.box(bronze, x * 0.692, -0.103, 5.679, 2.466, 0.063, 0.042)
    for z in (4.966, 5.017, 5.076):
        g.box(bronze, 0, -0.094, z, 7.494, 0.206, 0.039)
    trim = g.mesh("Arcade • cornice and sconces")
    for ob in sorted(list(D.objects), key=lambda o: o.name):
        if not ob.name.startswith("Gallery module"):
            continue
        x = ob.location.x
        side = 1 if cos(ob.rotation_euler.z) > 0 else -1
        spin = 0 if side > 0 else pi
        idx = round((abs(x) - 24.75) / 7.5)
        place(col, panels, (x, side * 29.642, 0), spin)
        place(col, trim, (x, side * 20.12, 0), spin)
        if idx % 3 == 1:
            msg = labels[(idx // 3 + (2 if side > 0 else 0) + (4 if x < 0 else 0)) % len(labels)]
            place(col, boards, (x, side * 14.304, 6.894), spin)
            legend(col, msg, (x, side * 14.177, 6.894), 4.217, 0.358, spin)
        for dx in [-2.5, 0.0, 2.5]:
            p = x + dx
            if dx == 0.0 or (idx % 5 == 2 and dx == 2.5):
                place(col, rnd.choice(doors), (p, side * 20.42, 0), spin)
            else:
                style = rnd.randrange(4)
                place(col, cases[style], (p, side * 20.461, 0.0), spin)
                if abs(x) > 148:
                    continue
                for ext in [-0.453, 0.453] if style % 2 else [0.0]:
                    for z in [0.766, 2.008]:
                        obj = rnd.choice(objects)
                        sz = (
                            u(0.361, 0.582)
                            if "vase_01" in obj.name or "pot" in obj.name
                            else u(0.573, 0.859)
                        )
                        place(col, obj, (p + ext, side * 20.122, z), u(-3, 3), sz)
    # A border and a rail down the long upper walk.
    g = Geo()
    for side in (-1.0, 1.0):
        for axis in (-1.0, 1.0):
            x = axis * 110.87
            for y in [16.937, 26.937]:
                for d, ma, sz in [
                    (0.0, bronze, 0.076),
                    (0.106, "Ivory enamel", 0.028),
                    (0.184, bronze, 0.031),
                ]:
                    g.box(ma, x, (y + d) * side, 7.471, 179.74, sz, 0.004)
            for left in [21.44, 81.28, 141.12]:
                for y in [15.227, 29.177]:
                    g.beam(
                        mahogany,
                        (axis * left, y * side, 8.687),
                        (axis * (left + 59.847), y * side, 8.687),
                        0.049,
                        12,
                    )
            for i in range(69):
                for y in [15.227, 29.177]:
                    x0 = axis * (21.441 + 2.621 * i)
                    if y > 28.0:
                        g.beam(
                            brass, (x0, y * side, 8.687), (x0, (y + 0.371) * side, 8.614), 0.031, 7
                        )
                    else:
                        g.beam(
                            brass, (x0, y * side, 8.687), (x0, (y - 0.292) * side, 8.594), 0.022, 7
                        )
    g.flush(col, "Upper gallery • walk and polished rails")
    print("Arcade", len(col.objects), round(time.time() - start, 3), flush=True)
