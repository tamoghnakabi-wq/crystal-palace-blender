"""Local MotionBricks SOMA adapter for the Crystal Palace production.
SOMA interface for NVIDIA MotionBricks. See the upstream terms for code and weights.
Right handed axes: +X anatomical left, +Y up, +Z forward. Positions in metres.
"""

import os, sys, time, json, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d as filt
from math import sin, cos, atan2, sqrt, acos, pi, tau
from functools import lru_cache

here = Path(__file__).resolve().parent
MB = Path(os.environ.get("MOTIONBRICKS_PACKAGE", here / "nvidia" / "motionbricks"))
modelpath = MB / "assets/onnx/soma/mmm_v6_soma_fp32.onnx"
if not modelpath.is_file():
    modelpath = here / "nvidia/motionbricks/assets/onnx/soma/mmm_v6_soma_fp32.onnx"
bind = np.load(here / "bind.npz")
base = bind["positions"] * 0.01
names = list(bind["names"])
parents = bind["parents"].copy()
parents[[14, 15, 20, 21]] = [13, 13, 19, 19]
offs = base - base[parents]
offs[0] = 0
I = np.eye(3)


def x(a):
    s = sin(a)
    c = cos(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def y(a):
    s = sin(a)
    c = cos(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def z(a):
    s = sin(a)
    c = cos(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def apply(A, b):
    return (A @ b[..., None])[..., 0]


def tr(a):
    return a.swapaxes(-1, -2)


def positions(p, m):
    a = np.empty(m.shape[:-1])
    a[..., 0, :] = p
    for i in range(1, 30):
        a[..., i, :] = a[..., parents[i], :] + m[..., parents[i], :, :] @ offs[i]
    return a


def local(m):
    r = tr(m[..., parents, :, :]) @ m
    r[..., 0, :, :] = m[..., 0, :, :]
    return r


def world(l):
    m = l.copy()
    for i in range(1, 30):
        m[..., i, :, :] = m[..., parents[i], :, :] @ l[..., i, :, :]
    return m


def slerp(a, b, t):
    d = tr(a) @ b
    w = R.from_matrix(d.reshape(-1, 3, 3)).as_rotvec().reshape(d.shape[:-1])
    return a @ R.from_rotvec((w * np.asarray(t)[..., None]).reshape(-1, 3)).as_matrix().reshape(
        (-1,) + d.shape[1:]
    )


def orth(a):
    u = unit(a[..., 0])
    w = unit(np.cross(u, a[..., 1]))
    return np.stack([u, np.cross(w, u), w], axis=-1)


def pose(t, speed=1.23, period=1.08, phase=0, style=0, look=0):
    h = t * tau / period + phase
    q = cos(h)
    r = np.tile(I, (30, 1, 1))
    p = np.array([0.025 * sin(h - 0.3), 0.969 - 0.019 * cos(2 * h - 0.31), speed * t])
    r[0] = y(-0.099 * q) @ z(-0.038 * sin(h)) @ x(0.044)
    r[1] = y(-0.056 * q) @ z(-0.018 * sin(h)) @ x(0.023)
    r[2] = y(0.009 * q) @ x(0.028)
    r[3] = y(0.096 * q) @ z(0.025 * sin(h)) @ x(0.018)
    r[4] = y(0.053 * q + 0.26 * look) @ x(0.075)
    r[5] = y(0.035 * q + 0.60 * look) @ x(0.028)
    r[6] = y(0.034 * q + look) @ x(-0.032)
    r[7:10] = r[6]
    for i, (side, shoulder, leg) in enumerate([(1, 10, 22), (-1, 16, 26)]):
        g = h + i * pi
        stance = (g / tau) % 1
        # heel strike to toe off
        stride = period * speed
        if stance < 0.59:
            ft = (0.26 - stance) * stride
            heel = (
                0.072
                + 0.016 * max(1 - stance * 12, 0)
                + 0.068 * max(0, (stance - 0.46) / 0.13) ** 1.95
            )
            tilt = -0.22 * max(0, 1 - stance * 11) + 0.85 * max(0, (stance - 0.46) / 0.13) ** 1.6
        else:
            u = (stance - 0.59) / 0.41
            ft = (0.26 - 0.59 * (1 + cos(pi * u)) * 0.5 - 0.055 * sin(2 * pi * u)) * stride
            heel = 0.14 - 0.052 * u + 0.074 * sin(pi * u) ** 1.5
            tilt = 0.85 - 1.07 * u + 0.149 * sin(2 * pi * u)
        hip = p + r[0] @ offs[leg]
        tfoot = np.array([side * 0.075, heel, p[2] + ft + 0.013])
        d = tfoot - hip
        a = atan2(-d[2], -d[1])
        k = acos(np.clip(np.linalg.norm(d) / 0.85724, 0.01, 0.9998))
        ab = atan2(d[0], -d[1])
        r[leg] = z(ab) @ x(a - k)
        r[leg + 1] = z(ab) @ x(a + k)
        r[leg + 2] = y(side * 0.1) @ x(tilt)
        r[leg + 3] = y(side * 0.10) @ x(min(tilt, 0.08))
        r[shoulder] = r[3] @ y(side * 0.031)
        u = (0.33 + style * 0.06) * cos(g - 0.12) + 0.107
        r[shoulder + 1] = x(u) @ z(-side * (1.424 - 0.035 * style))
        r[shoulder + 2] = x(u - 0.324 - 0.132 * style + 0.054 * cos(g)) @ z(-side * 1.544)
        r[shoulder + 3 : shoulder + 6] = r[shoulder + 2] @ y(-side * 0.13)
    return p, r


def batch(fn, ts):
    return tuple(map(np.array, zip(*(fn(t) for t in ts))))


def heading(g):
    across = g[:, 26] - g[:, 22]
    return np.arctan2(across[:, 2], -across[:, 0])


@lru_cache(None)
def session():
    import onnxruntime as ort

    ort.disable_telemetry_events()
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 4
    opt.inter_op_num_threads = 1
    opt.add_session_config_entry("session.intra_op.allow_spinning", "0")
    opt.log_severity_level = 3
    print("Loading NVIDIA MotionBricks", modelpath, flush=True)
    start = time.time()
    sess = ort.InferenceSession(
        str(modelpath), sess_options=opt, providers=["CPUExecutionProvider"]
    )
    print("Ready", sess.get_providers(), round(time.time() - start, 3), flush=True)
    return sess


def infer(start, end, allowed=range(6, 17), correct=True, debug=False):
    p, m = (np.concatenate([s, e]) for s, e in zip(start, end))
    n = len(p)
    if n < 8:
        p = np.concatenate([p] + [p[-1:]] * (8 - n))
        m = np.concatenate([m] + [m[-1:]] * (8 - n))
    assert n > 4 and n <= 8
    center = p[3] * [1, 0, 1]
    H = y(heading(positions(p, m))[3] - pi / 2)
    p = (p - center) @ H
    m = H.T @ m
    g = positions(p, m)
    angle = heading(g)
    globalroot = np.c_[p, np.cos(angle), np.sin(angle)]
    nxt = [1, 2, 3, 3, 5, 6, 7, 7]
    vel = (p[nxt] - p) * 30
    da = angle[nxt] - angle
    localroot = np.c_[np.arctan2(np.sin(da), np.cos(da)) * 30, vel[:, [0, 2]], p[:, 1]]
    localpose = np.c_[
        (g[:, 1:] - p[:, None, :] * [1, 0, 1]).reshape(8, 87),
        tr(m @ bind["rotations"])[..., :2, :].reshape(8, 180),
    ]
    F = lambda a: np.asarray(a, dtype="f")[None]
    mask = (np.arange(8) < n).astype("i")[None]
    lm = mask.copy()
    lm[0, [3, n - 1]] = 0
    params = dict(
        global_root_values=F(globalroot),
        local_root_values=F(localroot),
        local_poses=F(localpose),
        has_global_root_values=mask,
        has_local_root_values=lm,
        has_local_poses=mask,
        allowed_pred_num_tokens=np.isin(np.arange(6, 17), allowed).astype("i")[None],
    )
    model = session()
    st = time.time()
    data, num = model.run(["pred_global_motions", "pred_num_tokens"], params)
    length = int(num[0]) * 4
    d = data[0, 3 : length - 3].astype("d")
    assert len(d) > 0 and np.isfinite(d).all()
    root = d[:, :3] @ H.T + center
    rot = H @ orth(tr(d[:, 92:272].reshape(-1, 30, 2, 3))) @ tr(bind["rotations"])
    contacts = d[:, -4:].clip(0, 1)
    if debug:
        print("tokens", num, "duration", time.time() - st, flush=True)
        print("end err", root[0] - start[0][-1], root[-1] - end[0][0])
        print(
            "rotation delta",
            np.linalg.norm(R.from_matrix(tr(rot[0]) @ start[1][-1]).as_rotvec(), axis=-1).round(2),
        )
        print("startpos", p[3], "target", p[4], "raw", d[0, :5], d[-1, :5])
    if correct:
        t = np.linspace(0, 1, len(d))
        root += (start[0][-1] - root[0]) * (1 - t[:, None]) + (end[0][0] - root[-1]) * t[:, None]
        loc = local(rot)
        dr0 = local(start[1][-1]) @ tr(loc[0])
        dr1 = local(end[1][0]) @ tr(loc[-1])
        rot = world(slerp(dr0[None], dr1[None], t[:, None]) @ loc)
    return root, rot, contacts


if __name__ == "__main__":
    p = batch(pose, np.arange(-3, 1) / 30)
    q = batch(pose, np.arange(33, 37) / 30)
    a, b, c = infer(p, q, [10], False, True)
    G = positions(a, b)
    print("hips Ltoe Rtoe contacts")
    print(np.c_[a, G[:, [25, 29], :].reshape(-1, 6), c][::2].round(2))
    print("sample", G[len(G) // 2].round(3))
