"""Daylight, reflecting architectural materials, worn finishes and glass."""

from rehouse import *


def val(t, x, scale=1.0, add=0.0):
    return mathN(t, "MULTIPLY_ADD", x, scale, add)


def product(t, *terms):
    q = terms[0]
    for j in terms[1:]:
        q = mathN(t, "MULTIPLY", q, j)
    return q


def mult(t, a, c):
    return blend(t, "MULTIPLY", 1.0, a, c)


def add(t, a, c):
    return blend(t, "ADD", 1.0, a, c)


def shade(t, a, b, u):
    return blend(t, "MIX", u, a, b)


def dot(t, a, v):
    return vm(t, "DOT_PRODUCT", a, v)


def calc(t, op, *args):
    return mathN(t, op, *args)


def ao(t, radius):
    oc = node(t, "AmbientOcclusion", samples=1)
    plug(t, oc, "Distance", radius)
    return oc.outputs["AO"]


def part(t, vec, k):
    a = node(t, "SeparateXYZ")
    plug(t, a, 0, vec)
    return a.outputs[k]


def components(t, x, y, z):
    a = node(t, "CombineXYZ")
    for k, v in enumerate([x, y, z]):
        plug(t, a, k, v)
    return a.outputs[0]


def bump(t, height, amount, dist, normal=None):
    n = node(t, "Bump")
    plug(t, n, "Strength", amount)
    plug(t, n, "Distance", dist)
    plug(t, n, "Height", height)
    if normal is not None:
        plug(t, n, "Normal", normal)
    return n.outputs[0]


def bsdf(t, color, rough=0.45, metal=0, spec=0.5, normal=None, emission=0.0, coat=0.0, cr=0.24):
    bs = node(t, "BsdfPrincipled")
    for k, v in [
        ("Base Color", color),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Specular IOR Level", spec),
        ("Coat Weight", coat),
        ("Coat Roughness", cr),
    ]:
        plug(t, bs, k, v)
    if normal is not None:
        plug(t, bs, "Normal", normal)
    if type(emission) != float or emission:
        plug(t, bs, "Emission Color", color)
        plug(t, bs, "Emission Strength", emission)
    return bs


def finish(t, out, bs):
    plug(t, out, 0, bs.outputs[0])
    layout(t)


def diffusemap(t, path, coord=None, limit=2048, nc=False):
    im = sample(t, path, coord, limit=limit)
    if nc:
        im.image.colorspace_settings.name = "Non-Color"
    return im.outputs[0]


def refit_sky(s, opt):
    t = s.world.node_tree
    bg = get(t, "BACKGROUND")
    ray = node(t, "LightPath")
    col = bg.inputs[0].links[0].from_socket
    p = get(t, "TEX_COORD").outputs["Generated"]
    z = dot(t, p, (0.0, 0.0, 1.0))
    a = dot(t, p, (-0.325, 0.938, 0.105))
    spot = val(t, a, 1.0, -1.0)
    halo = calc(t, "EXPONENT", product(t, spot, 26.0))
    diffuse = ray.outputs["Is Diffuse Ray"]
    geo = ramps(t, z, -0.052, 0.576)
    # Bright horizon and a cooler overhead sky.
    fill = shade(t, (0.268, 0.249, 0.204, 1), (0.622, 0.789, 1.061, 1), geo)
    strength = node(t, "Value").outputs[0]
    tracked(strength, "default_value", timeline(0.63, 1.16, 0.625))
    color = mult(t, col, strength)
    warm = node(t, "Value").outputs[0]
    tracked(warm, "default_value", timeline(0.0, 1.94 if opt < 6 else 2.82, 0.0))
    color = add(t, color, mult(t, (1.0, 0.726, 0.491, 1), product(t, halo, warm)))
    # Independent control over the average radiance in broad indirect rays.
    indirect = add(t, mult(t, fill, 0.68 if opt != 5 else 1.28), mult(t, col, 0.456))
    color = shade(t, color, indirect, diffuse)
    plug(t, bg, 0, color)
    s.world.cycles.sampling_method = "NONE"
    sun = D.objects["June sunlight"]
    sun.data.energy = 12.9
    sun.data.angle = 0.0135
    tracked(sun.data, "energy", timeline(12.2, 13.4, 10.22))
    tracked(
        sun.data, "color", timeline((1.0, 0.738, 0.528), (1.0, 0.70, 0.439), (1.0, 0.604, 0.336))
    )
    poses = [
        (-0.598, 0.76, 0.432),
        (-0.815, 0.593, 0.424),
        (-0.352, 0.94, 0.321),
        (-0.533, 0.77, 0.584),
        (-0.771, 0.68, 0.355),
    ]
    angle = poses[(opt - 4) % len(poses)]
    # Stage direct light from the same side of the dome throughout.
    a1 = V((-0.89, -0.136, 0.232)).to_track_quat("Z", "Y").to_euler()
    a2 = V(angle).to_track_quat("Z", "Y").to_euler()
    a3 = V((-0.557, 0.812, 0.189)).to_track_quat("Z", "Y").to_euler()
    tracked(sun, "rotation_euler", timeline(a1, a2, a3))
    s.cycles.diffuse_bounces = 2 if opt in (5, 6) else 1
    s.view_settings.exposure = -0.69


def panes(s, opt):
    t = materialnodes("Crown glass • sky reflection")
    tr = get(t, "BSDF_TRANSPARENT")
    em = get(t, "EMISSION")
    g = get(t, "NEW_GEOMETRY")
    p = g.outputs["Position"]
    ray = node(t, "LightPath")
    # Seed minute changes in colour across successive units of the roof.
    grain = vm(t, "SNAP", p, (1.216, 1.487, 1.853))
    pane = noise(t, grain, 1.32, 1.0)
    stain = noise(t, vm(t, "MULTIPLY", p, (1.31, 1.31, 0.22)), 2.37, 2.0)
    dust = noise(t, p, 0.076, 3)
    an = calc(t, "ADD", val(t, pane, 0.308, 0.594), val(t, dust, 0.248, 0.0))
    a = calc(t, "ADD", an, val(t, stain, 0.17, 0.024))
    vis = node(t, "RGB").outputs[0]
    tracked(
        vis,
        "default_value",
        timeline((0.422, 0.518, 0.55, 1.0), (0.789, 0.818, 0.827, 1.0), (0.498, 0.565, 0.60, 1.0)),
    )
    col = mult(t, vis, a)
    col = shade(t, col, (0.827, 0.868, 0.929, 1.0), ray.outputs["Is Diffuse Ray"])
    col = shade(t, col, (0.867, 0.867, 0.835, 1.0), ray.outputs["Is Shadow Ray"])
    plug(t, tr, "Color", col)
    e = em.inputs[0].links[0].from_socket
    # Physical waviness of old unpolished crown glass and baked-in grime.
    old = get(t, "BUMP")
    plug(t, old, "Height", calc(t, "ADD", stain, product(t, noise(t, p, 0.79, 1.0), 3.15)))
    plug(t, old, "Strength", 0.43)
    plug(t, old, "Distance", 0.018)
    plug(t, em, 0, mult(t, e, val(t, pane, 1.68, 0.32)))
    for f, val0 in timeline(0.66, 0.196, 0.458):
        em.inputs[1].default_value = val0
        em.inputs[1].keyframe_insert("default_value", frame=f)
    layout(t)


def polished_floor(s, opt):
    t, out = blank("Parquet")
    geo = node(t, "NewGeometry")
    p = geo.outputs["Position"]
    vec = vm(t, "MULTIPLY", p, (0.359, 0.359, 0.21))
    tex = diffusemap(t, "resources/herringbone_parquet_Diffuse.jpg", vec)
    r = diffusemap(t, "resources/herringbone_parquet_Rough.jpg", vec, nc=True)
    # A low-frequency mottling where spectators have scuffed the wax.
    large = noise(t, p, 0.244, 4.3)
    scuffs = noise(t, vm(t, "MULTIPLY", p, (1.0, 0.19, 0.3)), 2.97, 4.01)
    grade = (0.444, 0.628, 0.802, 1.0) if opt != 6 else (0.56, 0.703, 0.862, 1.0)
    color = mult(t, tex, grade)
    color = mult(t, color, val(t, large, 0.90, 0.579))
    color = mult(t, color, val(t, scuffs, 0.547, 0.733))
    oc = ao(t, 1.23)
    color = mult(t, color, val(t, oc, 0.724, 0.276))
    # Slightly more polished along the middle lane.
    x0 = calc(t, "ABSOLUTE", part(t, p, 0))
    y0 = calc(t, "ABSOLUTE", part(t, p, 1))
    aisle = ramps(t, calc(t, "MINIMUM", x0, y0), 8.3, 3.1)
    rough = calc(t, "ADD", val(t, r, 1.541, 0.084), product(t, large, 0.205))
    rough = calc(t, "ADD", rough, val(t, scuffs, 0.107, -0.025))
    glass = val(t, aisle, 0.29, 0.13)
    n = bump(t, scuffs, 0.285, 0.0095)
    n = bump(t, tex, 0.30, 0.0065, n)
    # Low angle reflections carry the lit windows through the dark flooring.
    bs = bsdf(t, color, rough, 0.058, 0.401, n, 0.025, glass, val(t, large, 0.181, 0.117))
    if opt == 5:
        plug(t, bs, "Coat Weight", 0.51)
    plug(t, bs, "Coat Normal", n)
    finish(t, out, bs)


def ironwork(s, opt):
    materials = {
        "Brushed brass": ("ac793d", "d6a653", 0.829, 0.33, 0.262),
        "Patinated bronze": ("715039", "b27d43", 0.795, 0.411, 0.188),
        "Wrought iron": ("16212a", "363b3c", 0.58, 0.436, 0.124),
        "Prussian blue": ("26343a", "465962", 0.442, 0.439, 0.121),
        "Verdigris": ("254043", "467370", 0.306, 0.481, 0.178),
        "Ivory enamel": ("aea790", "dfdcc7", 0.193, 0.456, 0.166),
        "Silver fillets": ("637580", "bbbab0", 0.367, 0.388, 0.233),
        "Panelled mahogany": ("2d1913", "673b23", 0.031, 0.394, 0.35),
        "Pompeian red": ("582117", "903c29", 0.0, 0.631, 0.0),
    }
    for name, (a, b1, mt, rough, coat) in materials.items():
        t, out = blank(name)
        g = node(t, "NewGeometry")
        p = g.outputs["Position"]
        metal = mt > 0.6
        if name == "Panelled mahogany":
            p = vm(t, "MULTIPLY", p, (2.0, 0.76, 1.64))
        blotch = noise(t, p, 0.345 if not metal else 2.63, 3.1)
        dirt = noise(t, p, 8.3 if not metal else 48.9, 2.38)
        stripe = calc(t, "ADD", val(t, blotch, 1.58, -0.551), product(t, dirt, 0.56))
        color = shade(t, a, b1, stripe)
        if metal or name in ["Panelled mahogany", "Prussian blue", "Verdigris", "Ivory enamel"]:
            oc = ao(t, 0.4 if metal else 0.86)
            color = mult(t, color, val(t, oc, 0.63, 0.37))
        rough = val(t, dirt, 0.227, rough - 0.116)
        if metal:
            spot = ramps(t, blotch, 0.35, 0.217)
            color = shade(t, color, "3b4d44", product(t, spot, 0.54))
            rough = calc(t, "ADD", rough, product(t, 0.19, spot))
        n = bump(t, dirt, 0.37, 0.00261 if metal else 0.0112)
        bs = bsdf(t, color, rough, mt, 0.55 if metal else 0.41, n, 0.051 if metal else 0.035, coat)
        finish(t, out, bs)


def antique(s):
    registry = set()
    for o in D.objects:
        if not o.name.startswith("Cast from the antique") or o.data in registry:
            continue
        registry.add(o.data)
        mat = o.data.materials[0].name
        if mat == "Patinated bronze":
            model = "horse_statue_01"
        elif mat == "Brushed brass":
            model = "lion_head"
        elif mat == "Carrara marble":
            model = "marble_bust_01"
        else:
            model = "gothic_statue"
        m, t, bs = basic("Museum • " + model)
        folder = "../" + model + "/textures/" + model
        diff = diffusemap(t, folder + "_diff_1k.jpg")
        nor = diffusemap(t, folder + "_nor_gl_1k.jpg", nc=True)
        n = node(t, "NormalMap")
        plug(t, n, "Strength", 0.833)
        plug(t, n, "Color", nor)
        ao0 = ao(t, 0.52)
        g = node(t, "NewGeometry")
        p = g.outputs["Position"]
        dust = noise(t, p, 7.4, 4)
        d = noise(t, p, 92.0, 2)
        relief = bump(t, d, 0.24, 0.00152, n.outputs[0])
        plug(t, bs, "Normal", relief)
        if model in ("horse_statue_01", "lion_head"):
            horse = model == "horse_statue_01"
            arm = diffusemap(t, folder + "_arm_1k.jpg", nc=True)
            oxide = ramps(t, calc(t, "ADD", dust, product(t, d, 0.51)), 0.612, 0.419)
            metal = shade(
                t,
                "765437" if horse else "90632c",
                "c39a66" if horse else "d4ae6b",
                ramps(t, dust, 0.21, 0.782),
            )
            metal = shade(t, metal, "35524c", product(t, oxide, 0.66))
            metal = mult(t, metal, val(t, d, 0.52, 0.738))
            metal = mult(t, metal, val(t, part(t, arm, 0), 0.673, 0.32))
            col = mult(t, metal, val(t, ao0, 0.68, 0.32))
            plug(
                t,
                bs,
                "Roughness",
                calc(t, "ADD", val(t, dust, 0.224, 0.129), product(t, part(t, arm, 1), 0.20)),
            )
            plug(t, bs, "Metallic", val(t, oxide, -0.29, 0.876))
            plug(t, bs, "Coat Weight", 0.233)
            plug(t, bs, "Coat Roughness", 0.266)
            plug(t, bs, "Emission Color", col)
            plug(t, bs, "Emission Strength", 0.087)
        else:
            col = shade(t, "beb4a0", diff, 0.336)
            col = mult(t, col, val(t, ao0, 0.60, 0.40))
            col = mult(t, col, val(t, dust, 0.395, 0.79))
            plug(t, bs, "Roughness", val(t, d, 0.23, 0.43))
            plug(t, bs, "Subsurface Weight", 0.026)
            plug(t, bs, "Subsurface Scale", 0.021)
        plug(t, bs, "Base Color", col)
        layout(t)
        o.data.materials.clear()
        o.data.materials.append(m)


def lamps(s):
    t, out = blank("Opaline gas mantle")
    edge = node(t, "LayerWeight")
    plug(t, edge, "Blend", 0.567)
    angle = edge.outputs["Facing"]
    # Etched glass shades with a visibly warmer edge.
    col = shade(t, (8.0, 5.28, 2.76, 1.0), (1.831, 0.95, 0.36, 1.0), angle)
    p = node(t, "NewGeometry").outputs["Position"]
    n = noise(t, p, 19.2, 2.62)
    c = mult(t, col, val(t, n, 0.367, 0.817))
    bs = bsdf(t, "d3bc8f", 0.29, 0.067, 0.387)
    plug(t, bs, "Emission Color", c)
    plug(t, bs, "Emission Strength", 0.95)
    finish(t, out, bs)


def restage(s, opt=4):
    correction(s, 1)
    refit_sky(s, opt)
    panes(s, opt)
    polished_floor(s, opt)
    ironwork(s, opt)
    antique(s)
    lamps(s)
