# jets, wind blown spindrift and rebounding drops
group("12  •  Aerated water")
R.seed(224)
for k in range(28):
    for j in range(74):
        a = U(0, tau)
        r = U(3.04, 3.28) if j % 3 else U(5.8, 6.04)
        offset = U(-0.067, 0.067)
        ball(spray, r * cos(a), r * sin(a), offset, U(0.0025, 0.012), U(0.004, 0.023), 6)
    o = flush("Ballistic splash")
    height = U(0.087, 0.32)
    phase = U(0, 31)
    period = round(2 * sqrt(2 * height / 9.81) * 24) + 2
    for f in range(690, 899):
        v = ((f + phase) % period) / period
        o.location.z = 0.487 + height * 4 * v * (1 - v)
        o.rotation_euler.z = (v - 0.5) * 0.05
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", index=2, frame=f)
for k in range(40):
    for j in range(110):
        a = U(0, tau)
        d = U(2.11, 2.27)
        ball(spray, d * cos(a), d * sin(a), U(-0.14, 0.15), U(0.0025, 0.009), U(0.008, 0.061), 6)
    o = flush("Water veil")
    phase = U(0, 21)
    period = U(22.5, 23.6)
    for f in range(695, 894):
        t = ((f + phase) % period) / period
        o.location.z = 4.34 + 0.19 * t - 4.24 * t * t
        o.scale.x = o.scale.y = 1 + 0.485 * t
        o.rotation_euler.z = k * 0.37 + f * 0.0015
        o.keyframe_insert("scale", frame=f)
        o.keyframe_insert("location", index=2, frame=f)
        o.keyframe_insert("rotation_euler", index=2, frame=f)
