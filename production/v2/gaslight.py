"""Suspension chains, gas rings, lustres, globes and handrail finials."""

from arcade import *


def lampglass():
    m, t, bs = basic("Gas lamp • prism")
    col = (0.84, 0.773, 0.644, 1.0)
    plug(t, bs, "Base Color", col)
    plug(t, bs, "Metallic", 0.258)
    plug(t, bs, "Transmission Weight", 0.573)
    plug(t, bs, "Roughness", 0.071)
    plug(t, bs, "Coat Weight", 0.357)
    plug(t, bs, "Emission Color", (0.827, 0.755, 0.603, 1))
    plug(t, bs, "Emission Strength", 0.339)
    # Use the reflection from the bright glass dome across the facets.
    refl = vm(
        t,
        "REFLECT",
        vm(t, "MULTIPLY", node(t, "NewGeometry").outputs["Incoming"], (-1.0, -1.0, -1.0)),
        node(t, "NewGeometry").outputs["Normal"],
    )
    env = node(t, "TexEnvironment")
    env.image = D.images.load(str(here / "skies" / "kloppenheim_06_4k.hdr"), check_existing=True)
    plug(t, env, 0, refl)
    plug(t, bs, "Emission Color", mult(t, env.outputs[0], (1.06, 0.832, 0.57, 1.0)))
    layout(t)
    return m


def chandelier(s):
    start = time.time()
    obsolete = [o for o in D.objects if o.name.startswith(("Faceted drops", "Chandeliers"))]
    D.batch_remove(obsolete)
    g = Geo()
    crystal = lampglass()

    def drop(x, y, z, w, l):
        a = unitring(8)
        u = vec([0.051, 0.349, 1.0, 0.8, 0.125, 0.01])[:, None]
        heights = vec([-0.985, -0.908, -0.715, -0.451, -0.135, -0.0])[:, None] * l
        twist = vec([0.0, 0.092, 0.0, 0.372, 0.0, 0.0])[:, None]
        verts = np.stack(
            (
                x + u * w * np.cos(a + twist),
                y + u * w * np.sin(a + twist),
                np.broadcast_to(z + heights, (len(u), 8)),
            ),
            -1,
        )
        g.rows(crystal, verts, False)

    # Chain and turned distributor are suspended from the spine of the nave.
    g.beam(dark, (0, 0, 36.95), (0, 0, 14.64), 0.058, 9)
    g.lathe(
        iron,
        0,
        0,
        0,
        [
            (34.7, 0.094),
            (35.0, 0.187),
            (35.027, 0.171),
            (35.086, 0.147),
            (36.788, 0.112),
            (36.867, 0.411),
            (36.922, 0.437),
        ],
        18,
    )
    g.lathe(
        brass,
        0,
        0,
        0,
        [
            (14.42, 0.02),
            (14.65, 0.105),
            (15.648, 0.118),
            (15.887, 0.187),
            (16.528, 0.131),
            (17.135, 0.264),
            (17.413, 0.171),
            (18.391, 0.153),
            (18.6, 0.22),
            (19.148, 0.098),
            (20.441, 0.086),
            (20.636, 0.214),
            (20.94, 0.257),
            (21.12, 0.127),
            (21.29, 0.069),
            (21.44, 0.141),
            (21.64, 0.056),
        ],
        32,
        8,
        0.075,
    )
    for z, r in [(18.0, 2.2), (16.6, 1.45), (15.36, 0.8)]:
        n = 16 if r > 0.9 else 12
        # Reeding, engraved lips and a contrast band around the gas manifold.
        g.lathe(
            brass,
            0,
            0,
            z,
            [
                (-0.263, r - 0.126),
                (-0.251, r - 0.024),
                (-0.237, r + 0.026),
                (-0.196, r + 0.027),
                (-0.183, r - 0.004),
                (-0.158, r - 0.006),
                (-0.132, r + 0.014),
                (-0.103, r + 0.011),
                (-0.067, r + 0.005),
                (-0.048, r + 0.021),
                (0.002, r + 0.021),
                (0.036, r - 0.017),
                (0.041, r - 0.111),
                (-0.193, r - 0.126),
                (-0.263, r - 0.126),
            ],
            88,
        )
        g.lathe(
            bronze,
            0,
            0,
            z,
            [
                (-0.203, r + 0.002),
                (-0.188, r + 0.022),
                (-0.169, r + 0.018),
                (-0.138, r + 0.011),
                (-0.067, r + 0.014),
                (-0.051, r + 0.009),
            ],
            80,
        )
        for a in unitring(n):
            d = vec([cos(a), sin(a), 0])
            e = vec([-sin(a), cos(a), 0])
            up = vec([0, 0, 1])
            x, y, _ = d * r
            g.lathe(
                bronze,
                x,
                y,
                z,
                [
                    (-0.065, 0.041),
                    (-0.059, 0.14),
                    (-0.016, 0.145),
                    (0.043, 0.15),
                    (0.081, 0.121),
                    (0.11, 0.042),
                    (0.159, 0.039),
                ],
                16,
            )
            g.lathe(
                brass, x, y, z, [(0.079, 0.081), (0.101, 0.111), (0.123, 0.084), (0.131, 0.067)], 16
            )
            g.lathe(
                opal,
                x,
                y,
                z,
                [
                    (0.124, 0.063),
                    (0.158, 0.107),
                    (0.204, 0.119),
                    (0.263, 0.111),
                    (0.34, 0.073),
                    (0.393, 0.059),
                    (0.428, 0.031),
                    (0.456, 0.004),
                ],
                18,
                6,
                0.076,
            )
            g.lathe(
                brass,
                x,
                y,
                z,
                [(0.384, 0.046), (0.402, 0.069), (0.43, 0.059), (0.472, 0.02), (0.492, 0.015)],
                12,
            )
            g.ball(brass, x, y, z + 0.505, 0.0214, 7)
            for side in (-1, 1):
                # Two delicate stems climbing the etched shade.
                g.curve(
                    brass,
                    [
                        d * (r + s) + up * (z + v) + e * side * l
                        for s, v, l in [
                            (0.0, 0.061, 0.08),
                            (0.012, 0.157, 0.139),
                            (0.018, 0.236, 0.132),
                            (0.016, 0.31, 0.112),
                            (0.012, 0.43, 0.043),
                        ]
                    ],
                    0.0075,
                    5,
                )
            if abs((a * n / tau) % 4) < 0.001 or abs((a * n / tau) % 4 - 4) < 0.001:
                g.beam(brass, (x, y, z - 0.07), (0, 0, z - 0.08), 0.036, 7)
                p0 = d * (r - 0.066) + up * (z + 0.058)
                p1 = d * 0.15 + up * 20.92
                g.beam(bronze, p0, p1, 0.024, 6)
                for t in np.linspace(0.01, 0.99, 19):
                    g.ball(
                        brass,
                        p0[0] * (1 - t) + p1[0] * t,
                        p0[1] * (1 - t) + p1[1] * t,
                        p0[2] * (1 - t) + p1[2] * t,
                        0.0345,
                        6,
                        h=0.045,
                    )
            # Beaded festoons and cut crystal drops below the ring.
            pts = []
            for k in range(11):
                v = k / 10.0
                q = a + tau / n * v
                pos = vec(
                    [r * cos(q), r * sin(q), z - 0.264 - 0.204 * sin(v * pi) * (0.71 + 0.32 * r)]
                )
                pts.append(pos)
                g.ball(crystal, *pos, 0.023, 6, h=0.028)
                if k in (0, 3, 5, 7):
                    h0 = 0.165 if k == 5 else 0.118 if k == 0 else 0.084
                    drop(*pos, 0.039 if k == 5 else 0.028, h0)
            g.curve(brass, pts, 0.006, 4)
        for k, a in enumerate(unitring(n * 4)):
            d = vec([cos(a), sin(a), 0])
            p = d * (r + 0.026) + vec([0, 0, z - 0.121])
            g.ball(brass, *p, 0.044 if k % 2 else 0.034, 7, h=0.057)
            g.ball(crystal, *(p + d * 0.022), 0.029, 6, h=0.043)
        g.lathe(
            bronze,
            0,
            0,
            z,
            [
                (-0.258, 0.11),
                (-0.23, 0.242),
                (-0.174, 0.261),
                (-0.047, 0.279),
                (0.012, 0.311),
                (0.076, 0.208),
                (0.117, 0.086),
            ],
            24,
        )
    # Milk-glass centre with crown cap, external ribs and a stepped pendant.
    g.lathe(
        opal,
        0,
        0,
        14.68,
        [
            (-0.456, 0.074),
            (-0.397, 0.177),
            (-0.294, 0.247),
            (-0.18, 0.318),
            (-0.016, 0.36),
            (0.151, 0.338),
            (0.266, 0.24),
            (0.33, 0.143),
        ],
        56,
        12,
        0.029,
    )
    g.lathe(
        bronze,
        0,
        0,
        14.68,
        [
            (-0.643, 0.003),
            (-0.528, 0.087),
            (-0.494, 0.086),
            (-0.481, 0.141),
            (-0.436, 0.152),
            (-0.391, 0.192),
        ],
        28,
        8,
        0.049,
    )
    g.lathe(
        brass,
        0,
        0,
        14.68,
        [
            (0.221, 0.286),
            (0.241, 0.299),
            (0.259, 0.282),
            (0.302, 0.225),
            (0.341, 0.207),
            (0.387, 0.066),
        ],
        36,
    )
    for a in unitring(12):
        chain = [
            (r * cos(a), r * sin(a), 14.68 + z)
            for z, r in [
                (-0.427, 0.17),
                (-0.267, 0.292),
                (-0.125, 0.359),
                (0.016, 0.386),
                (0.117, 0.373),
                (0.266, 0.277),
            ]
        ]
        g.curve(brass, chain, 0.012, 5)
    drop(0, 0, 14.076, 0.066, 0.272)
    me = g.mesh("Gilded electrolier")
    col = next(c for c in D.collections if c.name.startswith("04 "))
    for x0 in [-155, -110, -65, -35, 35, 65, 95, 125, 155]:
        place(col, me, (x0, 0, 0))
    print("Lustres", len(me.polygons), round(time.time() - start, 3), flush=True)
