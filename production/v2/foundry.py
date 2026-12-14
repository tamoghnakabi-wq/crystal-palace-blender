"""Cast-iron brackets and floor details on the upper walk."""

from arcade import *


def foundry(s):
    col = collection("22  •  Upper walk and column collars")
    seen = set()
    for ob in D.objects:
        if ob.name.startswith("Visitor 60005"):
            for slot in ob.material_slots:
                if slot.material.name.startswith("Wardrobe | dress"):
                    slot.link = "OBJECT"
                    slot.material = material("dress4")
        if ob.name.startswith("Gallery module") and ob.data not in seen:
            me = ob.data
            seen.add(me)
            me.materials.append(D.materials["Parquet"])
            for p in me.polygons:
                if p.normal.z > 0.95 and abs(p.center.z - 7.47) < 0.001 and p.area > 80.0:
                    p.material_index = len(me.materials) - 1
                    print("Upper parquet", p.area)
            me.update()
    g = Geo()
    # Cast sockets confine the flutes, which die into plain collars.
    for z, r, v in [(7.49, 0.32, 1.0), (13.54, 0.29, -1.0)]:
        rows = [
            (0.0, r + 0.036),
            (0.043, r + 0.04),
            (0.062, r + 0.017),
            (0.11, r + 0.003),
            (0.13, r + 0.006),
            (0.169, r - 0.005),
            (0.237, r - 0.048),
            (0.306, 0.24),
            (0.331, 0.245),
            (0.35, 0.237),
            (0.356, 0.195),
        ]
        g.lathe(iron, 0, 0, z, [(v * dz, w) for dz, w in rows[:: int(v)]], 32)
        for d in [0.071, 0.213]:
            w = r + (0.019 if d < 0.1 else -0.01)
            g.lathe(
                bronze,
                0,
                0,
                z + v * d,
                [(-0.016, w - 0.03), (-0.009, w), (0.013, w), (0.02, w - 0.03)],
                24,
            )
        for a in unitring(12):
            g.ball(brass, r * cos(a), r * sin(a), z + v * 0.122, 0.029, 7)
    g.lathe(
        iron,
        0,
        0,
        0,
        [(7.81, 0.232), (8.341, 0.221), (12.794, 0.212), (13.209, 0.225)],
        60,
        15,
        0.031,
    )
    for z in (8.47, 8.53, 12.41, 12.447, 13.063):
        g.lathe(
            bronze if z > 12.42 or z == 8.47 else iron,
            0,
            0,
            z,
            [(-0.021, 0.21), (-0.011, 0.238), (0.01, 0.24), (0.022, 0.214)],
            24,
        )
    for k in [-1, 1]:
        # Swept ironwork and a raised central boss between the column and roof purlins.
        for mat, r, y in [(iron, 0.051, 0.0), (brass, 0.013, -0.046)]:
            a = np.linspace(pi / 2, pi, 20)
            g.curve(
                mat, [(k * (1.516 + 1.367 * cos(t)), y, 13.151 + 1.37 * sin(t)) for t in a], r, 6
            )
        g.beam(iron, (0.0, 0.0, 13.456), (k * 1.29, 0.0, 14.731), 0.055, 7)
        g.beam(iron, (k * 0.379, 0.0, 13.831), (k * 0.379, 0.0, 14.691), 0.038, 6)
        g.curve(
            iron,
            [
                (k * (0.566 + 0.149 * cos(t)), 0, 14.276 + 0.153 * sin(t))
                for t in np.linspace(0, tau, 19)
            ],
            0.027,
            6,
        )
        for h in [13.948, 14.439]:
            g.ball(brass, k * 0.385, -0.02, h, 0.052, 8)
    socket = g.mesh("Column • fluted casting")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for j in range(24):
                x = sx * (21 + j * 216 / 29.0)
                place(col, socket, (x, sy * 15, 0.0), 0 if sy > 0 else pi)
    # Discrete joints at each light in the glazed roof. The joiners sit over the ribs.
    g = Geo()
    for y in np.arange(-16.5, -29.5, -1.5):
        g.box(iron, 0, y, 14.703, 0.462, 0.246, 0.185)
        for dx in [-0.145, 0.145]:
            g.ball(bronze, dx, y, 14.605, 0.035, 7)
    ties = g.mesh("Column • glasshouse clips")
    for j in range(1, 22):
        place(col, ties, (21 + j * 7.5, 0, 0))
    print("Installed", len(col.objects), "gallery castings", flush=True)
