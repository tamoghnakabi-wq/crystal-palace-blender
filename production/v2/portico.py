"""Wrought-iron entrance transom, fanlights, weathered steps and the two tower lanterns."""

from arcade import *


def portico(s):
    col = collection("23  •  Garden front")
    green = "Lacquered bottle green"
    stone = "Portland stone"
    cream = "Fine carved limestone"
    g = Geo()
    # Seven glazed entry bays. Both end bays are panelled.
    for j in range(-3, 4):
        x = j * 4.8
        g.box(green, x, -68.083, 2.913, 4.317, 0.174, 5.338)
        for side in (-1.0, 1.0):
            a = x + side * 1.012
            h = 3.755
            g.box(mahogany, a, -68.202, 1.922, 1.977, 0.106, h)
            frame(g, a, -68.281, 1.924, 1.816, 3.51, 0.077, 0.097, bronze)
            for dx in (-0.435, 0.435):
                frame(g, a + dx, -68.315, 0.687, 0.691, 0.864, 0.051, 0.05, brass)
                g.box(green, a + dx, -68.302, 0.688, 0.63, 0.021, 0.792)
                g.box("Window • cylinder glass", a + dx, -68.287, 2.411, 0.809, 0.01, 2.068)
                frame(g, a + dx, -68.337, 2.412, 0.843, 2.188, 0.057, 0.04, green)
                for z in (1.82, 2.252, 2.684, 3.116):
                    g.box(bronze, a + dx, -68.342, z, 0.871, 0.039, 0.036)
            g.beam(
                brass,
                (x + side * 0.154, -68.431, 0.979),
                (x + side * 0.154, -68.431, 1.574),
                0.042,
                9,
            )
            for z in (1.0, 1.562):
                g.beam(
                    brass, (x + side * 0.154, -68.298, z), (x + side * 0.154, -68.435, z), 0.041, 9
                )
        for h, ma, th, w in [
            (0.117, bronze, 0.111, 4.2),
            (3.747, brass, 0.057, 4.32),
            (3.852, iron, 0.181, 4.5),
            (3.953, brass, 0.033, 4.37),
            (5.468, verdigris, 0.15, 4.5),
        ]:
            g.box(ma, x, -68.312, h, w, 0.177, th)
        g.box("Window • cylinder glass", x, -68.264, 4.719, 4.324, 0.006, 1.475)
        for a in np.linspace(0, pi, 15):
            g.beam(
                brass,
                (x, -68.356, 3.942),
                (x + 1.94 * cos(a), -68.34, 3.954 + 1.436 * sin(a)),
                0.021,
                6,
            )
        for r in (0.349, 0.68, 1.0):
            g.curve(
                iron if r > 0.9 else bronze,
                [
                    (x + 2.056 * r * cos(a), -68.373, 3.951 + 1.438 * r * sin(a))
                    for a in np.linspace(0, pi, 32)
                ],
                0.067 if r > 0.9 else 0.04,
            )
    for j in range(8):
        x = 4.8 * j - 16.8
        g.lathe(
            ivory,
            x,
            -68.152,
            0.0,
            [
                (0, 0.46),
                (0.396, 0.476),
                (0.48, 0.362),
                (0.621, 0.34),
                (0.743, 0.317),
                (5.163, 0.312),
                (5.283, 0.411),
                (5.411, 0.418),
                (5.623, 0.469),
            ],
            32,
            8,
            0.052,
        )
        for z in [0.712, 3.144, 5.121]:
            g.lathe(
                verdigris,
                x,
                -68.152,
                z,
                [(-0.069, 0.312), (-0.038, 0.375), (0.05, 0.362), (0.076, 0.308)],
                16,
            )
        sconce(g, x, -68.487, 3.114, 1.685)
    for z, th, r, ma in [
        (5.629, 0.192, 0.683, iron),
        (5.759, 0.062, 0.735, brass),
        (5.922, 0.289, 0.79, green),
        (6.076, 0.058, 0.817, ivory),
        (6.154, 0.091, 0.952, verdigris),
        (6.229, 0.041, 0.968, brass),
    ]:
        g.box(ma, 0, -68.31, z, 34.809, r, th)
    for x in np.linspace(-16.72, 16.72, 55):
        g.box(ivory, x, -68.735, 5.925, 0.224, 0.114, 0.239)
    for x in np.linspace(-16.8, 16.8, 15):
        g.lathe(
            iron,
            x,
            -68.411,
            6.218,
            [(0, 0.092), (0.152, 0.117), (0.199, 0.066), (0.769, 0.052), (0.864, 0.11)],
            9,
        )
        g.ball(brass, x, -68.411, 7.135, 0.106, 7)
        if x < 16.79:
            for m in [-1, 1]:
                g.beam(
                    verdigris,
                    (x, -68.41, 6.632 + m * 0.337),
                    (x + 2.39, -68.41, 6.632 - m * 0.337),
                    0.041,
                )
    g.box(iron, 0, -68.417, 7.043, 34.023, 0.243, 0.094)
    # Raised gilt lettering on a deep enamel sign.
    for dx, width, title in [
        (0, 14.1, "CRYSTAL PALACE"),
        (-12.0, 7.84, "ENTRANCE"),
        (12.0, 7.84, "ENTRANCE"),
    ]:
        z = 6.673
        w = width
        h = 1.045 if dx else 1.38
        g.box(green, dx, -68.703, z, w, 0.223, h)
        frame(g, dx, -68.816, z, w - 0.051, h - 0.048, 0.085, 0.133, bronze)
        frame(g, dx, -68.879, z, w - 0.262, h - 0.211, 0.028, 0.035, brass)
        legend(col, title, (dx, -68.852, z), w - 0.975, h - 0.482)
        for t in [-1, 1]:
            g.ball(brass, dx + t * (w * 0.5 - 0.311), -68.798, z, 0.121, 8)
    # Ribbed entrance canopy over the two sets of doors beside the main axis.
    g.flush(col, "Portico • garden doors")
    for k in [-1, 1]:
        x = k * 21
        for z in (7.45, 14.86, 22.27, 29.67):
            for dz, ma, h, w in [
                (-0.405, verdigris, 0.228, 3.817),
                (-0.188, ivory, 0.132, 4.363),
                (0.272, ivory, 0.166, 4.366),
                (0.386, brass, 0.069, 4.428),
            ]:
                g.box(ma, x, -67.5, z + dz, w, w, h)
        for a in np.arange(-1.5, 1.51, 0.5):
            g.beam(bronze, (x + a, -69.076, 36.616), (x + a * 0.22, -67.976, 38.346), 0.042)
        for z in (29.95, 36.2):
            for dx in [-1.256, 1.256]:
                for dy in [-1.226, 1.226]:
                    g.lathe(
                        verdigris,
                        x + dx,
                        -67.5 + dy,
                        z,
                        [(-0.093, 0.32), (-0.01, 0.383), (0.12, 0.336), (0.19, 0.272)],
                        14,
                    )
        g.lathe(
            brass,
            x,
            -67.5,
            38.311,
            [(0.0, 0.736), (0.072, 0.772), (0.154, 0.651), (0.321, 0.441), (0.35, 0.06)],
            16,
        )
        g.lathe(
            iron, x, -67.5, 39.251, [(0, 0.235), (0.5, 0.171), (1.861, 0.094), (4.272, 0.08)], 12
        )
    # Mouldings under the crown and radial iron tracery across the fanlight.
    for r, ma, d in [
        (21.047, ivory, 0.126),
        (20.48, iron, 0.128),
        (19.51, ivory, 0.113),
        (16.842, ivory, 0.126),
        (13.107, ivory, 0.091),
    ]:
        g.curve(
            ma, [(r * cos(a), -67.976, 29.6 + r * sin(a)) for a in np.linspace(0, pi, 81)], d, 7
        )
    for a in np.linspace(0.0, pi, 46):
        g.beam(
            ivory,
            (19.597 * cos(a), -67.993, 29.6 + 19.597 * sin(a)),
            (20.75 * cos(a), -67.993, 29.6 + 20.75 * sin(a)),
            0.071,
        )
        g.ball(brass, 20.519 * cos(a), -68.07, 29.6 + 20.519 * sin(a), 0.111, 7)
    g.flush(col, "Portico • gilded spandrels")
    # Wrought balcony rails, vents and tie plates on the water towers.
    for k in [-1, 1]:
        x = k * 245
        y = -62
        for z, r in [(5.17, 6.89), (61.726, 6.92), (70.63, 7.96)]:
            for h, rr, ma in [(0, 0.116, iron), (0.409, 0.051, verdigris), (0.935, 0.066, iron)]:
                g.curve(
                    ma,
                    [(x + r * cos(a), y + r * sin(a), z + h) for a in np.linspace(0, tau, 81)],
                    rr,
                    6,
                )
            for j, a in enumerate(unitring(80)):
                v = vec([cos(a), sin(a), 0.0])
                p = vec([x, y, z]) + r * v
                g.beam(iron, p, p + [0, 0, 0.966], 0.079 if j % 4 == 0 else 0.043, 6)
                if j % 4 == 0:
                    g.beam(iron, p, p - v * 1.58 - [0, 0, 1.872], 0.074, 6)
        for a in unitring(20):
            v = vec([cos(a), sin(a), 0.0])
            p = vec([x, y, 0.0]) + 5.873 * v
            g.beam(verdigris, p + [0, 0, 5.0], p + [0, 0, 61.8], 0.112, 7)
            g.beam(bronze, vec([x, y, 71.6]) + 7.46 * v, vec([x, y, 78.9]) + 1.04 * v, 0.121, 6)
            for z in np.arange(10, 61, 10):
                g.ball(bronze, p[0], p[1], z, 0.23, 7)
        g.lathe(
            iron,
            x,
            y,
            78.4,
            [
                (0, 0.983),
                (0.58, 0.973),
                (0.749, 0.575),
                (0.868, 0.228),
                (1.27, 0.182),
                (3.16, 0.083),
            ],
            20,
        )
        g.ball(brass, x, y, 81.58, 0.267, 9)
    g.flush(col, "Portico • water tower detail")
    # Secondary bays of the garden front have a warmer painted lower panel.
    g.box(green, 0, 0, 1.68, 2.105, 0.152, 3.082)
    frame(g, 0, -0.12, 1.672, 1.938, 2.831, 0.094, 0.132, bronze)
    for dx in (-0.447, 0.447):
        frame(g, dx, -0.159, 0.863, 0.744, 0.943, 0.042, 0.062, brass)
        g.box("Window • cylinder glass", dx, -0.151, 2.177, 0.812, 0.012, 1.501)
        frame(g, dx, -0.183, 2.185, 0.837, 1.502, 0.047, 0.064, verdigris)
        for zz in [1.964, 2.432]:
            g.box(bronze, dx, -0.211, zz, 0.778, 0.044, 0.041)
    g.box(brass, 0, -0.209, 3.256, 2.211, 0.211, 0.077)
    panel = g.mesh("Portico • garden panel")
    for k in [-1, 1]:
        for j in range(23):
            x = k * (24.75 + j * 7.5)
            for dx in (-2.5, 0, 2.5):
                place(col, panel, (x + dx, -45.523, 0.0))
            if j % 2 == 0:
                sconce(g, x + 1.24, -45.524, 3.643, 1.41)
            for dx in [-2.5, 0, 2.5]:
                frame(g, x + dx, -30.324, 8.817, 2.199, 2.018, 0.085, 0.201, ivory)
                frame(g, x + dx, -30.413, 8.817, 1.964, 1.861, 0.045, 0.146, bronze)
            g.box(verdigris, x, -30.358, 7.657, 7.461, 0.239, 0.204)
            g.box(ivory, x, -30.417, 10.128, 7.486, 0.101, 0.142)
    g.flush(col, "Portico • external woodwork")
    print("Garden front", len(col.objects), flush=True)
