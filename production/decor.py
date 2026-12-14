group("04  •  Statuary and palms")


def scan(k, m):
    b.ops.import_scene.gltf(filepath=os.path.abspath(k + "/" + k + "_1k.gltf"))
    o = next(o for o in b.context.selected_objects if o.type == "MESH")
    me = o.data
    me.transform(o.matrix_world)
    me.materials.clear()
    me.materials.append(m)
    for poly in me.polygons:
        poly.use_smooth = True
    b.data.objects.remove(o, do_unlink=True)
    return me


horse = scan("horse_statue_01", bronze)
bust = scan("marble_bust_01", marble)
lion = scan("lion_head", gold)
goth = scan("gothic_statue", trim)


def stat(me, x, y, z, h, ang):
    o = obj("Cast from the antique", me, (x, y, z))
    o.scale = (h / {horse: 0.22, bust: 0.515, lion: 0.436, goth: 1.72}[me],) * 3
    o.rotation_euler.z = ang


def plinth(x, y, z, w, h):
    for a, d, m, c in [
        (0, 0.12, trim, 1.3),
        (0.12, 0.07, stone, 1.15),
        (0.19, 0.6, stone, 1),
        (0.79, 0.09, trim, 1.12),
        (0.88, 0.12, marble, 1.23),
    ]:
        box(m, x, y, z + h * (a + 0.5 * d), w * c, w * c, d * h)
    box(bronze, x, y - w * 0.51, z + h * 0.52, w * 0.58, 0.045, h * 0.29)


def palm(seed):
    h = U(5, 8.8)
    a = U(-0.3, 0.3)
    c = U(-0.3, 0.3)
    lathe(
        stone,
        0,
        0,
        0,
        [(0, 1.05), (0.22, 1.06), (0.23, 0.88), (0.86, 1.04), (1, 1.14), (1.12, 1.15), (1.14, 0)],
        20,
    )
    for i in range(35):
        z = 1 + (h - 1) * i / 35
        lathe(bark, a * z / h, c * z / h, z, [(0, 0.184), (0.092, 0.209), (0.21, 0.18)], 9)
    for j in range(23):
        t = j * 2.4
        d = V((cos(t), sin(t), 0))
        e = V((-sin(t), cos(t), 0))
        l = U(2.8, 4.56) * (1 - 0.025 * j)
        lift = 1.8 + 0.21 * j
        f = U(0.7, 1.2)

        def p(q):
            return V((a, c, h + lift * q - 4.4 * f * q * q)) + d * l * q

        mat = pick(leaf[:5])
        for i in range(10):
            beam(leaf[2], p(i / 10), p((i + 1) / 10), 0.044 - 0.0038 * i, 4)
        for k in range(3, 35):
            q = k / 35
            r = 0.7 * (sin(pi * q) ** 0.65) * U(0.82, 1.24)
            for sig in [-1, 1]:
                tip = p(q) + r * (e * sig + d * 0.54 + V((0, 0, U(-0.85, -0.36))))
                mid = p(q).lerp(tip, 0.44) + V((0, 0, 0.17))
                quad(mat, p(q), mid - d * 0.055, tip, mid + d * 0.062)
    for k in range(65):
        t = k * 2.4
        x = cos(t)
        y = sin(t)
        h1 = U(0.54, 1.65)
        l = U(0.7, 1.64)
        r = U(0.07, 0.19)
        quad(
            pick(leaf),
            (x * 0.38, y * 0.38, 1.05),
            (x * 0.87 + y * r, y * 0.87 - x * r, 1 + h1),
            (x * l, y * l, 0.68 + h1),
            (x * 0.87 - y * r, y * 0.87 + x * r, 1 + h1),
        )
    return flush("Date palm")


palms = [palm(j) for j in range(5)]
for sign in [-1, 1]:
    for i in range(12):
        x = sign * (29 + 15 * i)
        for side in [-1, 1]:
            y = side * 10.1
            copy(pick(palms), x, y, 0, U(-pi, pi), U(0.86, 1.3))
            plinth(x + sign * 7, y, 0, 1.28, 1.75)
            stat(bust, x + sign * 7, y, 1.75, 1.55, 0 if side > 0 else pi)
            for dx in (2.25, -2.25):
                urn(x + dx, y, 0, 1)
        if i % 4 == 2:
            plinth(x, 0, 0, 2.6, 1.84)
            stat(horse, x, 0, 1.84, 4.1, pi * 0.5 * sign)
        if i % 4 == 3:
            flush("Parterre")
    for y in (-58, -43, -28, -13, 13, 28, 43):
        copy(pick(palms), 13 * sign, y, 0, U(-pi, pi), U(1, 1.6))
        if y < 40:
            plinth(13 * sign, y + 7.5, 0, 1.9, 1.67)
            stat(goth, 13 * sign, y + 7.5, 1.67, 3.4, -pi * 0.5 * sign)
    for i in range(6):
        y = side * 0 - 57 + 15 * i
        copy(pick(palms), sign * 23, y, 7.43, U(-pi, pi), 0.65)
flush("Pedestals")
for o in palms:
    b.data.objects.remove(o, do_unlink=True)


# sculpture pool
def pool(x, y, z, r):
    lathe(
        stone,
        x,
        y,
        z,
        [
            (0, r + 0.28),
            (0.15, r + 0.28),
            (0.21, r + 0.15),
            (0.54, r + 0.15),
            (0.58, r + 0.25),
            (0.71, r + 0.25),
            (0.76, r - 0.1),
            (0.15, r - 0.1),
        ],
        100,
    )
    lathe(water, x, y, z, [(0.55, 0), (0.55, r)], 100)


pool(0, 0, 0, 7.4)


def jet(x, y, z, reach, h, r, nj):
    # animated droplets on ballistic arcs
    for i in range(nj):
        a = i * tau / nj
        d = V((cos(a), sin(a), 0))
        e = V((-sin(a), cos(a), 0))

        def traj(t):
            return V((x, y, z + 4 * t * (1 - t) * h)) + d * t * reach

        for j in range(24):
            q = j / 24
            beam(spray, traj(q), traj(q + 1 / 24), r * (1 - 0.8 * q), 5)
        for j in range(42):
            q = U(0.35, 1)
            v = traj(q) + V((U(-1, 1), U(-1, 1), U(-1, 1))) * r * (q**2) * 5
            ball(spray, *v, U(0.07, 0.27) * r, n=6)


def fountain():
    lathe(
        bronze,
        0,
        0,
        0.47,
        [
            (0, 1.96),
            (0.53, 1.77),
            (0.78, 1.1),
            (1, 0.69),
            (2.3, 0.42),
            (2.84, 0.86),
            (3, 1.2),
            (3.31, 1.79),
            (3.74, 2.2),
            (3.91, 2.21),
            (3.98, 1.98),
            (3.77, 0.52),
            (5.93, 0.22),
            (6.31, 1.18),
            (6.63, 1.43),
            (6.7, 1.31),
            (6.5, 0),
        ],
        40,
    )
    for i in range(8):
        a = i * pi / 4
        stat(lion, 1.27 * sin(a), -1.27 * cos(a), 0.83, 1.35, a)
    for z, r in [(4.4, 2.16), (7.07, 1.4)]:
        for k in range(86):
            a = k * tau / 86

            def p(t):
                d = r + 1.03 * t
                return (
                    cos(a) * d,
                    d * sin(a),
                    z + 0.19 * t - (z - (0.55 if r > 2 else 4.15)) * t * t * 1.105,
                )

            for j in range(7):
                beam(spray, p(j / 7), p((j + 1) / 7), U(0.004, 0.012))
    stat(goth, 0, 0, 7, 2.54, 0.3)
    jet(0, 0, 0.58, 5.9, 2.62, 0.023, 24)
    flush("Triton fountain")


fountain()
# hanging illuminations
for x in [-155, -110, -65, -35, 35, 65, 95, 125, 155]:
    beam(coal, (x, 0, 36), (x, 0, 17.6), 0.048)
    for z, r in [(18, 2.2), (16.6, 1.45), (15.36, 0.8)]:
        lathe(gold, x, 0, z, [(-0.21, r - 0.18), (-0.18, r), (0.04, r), (0.12, r - 0.1)], 32)
        for k in range(16):
            a = k * tau / 16
            xx = x + r * cos(a)
            yy = r * sin(a)
            ball(lamp, xx, yy, z + 0.2, 0.105, 0.192, 8)
            if not k % 4:
                beam(gold, (xx, yy, z), (x, 0, 21), 0.031)
    beam(gold, (x, 0, 21), (x, 0, 14.64), 0.084)
    ball(lamp, x, 0, 14.7, 0.38, 0.56)
flush("Chandeliers")
