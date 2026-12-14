"""Distant gulls banking in the updraft on the garden facade."""

from arcade import *
from theatre import action, curve


def flight(s):
    old = [o for o in D.objects if o.name.startswith(("Swallow", "Wing"))]
    if old:
        D.batch_remove(old)
    col = collection("24  •  Flight over Sydenham Hill")
    feathers = "Ivory enamel"
    bill = "Brushed brass"
    g = Geo()
    g.ball(dark, 0, 0, 0, 0.206, 16, 0.079, 0.064)
    g.ball(feathers, 0.067, 0.0, 0.026, 0.152, 14, 0.065, 0.055)
    g.ball(feathers, 0.19, 0.0, 0.048, 0.075, 14, 0.058, 0.062)
    g.beam(bill, (0.234, 0, 0.036), (0.317, 0, 0.033), 0.023, 7, 0.006)
    g.rows(
        iron,
        [
            [[-0.145, y, 0.011] for y in [-0.047, 0.047]],
            [[-0.343, y, 0.046] for y in [-0.116, 0.116]],
        ],
        False,
        False,
    )
    body = g.mesh("Flight • gull")
    wings = []
    for side in [-1, 1]:
        path = [
            [0.074, 0.251, 0.0, -0.026],
            [0.131, 0.213, 0.209, 0.048],
            [0.128, 0.151, 0.352, 0.062],
            [0.065, 0.128, 0.447, 0.032],
            [-0.134, 0.027, 0.701, -0.017],
        ]
        for i in range(4):
            pts = []
            for x, w, y, z in path[i : i + 2]:
                pts.append(
                    [
                        [x - w * t, y * side, z + 0.039 * w * sin(pi * t)]
                        for t in np.linspace(0, 1, 4)
                    ]
                )
            g.rows(iron if i == 3 else "Silver fillets", pts, True, False, side < 0)
        for k in range(5):
            g.beam(
                dark,
                (0.032 - 0.021 * k, 0.449 * side, 0.027),
                (-0.116 - 0.023 * k, (0.708 - 0.032 * k) * side, -0.029 - 0.003 * k),
                0.015,
                4,
                0.0036,
            )
        wings.append(g.mesh("Flight • primaries"))
    rnd = random.Random(715)
    u = rnd.uniform
    for i in range(16):
        bird = place(col, body, scale=u(0.642, 0.939), animated=True)
        tips = [place(col, k, animated=True) for k in wings]
        for ob in tips:
            ob.parent = bird
        frames = []
        locations = []
        attitudes = []
        sweeps = []
        strokes = []
        for f0, f1 in [(1, 192), (1201, 1440)]:
            f = np.arange(f0 - 1, f1 + 2, dtype="f")
            t = (f - (f0 + f1) * 0.5) / 24.0
            frames.extend(f)
            p = u(0.1, tau)
            speed = u(6.8, 10.31)
            drift = u(0.057, 0.268)
            omega = u(0.352, 0.797)
            x = u(-39.0, 32.0) + speed * t + 2.13 * np.sin(p + 0.69 * t)
            y = u(-97.0, -78.0) + u(-0.58, 1.415) * t + 5.41 * np.sin(p + omega * t)
            height = u(37.0, 58.0) + u(-0.7, 0.77) * t + 2.63 * np.sin(0.62 * t + p * 2.0)
            freq = u(2.21, 3.276)
            flaps = np.clip(
                0.28 + 1.487 * np.cos(p + u(1.51, 2.647) * t) + 0.518 * np.sin(t * 4.71 + p),
                0.0,
                1.0,
            )
            phase = (freq * t + 0.095 * np.sin(t * 3.67) + p) * tau
            z = height + 0.031 * np.cos(phase) * flaps
            pitch = -np.arctan2(np.gradient(z), np.gradient(x))
            yaw = np.arctan2(np.gradient(y), np.gradient(x))
            roll = np.arctan(np.gradient(yaw) * 24.0 * speed / 9.81)
            locations.extend(zip(x, y, z))
            attitudes.extend(zip(roll, pitch, yaw))
            strokes.extend(0.148 + 0.049 * np.sin(p + 3.22 * t) + 0.651 * np.sin(phase) * flaps)
            sweeps.extend(0.157 * (1.0 - np.cos(phase - 0.63)) * flaps)
        bag = action(bird, "Flight • wheel over the transept")
        for j in range(3):
            curve(bag, "location", j, frames, vec(locations)[:, j])
            curve(bag, "rotation_euler", j, frames, vec(attitudes)[:, j])
        for sign, ob in zip([-1, 1], tips):
            bag = action(ob, "Flight • glide and stroke")
            curve(bag, "rotation_euler", 0, frames, sign * vec(strokes))
            curve(bag, "rotation_euler", 2, frames, sign * vec(sweeps))
    print("Flight", len(col.objects), flush=True)
