group("10  •  Fountain spray and flight")
# fine airborne mist catching the sun
R.seed(776)
for k in range(18):
    for j in range(70):
        a = U(0, tau)
        r = U(2.27, 3.24)
        ball(spray, r * cos(a), r * sin(a), U(0, 0.67), U(0.002, 0.006), U(0.004, 0.028), 6)
    o = flush("Fine spray")
    base = 700 + k * 2
    for f in range(base - 35, 912, 3):
        z = 4.1 - 4.3 * ((f - base) % 36 / 36) ** 2
        o.location.z = z
        o.rotation_euler.z = f * 0.008
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
# hills lit by the haze
for k in range(3):
    y = 235 + k * 137
    for j in range(75):
        x = (j - 42) * 18
        h = 13 + 7 * cos(x * 0.032 + k) + 6 * sin(x * 0.01) + U(-3, 3)
        ball(leaf[0], x, y, -26, 44, h + 26 + k * 9, 18)
flush("English countryside")
# the western ridge
col0 = list(D.objects)
for i in range(280):
    x = U(-478, 480)
    y = U(160, 391)
    copy(
        pick([q for q in col0 if q.name.startswith("English oak")][:5]),
        x,
        y,
        -6,
        U(-pi, pi),
        U(1.03, 2.45),
    )
# looping metallic highlight on the running water
t = spray.node_tree
q = next(n for n in t.nodes if n.type == "EMISSION")
pos = N(t, "NewGeometry").outputs["Position"]
drift = N(t, "VectorMath", operation="ADD")
plug(t, drift, 0, pos)
for f in [1, 1440]:
    drift.inputs[1].default_value = (0, 0, f * 0.112)
    drift.inputs[1].keyframe_insert("default_value", frame=f)
v = noise(t, drift.outputs[0], 5.3, 2)
plug(t, q, 1, op(t, "POWER", op(t, "MULTIPLY", v, 1.81), 4))
# sky highlights on polished bronze and brass
for mat in [bronze, gold, iron, green]:
    t = mat.node_tree
    g = next(n for n in t.nodes if n.type == "NEW_GEOMETRY")
    rr = vector(
        t,
        "REFLECT",
        vector(t, "MULTIPLY", g.outputs["Incoming"], (-1, -1, -1)),
        next(n for n in t.nodes if n.type == "BSDF_DIFFUSE").inputs["Normal"].links[0].from_socket,
    )
    ref = env(t, rr, 0.067 if mat == bronze else 0.187 if mat == gold else 0.027)
    ref = mix(
        t,
        "MULTIPLY",
        1,
        ref,
        (1, 0.655, 0.32, 1) if mat in (bronze, gold) else (0.6, 0.81, 0.95, 1),
    )
    n = next(n for n in t.nodes if n.type == "EMISSION")
    prev = n.inputs[0].links[0].from_socket
    plug(t, n, 0, mix(t, "ADD", 1, prev, ref))
# decorate pendant frames
for x in [35, 65, 95]:
    for z, r in [(18, 2.2), (16.6, 1.45), (15.36, 0.8)]:
        for j in range(64):
            a = j * tau / 64
            xx = x + r * cos(a)
            yy = r * sin(a)
            ball(bronze, xx, yy, z - 0.10, 0.056, 0.075, n=7)
            ball(gold, xx, yy, z - 0.10, 0.031, 0.041, n=7)
            h = 0.13 + 0.15 * abs(sin(4 * a))
            beam(gold, (xx, yy, z - 0.21), (xx, yy, z - 0.23 - h), 0.008)
            ball(trim, xx, yy, z - 0.23 - h, 0.041, 0.083, n=7)
            if j % 4 == 0:
                lathe(bronze, xx, yy, z - 0.04, [(0, 0.145), (0.082, 0.136), (0.15, 0.079)], 10)
                ball(gold, xx, yy, z + 0.403, 0.044, 0.058, 8)
        for dz in [-0.235, 0.033]:
            lathe(bronze, x, 0, z + dz, [(0, r + 0.02), (0.036, r + 0.02)], 64)
flush("Faceted drops")
# large opal lamps and statuary flank the entrance
for sign in (-1, 1):
    for i in range(5):
        x = sign * (26 + 9 * i)
        lampstand(x, -56.6, 0, 5.4)
        urn(x + 3, -58, 0, 1.82)
        urn(x - 3, -58, 0, 1.82)
    for j in range(3):
        x = sign * (7.5 + j * 5.7)
        plinth(x, -70, 0, 1.66, 1.53)
        stat(goth, x, -70, 1.53, 3.37, 0)
    for j in range(15):
        x = sign * (26 + j * 11.25)
        box(iron, x, -45.9, 4.52, 3.95, 2.15, 0.19)
        for dx in [-1.78, 1.78]:
            beam(iron, (x + dx, -46.8, 0), (x + dx, -46.8, 4.54), 0.095, 7)
            beam(white, (x + dx, -46.8, 3.74), (x + dx * 0.54, -46.8, 4.54), 0.07)
flush("Loggia")
# small flock over the skyline
for j in range(16):
    a = U(-34, 37)
    y = U(-95, -50)
    z = U(39, 56)
    ball(coal, 0, 0, 0, 0.22, 0.062, 7, 0.34)
    bird = flush("Swallow")
    for f in (1, 192, 1200, 1440):
        bird.location = (a + (f - 92 if f < 200 else f - 1300) * 0.31, y, z + f * 0.001)
        bird.keyframe_insert("location", frame=f)
    for sign in [-1, 1]:
        quad(
            coal,
            (-0.13, 0, 0),
            (0.15, 0, 0),
            (0.057, sign * 0.38, 0.047),
            (-0.18, sign * 0.65, 0.04),
        )
        wing = flush("Wing")
        wing.parent = bird
        for f in list(range(0, 195, 3)) + list(range(1198, 1445, 3)):
            wing.rotation_euler.x = sign * 0.74 * sin(f * 0.57 + j)
            wing.keyframe_insert("rotation_euler", index=0, frame=f)
