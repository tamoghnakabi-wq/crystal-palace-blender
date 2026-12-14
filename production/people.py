group("08  •  Visitors to the exhibition")
skin = [surface("Complexion " + c, c) for c in ["a66546", "ce8861", "e7ae83", "75422c"]]
fabric = [
    surface("Silk " + k, k, 0, 0.034, 0)
    for k in [
        "23262a",
        "424149",
        "4c3a2c",
        "1b2025",
        "43505b",
        "622635",
        "987151",
        "b4a485",
        "616146",
        "587282",
        "753d32",
        "4c514a",
        "754053",
        "ddc798",
        "37535b",
        "967f5f",
    ]
]
hair = [surface("Hair " + k, k, 0, 0, 0) for k in ["22170e", "513221", "a68753", "43342b"]]
spare = R.Random(3205)


def person(female, parasol=False):
    cloth = pick(fabric[5:] if female else fabric[:5])
    sk = pick(skin[:3] if R.random() < 0.86 else skin)
    head = pick(hair)
    hat = pick([dark, coal, cloth])
    band = pick([dark, white, gold, green])
    height = 1.57
    # portrait
    ball(sk, 0, -0.01, 1.595, 0.101, 0.134, 12, 1.07)
    ball(head, 0, 0.018, 1.636, 0.108, 0.116, 12, 1.04)
    ball(sk, 0, -0.116, 1.59, 0.017, 0.024, 6)
    lathe(sk, 0, 0, 1.406, [(0, 0.074), (0.131, 0.065)], 10)
    for a in (-1, 1):
        ball(sk, a * 0.097, 0, 1.586, 0.021, 0.035, 6)
        ball(head, a * 0.039, -0.11, 1.617, 0.012, 0.006, 6)
        beam(head, (a * 0.019, -0.111, 1.633), (a * 0.058, -0.098, 1.632), 0.0035, 5)
        ball(sk, 0.052 * a, -0.075, 1.577, 0.036, 0.028, 8, 0.7)
        ball(head, a * 0.086, -0.02, 1.65, 0.021, 0.029, 7)
    ball(red, 0, -0.109, 1.554, 0.024, 0.005, 8, 0.33)
    ball(sk, 0, -0.101, 1.526, 0.039, 0.027, 8, 0.32)
    if female:
        ball(head, 0, 0.11, 1.612, 0.093, 0.088, 9)
        lathe(
            hat,
            0,
            0,
            1.68,
            [(0, 0.084), (0.02, 0.218), (0.035, 0.224), (0.044, 0.131), (0.09, 0.101), (0.104, 0)],
            20,
        )
        ball(band, 0.095, -0.024, 1.753, 0.05, 0.042, 7)
        lathe(
            cloth,
            0,
            0,
            0,
            [
                (0.054, 0.475),
                (0.135, 0.473),
                (0.35, 0.443),
                (0.67, 0.364),
                (0.921, 0.212),
                (1.062, 0.139),
                (1.147, 0.13),
                (1.31, 0.193),
                (1.402, 0.198),
                (1.45, 0.094),
            ],
            24,
            0.94,
            0.052,
        )
        for i in range(24):
            a = tau * (i + 0.5) / 24

            def drape(l):
                r = 0.47 - 0.28 * l**1.74
                return (r * cos(a), r * sin(a) * 0.94, 0.065 + 0.892 * l)

            for j in range(4):
                beam(cloth, drape(j / 4), drape((j + 1) / 4), 0.024 - 0.003 * j, 6)
        for i in range(13):
            a = tau * i / 13
            ball(white, 0.134 * cos(a), 0.134 * sin(a), 1.409, 0.018, 0.02, 6)
        for z, r in [(0.09, 0.499), (0.143, 0.49), (0.256, 0.482), (1.063, 0.148)]:
            lathe(band, 0, 0, z, [(0, r), (0.016, r * 0.99)], 24, 0.94)
        lathe(white, 0, 0, 1.396, [(0, 0.142), (0.045, 0.124), (0.061, 0.07)], 14)
        for j in range(4):
            ball(gold, 0, -0.132 - j * 0.014, 1.13 + j * 0.057, 0.012, n=6)
        if parasol:
            beam(dark, (0.295, -0.217, 1.1), (0.286, 0.3, 2.208), 0.012, 6)
            lathe(
                pick([trim, white, cloth]),
                0.286,
                0.28,
                1.91,
                [(0, 0.523), (0.052, 0.473), (0.17, 0.41), (0.238, 0.24), (0.27, 0)],
                18,
                1,
                0.067,
            )
            ball(gold, 0.286, 0.28, 2.185, 0.038, 0.055, 7)
    else:
        ht = U(0.108, 0.193)
        lathe(
            hat,
            0,
            0,
            1.665,
            [(0, 0.163), (0.019, 0.167), (0.022, 0.106), (ht, 0.113), (ht + 0.009, 0)],
            16,
            1.1,
        )
        lathe(coal, 0, 0, 1.693, [(0, 0.112), (0.031, 0.112)], 14, 1.08)
        if R.random() < 0.56:
            ball(head, 0, -0.085, 1.524, 0.075, 0.067, 9, 0.49)
        lathe(
            cloth,
            0,
            0,
            0,
            [
                (0.674, 0.229),
                (0.84, 0.213),
                (1.017, 0.184),
                (1.141, 0.174),
                (1.368, 0.227),
                (1.426, 0.198),
                (1.476, 0.083),
            ],
            14,
            0.73,
        )
        quad(
            white,
            (-0.099, -0.137, 1.447),
            (0.1, -0.137, 1.447),
            (0.012, -0.153, 1.192),
            (-0.012, -0.153, 1.192),
        )
        for a in [-1, 1]:
            quad(
                coal,
                (a * 0.117, -0.143, 1.443),
                (a * 0.147, -0.14, 1.376),
                (a * 0.007, -0.152, 1.15),
                (a * 0.037, -0.159, 1.307),
            )
            ball(coal, 0.034 * a, -0.154, 1.413, 0.034, 0.02, 6)
        for a in [-1, 1]:
            beam(cloth, (a * 0.164, 0.056, 1.051), (a * 0.108, 0.099, 0.591), 0.073, 6, 0.111)
            if a == -1:
                ball(band, -0.135, -0.121, 1.352, 0.027, 0.031, 8)
        for j in range(4):
            ball(gold, 0, -0.134, 1.004 + j * 0.048, 0.012, n=6)
    body = flush("Promenade")
    limbs = []
    for a in [-1, 1]:
        if not female:
            beam(cloth, (0, 0, 0), (0, 0, -0.81), 0.096, 9, 0.059)
            ball(coal, 0, -0.041, -0.824, 0.078, 0.063, 8, 1.75)
            limbs.append((flush("Trouser leg"), (0.104 * a, 0, 0.886), a, 0.376))
        ball(cloth, 0, 0, 0, 0.085 if female else 0.073, 0.083, 8)
        bent = parasol and a == 1
        elbow = (a * 0.05, 0, -0.287)
        hand = (a * 0.066, -0.222 if bent else -0.091, -0.24 if bent else -0.546)
        beam(cloth, (0, 0, 0), elbow, 0.078, 9, 0.055)
        beam(cloth, elbow, hand, 0.062, 9, 0.041)
        beam(white, V(hand).lerp(V(elbow), 0.11), hand, 0.043, 8)
        ball(cloth, *elbow, 0.057, n=6)
        ball(white if female else sk, *hand, 0.047, 0.078, 7)
        limbs.append((flush("Sleeve"), (0.203 * a, 0, 1.354), -a, 0.017 if bent else 0.225))
    return body, limbs


models = [person(i % 2 == 1, i % 6 == 5) for i in range(49)]
R.seed(167)


def visit(x, y, z, angle, walk=None, model=None):
    body, limbs = model or pick(models)
    scale = U(0.886, 1.08)
    o = copy(body, x, y, z, angle, scale)
    if walk:
        f1, f2, vel = walk
        freq = 1.295 / vel * 24 * scale
        ph = U(0, tau)
        skirt = len(limbs) == 2
        for f in range(f1, f2 + 3, 2):
            offset = (f - (f1 + f2) / 2) * vel / 24
            theta = (f - f1) * tau / freq + ph
            zoff = (0.015 * cos(2 * theta) - 0.008) if skirt else (-0.021 + 0.022 * cos(2 * theta))
            sway = 0.027 * sin(theta + 0.57)
            o.location = (
                x + sin(angle) * offset + cos(angle) * sway,
                y - cos(angle) * offset + sin(angle) * sway,
                z + zoff,
            )
            o.rotation_euler.z = angle + 0.032 * sin(theta)
            o.rotation_euler.y = 0.018 * sin(theta + 0.6)
            o.rotation_euler.x = 0.021 + 0.009 * cos(theta * 2)
            o.keyframe_insert("rotation_euler", frame=f)
            o.keyframe_insert("location", frame=f)

    for limb, loc, a, amp in limbs:
        c = copy(limb, *loc)
        c.parent = o
        if walk:
            for f in range(f1 - 2, f2 + 6, 4):
                theta = (f - f1) * tau / freq + ph
                c.rotation_euler.x = amp * a * sin(theta) - (0.062 if amp < 0.3 else 0.011)
                if amp > 0.3:
                    c.location.z = loc[2] + max(0, -a * cos(theta)) * 0.047
                    c.keyframe_insert("location", index=2, frame=f)
                c.keyframe_insert("rotation_euler", index=0, frame=f)
        else:
            rx = U(-0.39, 0.09) if amp < 0.3 else a * U(0.055, 0.146)
            c.rotation_euler.x = rx
            if 0.03 < amp < 0.3 and abs(x) < 110 and y > -59:
                drift = spare.uniform(0.03, 0.38)
                for f in range(1, 1270, 63):
                    c.rotation_euler.x = rx + spare.uniform(-drift, drift)
                    c.keyframe_insert("rotation_euler", index=0, frame=f)


def pair(x, y, z):
    a = U(0, 6.28)
    for i in range(pick([1, 2, 2, 2, 3])):
        r = a + tau * i / 3
        visit(x + 0.85 * cos(r), y + 0.85 * sin(r), z, r - pi * 0.5 + U(-0.27, 0.27))


for sign in [-1, 1]:
    for i in range(28):
        x = U(25, 158) * sign
        y = pick([-1, 1]) * U(2.4, 7.7)
        if sign < 0 or not (x > 101 and y < 0):
            pair(x, y, 0)
    for i in range(21):
        x = U(28, 166) * sign
        y = pick([-1, 1]) * U(15.45, 17)
        pair(x, y, 7.47)
    for i in range(15):
        pair(sign * U(8.6, 11.1), U(-60, 45), 0)
    for i in range(8):
        pair(sign * U(1.2, 6.9), pick([-1, 1]) * U(11, 30), 0)
    for i in range(17):
        pair(sign * U(2, 98), U(-87, -83.2), 0)
    for i in range(10):
        pair(sign * U(2, 93), U(-104, -101), -4.14)
    for i in range(7):
        pair(sign * U(21.7, 23.9), U(-54, -19), 7.47)
    for j in range(3):
        pair(sign * U(3, 14), U(-81, -71), 0)
    for i in range(9):
        visit(sign * U(3, 80), U(-87, -83.2), 0, pick([pi / 2, -pi / 2]), (1, 192, U(0.7, 1.3)))
    for i in range(7):
        visit(sign * U(2.1, 8.1), U(-28, -20), 0, pick([0, pi]), (385, 552, U(0.82, 1.26)))
    for i in range(6):
        visit(sign * U(3.1, 8), U(14, 34), 0, pick([0, pi]), (385, 552, U(0.71, 1.34)))
    for i in range(12):
        visit(U(29, 99), U(2.29, 7.9) * sign, 0, pick([pi / 2, -pi / 2]), (193, 384, U(0.82, 1.38)))
    for i in range(9):
        visit(U(28, 47), U(1.8, 6.8) * sign, 0, pick([pi / 2, -pi / 2]), (553, 708, U(0.87, 1.225)))
for i in range(7):
    visit(U(-6, 6), U(-28, -21), 0, pi, (380, 552, 0.91))
for sign in [-1, 1]:
    for i in range(6):
        visit(sign * U(8.8, 10.48), U(6, 12), 0, pick([0, pi]), (709, 876, U(0.83, 1.13)))
    for i in range(4):
        visit(U(-5, 5), sign * U(11.8, 16), 0, pick([pi / 2, -pi / 2]), (1033, 1200, U(0.83, 1.13)))
for m, parts in models:
    b.data.objects.remove(m, do_unlink=True)
    for c, *rest in parts:
        b.data.objects.remove(c, do_unlink=True)
