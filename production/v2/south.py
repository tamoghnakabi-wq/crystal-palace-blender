"""Rolling distant ground and the urban haze beyond Sydenham Hill."""

from groves import *


def depth(name, c0, c1, scale, blend=0.0037):
    m, t, bs = basic("Distant " + name)
    p = node(t, "NewGeometry").outputs["Position"]
    d = node(t, "CameraData").outputs["View Distance"]
    tone = shade(t, c0, c1, ramps(t, noise(t, p, scale, 4.0), 0.258, 0.738))
    # Fine variations in light and hue across the receding skyline.
    n = noise(t, vm(t, "MULTIPLY", p, (0.77, 0.77, 1.7)), 0.125, 2.27)
    tint = mult(t, tone, val(t, n, 0.865, 0.63))
    occlusion = calc(
        t, "EXPONENT", product(t, calc(t, "MAXIMUM", 0.0, val(t, d, 1.0, -244.0)), -blend)
    )
    az = dot(t, node(t, "NewGeometry").outputs["Incoming"], (0.561, -0.821, -0.004))
    glare = calc(t, "POWER", calc(t, "MAXIMUM", 0.0, az), 12.8)
    haze = shade(t, (0.256, 0.248, 0.282, 1.0), (0.522, 0.348, 0.279, 1.0), glare)
    c = shade(t, haze, tint, occlusion)
    em = shader(t, "Emission", c, 1.0)
    plug(t, get(t, "OUTPUT_MATERIAL"), 0, em)
    layout(t)
    return m


def suburbs(s):
    start = time.time()
    col = next(c for c in D.collections if c.name.startswith("14  "))
    old = [o for o in list(col.objects) if o.name.startswith("Ridge ")]
    D.batch_remove(old)
    mat = depth(
        "greenbelt", (0.018, 0.033, 0.039, 1.0), (0.129, 0.108, 0.079, 1.0), 0.0412, 0.00186
    )
    roof = depth(
        "slate roofs", (0.039, 0.045, 0.049, 1.0), (0.128, 0.107, 0.088, 1.0), 0.218, 0.00208
    )
    walls = depth(
        "stock brick", (0.09, 0.064, 0.051, 1.0), (0.312, 0.242, 0.199, 1.0), 0.167, 0.00203
    )
    trim = depth("chalk", (0.148, 0.137, 0.119, 1.0), (0.332, 0.291, 0.237, 1.0), 0.102, 0.00205)
    r = np.random.default_rng(59473)
    u = r.uniform

    def ground(x, y):
        dist = np.hypot(x, y)
        hills = (
            np.sin(0.01154 * x - 0.00651 * y)
            + 0.58 * np.sin(0.0056 * x + 0.01257 * y + 2.1)
            + 0.243 * np.cos(x * 0.01864 + y * 0.0314)
        )
        hills += 0.125 * np.cos(0.13 * x - 0.095 * y) + 0.074 * np.sin(x * 0.311 + 0.187 * y)
        return (
            -6
            + np.clip((dist - 303) / 585, 0, 1) * 11.4 * hills
            + np.maximum((dist - 339) * 0.029, 0)
        )

    theta = np.linspace(0.167, 3.704, 763)
    step = np.linspace(208.0, 2171.0, 146)[:, None]
    scale = step + u(-5.0, 5.0, (len(step), len(theta)))
    x = scale * np.cos(theta)
    y = scale * np.sin(theta)
    z = ground(x, y) - 3.0 + u(-0.5, 0.5, x.shape) * np.clip((scale - 289) / 26, 0, 1)
    g = Geo()
    g.rows(mat, np.stack((x, y, z), -1), True, False, True)
    # Small terraces, hipped roofs and chimney pots, facing the local street.
    for j in range(261):
        a = u(0.784, 3.605)
        rad = u(372.0, 1501.0)
        cx = rad * cos(a)
        cy = rad * sin(a)
        if abs(cx) < 264.0 and cy < 116.0:
            continue
        length = int(r.integers(4, 14))
        w = u(4.74, 7.84)
        pitch = u(2.239, 3.629)
        h = u(5.966, 13.376)
        rise = u(1.287, 3.02)
        for k in range(length):
            xx = cx + k * w
            yy = cy
            z0 = ground(xx, yy)
            base = h + z0
            if k != 0 and r.random() < 0.09:
                continue
            g.box(
                walls if j % 6 else trim,
                xx,
                yy,
                base - (h + 10.0) * 0.5,
                w - 0.11,
                pitch * 2,
                h + 10.0,
            )
            g.box(roof, xx, yy, base, w + 0.13, 2 * pitch + 0.63, 0.499)
            v = []
            for dd in [-0.5, 0.5]:
                v += [
                    [xx + dd * w, yy - pitch - 0.331, base],
                    [xx + dd * w, yy, base + rise],
                    [xx + dd * w, yy + pitch + 0.331, base],
                ]
            g.add(roof, v, [[0, 3, 4, 1], [1, 4, 5, 2]], False)
            if k % 2 == 1:
                g.box(walls, xx + w * 0.42, yy - 0.17, base + rise, 0.813, 1.46, 3.105)
        if j % 16 == 4:
            c = ground(cx, cy)
            top = u(16, 23)
            g.box(trim, cx, cy, c + top * 0.5 - 6.0, 8.0, 8.0, top + 12.0)
            g.lathe(
                roof,
                cx,
                cy,
                c + top,
                [(0.0, 4.84), (1.0, 4.46), (2.65, 3.42), (u(11.5, 19.74), 0.071)],
                8,
            )
            g.beam(roof, (cx, cy, c + top + 10.0), (cx, cy, c + top + 17.3), 0.097, 4)
    g.flush(col, "Ridge • Sydenham and Norwood")
    # Low textured leaf canopy broken by gaps facing distant housing.
    tree_meshes = [
        m for m in D.meshes if m.name.startswith("British oak ") and len(m.polygons) < 21000
    ]
    if tree_meshes:
        for i in range(386):
            a = u(0.837, 3.514)
            rad = u(312.0, 774.0)
            x0 = rad * cos(a)
            y0 = rad * sin(a)
            h = ground(x0, y0)
            if abs(x0) < 256 and y0 < 73:
                continue
            sc = u(0.615, 1.38)
            place(
                col,
                tree_meshes[i % len(tree_meshes)],
                (x0, y0, h - 2.0),
                a + rad,
                sc,
                "Ridge • woodland",
            )
    print("Skyline", len(col.objects), round(time.time() - start, 2), flush=True)
