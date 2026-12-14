"""Period trims and personal fittings for the two featured couples."""

from atelier import *


class Personal(Tailor):
    def facial(self):
        rnd = random.Random(6176 + self.i)
        u = rnd.uniform
        if not self.f and self.i == 2:
            super().facial()
            return
        if not self.f:
            # Combed two-tone side whiskers and a swept moustache, fitted to the upper lip.
            for s in [-1, 1]:
                for k in range(73):
                    w = (k + u(-0.4, 0.4)) / 73
                    h = u(0.81, 1.16)
                    tip = u(0.0, 0.0029)
                    mat = rnd.choice(["hair0", "hair0", "hair2", "hair1", "hair0", "hair5"])
                    path = []
                    for f in np.linspace(0.0, 1.0, 9):
                        xx = s * (0.0008 + 0.0201 * w + 0.0122 * f**1.4 * (1.0 + 0.82 * w))
                        yy = 1.6175 - 0.0043 * w - 0.0128 * h * f + 0.0062 * f**4 * w**1.54 + tip
                        zz = self.front(xx, yy) + 0.0007 + 0.0087 * sin(f * 1.774) + 0.003 * tip
                        path.append([xx, yy, zz])
                    self.line(
                        mat,
                        path,
                        [0.0006, 0.001, 0.001, 0.00115, 0.0011, 0.001, 0.00088, 0.00069, 0.00016],
                        6,
                        4,
                    )
                for k in range(47):
                    w = (k + u(-0.45, 0.45)) / 47
                    h = u(0.81, 1.14)
                    mat = rnd.choice(["hair0", "hair0", "hair1", "hair2", "hair0"])
                    path = []
                    for f in np.linspace(0.0, 1.0, 8):
                        xx = s * (
                            0.068 + 0.0022 * sin(6.5 * f + w) - 0.0055 * f * f + 0.002 * cos(6 * w)
                        )
                        yy = 1.706 - 0.092 * f * h
                        zz = 0.051 + 0.028 * w - 0.011 * sin(f * 4.5)
                        path.append([xx, yy, zz])
                    self.line(
                        mat,
                        path,
                        [0.00092, 0.001, 0.0013, 0.0011, 0.00108, 0.001, 0.00075, 0.00016],
                        6,
                        4,
                    )
        if self.f:
            for s in [-1, 1]:
                # Loose strands about the temples and small drop earrings.
                for k in range(26):
                    w = k / 26
                    offset = u(0, 0.85)
                    span = u(0.935, 1.12)
                    pts = []
                    for f in np.linspace(0, 1, 16):
                        xx = s * (
                            0.062
                            + 0.008 * sin(pi * f)
                            + 0.0017 * sin(12 * f + offset)
                            + 0.005 * cos(w * 4)
                        )
                        yy = 1.729 - 0.106 * span * f
                        zz = 0.083 + 0.016 * w - 0.034 * f + 0.004 * sin(16 * f + offset)
                        pts.append([xx, yy, zz])
                    self.line(
                        rnd.choice(["hair0", "hair1", "hair5", "hair4"]),
                        pts,
                        0.001
                        * vec(
                            [
                                0.9,
                                1.0,
                                0.98,
                                0.96,
                                0.91,
                                0.88,
                                0.92,
                                0.9,
                                0.82,
                                0.72,
                                0.72,
                                0.59,
                                0.54,
                                0.47,
                                0.28,
                                0.07,
                            ]
                        ),
                        6,
                        4,
                    )
                c = vec([0.073 * s, 1.626, 0.047])
                self.ell("pearl", c, [0.0051, 0.005, 0.005], 6, 8)
                self.line(
                    "gilt",
                    [c, c + [0.003 * s, -0.011, 0], c + [0.003 * s, -0.017, 0.002]],
                    0.0011,
                    6,
                )
                self.ell("pearl", c + [0.003 * s, -0.019, 0.002], [0.0056, 0.007, 0.006], 6, 9)

    def body(self):
        super().body()
        if self.f:
            # A gathered lace collar and pierced gold cameo.
            for side in [-1, 1]:
                for k in range(17):
                    f = k / 17
                    u = f * pi
                    q = vec([side * 0.073 * sin(u), 1.504, 0.005 + 0.069 * cos(u)])
                    for d, r in [(0.003, 0.0046), (-0.002, 0.004), (0.007, 0.0025)]:
                        self.ell("lace", q + [0, d, 0], [r * 1.08, r, 0.0041], 4, 7)
            self.line(
                "gilt",
                [[0.0135 * sin(t), 1.478 + 0.015 * cos(t), 0.094] for t in np.linspace(0, tau, 19)],
                0.00161,
                4,
                6,
            )
            self.ell("pearl", [0.0003, 1.48, 0.098], [0.006, 0.008, 0.003], 4, 10)
        else:
            # A folded tie, a narrow sheen on the knot and a shirt stud.
            if self.i == 0:
                for s in [-1, 1]:
                    path = []
                    for t in np.linspace(0, 1, 9):
                        r = 0.009 + 0.009 * t
                        path.append(
                            [
                                [
                                    s * (0.009 + t * 0.042),
                                    1.459 + s * 0.003 * t + r * sin(a),
                                    0.123 + 0.01 * cos(a) + 0.004 * cos(2 * a + t),
                                ]
                                for a in np.arange(16) * tau / 16
                            ]
                        )
                    self.rings("tie0", path, 3, s > 0)
                self.band(
                    "tie0",
                    [0, 1.46, 0.132],
                    [
                        (-0.014, 0.01, 0.011),
                        (-0.008, 0.013, 0.013),
                        (0.009, 0.014, 0.014),
                        (0.015, 0.012, 0.011),
                    ],
                    3,
                    12,
                )
            for h, depth in [(1.347, 0.163), (1.382, 0.149), (1.413, 0.128)]:
                self.ell("gilt", [0, h, depth], [0.0038, 0.0036, 0.005], 3, 8)

    def hands(self, geom):
        old = len(self.v)
        super().hands(geom)
        # Relax fingertips, fill in under cuffs and introduce asymmetry.
        for k, (a, j) in enumerate([(1, 13), (-1, 19)]):
            v = self.v[old + k]
            local = v - base[j]
            f = smooth((local[:, 0] * a - 0.065) / 0.083)
            fingers = 0.83 + 0.31 * np.sin(28 * local[:, 2])
            grip = 1.0 if (self.gesture == "bag" and a < 0) else 0.0
            v[:, 0] -= a * f * (0.018 + 0.037 * grip) * fingers
            v[:, 1] -= f * (0.006 + 0.014 * grip) * fingers
            compress = smooth((local[:, 0] * a - 0.035) / 0.082)
            v[:, 2] -= 0.294 * local[:, 2] * compress
            # Closed fingers follow the arc of a leather bag handle or of a relaxed hand.
            v[:, 0] -= (
                a
                * (0.012 + 0.006 * (1 - self.f))
                * compress
                * smooth((-local[:, 1] - 0.021) / 0.044)
            )
            v[:, 1] += compress * 0.0029 * np.sin(local[:, 2] * 125.0)
            v[:, 2] += f * 0.0024 * np.cos(276 * local[:, 2])
            low = 1 - smooth((local[:, 0] * a - 0.014) / 0.035)
            v[:, 1:3] += local[:, 1:3] * (0.314 * low[:, None])

    def sleeves(self):
        super().sleeves()
        # Gathered finishing buttons and turned-down linen.
        for s, j in [(1, 12), (-1, 18)]:
            a = np.arange(36) * tau / 36
            rows = []
            for x0, r in [
                (0.686, 0.043),
                (0.70, 0.044),
                (0.719, 0.043),
                (0.724, 0.039),
                (0.726, 0.031),
                (0.722, 0.024),
            ]:
                q = x0 + 0.0016 * np.cos(a * 11.0 + 0.55)
                w = r + 0.001 * np.cos(a * 11.0 + 0.55)
                rows.append(np.stack([s * q, 1.441 + w * np.cos(a), -0.013 + w * np.sin(a)], 1))
            self.rings("lace" if self.f else "linen", rows, j, s > 0)
            self.ell(
                "pearl" if self.f else "gilt",
                [s * 0.709, 1.475, -0.04],
                [0.006, 0.007, 0.007],
                j,
                8,
            )


for k, i, f, mode in [
    (60000, 1, 1, "promenade"),
    (60001, 0, 0, "promenade"),
    (30000, 2, 0, "promenade"),
    (30001, 10, 1, "bag"),
]:
    t = Personal(i, f, 2, mode).make()
    print(k, t.emit("wardrobe/personal_%d.npz" % k))
