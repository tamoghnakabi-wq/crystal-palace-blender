# rolling wooded ridge and rooftops under the atmospheric horizon
group("14  •  Beyond the gardens")
R.seed(9342)
for j in range(4):

    def distance_mat(label, v):
        m, n, out = new(label)
        em = N(n, "Emission")
        plug(n, em, 0, (*v, 1))
        plug(n, out, 0, em.outputs[0])
        return m

    tone = [
        (0.084, 0.091, 0.096),
        (0.149, 0.143, 0.14),
        (0.246, 0.216, 0.201),
        (0.38, 0.312, 0.277),
    ][j]
    tree = [
        distance_mat("Woodland at dusk", tuple(x * k for x in tone))
        for k in [0.81, 0.91, 1, 1.06, 1.13, 1.29]
    ]
    walls = distance_mat("Distant brickwork", tuple(x * 1.46 for x in tone))
    tile = distance_mat("Slate", tuple(x * 0.69 for x in tone))

    def ridge(q):
        return (
            5
            + 10 * j
            + sin(q * 6.34 + j * 3) * 7
            + sin(q * 15 + j * 5) * 4
            + sin(q * 33 + j) * 1.87
            + 1.2 * sin(q * 80)
        )

    r = 475 + j * 312
    for i in range(1030):
        q = 0.08 + i * 0.00338
        x = r * cos(q)
        y = r * sin(q)
        z = ridge(q)
        q2 = q + 0.00338
        quad(
            tree[2],
            (x, y, -65),
            (r * cos(q2), r * sin(q2), -65),
            (r * cos(q2), r * sin(q2), ridge(q2)),
            (x, y, z),
        )
        if i % 31 == 2 and j < 3:
            for a in range(R.randint(4, 12)):
                t0 = q + 0.0074 * a
                xx = (r - 6) * cos(t0)
                yy = (r - 6) * sin(t0)
                h = ridge(t0) + U(3, 9)
                box(walls, xx, yy, h - 8, 5, 6, 16)
                box(tile, xx, yy, h, 5.2, 6.1, 1.98)
                box(tile, xx + 1, yy, h + 1.36, 0.88, 1.3, 2)
                if i % 5 == 0 and not a:
                    lathe(tile, xx, yy, h, [(0, 2.21), (6, 2.21), (17, 0.1)], 5)
        for l in range(3):
            rr = r - U(-3, 10)
            qt = q + U(-0.002, 0.002)
            ball(pick(tree), rr * cos(qt), rr * sin(qt), z + U(-0.5, 3), U(2, 5.6), U(3, 7), 6)
    flush("Ridge %d" % j)
