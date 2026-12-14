"""Fitting, tailoring and detailing in the SOMA rest pose. Units are metres."""

from bricks import *
import random, glob, sys, os

sys.path.insert(0, str(here.parent / "cast"))
import anatomy as mh
from pathlib import Path

DATA = here / "atelier"
# Auxiliary pivots for skirt, coat and neck, blink, and props
J = np.vstack(
    [
        base,
        [0, 1.10, 0],
        [0, 1.10, 0],
        [0, 0.954, 0],
        [0, 0.954, 0],
        [0, 1.127, 0],
        [0, 1.125, 0.32],
        [0, 1.685, 0.079],
        [0, 1.68, 0.09],
        [0, 1.55, 0.065],
    ]
)
BONES = names + [
    "Crinoline.L",
    "Crinoline.R",
    "Vent.L",
    "Vent.R",
    "Train",
    "Programme",
    "Plume",
    "Lid",
    "Chignon",
]


def sat(x):
    return np.clip(x, 0, 1)


def smooth(x):
    q = sat(x)
    return q * q * (3 - 2 * q)


def loadshape(n):
    f = DATA / (n + ".target")
    v = np.zeros_like(mh.vs)
    if f.exists():
        a = np.loadtxt(f)
        v[a[:, 0].astype(int)] = a[:, 1:4]
    return v


loadshape = lru_cache(None)(loadshape)


def joint(v, k):
    return v[mh.faces["joint-" + k]].mean((0, 1))


@lru_cache(None)
def obj(f):
    fs = []
    tv = []
    vi = []
    uv = []
    for l in open(f):
        if l.startswith("v "):
            vi.append([float(q) for q in l.split()[1:4]])
        elif l.startswith("vt "):
            tv.append([float(q) for q in l.split()[1:3]])
        elif l.startswith("f "):
            tmp = np.array([list(map(int, p.split("/")[:2])) for p in l.split()[1:]]) - 1
            fs.append(tmp[:, 0])
            uv.append(tmp[:, 1])
    return np.array(vi), np.array(fs), np.array(tv)[np.array(uv)]


@lru_cache(None)
def proxy(p):
    lines = (DATA / p / (p.split("/")[-1] + ".mhclo")).read_text().splitlines()
    scale = []
    idx = []
    bary = []
    extra = []
    n = len(obj(str(DATA / p / (p.split("/")[-1] + ".obj")))[0])
    on = False
    for l in lines:
        f = l.split()
        if not f:
            continue
        if f[0].endswith("_scale"):
            scale.append((f[0][0], int(f[1]), int(f[2]), float(f[3])))
        if on and f[0].isdigit():
            if len(f) == 1:
                f = f * 3 + ["1", "0", "0", "0", "0", "0"]
            idx.append([int(v) for v in f[:3]])
            bary.append([float(v) for v in f[3:6]])
            extra.append([float(v) for v in f[6:9]])
            if len(idx) == n:
                break
        if f[0] == "verts":
            on = True
    return np.array(idx), np.array(bary), np.array(extra), scale


def accessory(path, an):
    vv, fs, uv = obj(str(DATA / path / (path.split("/")[-1] + ".obj")))
    ids, wt, shift, scale = proxy(path)
    assert len(ids) == len(vv), (path, len(ids), len(vv))
    k = np.ones(3)
    for a, j, l, den in scale:
        i = "xyz".index(a)
        k[i] = abs(an[j, i] - an[l, i]) / den
    # MakeHuman's older files name the depth and height axes inconsistently.
    for a, j, l, den in scale:
        i = np.abs(mh.vs[j] - mh.vs[l]).argmax()
        k[i] = abs(an[j, i] - an[l, i]) / den
    k = np.clip(k, 0.68, 1.36)
    return (an[ids] * wt[:, :, None]).sum(1) + k * shift, fs, uv


def unit2(a):
    return a / np.maximum(1.0e-12, np.linalg.norm(a, axis=-1, keepdims=True))


def vec(p):
    return np.array(p, dtype="d")


def mix(a, b, t):
    return (1 - t) * a + t * b


def orient(axis):
    d = unit2(np.array(axis))
    a = unit2(np.cross(d, [0, 1, 0] if abs(d[1]) < 0.94 else [1, 0, 0]))
    return np.stack((a, np.cross(d, a), d), axis=0)


def pack4(ids, weights):
    w = np.asarray(weights, dtype=np.float32)
    ids = np.array(ids, dtype=np.int16)
    assert w.shape[-1] <= 4
    a = np.zeros((len(w), 4), "i2")
    b = np.zeros_like(a, dtype="f")
    a[:, : w.shape[-1]] = ids
    b[:, : w.shape[-1]] = w
    return a, b


def group(i):
    return {i: 1.0}


def jointmix(i, j, t):
    t = sat(t)
    return {i: 1 - t, j: t}


def vw(rows):
    a = np.zeros((len(rows), 4), "i2")
    b = np.zeros_like(a, dtype="f")
    for i, r in enumerate(rows):
        if isinstance(r, (int, np.integer)):
            a[i, 0] = r
            b[i, 0] = 1
        else:
            ks = list(r)
            a[i, : len(r)] = ks
            b[i, : len(r)] = list(r.values())
    return a, b


@lru_cache(None)
def seams(n, r):
    return np.array(
        [
            [i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n]
            for i in range(r - 1)
            for j in range(n)
        ],
        dtype="i",
    )


@lru_cache(None)
def griduv(n, r):
    return np.array(
        [
            [
                (j / n, i / (r - 1)),
                (j / n, (i + 1) / (r - 1)),
                ((j + 1) / n, (i + 1) / (r - 1)),
                ((j + 1) / n, i / (r - 1)),
            ]
            for i in range(r - 1)
            for j in range(n)
        ],
        dtype="f",
    )


def trunk(y):
    if y < 1.068:
        return jointmix(0, 1, smooth((y - 1.003) / 0.066))
    if y < 1.155:
        return jointmix(1, 2, smooth((y - 1.068) / 0.087))
    if y < 1.24:
        return jointmix(2, 3, smooth((y - 1.155) / 0.085))
    if y < 1.44:
        return 3
    return jointmix(3, 4, smooth((y - 1.44) / 0.064))


def sleeve(i, q):
    n = abs(q)
    if n < 0.23:
        return jointmix(i - 1, i, smooth((n - 0.095) / 0.132))
    if n < 0.59:
        return jointmix(i, i + 1, smooth((n - 0.39) / 0.119))
    return jointmix(i + 1, i + 2, 0.54 * smooth((n - 0.684) / 0.071))


def trousers(i, q):
    if q > 0.811:
        return jointmix(0, i, smooth((0.998 - q) / 0.179))
    if q > 0.35:
        return jointmix(i, i + 1, smooth((0.59 - q) / 0.18))
    return i + 1


class Tailor:
    def __init__(self, index, female, detail=2, gesture="walk"):
        self.i = index
        self.f = female
        self.gesture = gesture
        self.d = detail
        self.rand = random.Random((index + 1) * 9182 + (885 if female else 124))
        self.u = self.rand.uniform
        self.pick = self.rand.choice
        self.v = []
        self.faces = []
        self.uv = []
        self.skin = []
        self.w = []
        self.mat = []
        self.mats = {}
        self.n = 0
        self.coat = "coat" + str(index % 11)
        self.silk = "dress" + str(index % 14)
        self.rib = "trim" + str(index % 13)
        self.broad = self.u(0.949, 1.025)
        self.waist = self.u(0.909, 1.038) if female else self.u(0.978, 1.089)
        self.narrow = 0.947 if female else 1
        self.hair = "hair" + str(index % 7)
        self.older = index % 8 in (3, 7)
        self.gloved = female and index % 4 != 0
        self.angle = self.u(-0.074, 0.08)
        self.plain = index % 6 == 5
        self.summer = (not female and index % 11 in (4, 8, 10)) or (
            female and index % 12 in (4, 5, 10)
        )
        self.fitted = not female and index % 4 in (1, 3)
        self.riding = female and index % 6 in (0, 4)

    def add(self, mat, verts, fs, w, uv=None):
        if not len(fs):
            return
        v = np.asarray(verts, dtype="f").reshape(-1, 3)
        N = len(v)
        fs = np.asarray(fs, dtype="i").reshape(-1, 4)
        assert np.max(fs) < N and np.min(fs) >= 0
        if isinstance(w, tuple):
            a, b = w
        elif isinstance(w, list):
            a, b = vw(w)
        else:
            a, b = vw([w])
            a = np.repeat(a, N, 0)
            b = np.repeat(b, N, 0)
        if len(a) != N:
            raise ValueError((mat, len(a), N))
        self.v.append(v)
        self.faces.append(fs + self.n)
        self.uv.append(
            np.zeros((len(fs), 4, 2), "f") if uv is None else np.asarray(uv, "f").reshape(-1, 4, 2)
        )
        self.mat.append(np.full(len(fs), self.mats.setdefault(mat, len(self.mats)), dtype="i2"))
        self.skin.append(a)
        self.w.append(b)
        self.n += N

    def rings(self, mat, v, bone, reverse=False):
        v = vec(v)
        r, n = v.shape[:2]
        w = [b for b in bone for _ in range(n)] if type(bone) == list and len(bone) == r else bone
        k = -1 if reverse else 1
        self.add(mat, v, seams(n, r)[:, ::k], w, griduv(n, r)[:, ::k])

    def emit(self, path):
        data = dict(
            vertices=np.vstack(self.v),
            faces=np.vstack(self.faces),
            uv=np.concatenate(self.uv, axis=0),
            indices=np.vstack(self.skin),
            weights=np.vstack(self.w),
            materials=np.hstack(self.mat),
            labels=np.array(list(self.mats)),
            bones=J,
            bnames=BONES,
        )
        assert np.abs(data["weights"].sum(1) - 1).max() < 1e-4
        assert np.isfinite(data["vertices"]).all()
        np.savez(path, **data)
        return len(data["vertices"]), len(data["faces"])

    def ell(self, mat, p, r, wt, n=9, s=None, A=I):
        n = max(4, n)
        s = s or max(4, n // 2)
        ang = np.arange(n) * tau / n
        lat = np.linspace(-pi / 2 + 0.001, pi / 2 - 0.001, s + 1)
        yy = np.sin(lat)[:, None] * np.ones(n)
        xx = np.cos(lat)[:, None] * np.cos(ang)
        zz = np.cos(lat)[:, None] * np.sin(ang)
        v = (np.stack([xx, yy, zz], axis=-1) * r) @ A.T + vec(p)
        self.rings(mat, v, wt)

    def line(self, mat, path, radius, bone, n=6):
        path = vec(path)
        axis = unit2(np.gradient(path, axis=0))
        u = orient(axis[0])[0]
        vs = []
        radii = np.broadcast_to(radius, (len(path),))
        angles = np.arange(n) * tau / n
        for pos, d, r in zip(path, axis, radii):
            w = unit2(np.cross(d, u))
            u = np.cross(w, d)
            vs.append(
                pos + r * (u[None] * np.cos(angles)[:, None] + w[None] * np.sin(angles)[:, None])
            )
        self.rings(mat, vs, bone, True)

    def band(self, mat, p, rows, wt, n=36, A=I, wave=0):
        v = []
        for h, a, b in rows:
            v.append(
                [
                    vec(p)
                    + A
                    @ vec(
                        (a * sin(t), h + wave * (0.5 * cos(t * 2) + 0.26 * cos(t * 3)), b * cos(t))
                    )
                    for t in np.arange(n) * tau / n
                ]
            )
        self.rings(mat, v, wt, True)

    def basebody(self):
        # Morph each face on the original MakeHuman topology and fit the matching eye and hair proxies.
        n = self.i
        f = self.f
        gender = "female" if f else "male"
        ethnicity = "african" if n % 12 in (6,) else "asian" if n % 12 in (9,) else "caucasian"
        age = "young" if not self.older else "old"
        u = self.u
        agef = u(0.47, 0.92) if self.older else u(0.0, 0.24)
        geom = mh.vs.copy()
        for eg, k in [(ethnicity, 0.805), ("caucasian", 0.13), ("asian", 0.065)]:
            geom += k * (
                loadshape(eg + "-" + gender + "-young") * (1 - agef)
                + loadshape(eg + "-" + gender + "-old") * agef
            )
        for stem in [
            "nose-scale-horiz",
            "nose-scale-depth",
            "nose-scale-vert",
            "head-fat",
            "mouth-scale-horiz",
            "chin-width",
            "chin-prominent",
        ]:
            v = u(-0.38, 0.48)
            geom += abs(v) * loadshape(stem + ("-incr" if v > 0 else "-decr"))
        geom += self.pick([0.11, 0.13, 0.19, 0.33]) * loadshape("mouth-angles-up")
        geom += u(0.11, 0.31) * loadshape(
            self.pick(
                ["head-oval", "head-square", "head-round", "head-rectangular", "head-diamond"]
            )
        )
        geom += u(0.0, 0.32) * loadshape("eyebrows-angle-" + self.pick(["down", "up"]))
        sk = (
            (
                "old_caucasian"
                if self.older and ethnicity == "caucasian"
                else "middleage_caucasian"
                if n % 3 == 1 and ethnicity == "caucasian"
                else "young_" + ethnicity
            )
            + "_"
            + gender
        )
        if sk.startswith("young_caucasian") and n % 11 in (5, 8):
            sk += "2"
        self.complex = "skin:" + sk
        eyes = (joint(geom, "l-eye") + joint(geom, "r-eye")) / 2
        chin = geom[np.where((mh.vs[:, 1] > 6.18) & (mh.vs[:, 1] < 6.32) & (mh.vs[:, 2] > 0.98))][
            :, 1
        ].min()
        a = 0.105 / max(0.81, (eyes[1] - chin))
        hscale = vec((a * u(0.976, 1.066), a, a * u(0.967, 1.022))) * (1.013 if f else 1.114)

        def place(v):
            o = (v - eyes) * hscale + np.array([0, 1.663, 0.109])
            o[..., 0] += (
                smooth((o[..., 2] - 0.058) / 0.032)
                * smooth((0.067 - np.abs(o[..., 0])) / 0.029)
                * np.tanh(50 * o[..., 0])
                * (0.0303 - (joint(geom, "l-eye")[0] - eyes[0]) * hscale[0])
            )
            return o

        vs = place(geom)
        fs = mh.B
        select = mh.vs[fs, 1].min(1) > 5.72
        keys, fa = np.unique(fs[select], return_inverse=True)
        vf = vs[keys]
        # Bend the cervical transition toward the shoulder line.
        # Continuously taper and extend the open neck ring into the collar.
        edges = np.stack([fa.ravel(), np.roll(fa.reshape(-1, 4), 1, axis=1).ravel()], 1)
        un, count = np.unique(np.sort(edges, 1), axis=0, return_counts=True)
        ring = np.unique(un[count == 1])
        ring = ring[vf[ring, 1] < 1.575]
        h0 = vf[:, 1].copy()
        a0 = smooth((1.568 - h0) / 0.044) * smooth((0.109 - vf[:, 2]) / 0.026)
        a0[ring] = 1.0
        vf[:, 1] -= a0 * 0.049
        vf[ring, 1] = np.minimum(vf[ring, 1], 1.469)
        f0 = vf[:, [0, 2]] - np.array([0, 0.026])
        r0 = np.linalg.norm(f0, axis=-1)
        vf[:, [0, 2]] = (
            vf[:, [0, 2]] * (1 - a0[:, None])
            + (unit2(f0) * [0.05 if f else 0.055, 0.052 if f else 0.055] + [0, 0.007]) * a0[:, None]
        )
        # Relax four rings across the collar line, retaining the contour of the jaw.
        weak = smooth((1.561 - vf[:, 1]) / 0.021) * smooth((0.109 - vf[:, 2]) / 0.017)
        src, dst = edges.T
        degree = np.bincount(src, minlength=len(vf)).clip(1)
        for _ in range(4):
            nei = np.stack(
                [
                    np.bincount(src, weights=vf[dst, j], minlength=len(vf)) / degree
                    for j in range(3)
                ],
                1,
            )
            vf += 0.57 * weak[:, None] * (nei - vf)
        vf[ring, 1] = np.minimum(vf[ring, 1], 1.481)
        a = 1 - smooth((vf[:, 1] - 1.499) / 0.079)
        jaw = smooth((vf[:, 2] - 0.077) / 0.03) * smooth((1.638 - vf[:, 1]) / 0.056) * 0.67
        neck = np.where(vf[:, 1] < 1.529, 4, 5)
        eyer = (np.abs(vf[:, 0]) - 0.0315) / 0.019
        lid = (
            smooth((1 - np.abs(eyer)) / 0.43)
            * smooth((vf[:, 1] - 1.661) / 0.006)
            * smooth((1.683 - vf[:, 1]) / 0.013)
            * smooth((vf[:, 2] - 0.112) / 0.008)
        )
        jaw *= 1 - a
        lid *= 1 - a
        # Share the neck twist across a whole strip of skin, without a hard joint at the collar.
        cervical = 1 - smooth((vf[:, 1] - 1.476) / 0.081)
        a *= 0.928
        neck0 = np.full(len(vf), 4)
        neck = np.full(len(vf), 5)
        w4 = cervical * a
        w5 = a - w4
        # Blink vertices do not overlap the jaw.
        control = np.where(lid > 0, 37, 7)
        self.add(
            self.complex,
            vf,
            fa.reshape(-1, 4),
            pack4(
                np.stack([neck0, neck, np.full(len(vf), 6), control], 1),
                np.stack([w4, w5, 1 - a - jaw - lid, jaw + lid], 1),
            ),
            mh.u[mh.uv[select]],
        )
        self.top = vs[keys, 1].max()
        self.skull = vf
        self.eyeC = np.stack([place(joint(geom, k + "-eye")) for k in ["l", "r"]])

        def facepiece(path, mat, j=6, filterfn=None):
            v, fs, uv = accessory(path, geom)
            vv = place(v)
            if filterfn is not None:
                keep = filterfn(vv, fs)
                fs = fs[keep]
                uv = uv[keep]
            if mat.startswith("iris:"):
                # Project the iris and sclera onto the cornea, omitting the inner double shell.
                mask = np.linalg.norm(uv.mean(1) - [0.933, 0.072], axis=-1) < 0.1
                fs = fs[mask]
                centre = self.eyeC[(vv[:, 0] < 0).astype(int)]
                middle = np.where((vv[:, 0:1] > 0), [0.292, 0.29], [0.708, 0.704])
                uv = (middle + (vv[:, :2] - centre[:, :2]) * [19.3, 19.1])[fs]
            wt = j(vv) if callable(j) else j
            self.add(mat, vv, fs, wt, uv)

        if self.d:
            iris = ["brown", "bluegreen", "deepblue", "brownlight", "deepblue", "brown"][n % 6]
            facepiece("eyes/high-poly", "iris:" + iris, lambda v: list(np.where(v[:, 0] > 0, 8, 9)))
            brow = ["eyebrow001", "eyebrow005", "eyebrow009"][n % 3]
            facepiece("eyebrows/" + brow, "brow:" + brow)
            if self.d == 2:
                facepiece("eyelashes/eyelashes01", "lash", 37)
        # The alpha-textured hair follows the same morph as the scalp.
        hair = (
            ["braid01", "ponytail01", "braid01", "braid01", "ponytail01"][n % 5]
            if f
            else ["short04", "short02", "short01", "short04", "short02"][n % 5]
        )
        v, fs, uv = accessory("hair/" + hair, geom)
        v = place(v)
        if f:
            # Roll the hair up in sections to form a late-Victorian chignon.
            h = np.maximum(0, 1.638 - v[:, 1])
            v[:, 2] -= 0.04 * smooth(h / 0.21)
            v[:, 1] += h * 0.93
            v[:, 2] = np.maximum(v[:, 2], -0.125 + 0.014 * np.sin(33 * h))
            a = smooth((1.701 - v[:, 1]) / 0.048) * smooth((v[:, 2] - 0.078) / 0.047)
            v[:, 2] -= a * 0.054
            v[:, 0] += np.tanh(v[:, 0] * 135) * a * 0.016
        if f or hair in ("short02", "short01"):
            v[:, 1] = np.minimum(v[:, 1], self.top + 0.038)
        self.add("locks:" + hair + ":" + str((n % 4) if not self.older else 4), v, fs, 6, uv)
        if f:
            self.ell(self.hair, [0, 1.617, -0.062], [0.059, 0.048, 0.047], 38, 19)
            for i in range(11):
                theta = tau * i / 11
                self.ell(
                    self.hair,
                    [0.036 * cos(theta), 1.617 + 0.029 * sin(theta), -0.079],
                    [0.018, 0.016, 0.019],
                    38,
                    9,
                )
        if self.d and (n % 9 == 7 or (n % 7 == 3 and not f)):
            for a in (-1, 1):
                eye = self.eyeC[0 if a == 1 else 1]
                c = eye + [a * 0.0015, -0.001, 0.032]
                path = [
                    c + vec([0.0211 * cos(v), 0.0162 * sin(v), -0.0032 * a * cos(v)])
                    for v in np.linspace(0, tau, 26)
                ]
                self.line("gilt", path, 0.00122, 6, 5)
                self.line(
                    "horn",
                    [
                        c + [a * 0.021, 0, -0.003],
                        c + [a * 0.032, 0.003, -0.01],
                        [a * 0.069, 1.664, 0.098],
                        [a * 0.078, 1.669, 0.051],
                        [a * 0.079, 1.65, 0.033],
                    ],
                    0.00172,
                    6,
                    6,
                )
                self.line(
                    "gilt",
                    [c + [-a * 0.021, 0, 0.003], [a * 0.006, 1.668, 0.154], [0, 1.67, 0.155]],
                    0.00147,
                    6,
                    6,
                )
        self.hands(geom)
        self.facial()

    def hands(self, geom):
        # Rotate the relaxed mesh hands into the wrist coordinate systems.
        for a, j, side in [(1, 13, "l"), (-1, 19, "r")]:
            wrist = joint(geom, side + "-hand")
            tip = joint(geom, side + "-finger-3-4")
            fore = joint(geom, side + "-finger-2-1")
            little = joint(geom, side + "-finger-5-1")
            d = unit2((tip - wrist) * a)
            h = unit2(np.cross(fore - little, d))
            A = np.stack([d, h, np.cross(d, h)], 0)
            s = 0.182 / np.linalg.norm(tip - wrist)
            tr = (geom - wrist) @ A.T * s
            f = mh.B
            mask = (mh.vs[f, 0] * a > 3.68).all(1) & (mh.vs[f, 2] > 1.13).all(1)
            keys, fs = np.unique(f[mask], return_inverse=True)
            v = tr[keys]
            # Natural finger curl
            bend = sat((a * v[:, 0] - 0.066) / 0.125)
            v[:, 1] -= (0.04 if self.gesture in ("read", "study") else 0.063) * bend**1.56
            v[:, 2] *= 1.0 - 0.15 * bend
            # Tuck unused forearm vertices into the cuff.
            slip = smooth((0.006 - a * v[:, 0]) / 0.039)
            v[:, 1:3] *= 1 - 0.43 * slip[:, None]
            v[:, 0] = a * np.maximum(-0.044, a * v[:, 0])
            v[:, 0] -= a * 0.018 * bend**2
            v += base[j]
            self.add(
                "glove" if self.gloved else self.complex,
                v,
                fs.reshape(-1, 4),
                pack4([j - 1, j], np.stack([slip, 1 - slip], 1)),
                mh.u[mh.uv[mask]],
            )

    def front(self, x, y, default=0.122):
        q = self.skull
        r = (q[:, 0] - x) ** 2 + (q[:, 1] - y) ** 2
        valid = np.flatnonzero((q[:, 2] > 0.078) & (r < 0.000092))
        if len(valid):
            w = 1 / (r[valid] + 0.000026)
            return (q[valid, 2] * w).sum() / w.sum()
        return default

    def facial(self):
        # Sideburns, whiskers and moustaches are trimmed against each individual face.
        if self.f:
            return
        if self.i % 6 in (0, 1, 5):
            return
        tip = self.skull[(self.skull[:, 1] > 1.609) & (self.skull[:, 1] < 1.657)]
        y0 = tip[tip[:, 2].argmax(), 1] - 0.015
        for a in [-1, 1]:
            pts = []
            for t in np.linspace(0, 1, 8):
                xx = a * (0.002 + 0.033 * t)
                yy = y0 - 0.002 - 0.009 * t + 0.004 * t**6
                pts.append([xx, yy, self.front(xx, yy) + 0.004])
            self.line(
                self.hair, pts, [0.002, 0.004, 0.005, 0.005, 0.004, 0.003, 0.001, 0.0004], 6, 8
            )
            if self.d == 2:
                r = random.Random(512 + self.i)
                for it in range(13):
                    pts2 = []
                    k = (it + 1) / 14
                    w = r.uniform(0.7, 1.11)
                    for j in range(5):
                        h = j * 0.25
                        xx = a * (0.001 + 0.024 * k + h * (0.006 + 0.003 * k**2))
                        yy = y0 - 0.003 * k - 0.011 * w * h
                        pts2.append([xx, yy, self.front(xx, yy) + 0.003 + 0.006 * np.sin(h * 2)])
                    self.line(self.hair, pts2, [0.0007, 0.001, 0.0011, 0.00086, 0.00027], 6, 4)

            if self.i % 2 == 0:
                self.line(
                    self.hair,
                    [
                        [a * 0.071, 1.68, 0.066],
                        [a * 0.068, 1.651, 0.071],
                        [a * 0.066, 1.625, 0.071],
                        [a * 0.061, 1.61, 0.078],
                    ],
                    [0.008, 0.008, 0.004, 0.001],
                    6,
                    8,
                )
            if self.i % 5 == 3:
                self.line(
                    self.hair,
                    [
                        [a * 0.068, 1.634, 0.072],
                        [a * 0.06, 1.602, 0.086],
                        [a * 0.04, 1.584, 0.105],
                        [a * 0.009, 1.569, 0.117],
                    ],
                    [0.012, 0.022, 0.029, 0.026],
                    6,
                    9,
                )
                self.ell(self.hair, [0, 1.561, 0.118], [0.033, 0.033, 0.026], 7, 10)

    def shoes(self):
        path = "clothes/shoes03" if self.i % 2 or self.f else "clothes/shoes04"
        v, fs, uv = accessory(path, mh.vs)
        foot = np.where(v[:, 0] > 0, 24, 28)
        a = np.sign(v[:, 0])
        scale = 0.948 if self.f else 1.015
        v[:, 0] = (v[:, 0] - 2.18 * a) * 0.089 * scale + a * 0.1
        v[:, 1] = (v[:, 1] - v[:, 1].min()) * 0.089 - 0.003
        v[:, 2] = v[:, 2] * 0.104 * scale + 0.016
        taper = smooth((v[:, 1] - 0.078) / 0.078)
        v[:, 0] = mix(v[:, 0], a * 0.1, 0.48 * taper)
        v[:, 2] = mix(v[:, 2], 0.018, 0.58 * taper)
        v[:, 1] -= np.maximum(0, v[:, 1] - 0.092) * 0.53
        q = smooth((v[:, 2] - 0.116) / 0.072)
        self.add(
            "boot:" + path.split("/")[-1],
            v,
            fs,
            pack4(np.stack([foot, foot + 1], 1), np.stack([1 - q, q], 1)),
            uv,
        )

    def legs(self):
        if self.f:
            return
        n = 24 if self.d else 12
        mat = self.coat if self.i % 3 else "worsted"
        width = self.u(0.956, 1.077)
        for a, k in [(1, 22), (-1, 26)]:
            heights = [
                (0.079, 0.064, 0.075, 0.003),
                (0.096, 0.067, 0.075, 0.003),
                (0.12, 0.069, 0.071, 0.006),
                (0.151, 0.069, 0.07, 0.016),
                (0.168, 0.066, 0.07, 0.012),
                (0.179, 0.065, 0.071, 0.003),
                (0.208, 0.067, 0.07, 0.004),
                (0.22, 0.066, 0.073, 0.006),
                (0.264, 0.066, 0.076, 0.004),
                (0.291, 0.065, 0.074, -0.002),
                (0.32, 0.066, 0.079, -0.004),
                (0.354, 0.068, 0.079, -0.006),
                (0.378, 0.067, 0.072, -0.008),
                (0.411, 0.065, 0.068, -0.004),
                (0.435, 0.069, 0.07, 0.001),
                (0.467, 0.073, 0.074, 0.004),
                (0.49, 0.072, 0.079, 0.004),
                (0.52, 0.074, 0.079, 0.006),
                (0.556, 0.071, 0.078, 0.002),
                (0.602, 0.072, 0.083, -0.003),
                (0.641, 0.076, 0.086, -0.003),
                (0.705, 0.079, 0.095, -0.004),
                (0.77, 0.086, 0.106, -0.012),
                (0.823, 0.093, 0.116, -0.021),
                (0.879, 0.101, 0.122, -0.017),
                (0.911, 0.105, 0.132, -0.012),
                (0.972, 0.104, 0.123, -0.01),
                (1.011, 0.096, 0.114, -0.006),
            ]
            vv = []
            weights = []
            for h, r, s, d in heights:
                row = []
                for ang in np.arange(n) * tau / n:
                    crease = 0.022 * cos(4 * ang + 0.12) + 0.011 * sin(9 * ang + h * 5)
                    crease += (0.046 * sin(149 * h + 3 * ang) + 0.019 * sin(213 * h - 2 * ang)) * (
                        0.21 + 0.8 * max(0, cos(8 * h - 0.99))
                    )
                    dr = 1 + crease
                    top = smooth((h - 0.608) / 0.264)
                    sway = 0.0019 * sin(ang * 2 + h * 14) + (0.005 + 0.004 * cos(ang)) * cos(
                        h * 59 + ang * 3
                    )
                    row.append(
                        [
                            a * (0.10 - 0.025 * smooth((h - 0.7) / 0.26))
                            + r * width * (1 - 0.128 * top) * sin(ang) * dr,
                            h + sway,
                            0.017 + d + s * width * (1 - 0.132 * top) * cos(ang) * dr,
                        ]
                    )
                vv.append(row)
                weights.append(trousers(k, h))
            self.rings(mat, vv, weights, True)
            if self.d:
                self.line(
                    mat,
                    [
                        np.array(row[n // 4 if a == 1 else -n // 4]) + np.array([a * 0.0005, 0, 0])
                        for row in vv
                    ],
                    0.00132,
                    weights,
                    5,
                )
                self.rings(mat, [vv[0], (vec(vv[0]) + [0, 0.002, 0]) * 0.997], weights[:2])

    def sleeves(self):
        f = self.f
        material = "linen" if self.summer else self.silk if f else self.coat
        n = [12, 18, 26][self.d]
        inflate = [0.006, 0.016, 0.039, 0.019, 0.005, 0.027][self.i % 6] if f else 0
        for a, j in [(1, 11), (-1, 17)]:
            radii = [
                (0.112, 0.018, 0.029),
                (0.129, 0.042, 0.061),
                (0.154, 0.057, 0.073),
                (0.173, 0.061, 0.076),
                (0.205, 0.062, 0.073),
                (0.237, 0.06, 0.07),
                (0.27, 0.056, 0.066),
                (0.305, 0.055, 0.065),
                (0.34, 0.052, 0.058),
                (0.376, 0.054, 0.058),
                (0.398, 0.054, 0.057),
                (0.423, 0.053, 0.053),
                (0.444, 0.057, 0.059),
                (0.456, 0.061, 0.058),
                (0.474, 0.059, 0.057),
                (0.501, 0.06, 0.056),
                (0.524, 0.057, 0.054),
                (0.558, 0.056, 0.052),
                (0.604, 0.052, 0.048),
                (0.657, 0.048, 0.044),
                (0.699, 0.048, 0.043),
                (0.707, 0.047, 0.043),
                (0.709, 0.042, 0.038),
            ]

            def wristh(c):
                return 1.44 - 0.017 * smooth((0.31 - c) / 0.145)

            vv = []
            ws = []
            if self.d:
                radii = [
                    tuple(mix(vec(start), vec(end), k / 3))
                    for start, end in zip(radii, radii[1:])
                    for k in range(3)
                ] + radii[-1:]
            for h, d, r in radii:
                row = []
                full = inflate * np.exp(-(((h - 0.253) / 0.085) ** 2))
                for ang in np.arange(n) * tau / n:
                    crease = (
                        0.046 * sin(7 * ang + h * 12)
                        + (0.013 + 0.039 * np.exp(-(((h - 0.46) / 0.078) ** 2)))
                        * sin(h * 213 + ang * 3)
                        + 0.019 * sin(h * 88 - 2 * ang)
                    )
                    if f:
                        crease += 0.045 * sin(ang * 11 - 1.11 * cos(h * 17))
                    crease += (
                        0.006
                        + 0.073 * np.exp(-(((h - 0.44) / 0.063) ** 2))
                        + 0.018 * np.exp(-(((h - 0.626) / 0.055) ** 2))
                    ) * sin(h * 232 - 4 * ang + 1.85 * cos(ang * 3 + 0.34))
                    width = (1 + crease) * self.narrow * 0.946
                    row.append(
                        [
                            a * (h + 0.0016 * sin(ang * 3 + h * 10)),
                            wristh(h) + (d + full) * cos(ang) * width,
                            -0.013 + (r + full) * sin(ang) * width,
                        ]
                    )
                # Round sleeve head under the arm's normal hanging angle.
                vv.append(row)
                ws.append(
                    jointmix(j - 1, j, smooth((h - 0.10) / 0.105)) if h < 0.21 else sleeve(j, h)
                )
            self.rings(material, vv, ws, a > 0)
            if f and self.i % 2:
                ii = 18 if self.d else 6
                self.rings(
                    self.rib,
                    [
                        (vec(vv[k]) - [0, 1.44, -0.013]) * [1, 1.03, 1.03] + [0, 1.44, -0.013]
                        for k in [ii, ii + 1]
                    ],
                    ws[ii : ii + 2],
                    a > 0,
                )
            rows = []
            for h, rx in [
                (0.672, 0.049),
                (0.687, 0.051),
                (0.694, 0.049),
                (0.708, 0.048),
                (0.712, 0.046),
                (0.713, 0.036),
            ]:
                rows.append(
                    [
                        [a * h, 1.439 + rx * cos(q), -0.013 + rx * sin(q)]
                        for q in np.arange(n) * tau / n
                    ]
                )
            self.rings(self.rib if f else material, rows, j + 1, a > 0)
            rows = []
            for h, rx in [(0.7, 0.044), (0.718, 0.042), (0.722, 0.041), (0.723, 0.029)]:
                rows.append(
                    [
                        [
                            a * (h + (0.003 * sin(9 * q) if f else 0)),
                            1.439 + rx * cos(q),
                            -0.013 + rx * sin(q),
                        ]
                        for q in np.arange(n) * tau / n
                    ]
                )
            self.rings("linen", rows, j + 1, a > 0)
            if self.d:
                for k in range(3):
                    self.ell(
                        "horn" if not f else "gilt",
                        [a * (0.695 - 0.013 * k), 1.486, -0.025],
                        [0.005, 0.003, 0.005],
                        j + 1,
                        6,
                    )

    def body(self):
        f = self.f
        n = [26, 36, 56][self.d]
        # Linen chemise and collar
        y0 = self.skull[:, 1].min()

        if f:
            rows = [
                (0.946, 0.178, 0.131, -0.018),
                (0.993, 0.163, 0.124, -0.014),
                (1.052, 0.137, 0.115, -0.003),
                (1.086, 0.122, 0.098, 0),
                (1.127, 0.12, 0.096, 0),
                (1.157, 0.125, 0.104, 0.002),
                (1.208, 0.148, 0.122, 0.004),
                (1.249, 0.155, 0.134, 0.013),
                (1.29, 0.164, 0.151, 0.014),
                (1.315, 0.166, 0.154, 0.01),
                (1.355, 0.17, 0.141, 0.004),
                (1.39, 0.176, 0.115, -0.002),
                (1.426, 0.178, 0.096, -0.004),
                (1.444, 0.167, 0.083, -0.006),
                (1.459, 0.13, 0.068, -0.003),
                (1.476, 0.085, 0.063, 0),
                (1.492, 0.061, 0.054, 0.004),
            ]
        else:
            h = [0.734, 0.668, 0.819, 0.827, 0.715, 0.664, 0.69][self.i % 7]
            if self.summer:
                h = 0.922
            elif self.fitted:
                h += 0.054
            if self.gesture in ("read", "listen", "rest"):
                h = 0.936
            rows = [
                (h, 0.214, 0.164, -0.027),
                (h + 0.014, 0.214, 0.163, -0.027),
                ((h + 0.93) / 2, 0.21, 0.161, -0.021),
                (0.931, 0.201, 0.152, -0.013),
                (0.976, 0.192, 0.149, -0.008),
                (1.021, 0.18, 0.144, -0.006),
                (1.086, 0.165, 0.134, -0.004),
                (1.12, 0.158, 0.133, -0.006),
                (1.143, 0.16, 0.135, -0.003),
                (1.204, 0.173, 0.138, -0.003),
                (1.268, 0.192, 0.148, 0.003),
                (1.314, 0.199, 0.148, 0.003),
                (1.361, 0.202, 0.142, -0.003),
                (1.406, 0.196, 0.12, -0.011),
                (1.437, 0.186, 0.101, -0.007),
                (1.463, 0.144, 0.088, -0.004),
                (1.481, 0.095, 0.072, 0.002),
                (1.488, 0.063, 0.062, 0),
            ]
        self.silhouette = vec(rows)

        def position(h, ang):
            w, r, d = [
                np.interp(h, self.silhouette[:, 0], self.silhouette[:, i]) for i in [1, 2, 3]
            ]
            wr = (
                0.012 * sin(11 * ang + 6 * h)
                + 0.007 * sin(7 * ang + 14 * h)
                + 0.005 * sin(3 * ang + 73 * h)
            )
            wr += (
                0.027 * sin(11 * ang - 9 * h) + 0.026 * sin(117 * h + 3 * ang + 0.77 * cos(ang * 2))
            ) * np.exp(-(((h - 1.156) / 0.108) ** 2))
            wr += 0.016 * sin(16 * ang + 6 * h) * smooth((0.989 - h) / 0.201)
            w *= mix(self.waist, self.broad, smooth((h - 1.09) / 0.18))
            if not f:
                w += 0.008 * smooth((1.22 - h) / 0.1) + 0.009 * smooth((0.986 - h) / 0.244)
                r += 0.009 * smooth((1.24 - h) / 0.17) + 0.018 * smooth((0.968 - h) / 0.244)
                d += 0.009 * smooth((1.026 - h) / 0.23)
                w -= 0.012 * smooth((h - 1.246) / 0.065)
                r -= 0.009 * smooth((h - 1.243) / 0.073)
            else:
                w += 0.009 * smooth((1.269 - h) / 0.13)
                d -= 0.003 * smooth((h - 1.236) / 0.097)
            r *= self.waist
            xx = sin(ang) * w * (1 + wr)
            yy = h + 0.0013 * sin(6 * ang + 17 * h)
            yy += smooth((h - 1.29) / 0.18) * (
                0.026 * smooth((h - 1.364) / 0.095) - 0.011 * abs(sin(ang))
            )
            if not f:
                xx *= 1 + 0.026 * np.exp(-(((h - 1.161) / 0.121) ** 2))
                d += 0.016 * np.exp(-(((h - 1.13) / 0.148) ** 2)) * cos(ang)
            zz = d + cos(ang) * r * (1 + wr)
            if f:
                zz -= 0.018 * np.exp(-(((h - 1.31) / 0.066) ** 2) - (ang / 0.213) ** 2)
                yy -= 0.04 * np.exp(-(((h - 1.06) / 0.063) ** 2) - (ang / 0.442) ** 2)
            return [xx, yy, zz]

        def front(h, u, pad):
            return vec(position(h, u)) + vec([sin(u) * pad, 0, cos(u) * pad])

        vv = []
        ws = []
        if self.d:
            rows = [
                mix(vec(a), vec(b), j / 3) for a, b in zip(rows, rows[1:]) for j in range(3)
            ] + rows[-1:]
        for i, (h, w, r, d) in enumerate(rows):
            row = []
            for aa in np.arange(n):
                q = aa * tau / n - pi + (pi / n if not f else 0)
                a = q
                if not f and h < 0.953:
                    a += (
                        np.sign(q if q != 0 else 1)
                        * 0.627
                        * smooth((0.95 - h) / 0.224)
                        * (1 - abs(q) / pi)
                    )
                pt = position(h, a)
                if not f:
                    # Weight on the skirt of the frock coat, including pressure over the knee.
                    hem = smooth((1.069 - h) / 0.307)
                    wr = (
                        0.0068 * np.sin(12.0 * a + 4.4 * h)
                        + 0.0036 * np.sin(14 * a - 19.63 * h + 0.3)
                        + 0.0065 * hem
                    )
                    pt[0] += np.sin(a) * wr * (0.34 + 0.66 * hem)
                    pt[2] += np.cos(a) * wr * (0.42 + 0.58 * hem)
                row.append(pt)
                if h < 0.954:
                    k = 32 if sin(a) > 0 else 33
                    weight = smooth((0.968 - h) / 0.204)
                    follow = smooth((cos(a) + 0.13) / 0.67)
                    if not f:
                        follow = 0.49 + 0.357 * follow
                        ws.append(
                            {
                                0: 1 - weight,
                                k: weight * (1 - follow),
                                (22 if k == 32 else 26): weight * follow,
                            }
                        )
                    else:
                        ws.append(jointmix(0, k, weight))
                elif h > 1.345 and abs(sin(q)) > 0.704:
                    arm = 10 if sin(q) > 0 else 16
                    ws.append(
                        jointmix(
                            3,
                            arm,
                            0.563
                            * smooth((h - 1.345) / 0.119)
                            * smooth((abs(sin(q)) - 0.704) / 0.273),
                        )
                    )
                else:
                    ws.append(trunk(h))
            vv.append(row)
        if f:
            self.rings("linen" if self.summer else self.silk, vv, ws, True)
        else:
            fs = seams(n, len(vv))[:, ::-1]
            valid = (fs[:, 0] % n != n // 2) | (vec(vv).reshape(-1, 3)[fs, 1].min(1) > 0.959)
            self.add(self.coat, vv, fs[valid], ws, griduv(n, len(vv))[:, ::-1][valid])
        if not f and self.d == 2:
            for sign in (-1, 1):
                points = np.array(vv)[:, (n // 2 if sign > 0 else n // 2 - 1), :]
                k = n // 2 if sign > 0 else n // 2 - 1
                ww = ws[k::n]
                take = np.flatnonzero(points[:, 1] < 1.146)
                self.line(self.coat, points[take], 0.0029, [ww[q] for q in take], 6)
        self.band(
            "linen",
            [0, 0, 0.006],
            [
                (1.458, 0.079, 0.071),
                (1.473, 0.072, 0.068),
                (1.496, 0.068, 0.064),
                (1.517, 0.069, 0.066),
                (1.528, 0.066, 0.064),
                (1.528, 0.054, 0.053),
            ],
            [3, 4, 4, 4, 4, 4],
            28,
            wave=0.002 if f else 0,
        )
        if f:
            # Velvet waist, gathered satin sleeves, shaped yoke
            self.band(
                self.rib,
                [0, 0, 0],
                [
                    (1.077, 0.152 * self.waist, 0.116 * self.waist),
                    (1.094, 0.148 * self.waist, 0.11 * self.waist),
                    (1.122, 0.141 * self.waist, 0.109 * self.waist),
                    (1.133, 0.141 * self.waist, 0.109 * self.waist),
                ],
                [1, 1, 2, 2],
                n,
                0.0 * I + I,
                0.004,
            )
            self.ell("gilt", [0, 1.104, 0.109 * self.waist], [0.021, 0.017, 0.006], 1, 10)
            for side in [-1, 1] if self.i % 5 not in (2, 4) else []:
                trail = []
                for j in range(19):
                    u = j / 18
                    h = 1.245 + 0.204 * u
                    trail.append(front(h, side * (0.021 + 0.819 * u), 0.011))
                ws = [trunk(h[1]) for h in trail]
                self.line(
                    "lace" if self.i % 2 and not self.summer else self.rib,
                    trail,
                    0.006 if self.i % 3 == 1 else 0.009,
                    ws,
                    7,
                )
                if self.d:
                    for j, q in enumerate(trail if not self.summer and self.i % 3 else []):
                        self.ell("linen", q, [0.0085, 0.009, 0.006], ws[j], 7)
                    seam = [front(1.14 + j * 0.015, 0.667 * side, 0.0026) for j in range(20)]
                    self.line(self.rib, seam, 0.0023, [trunk(r[1]) for r in seam], 5)
            for j in range(10):
                h = 1.147 + j * 0.029
                self.ell("pearl", front(h, 0, 0.006), [0.005, 0.006, 0.005], trunk(h), 7)
            self.band(
                self.rib,
                [0, 0, 0.005],
                [(1.465, 0.079, 0.072), (1.489, 0.07, 0.068), (1.501, 0.071, 0.068)],
                4,
                28,
            )
            self.ell("gilt", [0, 1.48, 0.084], [0.014, 0.018, 0.009], 4, 10)
            self.ell("jet", [0, 1.482, 0.091], [0.01, 0.012, 0.005], 4, 9)
        else:
            for side in [-1, 1]:

                def patch(mat, lines, pad):
                    lines = [
                        mix(vec(v), vec(z), k / 3)
                        for v, z in zip(lines, lines[1:])
                        for k in range(3)
                    ] + lines[-1:]
                    v = []
                    w = []
                    for h, a, b in lines:
                        for j in range(6):
                            u = mix(a, b, j / 5)
                            v.append(front(h, u * side, pad))
                            w.append(trunk(h))
                    fs = [
                        [6 * j + k, 6 * j + k + 1, 6 * j + k + 7, 6 * j + k + 6]
                        for j in range(len(lines) - 1)
                        for k in range(5)
                    ]
                    co = np.array(v)
                    self.add(
                        mat,
                        v,
                        np.array(fs)[:, ::side],
                        w,
                        ((co[:, :2] - 0.9) * 3.0)[np.array(fs)[:, ::side]],
                    )

                patch(
                    "brocade" + str(self.i % 4),
                    [
                        (1.133, -0.015, 0.025),
                        (1.25, -0.01, 0.225),
                        (1.332, -0.01, 0.288),
                        (1.42, -0.01, 0.512),
                        (1.471, -0.01, 0.682),
                    ],
                    0.008,
                )
                patch(
                    "linen",
                    [
                        (1.314, -0.012, 0.029),
                        (1.395, -0.01, 0.28),
                        (1.435, -0.01, 0.441),
                        (1.476, -0.01, 0.573),
                    ],
                    0.014,
                )
                patch(
                    "lapel" + str(self.i % 4),
                    [
                        (1.133, 0.01, 0.039),
                        (1.211, 0.146, 0.321),
                        (1.319, 0.299, 0.613),
                        (1.373, 0.383, 0.732),
                        (1.391, 0.424, 0.668),
                        (1.413, 0.475, 0.602),
                    ],
                    0.019,
                )
                patch(
                    "lapel" + str(self.i % 4),
                    [(1.389, 0.461, 0.526), (1.426, 0.523, 0.913), (1.482, 0.76, 0.861)],
                    0.022,
                )
                edge = [
                    front(h, a * side, 0.021)
                    for h, a in [
                        (1.133, 0.012),
                        (1.213, 0.146),
                        (1.319, 0.299),
                        (1.377, 0.389),
                        (1.417, 0.479),
                        (1.443, 0.59),
                        (1.483, 0.76),
                    ]
                ]
                self.line("edging", edge, 0.0022, [trunk(v[1]) for v in edge], 5)
                for j in range(4):
                    self.ell(
                        "horn",
                        front(1.079 + j * 0.051, side * 0.164, 0.015),
                        [0.008, 0.009, 0.005],
                        trunk(1.079 + j * 0.051),
                        8,
                    )
                patch(
                    "linen",
                    [
                        (1.421, 0.129, 0.131),
                        (1.456, 0.062, 0.442),
                        (1.468, -0.008, 0.52),
                        (1.481, -0.012, 0.612),
                    ],
                    0.023,
                )
                if self.i % 4 in [1, 2]:
                    patch(
                        "tie" + str(self.i % 5),
                        [
                            (1.304, -0.009, 0.063),
                            (1.345, -0.012, 0.124),
                            (1.416, -0.005, 0.069),
                            (1.458, -0.003, 0.13),
                        ],
                        0.029,
                    )
                else:
                    self.ell(
                        "tie" + str(self.i % 5),
                        [side * 0.031, 1.461, 0.121],
                        [0.025, 0.016, 0.012],
                        3,
                        12,
                        A=z(-side * 0.201),
                    )
                # welt pockets
                line = [
                    front(1.013 + 0.019 * k, 0.459 * side + 0.57 * side * k, 0.008)
                    for k in [0, 0.3, 0.65, 1.0]
                ]
                self.line(self.coat, line, 0.007, [trunk(p[1]) for p in line], 6)
            if self.d:
                chain = [
                    front(1.134 - 0.076 * sin(pi * k / 15), k * 0.047, 0.015) for k in range(16)
                ]
                self.line("gilt", chain, 0.00176, [trunk(p[1]) for p in chain], 5)
            self.ell("tie" + str(self.i % 5), [0, 1.458, 0.132], [0.015, 0.014, 0.013], 3, 12)
            if self.i % 4 == 0 and not self.summer:
                q = front(1.346, 0.547, 0.021)
                self.ell("linen", q, [0.023, 0.011, 0.009], 3, 10, A=z(0.31))
                self.ell("bud", q + [0, 0.013, 0.001], [0.015, 0.014, 0.013], 3, 12)

    def skirt(self):
        n = [40, 76, 120][self.d]
        width = self.u(0.316, 0.453) if not self.riding else self.u(0.289, 0.341)
        length = self.u(0.058, 0.093)
        count = self.pick([14, 16, 18, 20, 22])
        k = self.i % 6

        def row(h, margin=0, flounce=0, loop=0):
            u = sat((1.119 - h) / (1.119 - length))
            angle = np.arange(n) * tau / n
            fold = np.sin(angle * count + np.sin(angle * 7 + u * 1.43) * 0.58 + u * 0.66)
            fold += 0.43 * np.sin(angle * count * 2 + 0.84 * np.sin(angle * 6 + u * 2) + u * 0.93)
            fold += 0.62 * np.cos(7 * angle - 1.18 * u) + 0.33 * np.sin(6 * angle + u * 3.1)
            # Controlled irregularity in the gores
            r = (
                0.129 * self.waist
                + (width - 0.129 * self.waist)
                * (1 - (1 - u) ** (1.117 if not self.riding else 0.869)) ** 0.81
                + margin
            )
            rw = r * (1 + fold * (0.029 + 0.022 * u) + 0.013 * np.sin(5 * angle + u * 14))
            x0 = rw * np.sin(angle)
            z0 = rw * np.cos(angle) * (1.062 - 0.29 * (1 - u) ** 4) - 0.068 * u
            t = smooth(-np.cos(angle) + 0.13) * np.exp(-(((h - 0.792) / 0.244) ** 2))
            z0 -= t * (0.046 if self.riding else 0.118)
            y0shift = -0.074 * t * np.sin(5 * angle + h * 12)
            y0 = (
                h
                + y0shift
                + 0.014 * u * fold
                + 0.004 * np.sin(9 * angle + u * 31)
                + 0.029 * loop * np.cos(angle * 6 + u * 0.933)
            )
            # Lace gathered at the hem.
            if flounce:
                frill = flounce * (
                    1 + 0.28 * np.sin(32 * angle + 0.3) + 0.32 * np.cos(18 * angle + 0.91)
                )
                x0 += np.sin(angle) * frill
                z0 += np.cos(angle) * frill
                y0 += 0.015 * np.sin(6 * angle)
            left = 0.5 + 0.5 * np.sin(angle)
            train = smooth(-np.cos(angle)) * 0.59
            amount = smooth((u + 0.013) / 0.534) * 0.91 + 0.09 * u
            weights = np.stack(
                [
                    np.ones(n) * (1 - amount),
                    left * amount * (1 - train),
                    (1 - left) * amount * (1 - train),
                    amount * train,
                ],
                1,
            )
            return np.stack((x0, y0, z0), 1), weights

        def shell(mat, rows):
            V = []
            W = []
            for r in rows:
                v, w = row(*r)
                V.append(v)
                W.append(w)
            self.rings(mat, V, pack4([1, 30, 31, 34], np.vstack(W)), True)

        shell(self.silk, [(h,) for h in np.linspace(length, 1.123, [14, 28, 43][self.d])])
        border = self.rib if k in [1, 3, 5] else self.silk
        shell(border, [(length - 0.002, 0.007), (length + 0.014, 0.006), (length + 0.052, 0.007)])
        if k not in (2, 4):
            shell(self.rib, [(length + 0.086, 0.009), (length + 0.099, 0.009)])
            for t in range([1, 2, 3, 1, 2, 2][k]):
                y0 = length + 0.118 + t * 0.115
                shell(
                    self.silk,
                    [
                        (y0, 0.011, 0.042, 1),
                        (y0 + 0.042, 0.014, 0.027, 1),
                        (y0 + 0.095, 0.013, 0.016, 1),
                        (y0 + 0.117, 0.011, 0.002, 1),
                    ],
                )
                shell(
                    "lace" if k == 1 else border,
                    [(y0, 0.012, 0.044, 1), (y0 + 0.017, 0.017, 0.041, 1)],
                )
        if k in (0, 1, 3, 5):
            hh = self.u(0.566, 0.715)
            shell(
                self.silk,
                [(h, 0.016, (1.117 - h) ** 2 * 0.16, 0.73) for h in np.linspace(hh, 1.092, 11)],
            )
            shell(
                border,
                [
                    (hh, 0.023, (1.117 - hh) ** 2 * 0.16, 0.73),
                    (hh + 0.024, 0.023, (1.117 - hh - 0.024) ** 2 * 0.16, 0.73),
                ],
            )
            for j in range(6 if self.i % 4 == 0 else 0):
                theta = j * tau / 6 + pi / 6
                hem = row(hh + 0.054, 0.017, 0.039, 0.72)
                t = int(theta * n / tau)
                self.ell(
                    self.rib,
                    hem[0][t],
                    [0.026, 0.019, 0.021],
                    dict(zip([1, 30, 31, 34], hem[1][t])),
                    8,
                )
        # a bow at the small of the back
        for a in [-1, 1]:
            self.ell(
                self.rib, [0.053 * a, 1.083, -0.143], [0.063, 0.036, 0.042], 1, 10, A=z(a * 0.36)
            )
            r = []
            for h in np.linspace(1.076, 0.803, 10):
                p = row(h, 0.023)[0][n // 2]
                u = (1.076 - h) / 0.273
                r.append([a * (0.024 + 0.032 * sin(u * 3.032) + 0.013 * u), h, p[2] - 0.034])
            self.line(
                self.rib,
                r,
                [0.014, 0.017, 0.019, 0.021, 0.022, 0.022, 0.021, 0.02, 0.017, 0.013],
                [jointmix(1, 34, smooth((1.073 - p[1]) / 0.32)) for p in r],
                6,
            )

    def hat(self):
        d = self.d
        n = [22, 40, 55][d]
        i = self.i
        k = i % 8
        if not self.f:
            if k == 5:
                return
            if self.i % 11 in (4, 8):
                p = np.array([0, self.top - 0.055, 0.046])
                a = x(self.u(-0.01, 0.109)) @ z(self.u(-0.06, 0.08))
                if self.i % 11 == 4:
                    self.band(
                        "straw0",
                        p,
                        [
                            (-0.004, 0.09, 0.114),
                            (0.074, 0.089, 0.11),
                            (0.079, 0.083, 0.102),
                            (0.079, 0.001, 0.001),
                        ],
                        6,
                        n,
                        a,
                    )
                    self.band(
                        "straw0",
                        p,
                        [
                            (-0.005, 0.083, 0.116),
                            (-0.005, 0.139, 0.155),
                            (0.002, 0.139, 0.154),
                            (0.002, 0.088, 0.108),
                        ],
                        6,
                        n,
                        a,
                        0.008,
                    )
                    self.band("tie4", p, [(0.011, 0.091, 0.115), (0.034, 0.091, 0.115)], 6, n, a)
                else:
                    self.band(
                        self.coat,
                        p,
                        [
                            (-0.015, 0.085, 0.113),
                            (-0.009, 0.093, 0.118),
                            (0.007, 0.102, 0.126),
                            (0.038, 0.094, 0.119),
                            (0.056, 0.077, 0.095),
                            (0.066, 0.049, 0.068),
                            (0.076, 0.001, 0.001),
                        ],
                        6,
                        n,
                        a,
                        0.006,
                    )
                    self.ell(
                        self.coat, p + [0, -0.014, 0.096], [0.083, 0.006, 0.061], 6, 19, A=x(0.173)
                    )
                return
            H = self.top - 0.052
            a = x(self.u(-0.1, 0.034)) @ z(self.u(-0.065, 0.064))
            p = np.array([0, H, 0.041])
            h = self.u(0.108, 0.151)
            r = 0.093
            style = "hat" + str(i % 4)
            if k in (1, 3, 6):
                rows = [
                    (-0.008, r, 0.112),
                    (0.005, r, 0.113),
                    (0.033, r * 0.994, 0.113),
                    (0.061, 0.083, 0.103),
                    (0.079, 0.068, 0.087),
                    (0.09, 0.034, 0.049),
                    (0.091, 0.001, 0.002),
                ]
                outer = 0.129
            else:
                rows = [
                    (-0.008, 0.094, 0.112),
                    (0.015, 0.094, 0.113),
                    (0.044, 0.092, 0.111),
                    (0.077, 0.091, 0.11),
                    (h - 0.016, 0.097, 0.116),
                    (h - 0.003, 0.099, 0.118),
                    (h, 0.095, 0.114),
                    (h, 0.002, 0.002),
                ]
                outer = 0.127
            self.band(style, p, rows, 6, n, a)
            self.band(
                style,
                p,
                [
                    (-0.006, 0.089, 0.105),
                    (-0.004, outer, 0.147),
                    (0.002, outer + 0.002, 0.151),
                    (0.004, outer, 0.149),
                    (0.006, 0.09, 0.109),
                ],
                6,
                n,
                a,
                0.013,
            )
            self.band(
                "lapel" + str(i % 4), p, [(0.005, 0.096, 0.115), (0.028, 0.095, 0.115)], 6, n, a
            )
            if d:
                self.ell(
                    "edging", p + a @ np.array([-0.093, 0.017, 0.003]), [0.007, 0.013, 0.029], 6, 10
                )
            return
        # feathered straw bonnets with silk edging
        if k == 4:
            return
        p = vec([self.u(-0.013, 0.015), self.top - 0.04, 0.035])
        a = x(0.22 if k in (0, 5) else self.u(-0.27, 0.04)) @ z(self.u(-0.217, 0.182))
        outer = self.u(0.131, 0.176)
        crown = self.silk if k in (0, 3, 7) else "straw" + str(i % 3)
        self.band(
            crown,
            p,
            [
                (-0.011, 0.09, 0.108),
                (0.014, 0.095, 0.112),
                (0.047, 0.094, 0.109),
                (0.069, 0.083, 0.098),
                (0.083, 0.069, 0.082),
                (0.086, 0.002, 0.002),
            ],
            6,
            n,
            a,
        )
        self.band(
            crown,
            p,
            [
                (-0.008, 0.084, 0.098),
                (-0.008, outer, outer + 0.016),
                (0.001, outer, outer + 0.017),
                (0.005, 0.081, 0.103),
            ],
            6,
            n,
            a,
            0.021,
        )
        self.band(
            self.rib,
            p,
            [(-0.01, outer + 0.001, outer + 0.019), (0.002, outer + 0.001, outer + 0.019)],
            6,
            n,
            a,
            0.021,
        )
        self.band(self.rib, p, [(0.004, 0.097, 0.115), (0.03, 0.097, 0.115)], 6, n, a, 0.004)
        for s in [-1, 1]:
            self.line(
                self.rib,
                [
                    [s * 0.07, p[1], -0.072],
                    [s * 0.067, 1.664, -0.092],
                    [s * 0.052, 1.595, -0.117],
                    [s * 0.038, 1.533, -0.122],
                    [s * 0.055, 1.487, -0.152],
                ],
                [0.008, 0.014, 0.013, 0.011, 0.014],
                [6, 6, 38, 38, 38],
                6,
            )
        for z0 in range(5 if d else 2):
            ang = 1.61 - z0 * 0.276
            c = p + a @ np.array(
                [0.094 * sin(ang), 0.025 + 0.019 * cos(z0 * 2.2), 0.111 * cos(ang)]
            )
            self.ell("bud" if z0 % 2 else "linen", c, [0.019, 0.021, 0.018], 6, 8)
            if d:
                for j in range(5):
                    q = tau * j / 5
                    self.ell(
                        "bud" if z0 % 2 else self.rib,
                        c + [0.008, 0.017 * cos(q), 0.017 * sin(q)],
                        [0.011, 0.012, 0.009],
                        6,
                        6,
                    )
        if k % 2 == 0 or k == 7:
            path = []
            for j in range(9):
                u = j / 8
                path.append(
                    p
                    + a
                    @ vec(
                        [0.093 + 0.068 * u, 0.049 + 0.237 * (u - u * u * 0.57), 0.023 - 0.198 * u]
                    )
                )
            self.line(
                "linen", path, [0.003, 0.006, 0.012, 0.02, 0.024, 0.027, 0.024, 0.016, 0.001], 36, 9
            )
            if d:
                for i in range(21):
                    v = i / 22
                    c = vec(path[min(7, int(v * 8))])
                    self.line(
                        "lace", [c, c + [0.005, 0.034 - 0.02 * v, -0.031]], [0.004, 0.0004], 36, 5
                    )

    def book(self):
        if self.gesture not in ("read", "study"):
            return
        for a in [-1, 1]:

            def pg(u, v, d):
                return vec([a * u, 0.092 * v - d, 0.099 * v - u * 0.227 + d]) + J[35]

            w = 0.165
            self.add(
                "vellum", [pg(0, -1, 0), pg(w, -1, 0), pg(w, 1, 0), pg(0, 1, 0)], [[0, 1, 2, 3]], 35
            )
            for j in range(13):
                t = j / 8 - 0.72
                self.line(
                    "printed",
                    [pg(0.023, t, 0.001), pg(self.u(0.1, 0.144), t, 0.001)],
                    0.00086,
                    35,
                    4,
                )
            self.line("printed", [pg(0.023, 0.765, 0.001), pg(0.143, 0.765, 0.001)], 0.003, 35, 4)

    def purse(self):
        if self.gesture != "bag":
            return
        # Silk reticule on a chain, gently following the hand like a pendulum.
        origin = J[35]
        n = [12, 22, 34][self.d]
        style = self.rib
        if not self.f:
            style = "lapel2"
        for a in [-1, 1]:
            grip = [
                origin + vec([0.008 * a, -0.045 + 0.048 * cos(v), 0.104 * sin(v)])
                for v in np.linspace(-pi / 2, pi / 2, 18)
            ]
            self.line("edging", grip, 0.0062, 35, 5)
            self.line(
                "gilt",
                [
                    origin + [a * 0.011, -0.047, -0.107],
                    origin + [a * 0.023, -0.056, 0],
                    origin + [a * 0.011, -0.047, 0.107],
                ],
                0.0042,
                35,
                6,
            )
        self.band(
            style,
            origin,
            [
                (-0.232, 0.008, 0.025),
                (-0.224, 0.047, 0.096),
                (-0.201, 0.061, 0.127),
                (-0.163, 0.067, 0.132),
                (-0.109, 0.057, 0.126),
                (-0.063, 0.028, 0.112),
                (-0.052, 0.019, 0.106),
                (-0.046, 0.001, 0.025),
            ],
            35,
            n,
            wave=0.005,
        )
        self.ell("gilt", origin + [0.002, -0.04, 0], [0.014, 0.015, 0.009], 35, 9)
        for a in [-1, 1]:
            self.line(
                "gilt",
                [
                    origin + [a * 0.027, -0.069, -0.083],
                    origin + [a * 0.056, -0.113, -0.053],
                    origin + [a * 0.068, -0.133, -0.026],
                    origin + [a * 0.068, -0.135, 0.01],
                    origin + [a * 0.059, -0.117, 0.049],
                    origin + [a * 0.039, -0.077, 0.077],
                ],
                0.0024,
                35,
                5,
            )

    def make(self):
        self.basebody()
        self.body()
        self.legs()
        if self.f:
            self.skirt()
        self.sleeves()
        self.hat()
        self.shoes()
        self.book()
        self.purse()
        return self


if __name__ == "__main__":
    Path("tailoring").mkdir(exist_ok=True)
    for n in range(8):
        t = Tailor(
            n, n % 2 == 1, 2, gesture="read" if n == 4 else "study" if n == 3 else "walk"
        ).make()
        print(n, t.emit(f"tailoring/test{n}.npz"))
