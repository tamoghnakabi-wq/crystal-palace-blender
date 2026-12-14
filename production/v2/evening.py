"""Cinematic skylight with low sun animation in the upper dome of real HDR skies."""

from lumiere import *
from ensemble import cuts
from foyer import curves

# measured azimuth and elevation from the unclipped source EXRs converted to RGBE
skies = {
    "klippad_sunrise_1": (-0.632, 0.10432),
    "klippad_sunrise_2": (-0.626, 0.17794),
    "grasslands_sunset": (-0.620, 0.06137),
    "cedar_bridge_sunset_1": (-0.626, 0.15339),
    "citrus_orchard_road": (-0.497, 0.0675),
}


def values(socket, seq):
    for shot, k in enumerate(seq, 1):
        a, b1 = cuts[shot]
        if isinstance(k, list):
            left, right = k
        else:
            left = right = k
        for f, q in [(a, left), (b1, right)]:
            socket.default_value = q
            socket.keyframe_insert("default_value", frame=f)
    return socket


def parameter(t, k, seq):
    val = node(t, "RGB" if isinstance(seq[0], tuple) else "Value")
    val.label = k
    val.name = k
    return values(val.outputs[0], seq)


def dome(t, p, name, azimuth, height, stretch, color, limit=0.042):
    rho, elev = skies[name]
    az = val(t, azimuth, -1.0, rho)
    rot = node(t, "VectorRotate", rotation_type="Z_AXIS")
    plug(t, rot, "Vector", p)
    plug(t, rot, "Angle", az)
    ray = rot.outputs[0]
    z = part(t, ray, 2)
    flat = calc(t, "SQRT", calc(t, "MAXIMUM", 0.0002, val(t, product(t, z, z), -1.0, 1.0)))
    # Fit only the sky portion. At the bottom it dissolves into aerial perspective.
    throw = calc(t, "SUBTRACT", z, height)
    k = calc(t, "ADD", product(t, throw, stretch), product(t, math.tan(elev), flat))
    safe = calc(t, "MAXIMUM", limit, k)
    v = components(t, part(t, ray, 0), part(t, ray, 1), safe)
    env = node(t, "TexEnvironment")
    env.image = D.images.load(str(here / "skies" / (name + "_4k.hdr")), check_existing=True)
    env.label = name.replace("_", " ").title()
    plug(t, env, "Vector", v)
    hdr = mult(t, env.outputs[0], color)
    # Glare at the horizon. The actual disc comes from the measured exposure.
    x = dot(t, ray, (cos(rho), sin(rho), 0.0))
    sun = calc(t, "EXPONENT", product(t, val(t, x, 1.0, -1.0), 9.6))
    haze = shade(t, (0.573, 0.649, 0.752, 1.0), (1.756, 1.123, 0.81, 1.0), sun)
    interp = ramps(t, k, limit, limit + 0.061)
    horizon = shade(t, haze, hdr, interp)
    return horizon


def outlook(s, version=0):
    t = s.world.node_tree
    bg = get(t, "BACKGROUND")
    old = bg.inputs[0].links[0].from_socket
    ray = get(t, "TEX_COORD").outputs["Generated"]
    p1, p2, p3 = version if isinstance(version, tuple) else (version, version, version)
    first, az1, h1, sc1, c1 = [
        ("citrus_orchard_road", 3.196, 0.078, 1.31, (0.55, 0.711, 0.936, 1.0)),
        ("klippad_sunrise_1", 3.317, 0.192, 1.076, (0.714, 0.826, 1.0, 1.0)),
        ("grasslands_sunset", 3.176, 0.095, 1.269, (0.65, 0.839, 1.093, 1.0)),
        ("cedar_bridge_sunset_1", 3.658, 0.106, 1.342, (0.457, 0.518, 0.626, 1.0)),
        ("klippad_sunrise_2", 3.096, 0.165, 1.336, (0.46, 0.599, 0.744, 1.0)),
    ][p1]
    middle, sc2, c2 = [
        ("klippad_sunrise_2", 1.062, (1.27, 0.875, 0.573, 1.0)),
        ("klippad_sunrise_1", 1.068, (1.42, 1.017, 0.742, 1.0)),
        ("grasslands_sunset", 1.044, (1.73, 1.172, 0.742, 1.0)),
        ("cedar_bridge_sunset_1", 0.943, (1.126, 0.858, 0.635, 1.0)),
        ("citrus_orchard_road", 1.177, (1.527, 1.068, 0.736, 1.0)),
    ][p2]
    last, az3, h3, sc3, c3 = [
        ("klippad_sunrise_1", 2.133, 0.109, 1.33, (1.487, 0.949, 0.637, 1.0)),
        ("klippad_sunrise_2", 2.131, 0.133, 1.28, (1.119, 0.661, 0.437, 1.0)),
        ("grasslands_sunset", 2.09, 0.104, 1.38, (1.791, 1.088, 0.687, 1.0)),
        ("cedar_bridge_sunset_1", 2.109, 0.156, 1.361, (1.308, 0.79, 0.472, 1.0)),
        ("citrus_orchard_road", 2.121, 0.147, 1.209, (1.673, 0.976, 0.542, 1.0)),
    ][p3]
    azs = [az1, 2.396, 1.956, 2.751, 1.798, 1.257, 1.234, az3]
    heights = [h1, 0.308, 0.232, 0.271, 0.169, 0.223, 0.216, h3]
    angle = parameter(t, "Sun • azimuth", [[k + 0.0021, k - 0.0034] for k in azs])
    pitch = parameter(t, "Sun • height", [[sin(k + 0.002), sin(k - 0.003)] for k in heights])
    opening = dome(t, ray, first, angle, pitch, sc1, c1, 0.052)
    interior = dome(t, ray, middle, angle, pitch, sc2, c2, 0.044 if p2 != 2 else 0.012)
    sunset = dome(t, ray, last, angle, pitch, sc3, c3, 0.039 if p3 != 2 else 0.011)
    w = parameter(t, "Opening", [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    u = parameter(t, "Finale", [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
    result = shade(t, shade(t, interior, opening, w), sunset, u)
    lp = node(t, "LightPath")
    # Use the measured sky for the lens and for specular reflections in water.
    mix = calc(
        t, "MAXIMUM", lp.outputs["Is Camera Ray"], product(t, 0.615, lp.outputs["Is Glossy Ray"])
    )
    plug(t, bg, 0, shade(t, old, result, mix))
    for fc in curves(t):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.update()
    layout(t)
    return t


def photographic(s, variant=0, high=False):
    t = s.world.node_tree
    bg = get(t, "BACKGROUND")
    p = get(t, "TEX_COORD").outputs["Generated"]
    old = bg.inputs[0].links[0].from_socket
    rho = -0.7025
    h = 0.0813
    envname = "kloppenheim_06"
    image = D.images.load(
        str(here / "skies" / (envname + ("_8k" if high else "_4k") + ".hdr")), check_existing=True
    )

    def program(t):
        az = [3.298, 2.424, 1.904, 2.731, 1.769, 1.249, 1.264, 2.068]
        ht = [-0.047, 0.262, 0.189, 0.226, 0.153, 0.224, 0.167, 0.102]
        stretch = [1.143, 1.011, 0.778, 0.933, 0.847, 0.828, 0.805, 1.136]
        if variant == 1:
            az = [3.506, 2.287, 1.794, 2.486, 1.355, 1.615, 1.113, 2.119]
            ht = [-0.089, 0.28, 0.238, 0.316, 0.143, 0.306, 0.21, 0.115]
            stretch = [1.477, 1.238, 0.935, 1.02, 0.983, 0.812, 0.798, 1.046]
        if variant == 2:
            az = [3.027, 2.49, 1.971, 2.649, 1.669, 1.89, 1.318, 2.044]
            ht = [-0.131, 0.359, 0.165, 0.201, 0.149, 0.217, 0.227, 0.119]
            stretch = [1.06, 1.23, 0.907, 1.06, 0.936, 1.031, 0.907, 1.03]
        if variant >= 3:
            az = [3.246, 2.471, 1.864, 2.472, 1.435, 1.938, 1.255, 2.113]
            ht = [-0.002, 0.246, 0.202, 0.311, 0.168, 0.212, 0.17, 0.083]
            stretch = [1.087, 1.058, 0.881, 1.04, 0.842, 0.828, 0.874, 1.08]
        angle = parameter(t, "Vault • azimuth", [[k + 0.002, k - 0.0026] for k in az])
        elev = parameter(
            t, "Vault • height", [[math.tan(k + 0.0018), math.tan(k - 0.0021)] for k in ht]
        )
        scale = parameter(t, "Vault • scale", stretch)
        sub = parameter(t, "Skylight", [0.0] + [1.0] * 6 + [0.0])
        aft = parameter(t, "Dusk", [0.0] * 7 + [1.0])
        return angle, elev, scale, sub, aft

    def sample_dome(t, p, ref=False):
        az, height, stretch, indoor, dusk = program(t)
        rot = node(t, "VectorRotate", rotation_type="Z_AXIS")
        plug(t, rot, "Vector", p)
        plug(t, rot, "Angle", val(t, az, -1.0, rho))
        direction = rot.outputs[0]
        z = part(t, direction, 2)
        xy = vm(t, "MULTIPLY", direction, (1.0, 1.0, 0.0))
        r = vm(t, "LENGTH", xy)
        k = calc(t, "SUBTRACT", z, product(t, r, height))
        v = calc(t, "ADD", product(t, k, stretch), product(t, math.tan(h), r))
        # Carry sky texture and changing colour all the way down to the ridge.
        safe = calc(t, "MAXIMUM", 0.017, v)
        vec0 = vm(t, "ADD", xy, components(t, 0.0, 0.0, safe))
        env = node(t, "TexEnvironment")
        env.image = (
            image
            if not ref or not high
            else D.images.load(str(here / "skies" / "kloppenheim_06_4k.hdr"), check_existing=True)
        )
        env.label = "Cloud bank • captured panorama"
        plug(t, env, "Vector", vec0)
        c = env.outputs[0]
        ray = vm(t, "NORMALIZE", vec0)
        seal = dot(t, ray, (cos(rho) * cos(h), sin(rho) * cos(h), sin(h)))

        def ad(a, b):
            return calc(t, "ADD", a, b)

        def highlight(mult):
            return calc(t, "EXPONENT", val(t, calc(t, "MINIMUM", seal, 1.0), mult, -mult))

        halo = highlight(13.0)
        cloud = ramps(t, z, 0.002, 0.358)
        lo = shade(t, (0.356, 0.451, 0.568, 1.0), (0.157, 0.234, 0.321, 1.0), cloud)
        if variant == 1:
            lo = shade(t, (0.345, 0.387, 0.465, 1.0), (0.204, 0.317, 0.428, 1.0), cloud)
        if variant == 2:
            lo = shade(t, (0.507, 0.544, 0.736, 1.0), (0.231, 0.338, 0.474, 1.0), cloud)
        w = shade(t, (0.93, 0.607, 0.413, 1.0), (0.459, 0.429, 0.475, 1.0), cloud)
        if variant == 1:
            w = shade(t, (0.861, 0.43, 0.26, 1.0), (0.401, 0.346, 0.335, 1.0), cloud)
        if variant == 2:
            w = shade(t, (1.02, 0.555, 0.392, 1.0), (0.362, 0.332, 0.374, 1.0), cloud)
        if variant >= 3:
            w = shade(t, (0.891, 0.479, 0.277, 1.0), (0.383, 0.396, 0.516, 1.0), cloud)
        ic = shade(t, (1.176, 0.889, 0.658, 1.0), (0.534, 0.525, 0.604, 1.0), cloud)
        q = shade(t, shade(t, lo, ic, indoor), w, dusk)
        # Preserve low-frequency variation across the cloud bank.
        graded = mult(t, c, q)
        gc = node(t, "Gamma")
        plug(t, gc, 0, graded)
        plug(t, gc, 1, 1.129 if variant != 1 else 1.213)
        graded = gc.outputs[0]
        hazecolor = shade(
            t, (0.442, 0.577, 0.758, 1.0), (1.148, 0.754, 0.512, 1.0), ad(indoor, dusk)
        )
        fog = add(t, hazecolor, mult(t, (1.09, 0.372, 0.12, 1.0), halo))
        a = ramps(t, v, 0.009, 0.056)
        a = calc(t, "MAXIMUM", a, ramps(t, seal, 0.9991, 0.99965))
        horizon = ramps(t, z, -0.113, 0.073)
        # Warm silver haze, cooler towards the tree line, lit from the position of the disc.
        gradient = shade(t, (0.283, 0.293, 0.373, 1.0), (1.255, 0.61, 0.283, 1.0), horizon)
        gradient = mult(t, gradient, val(t, halo, 1.38, 0.68))
        fog = shade(t, fog, gradient, dusk)
        col = shade(t, fog, graded, a)
        # A narrow solar core within the photographed bright patch. A softer halo fills just the cloud edge.
        srad = ad(
            product(t, highlight(95.0), 0.638),
            ad(product(t, highlight(2401.0), 1.72), product(t, highlight(62410.0), 80.0)),
        )
        col = add(t, col, mult(t, (1.0, 0.708, 0.427, 1.0), srad))
        if ref:
            # At negative elevation the glass sees the shadowed grounds.
            col = shade(t, (0.052, 0.071, 0.088, 1.0), col, ramps(t, z, -0.006, 0.152))
        return col

    sky = sample_dome(t, p)
    lp = node(t, "LightPath")
    w = calc(
        t, "MAXIMUM", lp.outputs["Is Camera Ray"], product(t, 0.65, lp.outputs["Is Glossy Ray"])
    )
    plug(t, bg, 0, shade(t, old, sky, w))
    layout(t)
    gt = materialnodes("Crown glass • sky reflection")
    em = get(gt, "EMISSION")
    g = get(gt, "NEW_GEOMETRY")
    c = em.inputs[0].links[0].from_socket
    normal = get(gt, "BUMP").outputs[0]
    reflect = vm(
        gt, "REFLECT", vm(gt, "MULTIPLY", g.outputs["Incoming"], (-1.0, -1.0, -1.0)), normal
    )
    fres = node(gt, "Fresnel")
    plug(gt, fres, 0, 1.49)
    plug(gt, fres, 1, normal)
    film = sample_dome(gt, reflect, True)
    n = noise(gt, vm(gt, "SNAP", g.outputs["Position"], (1.25, 1.61, 1.85)), 0.932, 1.0)
    film = mult(
        gt, film, product(gt, val(gt, n, 0.991, 0.52), val(gt, fres.outputs[0], 0.855, 0.119))
    )
    strength = parameter(
        gt, "Sky reflected in glass", [0.674, 0.117, 0.116, 0.168, 0.124, 0.129, 0.162, 0.691]
    )
    plug(gt, em, 0, shade(gt, c, film, strength))
    for tr in [t, gt]:
        for fc in curves(tr):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
            fc.update()
    layout(gt)
    return image
