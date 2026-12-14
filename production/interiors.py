group("03  •  The exhibition courts")
box(floor, 0, 0, -0.28, 475, 90, 0.56)
box(floor, 0, -7, -0.303, 42, 121, 0.6)
box(floor, 213, -3.75, -0.31, 27, 97.5, 0.6)
box(floor, -213, -3.75, -0.31, 27, 97.5, 0.6)
for i in (-1, 1):
    for a, d in [(9, 0.16), (9.35, 0.07), (10, 0.5), (13.5, 0.45)]:
        for side in [-1, 1]:
            box(dark, side * 129, i * a, 0.01, 216, d, 0.018)
            box(dark, i * a, -7, 0.014, d, 120, 0.02)


def fence(x, y, z, w, axis, m=iron):
    grid(m, x, y, z + 0.18, w, 0.084, 0.085, axis)
    grid(m, x, y, z + 0.94, w, 0.1, 0.08, axis)
    grid(gold, x, y, z + 1.07, w, 0.124, 0.086, axis)
    for i in range(round(w * 5) + 1):
        u = x - w / 2 + i * w / round(w * 5)
        grid(m, u, y, z + 0.52, 0.07 if i % 5 == 0 else 0.035, 0.07, 1.06, axis)
        if i % 10 == 0:
            ball(gold, *point(u, y, z + 1.1, axis), 0.092, n=6)


def arch(x, y, z, r, axis, ma=trim):
    for j in range(16):

        def a(k):
            return point(x + r * cos(k * pi / 16), y, z + r * sin(k * pi / 16), axis)

        beam(ma, a(j), a(j + 1), 0.195, 6)


def urn(x, y, z, r=1):
    lathe(
        stone,
        x,
        y,
        z,
        [
            (a * r, c * r)
            for a, c in [
                (0, 0.35),
                (0.14, 0.35),
                (0.18, 0.21),
                (0.45, 0.13),
                (0.56, 0.18),
                (0.64, 0.4),
                (0.86, 0.54),
                (1.1, 0.56),
                (1.12, 0.61),
                (1.17, 0.62),
                (1.19, 0.49),
                (1.1, 0),
            ]
        ],
        16,
    )
    for j in range(9):
        a = j * tau / 9
        ball(
            pick(leaf),
            x + cos(a) * r * 0.4,
            y + sin(a) * r * 0.4,
            z + 1.23 * r,
            0.25 * r,
            0.32 * r,
            6,
        )
        for k in range(4):
            ball(
                pick(flower[:3]),
                x + cos(a) * r * 0.42 + U(-0.15, 0.15),
                y + sin(a) * r * 0.42 + U(-0.15, 0.15),
                z + U(1.28, 1.56) * r,
                0.09 * r,
                0.09 * r,
                5,
            )


def lampstand(x, y, z, h=4):
    lathe(
        coal,
        x,
        y,
        z,
        [
            (0, 0.23),
            (0.14, 0.24),
            (0.21, 0.15),
            (0.64, 0.116),
            (0.86, 0.066),
            (h - 0.5, 0.047),
            (h - 0.34, 0.117),
            (h - 0.25, 0.21),
        ],
        10,
    )
    for a in [-1, 0, 1]:
        beam(
            gold,
            (x, y, z + h - 0.85),
            (x + a * 0.49, y, z + h - 0.38 + (0.32 if a == 0 else 0)),
            0.044,
        )
        ball(lamp, x + a * 0.49, y, z + h - 0.16 + (0.32 if a == 0 else 0), 0.18, 0.236)


def gallery():
    box(iron, 0, 22.5, 7.18, 7.5, 15, 0.51)
    box(dark, 0, 22.5, 7.44, 7.5, 15, 0.06)
    for z, w, h, m in [
        (6.3, 0.58, 0.18, white),
        (6.58, 0.59, 0.16, gold),
        (7.2, 0.6, 0.31, green),
        (7.4, 0.74, 0.11, white),
    ]:
        box(m, 0, 15, z, 7.5, w, h)
    lattice(0, 15, 6.9, 7.5, 0.64, 0, white, 12)
    fence(0, 14.91, 7.48, 7.5, 0, white)
    for k in range(3):
        x = (k - 1) * 2.5
        box(red, x, 21, 2.8, 2.55, 0.5, 5.6)
        box(dark, x, 20.7, 1.7, 2.15, 0.3, 3.4)
        lathe(
            white,
            x - 1.24,
            20.51,
            0,
            [(0, 0.29), (0.32, 0.29), (0.48, 0.21), (3.55, 0.163), (3.69, 0.26), (3.8, 0.27)],
            10,
        )
        arch(x, 20.5, 3.8, 1.22, 0)
    for z, h, m in [
        (5.2, 0.28, trim),
        (5.52, 0.39, green),
        (5.91, 0.17, gold),
        (6.12, 0.22, white),
    ]:
        box(m, 0, 20.68, z, 7.51, 1.15, h)
    for sign in [-1, 1]:
        for k in range(6):
            a = k * pi / 12
            c = (k + 1) * pi / 12
            beam(
                white,
                (sign * (1.07 + 2.68 * sin(a)), 15, 3.65 + 2.62 * cos(a)),
                (sign * (1.07 + 2.68 * sin(c)), 15, 3.65 + 2.62 * cos(c)),
                0.091,
            )
        beam(iron, (sign * 3.75, 15, 3.5), (sign * 0.45, 15, 6.3), 0.085)
    beam(coal, (0, 16, 6.8), (0, 16, 5), 0.033)
    ball(lamp, 0, 16, 4.84, 0.215, 0.27)
    lathe(gold, 0, 16, 5, [(0, 0.36), (0.16, 0.096), (0.23, 0.06)], 10)
    return flush("Gallery module")


flush("Nave floor")
gal = gallery()
for sign in (-1, 1):
    for side in (-1, 1):
        for i in range(23):
            x = sign * (24.75 + i * 7.5)
            copy(gal, x, 0, 0, 0 if side > 0 else pi)
            if i % 3 == 0:
                lampstand(x, side * 11.27, 0)
            if i % 2 == 1:
                urn(x, side * 14.95, 7.46, 0.75)
        flush("Balcony fittings")
b.data.objects.remove(gal, do_unlink=True)
for side in (-1, 1):
    for y in [-41.25, 33.75]:
        w = 52.5 if y < 0 else 37.5
        box(iron, side * 24, y, 7.22, 6, w, 0.43)
        box(white, side * 21, y, 7.36, 0.75, w, 0.34)
        fence(y, side * 20.77, 7.47, w, 1, white)
        for i in range(round(w / 7.5)):
            yy = y - w / 2 + 3.75 + i * 7.5
            lampstand(16.3 * side, yy, 0, 5.1)
            urn(20.83 * side, yy, 7.47, 0.98)
            lattice(yy, 21 * side, 6.65, 7.5, 0.94, 1, white)
    flush("Transept loggia")
for i in range(-3, 4):
    x = i * 4.8
    box(dark, x, -67.57, 2.5, 4.79, 0.48, 5)
    for j in (-1, 1):
        box(iron, x + j * 1.08, -67.86, 2.8, 1.96, 0.17, 3.82)
    lathe(
        white,
        x - 2.4,
        -68,
        0,
        [(0, 0.45), (0.35, 0.43), (0.47, 0.29), (5.4, 0.28), (5.61, 0.43), (6, 0.51)],
    )
    box(white, x, -68, 5.82, 4.8, 1.3, 0.5)
for xx in (-21, 21):
    for y in (-67.5, 52.5):
        for k in range(5):
            h = 7.4 * k
            box(white, xx, y, h, 3.1, 3.1, 0.42)
            for side in (-1, 1):
                box(white, xx + 1.24 * side, y - 1.22, h + 3.7, 0.43, 0.44, 7.4)
                beam(
                    white,
                    (xx + 1.24 * side, y - 1.22, h),
                    (xx - 1.24 * side, y - 1.22, h + 7.4),
                    0.14,
                )
            ball(gold, xx, y, 37.3, 0.5)
flush("Entrance")
