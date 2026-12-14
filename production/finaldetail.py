group("11  •  Fountain details")
# irregular splash crowns and foam at the receiving basin
for k in range(14):
    for j in range(147):
        a = U(0, tau)
        r = U(2.76, 3.54) if j % 3 else U(5.69, 6.08)
        ball(spray, r * cos(a), r * sin(a), U(0.496, 0.547), U(0.006, 0.025), U(0.007, 0.045), 7)
    o = flush("Broken foam")
    for f in range(700, 900, 2):
        o.location.z = 0.023 * sin(k + f * 0.32)
        o.rotation_euler.z = 0.018 * sin(k + f * 0.16)
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
for z, r in [(4.37, 2.18), (7.124, 1.41), (0.93, 1.78), (1.47, 1.12)]:
    for dz in (0.06, -0.06):
        lathe(
            gold,
            0,
            0,
            z + dz,
            [(-0.03, r), (-0.01, r + 0.045), (0.027, r + 0.043), (0.04, r - 0.014)],
            72,
        )
    for a, c in ring(60):
        ball(bronze, r * a, r * c, z, 0.049, 0.049, 7)
for x, y in ring(8):
    for i in range(18):
        a = (i / 18) * tau / 8
        xx = x * cos(a) - y * sin(a)
        yy = x * sin(a) + y * cos(a)
        ball(gold, xx * 1.7, yy * 1.7, 1.045, 0.047, n=6)
    for k in range(14):
        t = k / 14

        def drop(q):
            r = 1.48 + 0.84 * q
            return (x * r, y * r, 1.37 + 0.21 * q - 1.09 * q * q)

        beam(spray, drop(t), drop(t + 1 / 14), U(0.015, 0.039), 6)
flush("Cast mouldings")
# paths across the far balconies
for sign in [-1, 1]:
    for k in range(14):
        x = 29 + k * 10
        if k % 2:
            copy(
                next(q for q in D.objects if q.name.startswith("Date palm")),
                x,
                sign * 23,
                7.48,
                U(0, tau),
                U(0.46, 0.71),
            )
        for q in [-1, 1]:
            urn(x + q * 2.24, sign * 16.3, 7.51, 0.84)
flush("Upper garden")
# groups in conversation shift their weight
for idx, o in enumerate([ob for ob in D.objects if ob.name.startswith("Promenade")]):
    if o.animation_data:
        continue
    x, y, z = o.location
    if x > 48 and x < 83 and abs(y) < 6.4 and z < 1:
        if x > 52 and abs(y) < 4.72:
            o.location.y += -5.85 if y <= 0 else 5.85
            o.location.x -= 5.16
    angle0 = o.rotation_euler.z
    for f in range(1, 1540, 93):
        o.rotation_euler.z = angle0 + 0.145 * sin(f * 0.024 + idx * 4.4)
        o.rotation_euler.x = 0.021 * sin(idx + f * 0.042)
        o.keyframe_insert("rotation_euler", frame=f)
# iron filigree and crowns on the terrace
for side in [-1, 1]:
    for i in range(2):
        x = 21 * side
        y = -67.5 + 120 * i
        lathe(
            white,
            x,
            y,
            36.45,
            [(0, 1.84), (0.45, 1.84), (0.51, 1.49), (1.7, 0.72), (2.03, 0.72), (2.14, 0.11)],
            8,
        )
        ball(gold, x, y, 38.96, 0.42, 0.56)
        lathe(coal, x, y, 39, [(0, 0.093), (4.8, 0.053)], 8)
        ball(gold, x, y, 43.8, 0.16, 0.21, 7)
    for i in range(24):
        x = side * (24.75 + i * 7.5)
        for j in range(6):
            u = x - 3.75 + j * 1.25
            for y, z in [(-45, 7.51), (-30, 14.92), (-15, 22.32)]:
                box(white, u, y, z + 0.46, 0.092, 0.11, 0.93)
                box(white, u + 0.625, y, z + 0.81, 1.25, 0.13, 0.091)
                beam(white, (u, y, z), (u + 1.25, y, z + 0.8), 0.044)
                beam(white, (u, y, z + 0.8), (u + 1.25, y, z), 0.044)
                if j == 0:
                    ball(gold, u, y, z + 1.02, 0.145, n=6)
        if i % 4 == 3:
            flush("Parapet")
for side in [-1, 1]:
    for j in range(7):
        x = side * (2.75 + 5.5 * j)
        if abs(x) > 21:
            continue
        beam(white, (x, -68.4, 6.21), (x, -68.4, 21.8), 0.11, 7)
        for z in [7.7, 14.83, 22.3]:
            lathe(gold, x, -68.4, z, [(-0.14, 0.16), (0.14, 0.16)], 8)
flush("Facade ribs")
