from bricks import *
import random


def smooth(a):
    a = np.clip(a, 0.0, 1.0)
    return a * a * (3.0 - 2.0 * a)


def norm(a):
    return np.linalg.norm(a, axis=-1)


def shortest(a, b):
    a = unit(a)
    b = unit(b)
    u = np.cross(a, b)
    d = (a * b).sum(axis=-1)
    rv = u / np.maximum(norm(u)[..., None], 1.0e-8) * np.arccos(np.clip(d, -1, 1))[..., None]
    return R.from_rotvec(rv.reshape(-1, 3)).as_matrix().reshape(rv.shape + (3,))


def two_bone(root, mid, tip, goal, l1, l2, bias):
    d = goal - root
    length = np.clip(norm(d), abs(l1 - l2) + 0.001, l1 + l2 - 0.0005)
    axis = unit(d)
    bend = mid - root + bias
    bend = unit(bend - axis * (axis * bend).sum(axis=-1, keepdims=True))
    along = (length**2 + l1 * l1 - l2 * l2) / (2 * length)
    perp = np.sqrt(np.maximum(0, l1 * l1 - along * along))
    el = root + axis * along[..., None] + bend * perp[..., None]
    end = root + axis * length[..., None]
    return shortest(mid - root, el - root), shortest(tip - mid, end - el)


def reach(p, m, i, target, pole=0.04):
    g = positions(p, m)
    sign = 1 if i == 11 else -1
    a, b = two_bone(
        g[..., i, :],
        g[..., i + 1, :],
        g[..., i + 2, :],
        target,
        0.28916,
        0.270263,
        np.array([pole * sign, -0.21, -0.092]),
    )
    m[..., i, :, :] = a @ m[..., i, :, :]
    m[..., i + 1 : i + 5, :, :] = b[..., None, :, :] @ m[..., i + 1 : i + 5, :, :]


def legik(p, m, i, goal):
    g = positions(p, m)
    a, b = two_bone(
        g[..., i, :],
        g[..., i + 1, :],
        g[..., i + 2, :],
        goal,
        0.433003,
        0.424241,
        np.array([0.014 if i == 22 else -0.014, 0, 0.060]),
    )
    m[..., i, :, :] = a @ m[..., i, :, :]
    m[..., i + 1, :, :] = b @ m[..., i + 1, :, :]


def soften_rot(rot, sigma):
    return orth(filt(rot, sigma, axis=0, mode="nearest"))


def guide(actor, t):
    # Pose controls in metres, using a relaxed contrapposto for stationary visitors.
    walk = actor["move"]
    vel = actor["speed"]
    style = actor["style"]
    kind = actor["gesture"]
    phase = actor["phase"]
    f = actor["female"]
    o = actor["side"]
    seated = kind in ("rest", "read", "listen")
    glance = actor.get("gaze", 1)
    tempo = actor.get("tempo", 1.0)
    wave = sin(t * 2.272 * tempo + phase)
    sway = sin(t * 1.456 * tempo + phase * 1.3)
    dip = cos(t * 3.11 + phase * 2)
    look = o * (0.06 + 0.54 * smooth((sin(t * 1.736 + phase) + 0.12) / 0.94)) * glance
    pitch = -0.088 - 0.162 * smooth((cos(t * 1.03 + phase * 2) + 0.21) / 0.88) + 0.043 * dip
    talk = kind in ("explain", "debate", "listen", "friend", "story", "tea", "greet")
    # On the balcony the woman starts to speak. Her companion turns to her a moment later.
    moment = t - actor["offset"] / 30
    number = actor["id"]
    if number in (60000, 60001, 30000, 30001):
        if number == 60000:
            glance = smooth((moment + 0.18) / 0.648) * smooth((1.93 - moment) / 0.465)
            look = 0.048 + 0.967 * glance + 0.073 * sway - 0.158 * smooth((moment - 2.2) / 0.75)
            pitch = -0.072 - 0.184 * glance + 0.039 * dip - 0.087 * sin(moment * 9.5) * glance
        elif number == 60001:
            glance = smooth((moment - 0.186) / 0.55) * smooth((2.31 - moment) / 0.605)
            look = -0.059 - 1.058 * glance + 0.046 * wave
            pitch = (
                -0.038
                + 0.186 * glance
                + 0.028 * dip
                + 0.137 * glance * sin((moment - 1.28) * 10.62) * smooth((moment - 0.99) / 0.33)
            )
        elif number == 30000:
            glance = smooth((moment - 2.181) / 0.77) * smooth((4.68 - moment) / 0.71)
            look = 0.06 + 0.951 * glance + 0.136 * sway
            pitch = -0.094 + 0.178 * glance - 0.046 * dip
        else:
            glance = smooth((moment - 2.802) / 0.58) * smooth((5.076 - moment) / 0.96)
            look = -0.042 - 0.909 * glance + 0.118 * sway
            pitch = -0.115 - 0.065 * glance + 0.044 * dip
    if walk:
        p, m = pose(t, vel, actor["period"], 0, style, look)
        h = t * tau / actor["period"]
        p[0] += 0.046 * sin(t * 1.3 + phase)
        m[3] = y(0.13 * look) @ m[3]
        m[6] = x(pitch * 0.72 + 0.082) @ m[6]
        if number in (60000, 60001, 30000, 30001):
            m[6] = y(look + 0.027 * cos(h)) @ x(pitch) @ z(0.026 * wave + 0.033 * o * glance)
            m[5] = y(0.664 * look) @ x(0.51 * pitch) @ z(0.036 * o * glance)
            m[4] = y(0.304 * look) @ x(0.057 + 0.165 * pitch)
    else:
        moment = actor["lean"] + 0.014 * wave
        shift = actor["shift"] + 0.013 * sway
        p = np.array([shift, 0.992 + 0.004 * dip, 0.013 * sway])
        if seated:
            p = np.array([0.004 * sway, 0.548, -0.014 + 0.013 * wave])
            moment += 0.134
        if kind in ("study", "read", "rest"):
            pitch = 0.365 + 0.118 * sway
            look = 0.095 * sway
            moment += 0.146 if seated else 0.048
        if kind in ("marvel", "indicate", "raise"):
            pitch = -0.24 - 0.232 * smooth(0.55 + 0.61 * sway)
            look = o * (0.31 + 0.24 * wave)
        if talk:
            look = o * (0.135 + 0.12 * wave + 0.39 * smooth(1.95 * sway - 0.76))
            pitch = (
                0.046
                + 0.092 * dip
                + (
                    0.104 * sin(t * 5.67 + phase) * smooth(sway + 0.6)
                    if kind in ("listen", "friend")
                    else 0
                )
            )
        m = np.tile(I, (30, 1, 1))
        m[0] = y(actor["hips"]) @ z(-shift * 1.19) @ x(0.076 if not seated else -0.17)
        m[1] = y(actor["hips"] * 0.51) @ z(-shift * 0.75) @ x(moment * 0.27)
        m[2] = y(look * 0.11) @ x(moment * 0.67)
        m[3] = y(0.265 * look + 0.13 * actor["hips"] + 0.031 * wave) @ z(shift * 0.92) @ x(moment)
        m[4] = y(0.37 * look) @ x(moment * 0.57 + pitch * 0.31)
        m[5] = y(0.683 * look) @ x(moment * 0.18 + pitch * 0.66)
        m[6] = y(look) @ x(pitch) @ z(0.063 * wave)
        for a, j, k in [(1, 10, 22), (-1, 16, 26)]:
            m[j] = m[3] @ y(0.065 * a) @ z(-0.022 * a)
            m[j + 1] = x(0.108 + 0.076 * sway * a) @ z(-a * (1.398 + 0.029 * style))
            m[j + 2] = x(-0.22 + 0.058 * wave) @ z(-a * 1.543)
            m[j + 3 : j + 6] = m[j + 2] @ z(a * 0.124)
            m[k] = x(-1.63 if seated else -0.28)
            m[k + 1] = x(0.087 if seated else 0.195)
            m[k + 2 : k + 4] = y(a * (0.144 + actor["stance"] * 0.4))
            legik(
                p,
                m,
                k,
                np.array(
                    [
                        a * (0.103 + actor["stance"]),
                        0.077,
                        (0.5 if seated else 0.022) + a * actor["split"],
                    ]
                ),
            )
    m[7:10] = m[6]
    for side, j in [(1, 11), (-1, 17)]:
        active = side == o
        q = 0.5 + 0.5 * sin(t * 2.101 * tempo + phase)
        amount = smooth(1.4 * q - 0.18)
        target = None
        if kind == "read" or kind == "study":
            target = [
                side * 0.145,
                1.139 + 0.024 * wave - (0.459 if seated else 0),
                0.369 + 0.043 * sway,
            ]
        elif seated:
            target = [side * (0.159 + 0.041 * q), 0.607 + 0.024 * wave, 0.313 + side * 0.055 * sway]
            if active and kind == "listen":
                target = [side * 0.191, 0.661 + 0.074 * q, 0.28 + 0.071 * wave]
        elif kind in ("indicate", "raise") and active:
            target = [side * (0.239 + 0.146 * wave), 1.308 + 0.32 * amount, 0.352 + 0.12 * amount]
            if kind == "raise":
                target = [side * (0.17 + 0.04 * q), 1.61 + 0.079 * amount, 0.223 + 0.024 * sway]
        elif talk and active:
            target = [
                side * (0.193 + 0.091 * wave),
                1.043 + 0.217 * amount + 0.076 * dip,
                0.284 + 0.139 * q,
            ]
            if kind == "friend":
                target = [0.147 * side, 1.123 + 0.043 * dip, 0.229 + 0.06 * q]
            if kind == "greet":
                target = [0.347 * side, 1.338 + 0.29 * amount, 0.227 + 0.047 * wave]
            if kind == "story":
                target = [side * (0.134 + 0.199 * q), 1.053 + 0.324 * amount, 0.275 + 0.08 * wave]
        elif (f and not walk) or kind in ("folded", "tea", "friend") or (f and kind == "poise"):
            target = [
                side * (0.075 + 0.012 * q),
                1.082 + 0.025 * wave + 0.031 * side,
                0.198 + 0.027 * sway,
            ]
        elif kind in ("ponder", "watch") and active:
            target = (
                [side * 0.161, 1.211 + 0.038 * wave, 0.215 + 0.011 * sway]
                if kind == "watch"
                else [side * 0.089, 1.497 + 0.041 * wave, 0.198 + 0.018 * sway]
            )
        elif kind == "handbag" and active:
            target = [side * 0.315, 0.886 + 0.016 * dip, 0.086 + 0.054 * wave]
        elif f and walk:
            target = [
                side * (0.26 + 0.037 * q),
                0.924 + 0.019 * wave,
                0.135 + 0.115 * side * cos(h),
            ]
        if number == 60001 and active:
            # A short movement of one hand accompanies the gentleman's reply.
            a = smooth((moment - 0.55) / 0.53) * smooth((2.69 - moment) / 0.63)
            if a > 0.003:
                start = positions(p, m)[j + 2] - p * [1, 0, 1]
                target = (1.0 - a) * start + a * np.array(
                    [
                        side * (0.149 + 0.031 * wave),
                        1.158 + 0.064 * sin(moment * 9.08),
                        0.318 + 0.059 * wave,
                    ]
                )
        if number == 30001 and not active:
            target = [side * (0.113 + 0.042 * q), 1.067 + 0.036 * sway, 0.204 + 0.026 * wave]
        if target is not None:
            goal = np.array(target) + p * [1, 0, 1]
            if f:
                goal[0] += side * 0.035
            reach(p, m, j, goal, 0.114 if f else 0.064)
            if number == 30001 and not active:
                m[j + 2 : j + 5] = y(side * 0.56) @ z(-side * 2.706)
            if kind in ("read", "study", "folded", "tea", "poise", "friend") or (f and not walk):
                m[j + 2 : j + 5] = y(side * 1.12) @ z(-side * 2.641)
    return p, m


def locks(p, m, c, actor):
    # Plant heels and metatarsals, retaining natural roll on toe-off.
    g = positions(p, m)
    length = len(p)
    f = np.arange(length)
    goals = []
    for side, k in [(1, 22), (-1, 26)]:
        idx = 0 if side == 1 else 2
        foot = k + 2
        sign = side
        centre = g[:, foot].copy()
        yaw = np.arctan2(m[:, foot, 0, 2], m[:, foot, 2, 2])
        pitch = np.arctan2(
            -m[:, foot, 1, 2], np.sqrt(m[:, foot, 0, 2] ** 2 + m[:, foot, 2, 2] ** 2)
        )
        if not actor["move"]:
            yaw = yaw * 0 + side * (0.144 + actor["stance"] * 0.4)
            pitch[:] = 0
            centre[:] = np.array(
                [
                    side * (0.103 + actor["stance"]),
                    0.08,
                    (0.5 if actor["gesture"] in ("read", "rest", "listen") else 0.022)
                    + side * actor["split"],
                ]
            )
        else:
            times = f / 30
            yaw = filt(np.unwrap(yaw), 2.12, mode="nearest")
            yaw = np.clip(yaw, -0.29, 0.29)
            pitch = filt(pitch, 0.86, mode="nearest")
            step = actor["period"] * 30
            for strike in np.arange((-step if side == 1 else -0.5 * step), length, step):
                ph = (f - strike) / step
                live = (ph > 0.1) & (ph < 0.41)
                if not np.any(live):
                    continue
                contact = smooth((ph + 0.116) / 0.168) * smooth((0.67 - ph) / 0.126)
                heel, toe = c[:, idx], c[:, idx + 1]
                known = (
                    filt(np.maximum(heel, toe), 1.15, mode="nearest")
                    * smooth((ph + 0.06) / 0.079)
                    * smooth((0.7 - ph) / 0.093)
                )
                contact = np.maximum(contact, known)
                flat = smooth((ph + 0.006) / 0.105) * smooth((0.519 - ph) / 0.147)
                yaw += (np.median(yaw[live]) - yaw) * contact
                pitch *= 1.0 - flat
                votes = (0.04 + np.minimum(heel, toe))[live]
                pos = np.average(centre[live], 0, weights=votes)
                along = np.stack((np.sin(yaw), np.zeros(length), np.cos(yaw)), axis=1)
                travel = 0.143 * (1 - np.cos(pitch)) + 0.073 * np.sin(pitch)
                target = pos + along * travel[:, None]
                centre[:, [0, 2]] = (
                    centre[:, [0, 2]] + (target[:, [0, 2]] - centre[:, [0, 2]]) * contact[:, None]
                )
                centre[:, 1] += (0.077 - centre[:, 1]) * contact
        rm = (
            R.from_euler("Y", yaw[:, None]).as_matrix()
            @ R.from_euler("X", pitch[:, None]).as_matrix()
        )
        toe = (
            R.from_euler("Y", yaw[:, None]).as_matrix()
            @ R.from_euler("X", np.minimum(pitch, 0.017)[:, None]).as_matrix()
        )
        m[:, foot] = rm
        m[:, foot + 1] = toe
        # Hard floor for heel, sole and articulated toe.
        sole0 = apply(rm, np.array([0, -0.075, -0.059]))
        sole1 = apply(rm, np.array([0, -0.074, 0.132]))
        sole2 = apply(rm, offs[foot + 1]) + apply(toe, np.array([0, -0.024, 0.076]))
        minY = -np.minimum.reduce([a[:, 1] for a in (sole0, sole1, sole2)])
        centre[:, 1] = np.maximum(minY, centre[:, 1] - 0.003)
        goals.append(centre)
    h = np.zeros(length)
    for k, goal in zip((22, 26), goals):
        d = g[:, k] - goal
        h = np.maximum(
            h, d[:, 1] - np.sqrt(np.maximum(0.03, 0.855**2 - d[:, 0] ** 2 - d[:, 2] ** 2))
        )
    p[:, 1] -= np.maximum(filt(h, 1.6), h - 0.003)
    for k, goal in zip((22, 26), goals):
        legik(p, m, k, goal)
    return p, m


def perform(actor, frames):
    # Predict consecutive motions from authored pose windows. One timeline second is 30 SOMA evaluations.
    total = int(np.ceil((frames + 1) * 30 / 24)) + 47
    model = []
    stride_choices = [9, 10, 11, 12]
    period = actor["period"]
    walk = actor["move"]
    idx = 0
    f = lambda t: guide(actor, t)
    rng = random.Random(actor["id"])
    while idx < total:
        n = round((period * 30 + 7) / 4) if walk else rng.choice([10, 11, 12, 13, 14, 15])
        num = n * 4 - 7
        pre = batch(f, (idx + np.arange(-3, 1)) / 30)
        post = batch(f, (idx + num + np.arange(0, 4)) / 30)
        p, m, c = infer(pre, post, [n], True)
        model.append([p[:-1], m[:-1], c[:-1]])
        idx += num
    p, m, c = [np.concatenate(a) for a in zip(*model)]
    # Smooth only the small matching corrections at the joins.
    p = filt(p, 1.28, axis=0, mode="nearest")
    m = soften_rot(m, 1.19)
    count = len(p)
    t = np.arange(count) / 30
    key = np.arange(0, count + 4, 4)
    a, r = batch(f, key / 30)
    from scipy.interpolate import CubicSpline

    controls = orth(CubicSpline(key, r)(np.arange(count)))
    # Restrict the variable head rotation to preserve eyelines. Small adjustments maintain garment clearance.
    alpha = np.zeros((1, 30))
    alpha[:, 4:10] = 0.538
    if actor["female"]:
        alpha[:, 11:22] = 0.48
    if actor["gesture"] in (
        "read",
        "study",
        "poise",
        "folded",
        "tea",
        "friend",
        "handbag",
        "ponder",
        "raise",
    ):
        alpha[:, 11:22] = 0.69
    if actor["gesture"] in ("rest", "listen", "read"):
        alpha[:, 22:] = 0.81
    if actor["id"] in (60000, 60001, 30000, 30001):
        alpha[:, 4:10] = 0.874
    m = slerp(m, controls, alpha)
    p, m = locks(p, m, c, actor)
    # Time sample at 24 frames with a unique start phase.
    t0 = actor["offset"]
    sample = t0 + np.arange(frames) * 1.25
    whole = sample.astype(int)
    frac = sample - whole
    a = whole
    b = whole + 1
    P = p[a] + (p[b] - p[a]) * frac[:, None]
    M = slerp(m[a], m[b], frac[:, None])
    P[:, 2] -= P[frames // 2, 2]
    return P, M, c[whole]


def person(n, female, kind="walk", speed=1.1, side=None, period=None):
    rng = random.Random(n * 23627 + 96)
    u = rng.uniform
    walk = speed > 0
    period = period or (37 / 30 if speed < 1.05 else 33 / 30)
    if walk and kind == "walk":
        kind = "stroll" if not female else rng.choice(["poise", "stroll", "handbag", "poise"])
    return dict(
        id=n,
        move=walk,
        gesture=kind,
        speed=speed,
        period=period,
        female=female,
        side=side or rng.choice([-1, 1]),
        phase=u(0, tau),
        tempo=u(0.841, 1.13),
        offset=rng.randint(4, 33),
        style=u(-0.78, 0.82),
        lean=u(0.005, 0.093),
        shift=u(-0.044, 0.044),
        hips=u(-0.197, 0.197),
        stance=u(-0.026, 0.039),
        split=u(-0.113, 0.114),
    )


if __name__ == "__main__":
    Path("tests").mkdir(exist_ok=True)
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
        actor = person(120 + n, n % 2 == 1, kind, speed)
        p, m, c = perform(actor, 192)
        G = positions(p, m)
        delt = norm(np.diff(G, axis=0))
        print(
            n,
            kind,
            "root",
            p[:, 1].min().round(3),
            p[:, 1].max().round(3),
            "toeY",
            G[:, [25, 29], 1].min().round(3),
            "headspeed",
            round(delt[:, 6].max() * 24, 2),
            "hand",
            round(delt[:, [13, 19]].max() * 24, 2),
            "foot",
            round(delt[:, [24, 28]].max() * 24, 2),
            flush=True,
        )
        np.savez(f"tests/actor{n:02d}.npz", p=p, m=m, c=c, g=G)
