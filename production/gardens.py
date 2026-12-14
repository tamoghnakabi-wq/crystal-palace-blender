group("05  •  Terraces and monumental fountains")
box(grass, 0, -166, -8.44, 1900, 1200, 1)
box(stone, 0, -12.5, -4.35, 525, 157, 8.56)
box(gravel, 0, -65, -0.13, 515, 50, 0.21)
box(stone, 0, -108, -6.25, 504, 34, 4.13)
box(gravel, 0, -106, -4.22, 504, 37, 0.16)
box(gravel, 0, -206, -7.97, 26, 188, 0.2)
for z, y in [(0, -91), (-4.14, -125)]:
    for i in range(24):
        box(trim, 0, y - i * 0.39 - 0.19, z - 0.172 * i - 0.12, 29, 0.4, 0.24)
    for side in [-1, 1]:
        for x0 in (16,):
            x = side * (x0 + 245) / 2
            w = 245 - x0
            box(stone, x, y - 0.16, z - 2, w, 0.93, 4.36)
            box(trim, x, y - 0.19, z + 0.92, w, 1, 0.21)
            box(trim, x, y - 0.21, z + 0.07, w, 1.12, 0.32)
            for i in range(int(w / 0.54)):
                xx = side * (x0 + i * 0.54)
                lathe(
                    trim,
                    xx,
                    y - 0.29,
                    z,
                    [
                        (0, 0.16),
                        (0.21, 0.17),
                        (0.28, 0.11),
                        (0.56, 0.167),
                        (0.84, 0.09),
                        (0.96, 0.16),
                    ],
                    7,
                )
            for i in range(0, int(w), 6):
                xx = side * (x0 + i)
                box(stone, xx, y - 0.31, z + 0.48, 1.02, 1.2, 1.22)
                box(trim, xx, y - 0.31, z + 1.12, 1.33, 1.41, 0.18)
                if i % 18 == 0:
                    urn(xx, y - 0.31, z + 1.2, 1.16)
                if i % 18 == 6 and z == 0:
                    stat(goth, xx, y - 0.31, z + 1.2, 2.5, 0)
            beam(trim, (side * 15.22, y, z + 0.92), (side * 15.22, y - 9.8, z - 3.35), 0.35, 8)
            for i in range(24):
                box(stone, side * 15.22, y - i * 0.4, z - 0.17 * i - 0.32, 1.21, 0.4, 2.2)
        flush("Balusters")
for side in (-1, 1):
    for j in range(10):
        x = side * (31 + j * 22)
        for y, z in [(-76, 0), (-110, -4.14)]:
            box(grass, x, y, z, 19, 12, 0.18)
            for k in range(4):
                for sig in (-1, 1):
                    xx = x - 7.5 + k * 5
                    box(pick(leaf[:3]), xx, y + sig * 5, z + 0.28, 4.95, 0.85, 0.5)
                    for n in range(38):
                        ball(
                            pick(flower),
                            U(-2.5, 2.5) + xx,
                            y + sig * 5 + U(-0.45, 0.45),
                            z + U(0.49, 0.68),
                            U(0.12, 0.26),
                            n=4,
                        )
            for sig in (-1, 1):
                for dx in [-8.6, 8.6]:
                    lathe(
                        leaf[1],
                        x + dx,
                        y + sig * 3.4,
                        z,
                        [(0, 0.78), (0.26, 0.96), (3.5, 0.04)],
                        11,
                    )
        if j % 2 == 0:
            flush("Italian garden")
    for x in [15, 28, 61, 94, 127, 160, 193, 226]:
        lampstand(side * x, -85, 0, 5.5)
        lampstand(side * x, -119, -4.15, 5.5)
    for x in [46, 90, 134, 178, 222]:
        plinth(x * side, -76, 0, 2.4, 2.4)
        stat(horse, x * side, -76, 2.4, 4.32, -0.27)
flush("Topiary")
for x in [-245, 245]:
    y = -62
    lathe(
        stone,
        x,
        y,
        -0.15,
        [
            (0, 7.22),
            (2.2, 7.22),
            (2.4, 6.31),
            (5.2, 6.29),
            (5.64, 5.61),
            (62, 5.61),
            (63, 6.67),
            (64, 6.93),
            (70, 6.93),
            (71, 7.04),
        ],
        32,
    )
    lathe(iron, x, y, 70.4, [(0, 7.46), (1.1, 7.33), (7.3, 1.9), (8, 0.88), (8.2, 0)], 16)
    for a, c in ring(20):
        box(iron, x + a * 5.6, y + c * 5.6, 33, 0.41, 0.39, 60)
        box(iron, x + a * 7, y + c * 7, 67, 0.71, 0.74, 6)
    for z in [6, 16, 26, 36, 46, 56, 62, 64, 70]:
        r = 5.94 if z < 62 else 7.19
        lathe(iron, x, y, z, [(0, r), (0.39, r), (0.44, r - 0.5)], 32)
flush("Brunel towers")
pool(0, -192, -7.9, 37)
for i in range(20):
    a = tau * i / 20
    x = 39 * cos(a)
    y = -192 + 39 * sin(a)
    plinth(x, y, -7.92, 2, 1.77)
    stat(goth, x, y, -6.15, 3.45, a + pi / 2)
jet(0, -192, -7.32, 7, 22, 0.125, 17)
jet(0, -192, -7.32, 19, 9, 0.085, 37)
flush("Grand waterworks")
# copses
group("06  •  Sydenham Hill")


def oak():
    beam(dark, (0, 0, 0), (0.46, 0.2, 8), 0.59, 9, 0.22)
    for k in range(18):
        a = k * 2.4
        l = U(2.1, 5.2)
        h = U(7.2, 15) - l * 0.46
        v = V((l * cos(a), l * sin(a), h))
        beam(dark, (0.2, 0.1, h * 0.4), v, 0.2, 6, 0.065)
        for c in range(14):
            p = v + V((U(-2, 2), U(-2, 2), U(-1, 1)))
            r = U(0.72, 1.75)
            ball(pick(leaf[:4]), *p, r, r * 1.16, 6)
            for j in range(12):
                e = V((U(-1, 1), U(-1, 1), U(-1.25, 1.25))).normalized()
                q = p + e * r
                ball(pick(leaf), *q, U(0.12, 0.56), n=4)
    return flush("English oak")


trees = [oak() for i in range(4)]
for i in range(335):
    x = U(-400, 400)
    y = U(69, 252)
    if i % 3 == 0:
        x = pick([-1, 1]) * U(265, 450)
        y = U(-250, 90)
    if i % 7 == 0:
        x = pick([-1, 1]) * U(60, 280)
        y = U(-300, -152)
    copy(pick(trees), x, y, -8, U(0, 6), U(0.74, 2.4))
for side in []:
    for x in range(42, 249, 24):
        copy(pick(trees), x * side, -143, -8, U(0, 6), U(0.73, 1.04))
for o in trees:
    b.data.objects.remove(o, do_unlink=True)
