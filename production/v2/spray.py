"""Ballistic water, breaking films, the bronze shell and animated receiving surface."""

from forms import *
from foyer import curves


def linear_cycle(o):
    for fc in curves(o):
        k = fc.keyframe_points
        k.foreach_set("interpolation", np.ones(len(k), "i"))
        fc.update()
        fc.modifiers.new("CYCLES")


def wavekey(o, name, v, delta, period, phase=0):
    # The derivative is continuous at the seam.
    key = o.shape_key_add(name=name, from_mix=False)
    key.slider_min = -1.0
    key.slider_max = 1.0
    key.data.foreach_set("co", np.ascontiguousarray(v + delta, "f").ravel())
    n = max(8, int(period * 1.75))
    for f in np.linspace(0, period, n + 1):
        key.value = sin(phase + f * tau / period)
        key.keyframe_insert("value", frame=f)
    return key


def clocknode(t):
    seconds = node(t, "Value").outputs[0]
    for f in (1, 1440):
        seconds.default_value = f / 24.0
        seconds.keyframe_insert("default_value", frame=f)
    for fc in curves(t):
        if ('nodes["' + seconds.node.name + '"]') in fc.data_path:
            for pt in fc.keyframe_points:
                pt.interpolation = "LINEAR"
            fc.update()
    return seconds


def bubbles(kind):
    m, t, bs = basic("Basin | " + kind)
    out = get(t, "OUTPUT_MATERIAL")
    strand = kind == "Falling glass"
    sheet = kind == "Nappe"
    water = sheet or strand
    fine = kind == "Diamond spray"
    n = node(t, "NewGeometry")
    p = n.outputs["Position"]
    clock = clocknode(t)
    # High-frequency variation is carried downstream with the water.
    if water:
        flow = node(t, "Attribute", attribute_name="Flight").outputs["Vector"]
        travel, progress, stream = [part(t, flow, k) for k in range(3)]
        moving = calc(t, "SUBTRACT", travel, clock)
        coord = components(t, product(t, moving, 4.31), stream, progress)
        rough = noise(t, coord, 3.46, 3.0)
        wind = noise(t, coord, 1.98, 2.0)
        brk = ramps(t, progress, 0.251, 0.83)
        life = calc(t, "ADD", rough, product(t, wind, 0.27))
        gate = calc(t, "SUBTRACT", life, product(t, 0.521 if strand else 0.489, brk))
        ap = ramps(t, gate, 0.087, 0.341)
        sparkles = ramps(t, rough, 0.551, 0.79)
        strength = product(t, sparkles, val(t, brk, 1.5, 0.57))
        strength = calc(t, "ADD", strength, product(t, ramps(t, wind, 0.59, 0.793), 1.16))
        relief = bump(t, rough, 0.753, 0.012 if sheet else 0.006)
    else:
        rough = node(t, "ObjectInfo").outputs["Random"]
        ap = 1.0
        strength = val(t, rough, 1.15, 0.012)
        relief = n.outputs["Normal"]
    # Visible droplets carry interreflection from the glass vault. Fresnel controls transparency.
    fres = node(t, "Fresnel")
    plug(t, fres, "IOR", 1.334)
    plug(t, fres, "Normal", relief)
    fac = fres.outputs[0]
    c = shade(t, (0.082, 0.133, 0.162, 1.0), (0.748, 0.812, 0.874, 1.0), rough)
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Metallic", 0.413)
    plug(t, bs, "Roughness", val(t, rough, 0.126, 0.018))
    plug(t, bs, "Specular IOR Level", 0.786)
    plug(t, bs, "IOR", 1.332)
    plug(t, bs, "Coat Weight", 0.29)
    plug(t, bs, "Coat Roughness", 0.078)
    plug(t, bs, "Normal", relief)
    plug(t, bs, "Coat Normal", relief)
    plug(t, bs, "Transmission Weight", 0.342 if water else 0.225)
    plug(t, bs, "Emission Color", (0.807, 0.932, 1.0, 1.0))
    plug(
        t,
        bs,
        "Emission Strength",
        val(t, strength, 0.625 if water else 0.479, 0.014 if water else 0.037),
    )
    transparent = shader(t, "BsdfTransparent", (0.997, 0.998, 1.0, 1.0))
    a = val(t, fac, 0.497, 0.303 if sheet else 0.372 if strand else 0.672 if fine else 0.839)
    a = product(t, a, ap)
    ray = node(t, "LightPath")
    a = product(t, a, val(t, ray.outputs["Is Shadow Ray"], -0.921, 1.0))
    mix = shader(t, "MixShader", a, transparent, bs.outputs[0])
    plug(t, out, 0, mix)
    layout(t)
    return m


def water_surface(col):
    m, t, bs = basic("Basin | ripples and aeration")
    n = node(t, "NewGeometry")
    p = n.outputs["Position"]
    rad = vm(t, "LENGTH", vm(t, "MULTIPLY", p, (1.0, 1.0, 0.0)))
    sec = clocknode(t)

    def vtime(c):
        return components(t, *[product(t, i, sec) if i else 0.0 for i in c])

    def whorl(speed, v, k, octaves):
        vec = vm(t, "MULTIPLY", p, v)
        return noise(t, vm(t, "ADD", vec, vtime(speed)), k, octaves)

    swell = whorl((0.316, -0.198, 0.227), (0.844, 1.25, 1.0), 1.725, 3.0)
    wind = whorl((-0.184, 0.209, -0.482), (1.14, 3.32, 1.0), 3.532, 2.6)
    edge = whorl((0.185, -0.313, 0.66), (1.0, 1.0, 1.0), 14.42, 2.31)
    micro = whorl((-0.157, -0.214, 0.36), (1.0, 1.0, 1.0), 41.65, 1.447)
    r = calc(t, "ADD", rad, val(t, swell, 0.521, -0.265))

    def pulse(c, w):
        return ramps(t, calc(t, "ABSOLUTE", val(t, r, 1, -c)), w, 0.0)

    basin = pulse(3.274, 0.76)
    inner = pulse(2.354, 0.44)
    streams = pulse(5.912, 0.608)
    spokes = calc(t, "ARCTAN2", part(t, p, 1), part(t, p, 0))
    arc = val(t, calc(t, "COSINE", product(t, spokes, 20.0)), 0.5, 0.5)
    lions = val(t, calc(t, "COSINE", product(t, spokes, 8.0)), 0.5, 0.5)
    churn = calc(
        t, "MAXIMUM", basin, calc(t, "MAXIMUM", product(t, inner, lions), product(t, streams, arc))
    )
    foam = ramps(
        t,
        calc(
            t,
            "ADD",
            product(t, 0.646, churn),
            calc(t, "ADD", product(t, edge, 0.54), product(t, wind, 0.297)),
        ),
        0.758,
        1.083,
    )
    spot = ramps(t, calc(t, "ADD", micro, product(t, foam, 0.393)), 0.763, 0.954)
    foam = calc(t, "MAXIMUM", product(t, foam, 0.767), spot)
    a = calc(t, "ADD", product(t, swell, 0.462), product(t, wind, 0.106))
    a = calc(t, "ADD", a, product(t, edge, val(t, churn, 0.093, 0.013)))
    b0 = bump(t, a, 0.728, 0.115)
    b0 = bump(t, micro, 0.532, 0.00233, b0)
    # The clear surface picks up the vault, the foam rolls into diffuse highlights at contact.
    base = shade(t, (0.002, 0.022, 0.024, 1.0), (0.012, 0.079, 0.094, 1.0), wind)
    c = shade(t, base, (0.774, 0.827, 0.82, 1), foam)
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Normal", b0)
    plug(t, bs, "Roughness", val(t, foam, 0.457, 0.066))
    plug(t, bs, "IOR", 1.334)
    plug(t, bs, "Specular IOR Level", 0.822)
    plug(t, bs, "Coat Weight", val(t, foam, -0.318, 0.421))
    plug(t, bs, "Coat Normal", b0)
    plug(t, bs, "Coat Roughness", 0.072)
    plug(t, bs, "Metallic", val(t, foam, -0.167, 0.189))
    plug(t, bs, "Emission Color", c)
    plug(t, bs, "Emission Strength", 0.487)
    layout(t)
    # Real wave crests at the reflection line with shorter wavelets about the falls.
    a = unitring(344)[None]
    r = np.linspace(0.04, 7.352, 172)[:, None]
    x, y = r * np.cos(a), r * np.sin(a)
    z = 0.55 + 0.0 * x
    v = np.stack([x, y, z], -1)
    g = Geo()
    g.rows(m, v, True, True, True)
    o = place(col, g.mesh("Cascade • surface"), animated=True)
    o.shape_key_add(name="Still pool", from_mix=False)
    for i, (field, amp, wave) in enumerate(
        [
            (
                r * 13.0 + 0.42 * np.sin(a * 8) + 0.35 * np.sin(a * 15.0),
                np.exp(-abs(r - 3.265) * 0.692) * 0.011,
                13.71,
            ),
            (
                r * 24.64 + 2.0 * np.cos(20.0 * a) + 2.0 * np.cos(15.0 * a),
                np.exp(-abs(r - 5.914) * 2.6) * 0.009,
                10.39,
            ),
            ((x + 0.71 * y) * 7.638 + np.cos(0.71 * x + 2.07 * y), 0.0057, 18.41),
            ((0.4 * x - 1.373 * y) * 11.751 + np.sin(x * 0.61 - 3.11 * y), 0.0043, 13.13),
        ]
    ):
        for j in range(2):
            delta = np.zeros_like(v)
            delta[:, :, 2] = amp * np.sin(field + j * pi * 0.5)
            wavekey(o, "Wave %d.%d" % (i, j), v, delta, wave, pi * 0.5 * j)
    linear_cycle(o.data.shape_keys)


def streams(col):
    rng = np.random.default_rng(27300)
    u = rng.uniform
    ma = [bubbles("Falling glass"), bubbles("Nappe")]
    g = Geo()
    flow = []
    deltas = []

    def pour(kind, angle, r0, z0, r1, z1, T, w, ratio=1.0, noisy=1.0):
        n = 7 if kind == 0 else 8
        count = max(23, int(57 * T))
        time = np.linspace(0, T, count)[:, None]
        v = time / T
        d = vec([cos(angle), sin(angle), 0])
        lat = vec([-sin(angle), cos(angle), 0])
        top = vec([0, 0, 1])
        vz = (z1 - z0) / T + 4.905 * T
        vh = (r1 - r0) / T
        path = d * (r0 + vh * time) + top * (z0 + vz * time - 4.905 * time * time)
        path += lat * u(-0.059, 0.059) * v**2
        vel = np.sqrt((vz - 9.81 * time) ** 2 + vh * vh)
        width = w * np.sqrt(vel[0, 0] / vel)
        along = unit(np.gradient(path, axis=0))
        ort = np.cross(along, lat)
        ang = unitring(n)
        ellipse = lat * ratio * np.cos(ang)[:, None] + ort[:, None, :] * np.sin(ang)[None, :, None]
        vertices = path[:, None, :] + ellipse * width[:, None, :]
        g.rows(ma[kind], vertices)
        stream_id = u(0.0, 185.0)
        flow.append(
            np.broadcast_to(
                np.stack([time[:, 0], v[:, 0], np.full(count, stream_id)], 1)[:, None, :],
                (count, n, 3),
            ).reshape(-1, 3)
        )
        jitter = (0.0006 + v**1.76 * (0.043 if not kind else 0.037)) * noisy
        shift = np.zeros((4, count, n, 3))
        for j, (period, amount) in enumerate([(4.77, 0.81), (8.46, 0.59)]):
            phase = u(0.0, tau) - time * (24 * tau / period)
            for k in (0, 1):
                a = phase + k * pi * 0.5
                flutter = 0.419 * np.sin(a + 0.674) * width * (0.49 + v)
                offset = (lat * np.cos(a) + ort * np.sin(a)) * jitter * amount
                shift[j * 2 + k] = offset[:, None, :] + ellipse * flutter[:, None, :]
        deltas.append(shift.reshape(4, -1, 3))

    # Parabolic fans thrown clear of the bronze base.
    for k in range(20):
        a = k * tau / 20
        t = u(1.141, 1.188)
        pour(0, a, 1.237, 1.346, u(5.786, 6.033), 0.507, t, u(0.0106, 0.0167))
        if k % 3 == 1:
            pour(0, a + 0.0067, 1.255, 1.36, 5.91, 0.50, t - 0.025, 0.0064)
    for k in range(8):
        a = k * tau / 8
        pour(0, a, 1.42, 1.436, 2.394, 0.49, 0.496, 0.027, 1.12, 0.657)
        for j in range(2):
            pour(0, a + u(-0.016, 0.016), 1.46, 1.421, u(2.28, 2.44), 0.49, 0.456, 0.011)
    for j, (z0, r0, r1, z1, number) in enumerate(
        [(4.483, 2.207, 3.233, 0.499, 114), (7.186, 1.406, 2.039, 4.393, 83)]
    ):
        t0 = sqrt((z0 - z1) * 2 / 9.81)
        for k in range(number):
            a = (k + u(-0.33, 0.33)) * tau / number
            sheet = k % 4 == 1 or rng.random() < 0.23
            pour(
                1 if sheet else 0,
                a,
                r0,
                z0 + u(-0.034, 0.0),
                r1 + u(-0.12, 0.11),
                z1,
                t0 + u(-0.002, 0.039),
                u(0.0055, 0.0146),
                u(1.61, 5.2) if sheet else u(0.819, 1.67),
            )
    me = g.mesh("Cascade • turbulent filaments")
    v = np.concatenate(g.v)
    attr = me.attributes.new("Flight", "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", np.ascontiguousarray(np.concatenate(flow), "f").ravel())
    ob = place(col, me, animated=True)
    ob.shape_key_add(name="Laminar", from_mix=False)
    for i, d in enumerate(np.concatenate(deltas, axis=1)):
        wavekey(ob, "Instability %d" % i, v, d, [4.77, 8.46][i // 2], (i % 2) * pi * 0.5)
    linear_cycle(me.shape_keys)


def coronas(col):
    # Each bundle has a different birth, pressure and velocity. The cut in every loop is between shutters.
    rng = np.random.default_rng(7228)
    u = rng.uniform
    dense = bubbles("Whitewater")
    spark = bubbles("Diamond spray")

    def drops(kind, k, angle, start, end, h0, h1, sz, tall, period, spread=0.05, ratio=0.012):
        n = len(angle)
        grav = 4.905
        dur = period / 24.0
        vz = (h1 - h0) / dur + grav * dur
        z = u(-spread, spread, n)
        loc = np.column_stack([np.cos(angle), np.sin(angle), z])
        radius = rng.normal(1.0, ratio, n)
        loc[:, :2] *= radius[:, None]
        # World units in vertical direction, unit radius scaled radially in the animation.
        shape = vec([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]])
        triangles = np.array(
            [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]
        )
        base = 0.5 * (start + end)
        dims = np.column_stack([sz / base, sz / base, sz * tall])
        v = shape[None] * dims[:, None] + loc[:, None, :]
        f = triangles[None, :, :] + np.arange(n)[:, None, None] * 6
        me = arraymesh(
            "Spray • " + kind,
            v.reshape(-1, 3),
            f.reshape(-1, 3),
            spark if kind != "Suds" else dense,
        )
        ob = place(col, me)
        ob.visible_shadow = False
        ob.visible_diffuse = False
        phase = int(k % period)
        spin = u(-0.059, 0.059) if kind not in ["Arch", "Spout"] else u(-0.006, 0.006)
        times = np.r_[-0.346, np.arange(0, period), period - 0.655, period - 0.346]
        prog = (times + 0.5) / period
        prog[-1] = prog[0]
        travel = prog * dur
        # Hide reset under the pool or close inside the source water, off the exposed samples.
        scale = start + (end - start) * prog
        z = h0 + vz * travel - grav * travel**2
        bag = action(ob, "Spray • " + kind)
        for name, i, val0 in [
            ("scale", 0, scale),
            ("scale", 1, scale),
            ("location", 2, z),
            ("rotation_euler", 2, prog * spin),
        ]:
            curve(bag, name, i, times + phase, val0)
            bag.fcurves[-1].modifiers.new("CYCLES")

    for k in range(40):
        n = 162
        a = u(0, tau, n)
        sz = rng.lognormal(-5.45, 0.496, n).clip(0.0013, 0.014)
        drops(
            "Fall",
            k,
            a,
            u(2.158, 2.238),
            u(3.17, 3.356),
            4.39,
            0.294,
            sz,
            u(1.263, 2.6, n),
            int(rng.integers(22, 25)),
            0.147,
            0.021,
        )
    for k in range(26):
        n = 114
        drops(
            "Arch",
            k,
            u(-0.013, 0.013, n) + rng.integers(0, 20, n) * tau / 20,
            1.4,
            u(5.86, 6.01),
            1.487,
            0.348,
            u(0.0013, 0.0069, n),
            u(0.872, 1.81, n),
            int(rng.integers(26, 29)),
            0.095,
            0.012,
        )
    for k in range(14):
        n = 52
        drops(
            "Spout",
            k,
            u(-0.015, 0.015, n) + rng.integers(0, 8, n) * tau / 8,
            1.512,
            2.36,
            1.411,
            0.438,
            u(0.002, 0.011, n),
            u(1.02, 2.37, n),
            int(rng.integers(11, 14)),
            0.053,
            0.021,
        )
    for k in range(92):
        n = 129
        if k % 3 == 0:
            a = rng.integers(0, 20, n) * tau / 20 + rng.normal(0.0, 0.023, n)
            r = 5.91
        elif k % 5 == 4:
            a = rng.integers(0, 8, n) * tau / 8 + rng.normal(0.0, 0.047, n)
            r = 2.361
        else:
            a = u(0, tau, n)
            r = 3.252
        dur = int(rng.integers(8, 17 if k % 5 == 4 else 19))
        scatter = u(-0.508, 0.508)
        drops(
            "Suds",
            k,
            a,
            r,
            r + scatter,
            0.49,
            0.468,
            rng.lognormal(-5.577, 0.433, n).clip(0.0011, 0.0128),
            u(0.717, 1.627, n),
            dur,
            0.052,
            0.034,
        )


def embellish(col):
    bronze, t, bs = basic("Waterworks • bronze with verdigris")
    P = node(t, "NewGeometry").outputs["Position"]
    p = vm(t, "MULTIPLY", P, (1.2, 1.2, 0.5))
    a = noise(t, p, 1.94, 4.87)
    b0 = noise(t, p, 8.75, 3.71)
    c = noise(t, p, 51.8, 3.33)
    age = ramps(t, calc(t, "ADD", a, product(t, 0.349, b0)), 0.622, 0.846)
    tint = shade(t, "493427", "af804c", ramps(t, b0, 0.217, 0.824))
    color = shade(t, tint, shade(t, "23473d", "6b8871", a), age)
    color = mult(t, color, val(t, c, 0.721, 0.64))
    color = mult(t, color, val(t, ao(t, 0.529), 0.73, 0.27))
    plug(t, bs, "Base Color", color)
    plug(t, bs, "Roughness", val(t, c, 0.312, 0.163))
    plug(t, bs, "Metallic", val(t, age, -0.518, 0.899))
    plug(t, bs, "Coat Weight", 0.48)
    plug(t, bs, "Coat Roughness", val(t, b0, 0.197, 0.081))
    plug(t, bs, "Normal", bump(t, c, 0.48, 0.005, bump(t, b0, 0.28, 0.019)))
    plug(t, bs, "Emission Color", color)
    plug(t, bs, "Emission Strength", 0.084)
    layout(t)
    me = D.objects["Triton fountain"].data
    for k, q in enumerate(me.materials):
        if q.name.startswith("Patinated bronze"):
            me.materials[k] = bronze
    g = Geo()
    brass = "Brushed brass"
    for z, r in [
        (0.71, 1.915),
        (0.83, 1.874),
        (1.27, 1.16),
        (1.48, 0.709),
        (2.37, 0.547),
        (2.66, 0.463),
        (3.36, 1.013),
        (3.557, 1.376),
        (3.852, 1.918),
        (4.206, 2.191),
        (6.627, 0.718),
        (7.015, 1.367),
    ]:
        g.lathe(
            bronze,
            0,
            0,
            z,
            [
                (-0.054, r - 0.047),
                (-0.044, r + 0.01),
                (-0.028, r + 0.034),
                (0.027, r + 0.034),
                (0.04, r + 0.012),
                (0.06, r - 0.062),
            ],
            92,
        )
        g.lathe(
            brass,
            0,
            0,
            z,
            [(-0.019, r + 0.032), (-0.012, r + 0.041), (0.012, r + 0.041), (0.019, r + 0.03)],
            92,
        )
    for a in unitring(48):
        x, y = cos(a), sin(a)
        shape = [
            (0.671, 3.114),
            (0.841, 3.245),
            (1.018, 3.393),
            (1.231, 3.476),
            (1.5, 3.647),
            (1.812, 3.775),
            (2.052, 4.035),
            (2.204, 4.21),
        ]
        path = [[r * x, r * y, z] for r, z in shape]
        g.curve(bronze, path, [0.036, 0.042, 0.064, 0.083, 0.107, 0.104, 0.067, 0.026], 9, 0.536)
        if int(round(a * 48 / tau)) % 2 == 0:
            g.curve(
                brass,
                [[r * 1.008 * x, r * 1.008 * y, z - 0.043] for r, z in shape],
                [0.012, 0.014, 0.012, 0.019, 0.013, 0.012, 0.015, 0.008],
                6,
            )
        g.ball(brass, x * 1.851, y * 1.851, 3.77, 0.042, 8, h=0.055)
        g.ball(bronze, x * 1.911, y * 1.911, 0.784, 0.049, 8, h=0.058)
    for a in unitring(20):
        x, y = cos(a), sin(a)
        g.beam(
            bronze, (x * 1.278, y * 1.278, 1.27), (x * 1.477, y * 1.477, 1.699), 0.062, 12, 0.043
        )
        g.ball(brass, x * 1.484, y * 1.484, 1.709, 0.043, 9)
    g.flush(col, "Fountain • repoussé work")


def cascade(s):
    start = time.time()
    old = [
        o
        for o in list(D.objects)
        if o.name.startswith(("Broken foam", "Water veil", "Ballistic splash", "Fine spray"))
    ]
    if old:
        D.batch_remove(old)
    for k in ["Triton fountain", "Cast mouldings"]:
        cleanfaces(D.objects[k].data, ["Sunlit spray", "Basin"])
    col = next(c for c in D.collections if c.name.startswith("12  "))
    water_surface(col)
    streams(col)
    coronas(col)
    embellish(col)
    print("Water built", round(time.time() - start, 2), flush=True)
