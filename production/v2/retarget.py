from performance import *
from atelier import J, BONES

# SOMA / Blender coordinate conversion
C = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])


def make_animation(actor, perf):
    p, r, c = perf
    N = len(p)
    F = np.arange(N)
    f = F / 24
    phase = actor["phase"]
    seated = actor["gesture"] in ("read", "rest", "listen")
    talking = actor["gesture"] in (
        "debate",
        "talk",
        "explain",
        "friend",
        "story",
        "tea",
        "listen",
        "greet",
        "indicate",
        "raise",
    )
    g = positions(p, r)
    m = np.tile(I, (N, len(J), 1, 1))
    m[:, :30] = r
    q = np.tile(J, (N, 1, 1))
    q[:, :30] = g
    wave = np.sin(2.748 * f + phase)
    u = actor["side"]

    def trans(j, i):
        return q[:, i] + m[:, i] @ (J[j] - J[i])

    def rx(a):
        return R.from_euler("X", np.broadcast_to(a, (N,))[:, None]).as_matrix()

    def ry(a):
        return R.from_euler("Y", np.broadcast_to(a, (N,))[:, None]).as_matrix()

    def rz(a):
        return R.from_euler("Z", np.broadcast_to(a, (N,))[:, None]).as_matrix()

    def past(x, k, s):
        a = filt(x, s, axis=0, mode="nearest")
        return a[np.maximum(F - k, 0)]

    # Blink pairs and small gaze leads around turns.
    angle = np.unwrap(np.arctan2(m[:, 6, 0, 2], m[:, 6, 2, 2]))
    pitch = m[:, 6, 1, 2]
    eyaw = np.clip(4.1 * np.gradient(angle), -0.18, 0.18) + 0.034 * np.tanh(
        6 * np.sin(4.24 * f + phase)
    )
    eyeheight = -0.039 * wave
    if actor["id"] in (60000, 60001, 30000, 30001):
        # Gaze leads the turn and holds on the other face.
        hold = smooth((np.abs(angle) - 0.279) / 0.466)
        eyaw = np.clip(4.1 * np.gradient(angle) + 0.355 * u * hold + 0.018 * wave, -0.456, 0.456)
        eyeheight = (0.048 if not actor["female"] else -0.005) * hold - 0.019 * wave
    for j in [8, 9]:
        m[:, j] = m[:, 6] @ ry(eyaw) @ rx(eyeheight)
    blink = np.zeros(N)
    rng = random.Random(actor["id"] * 1451 + 41)
    ti = rng.uniform(11, 78)
    while ti < N:
        blink = np.maximum(blink, np.exp(-(((F - ti) / 1.34) ** 2)))
        ti += rng.uniform(48, 113)
    q[:, 37] = trans(37, 6) + apply(
        m[:, 6], np.stack([0.0 * blink, -0.009 * blink, 0.001 * blink], 1)
    )
    m[:, 37] = m[:, 6]
    amount = smooth(0.54 + np.sin(3.25 * f + phase) * 0.67)
    jaw = (
        (0.044 + 0.043 * np.sin(24 * f + phase) * np.sin(5.72 * f) + 0.02 * wave) * amount
        if talking
        else 0.009 + 0.007 * wave
    )
    if actor["id"] in (60000, 60001, 30000, 30001):
        a, b = {
            60000: (-0.12, 1.16),
            60001: (1.21, 2.64),
            30000: (2.45, 3.98),
            30001: (4.15, 5.327),
        }[actor["id"]]
        amount = smooth((f - a) / 0.126) * smooth((b - f) / 0.212)
        jaw = (
            0.004
            + 0.006 * (wave + 1)
            + (0.039 + 0.028 * np.sin(25.19 * f + phase) + 0.022 * np.cos(18.95 * f + phase))
            * amount
        )
    m[:, 7] = m[:, 6] @ rx(jaw)
    # Shorten the very upright neck of the T reference, retaining the head's gaze.
    shift = apply(m[:, 4], np.array([0.0, -0.021, 0.002]))
    q[:, 5] += shift * 0.55
    for j in [6, 7, 8, 9, 37]:
        q[:, j] += shift
    # Gait-driven skirt rig. Vertical stabilization of the hem, separate tension on each side.
    heading = np.unwrap(np.arctan2(r[:, 0, 0, 2], r[:, 0, 2, 2]))
    warm = past(heading, 2, 1.18)
    sway = p[:, 0] - past(p[:, 0], 4, 2)
    for j, k, sig in [(30, 22, 1), (31, 26, -1)]:
        h = g[:, k + 1, 2] - p[:, 2]
        angle = past(h, 2, 1.59)
        if not actor["move"]:
            angle = angle * 0.23
        q[:, j] = trans(j, 1)
        q[:, j, 1] += (0.972 - p[:, 1]) * 0.71
        q[:, j, 0] -= sway * 0.43
        flutter = 0.012 * np.sin(6.8 * f + phase + sig) + 0.004 * wave
        m[:, j] = ry(warm * 0.51) @ rz(-0.5 * sway + flutter) @ rx(-0.262 * angle + flutter + 0.017)
        # Coat tails clear the moving hips.
        q[:, j + 2] = trans(j + 2, 0)
        lag = past(h, 1, 1.061)
        scale = 0.018 if seated else 0.73
        m[:, j + 2] = (
            ry(0.77 * warm) @ rx(0.053 - scale * lag + 0.025 * wave) @ rz(sig * 0.04 - sway * 0.18)
        )
    q[:, 34] = trans(34, 1)
    q[:, 34, 1] += (0.972 - p[:, 1]) * 0.73
    q[:, 34, 0] -= sway * 0.557
    m[:, 34] = (
        ry(past(heading, 4, 2.1) * 0.38)
        @ rz(-0.59 * sway + 0.014 * wave)
        @ rx(0.028 + 0.016 * np.sin(f * 6.7 + phase))
    )
    q[:, 35] = 0.5 * (g[:, 13] + g[:, 19]) + apply(m[:, 3], np.array([0, 0.091, 0.136]))
    m[:, 35] = ry(0.82 * np.unwrap(np.arctan2(m[:, 3, 0, 2], m[:, 3, 2, 2]))) @ rz(0.04 * wave)
    for j in [36, 38]:
        q[:, j] = trans(j, 6)
        m[:, j] = (
            m[:, 6] @ ry(-eyaw * 0.11) @ rx(0.027 * wave + 0.063 * (pitch - past(pitch, 3, 1)))
        )
    # Give the wrists purchase on the programme, or lace folded hands together at the waist.
    kind = actor["gesture"]

    def handaxis(side, direction, palm):
        x0 = unit(np.asarray(direction) * side)
        z0 = unit(np.cross(x0, -np.asarray(palm)))
        return np.stack([x0, np.cross(z0, x0), z0], 1)

    if kind in ("read", "study"):
        for a, j in [(1, 11), (-1, 17)]:
            wrist = q[:, 35] + apply(m[:, 35], np.array([0.159 * a, -0.11, -0.121]))
            reach(p, m, j, wrist)
            hand = handaxis(a, [-a * 0.49, 0.38, 0.79], [-a * 0.76, 0.59, -0.56])
            for l in (j + 2, j + 3, j + 4):
                m[:, l] = m[:, 35] @ hand
            q[:, j + 1 : j + 3] = positions(p, m)[:, j + 1 : j + 3]
    elif kind in ("poise", "friend", "folded", "tea") or (
        actor["female"] and not actor["move"] and kind in ("marvel", "watch", "ponder")
    ):
        centre = 0.5 * (g[:, 13] + g[:, 19])
        for a, j in [(1, 11), (-1, 17)]:
            w = 0.056 * wave + 0.036 * np.sin(f * 1.73 + phase)
            extra = np.stack([0.006 * wave, 0.006 * np.sin(3.7 * f + phase), 0.009 * wave], 1)
            wrist = centre + apply(
                m[:, 3], np.array([0.085 * a, 0.023 * a * u, 0.022 * a * u]) + a * u * extra
            )
            reach(p, m, j, wrist)
            hand = (
                handaxis(a, [-a * 0.829, -0.166, 0.52], [0, -0.854, -0.617])
                if a == u
                else handaxis(a, [-a * 0.75, -0.233, 0.661], [0, -0.577, -0.792])
            )
            for l in (j + 2, j + 3, j + 4):
                m[:, l] = m[:, 3] @ ry(w) @ hand
            q[:, j + 1 : j + 3] = positions(p, m)[:, j + 1 : j + 3]
    if actor["id"] == 30001:
        hand = handaxis(1, [-0.744, -0.252, 0.66], [0, -0.769, -0.626])
        for j in [13, 14, 15]:
            m[:, j] = m[:, 3] @ rz(0.045 * wave) @ hand
    if actor["id"] == 60001:
        # Fingers turn palm-up as he answers.
        val = smooth((f - 0.739) / 0.421) * smooth((2.44 - f) / 0.513)
        flick = val * (0.733 + 0.185 * np.sin(8.46 * f))
        for j in [19, 20, 21]:
            m[:, j] = m[:, j] @ rx(-flick) @ rz(0.061 * wave)
    if kind == "handbag":
        j = 13 if u > 0 else 19
        # A looped cord between the palm and the reticule, with delayed swing.
        lag = 0.188 * wave + 0.093 * np.sin(f * 5.7 + phase)
        q[:, 35] = q[:, j] + apply(m[:, j], np.array([u * 0.108, -0.042, -0.003]))
        m[:, 35] = ry(warm * 0.53) @ rz(-u * 0.061) @ rx(lag)
        q[:, 35, 0] += u * 0.024
    # Rotate about rest bone heads. Blender bones use an identity rest orientation.
    m = C @ m @ C.T
    q = (q - J) @ C.T
    Q = R.from_matrix(m.reshape(-1, 3, 3)).as_quat().reshape((N, len(J), 4))[:, :, [3, 0, 1, 2]]
    for j in range(1, N):
        Q[j, (Q[j] * Q[j - 1]).sum(1) < 0] *= -1
    return dict(
        loc=q.astype("f"),
        quat=Q.astype("f"),
        contacts=c.astype("f"),
        bind=J @ C.T,
        bones=np.array(BONES),
        fps=24,
    )


if __name__ == "__main__":
    for n, (kind, speed) in enumerate(
        [
            ("stroll", 1.2),
            ("poise", 1.06),
            ("indicate", 0),
            ("study", 0),
            ("read", 0),
            ("handbag", 0.947),
            ("explain", 0),
            ("friend", 0),
            ("rest", 0),
            ("raise", 0),
            ("stroll", 0.83),
            ("stroll", 1.38),
        ]
    ):
        a = person(120 + n, n % 2 == 1, kind, speed)
        d = np.load(f"tests/actor{n:02d}.npz")
        np.savez(f"tests/bake{n}.npz", **make_animation(a, (d["p"], d["m"], d["c"])))
