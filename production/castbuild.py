import bpy as b, os, sys, glob

b.ops.wm.open_mainfile(filepath=os.path.abspath("Revision.blend"))
# Reuse the original material and mesh helpers without rebuilding the scene.
exec(compile(open("primitives.py", encoding="utf-8").read(), "primitives.py", "exec"))
sys.path.insert(0, os.path.abspath("cast"))
import anatomy as mh

orig = next(c for c in D.collections if c.name.startswith("08  "))
for o in list(orig.objects):
    D.objects.remove(o, do_unlink=True)
D.collections.remove(orig)
group("08  •  The evening promenade")
s.frame_set(1)
unitSun = V((cos(2.37), sin(2.37), 0.52)).normalized()


def mat(n):
    return D.materials.get(n)


gold = mat("Brushed brass")
white = mat("Ivory enamel")
coal = mat("Wrought iron")
wood = mat("Panelled mahogany")
iron = mat("Prussian blue")
R.seed(9012)


def cloth(c, rough=1):
    m = surface("Broadcloth " + c, c, 16, 0.012)
    t = m.node_tree
    g = next(n for n in t.nodes if n.type == "NEW_GEOMETRY")
    em = next(n for n in t.nodes if n.type == "EMISSION")
    sheen = op(
        t,
        "POWER",
        op(t, "SUBTRACT", 1, vector(t, "DOT_PRODUCT", g.outputs["Incoming"], g.outputs["Normal"])),
        3.5,
    )
    plug(
        t,
        em,
        0,
        mix(
            t,
            "ADD",
            1,
            em.inputs[0].links[0].from_socket,
            mix(t, "MULTIPLY", 1, (0.059, 0.055, 0.05, 1), sheen),
        ),
    )
    return m


coats = [
    cloth(c)
    for c in (
        "252324",
        "2b3544",
        "554031",
        "484541",
        "75695a",
        "343632",
        "303133",
        "38343b",
        "44372d",
        "534036",
        "272627",
        "343032",
    )
]
gowns = [
    cloth(c)
    for c in (
        "335353",
        "7a3732",
        "b19774",
        "c3ab90",
        "aa927d",
        "605760",
        "744251",
        "835438",
        "bfaf8f",
        "876245",
        "504d46",
        "465464",
        "5a6c65",
        "344854",
        "595754",
        "414343",
        "536659",
        "847561",
    )
]
laces = [cloth(c) for c in ("dfd3b7", "b99960", "f2ead8", "bda885", "cabcac")]
hairs = [
    surface("Hair " + c, c, 64, 0.015)
    for c in ["2b201a", "4b3222", "37251b", "816045", "211917", "66371e", "685c50", "352418"]
]
skin = [surface("Warmth", c, 18) for c in ("c6815d", "a86c49", "7b4a2d", "dba075")]
eye = surface("Iris", "40352f")
paper = surface("Programme", "dfcdad", 6)
clothblack = cloth("18191b")


def profile(m, rows, n=24, amp=0.01, waves=13, phase=0, wr=0.01, ox=0):
    # z xradius yradius ycenter
    vv = []
    for z, x, y, dy in rows:
        for j, (c, a) in enumerate(ring(n)):
            u = tau * j / n
            d = (
                1
                + amp
                * (
                    sin(u * waves + 0.39 * sin(3 * u + phase) + phase + z * 2)
                    + 0.46 * sin(u * (waves + 4) + z * 4.8)
                )
                + wr * sin(z * 59 + u * 4 + phase)
            )
            vv.append((ox + c * x * d, dy + a * y * d, z + wr * 0.17 * sin(u * 7 + z * 8)))
    add(m, vv, [tuple(i + k * n for i in f) for k in range(len(rows) - 1) for f in wall(n)], True)


def meshpart(path):
    vs = []
    fs = []
    for line in open(path):
        if line.startswith("v "):
            vs.append(tuple(float(a) for a in line.split()[1:4]))
        if line.startswith("f "):
            fs.append(tuple(int(a.split("/")[0]) - 1 for a in line.split()[1:]))
    return np.array(vs), fs


hairparts = {p.split("/")[-2]: meshpart(p) for p in glob.glob("cast/hair/*/*.obj")}
portraits = {}
for gender in ["male", "female"]:
    portraits[gender] = []
    for cat in (
        "young_caucasian",
        "middleage_caucasian",
        "young_african",
        "young_asian",
        "old_caucasian",
    ):
        file = glob.glob("cast/skins/" + cat + "_" + gender + "/*diffuse*.png")[0]
        im = D.images.load(os.path.abspath(file), check_existing=True)
        if im.size[0] > 1024:
            im.scale(1024, 1024)
        im.pack()
        m, t, out = new("MakeHuman • " + cat + " " + gender)
        tex = N(t, "TexImage", image=im)
        plug(t, tex, 0, N(t, "TexCoord").outputs["UV"])
        color = tex.outputs[0]
        di = N(t, "BsdfDiffuse")
        plug(t, di, 0, color)
        oc = N(t, "AmbientOcclusion", samples=1)
        plug(t, oc, "Distance", 0.16)
        em = N(t, "Emission")
        plug(t, em, 0, color)
        plug(t, em, 1, op(t, "MULTIPLY_ADD", oc.outputs[1], 0.308, 0.105))
        combine(t, di, em, out)
        portraits[gender].append(m)


def face(fem, dress, l, style):
    cat = pick([0, 1, 1, 0, 0, 1, 0, 2, 3, 4, 0, 1])
    hair = hairs[-2] if cat == 4 else pick(hairs[:5] if cat != 2 else hairs[:2])
    sk = skin[[3, 0, 2, 1, 3][cat]]
    p = portraits["female" if fem else "male"][cat]
    fx = U(0.096, 0.109) if not fem else U(0.091, 0.103)
    fy = U(0.095, 0.103)
    fz = U(0.099, 0.106)

    def adjust(v):
        return (v[:, [0, 2, 1]] - np.array([0, 0.45, 6.35])) * np.array([fx, -fy, fz])

    flag = np.min(mh.vs[mh.B, 1], axis=1) > 5.82
    keys, faces = np.unique(mh.B[flag], return_inverse=True)
    add(p, adjust(mh.vs[keys]), faces.reshape(-1, 4), True)
    uv = mh.u[mh.uv[flag]].reshape(-1, 2)
    for a in [-1, 1]:
        xx = 0.312 * fx * a
        yy = -0.945 * fy
        zz = 0.927 * fz
        ball(white, xx, yy, zz, 0.0116, 0.011, 8)
        ball(eye, xx, yy - 0.0102, zz, 0.0057, 0.0057, 8)
        beam(
            hair,
            (xx - 0.016, yy - 0.011, zz + 0.017),
            (xx + 0.016, yy - 0.0105, zz + 0.018),
            0.0032,
            5,
        )
    named = (
        pick(["braid01", "bob01", "short04"]) if fem else pick(["short02", "short03", "short04"])
    )
    vs, fs = hairparts[named]
    hp = adjust(vs)
    # The fringe is sculpted back above the eyebrow line. Keep hair clear of cheeks.
    d = np.maximum(0, 1 - (np.abs(hp[:, 0]) / 0.079) ** 4) * np.clip(
        (0.153 - hp[:, 2]) / 0.033, 0, 1
    )
    hp[:, 1] = np.where(
        hp[:, 1] < -0.012, hp[:, 1] + d * np.maximum(0, -0.026 - hp[:, 1]), hp[:, 1]
    )
    hp[:, 2] = np.minimum(0.229, hp[:, 2])
    add(
        hair,
        hp,
        [
            f
            for f in fs
            if min(hp[i, 2] for i in f) > -0.019
            and not any(abs(hp[i, 0]) < 0.059 and hp[i, 1] < -0.042 and hp[i, 2] < 0.113 for i in f)
        ],
        True,
    )
    if fem:
        ball(hair, 0, 0.104, 0.075, 0.053, 0.062, 12)
        for j in range(9):
            ball(hair, 0.048 * cos(j * 0.77), 0.115, 0.083 + 0.044 * sin(j * 0.77), 0.022, 0.029, 7)
    else:
        if style % 4 != 0:
            for a in [-1, 1]:
                beam(hair, (0, -0.109, 0.047), (a * 0.031, -0.093, 0.028), 0.0084, 8, 0.004)
                if style % 5 == 2:
                    ball(hair, a * 0.052, -0.023, 0.044, 0.016, 0.042, 9)
            if style % 5 == 0:
                ball(hair, 0, -0.054, 0.011, 0.052, 0.044, 10, 0.98)
    h = pick([dress, l, coats[3]]) if fem else pick([coats[0], coats[3], clothblack])
    kind = style % 7
    if fem and kind not in (1, 6):
        width = U(0.108, 0.183)
        profile(
            h,
            [
                (0.163, 0.073, 0.082, 0),
                (0.169, width, width * 1.01, -0.014),
                (0.18, width, width * 1.01, -0.014),
                (0.182, 0.098, 0.111, 0.002),
                (0.222, 0.088, 0.103, 0),
                (0.243, 0.057, 0.087, 0),
                (0.246, 0, 0, 0),
            ],
            28,
            0.012,
            9,
            0.3,
            0.01,
        )
        lathe(l, 0, 0, 0.179, [(0, 0.106), (0.022, 0.102)], 22, 1.09)
        for j in range(4):
            ball(l if j % 2 else dress, 0.081, -0.062 + j * 0.019, 0.216, 0.023, 0.019, 7)
        for j in [-1, 1]:
            beam(dress, (0.071, 0.082, 0.188), (0.052 * j, 0.128, -0.12), 0.012, 5)
    elif not fem and kind not in (2,):
        width = U(0.126, 0.158)
        ht = pick([0.292, 0.292, 0.272, 0.248, 0.252, 0.319])
        if kind in (3, 4):
            ht = 0.252
        profile(
            h,
            [
                (0.149, 0, 0, 0),
                (0.15, width, width * 1.14, 0),
                (0.159, width, width * 1.14, 0),
                (0.164, 0.095, 0.113, 0.001),
                (ht - 0.03, 0.096, 0.114, 0),
                (ht, 0.072 if kind in (3, 4) else 0.104, 0.118, 0),
                (ht + 0.003, 0, 0, 0),
            ],
            26,
            0.002,
            7,
            0.1,
            0.003,
        )
        lathe(
            coats[4] if kind == 1 else clothblack,
            0,
            0.001,
            0.165,
            [(0, 0.098), (0.024, 0.097)],
            24,
            1.184,
        )
    o = flush("Portrait")
    layer = o.data.uv_layers.new()
    values = np.zeros((len(o.data.loops), 2), "f")
    values[: len(uv)] = uv
    layer.data.foreach_set("uv", values.ravel())
    return o, sk


def outfit(i, fem, seated=False):
    m = pick(gowns if fem else coats)
    l = pick(laces)
    h, sk = face(fem, m, l, i)
    trim = pick([l, m, coats[0], gowns[2]])
    # coat and bodice
    sh = U(0.184, 0.203) if not fem else U(0.157, 0.178)
    waist = U(0.144, 0.171) if not fem else U(0.114, 0.131)
    if not fem:
        profile(
            m,
            [
                (-0.196, 0.208, 0.153, 0.022),
                (-0.178, 0.206, 0.157, 0.023),
                (-0.032, 0.192, 0.133, 0.009),
                (0.062, 0.183, 0.137, 0.005),
                (0.136, waist, 0.131, 0),
                (0.189, waist + 0.002, 0.135, -0.001),
                (0.198, waist, 0.13, 0),
                (0.236, 0.174, 0.135, 0),
                (0.316, 0.183, 0.143, -0.007),
                (0.384, 0.195, 0.138, -0.01),
                (0.43, sh, 0.118, 0),
                (0.456, sh - 0.022, 0.094, 0.004),
                (0.48, 0.119, 0.087, 0.002),
                (0.499, 0.068, 0.078, 0),
            ],
            28,
            0.015,
            13,
            i,
            0.016,
        )
        for a in [-1, 1]:
            quad(
                l,
                (a * 0.101, -0.108, 0.46),
                (a * 0.018, -0.151, 0.362),
                (0, -0.16, 0.287),
                (0, -0.131, 0.475),
            )
            quad(
                trim,
                (a * 0.067, -0.113, 0.48),
                (a * 0.119, -0.125, 0.386),
                (a * 0.071, -0.156, 0.394),
                (a * 0.015, -0.165, 0.298),
            )
            quad(
                m,
                (a * 0.115, -0.121, 0.374),
                (a * 0.093, -0.136, 0.402),
                (a * 0.003, -0.161, 0.303),
                (a * 0.013, -0.154, 0.222),
            )
            ball(pick([clothblack, wood]), a * 0.024, -0.146, 0.426, 0.026, 0.014, 7, 0.38)
            if not seated:
                quad(
                    m,
                    (a * 0.01, 0.106, 0.094),
                    (a * 0.16, 0.096, 0.044),
                    (a * 0.145, 0.203, -0.301),
                    (a * 0.035, 0.176, -0.314),
                )
        for j in range(4):
            ball(gold, 0.008, -0.144, 0.084 + j * 0.048, 0.0061, n=6)
        if i % 2:
            quad(
                l,
                (0.093, -0.135, 0.312),
                (0.147, -0.117, 0.314),
                (0.131, -0.122, 0.335),
                (0.109, -0.136, 0.329),
            )
    else:
        profile(
            m,
            [
                (-0.046, 0.18, 0.152, 0.009),
                (0.059, 0.156, 0.123, 0.009),
                (0.104, waist, 0.116, 0),
                (0.138, waist, 0.105, 0),
                (0.195, waist + 0.016, 0.109, 0),
                (0.272, 0.156, 0.137, -0.021),
                (0.348, 0.169, 0.149, -0.025),
                (0.382, 0.169, 0.134, -0.011),
                (0.423, sh, 0.115, 0.003),
                (0.438, 0.167, 0.101, 0.008),
                (0.469, 0.097, 0.068, 0.008),
                (0.488, 0.058, 0.056, 0),
            ],
            32,
            0.02,
            13,
            i,
            0.016,
        )
        profile(
            trim,
            [(0.106, waist + 0.011, 0.122, 0), (0.134, waist + 0.011, 0.118, 0)],
            28,
            0.015,
            7,
            i,
        )
        for a in [-1, 1]:
            for j in range(10):
                ball(
                    l if i % 2 else trim,
                    a * (0.015 + j * 0.012),
                    -0.174 + 0.0077 * j,
                    0.309 + 0.012 * j,
                    0.015,
                    0.015,
                    7,
                )
        for j in range(5):
            ball(gold, 0, -0.125 - 0.011 * j, 0.172 + j * 0.04, 0.0055, n=6)
        ball(gold, 0, -0.121, 0.437, 0.014, 0.016, n=7)
    lathe(sk, 0, 0, 0.428, [(0, 0.053), (0.093, 0.049), (0.126, 0.048)], 12)
    lathe(l, 0, -0.003, 0.451, [(0, 0.087), (0.031, 0.067), (0.047, 0.061)], 18, 1.11)
    torso = flush("Tailoring")
    skirt = None
    if fem:
        wide = U(0.328, 0.49)
        for a, d in enumerate([0]):
            rows = [
                (-0.887, wide, wide * 1.05, 0.061),
                (-0.868, wide * 1.015, wide * 1.06, 0.061),
                (-0.81, wide * 0.998, wide * 1.04, 0.061),
                (-0.732, wide * 0.967, wide * 1.01, 0.052),
                (-0.63, wide * 0.93, wide * 0.98, 0.046),
                (-0.55, wide * 0.896, wide * 0.95, 0.041),
                (-0.433, wide * 0.836, wide * 0.91, 0.033),
                (-0.33, wide * 0.735, wide * 0.82, 0.023),
                (-0.19, wide * 0.59, wide * 0.7, 0.02),
                (-0.056, 0.196, 0.183, 0.01),
                (0.052, 0.165, 0.139, 0.008),
                (0.12, waist, 0.112, 0),
            ]
            if seated:
                rows = [
                    (z * 0.39 if z < 0 else z, x * 0.82, y, dy - 0.15 if z < 0 else dy)
                    for z, x, y, dy in rows
                ]
            profile(m, rows, 64, 0.061, 15, i, 0.024)
            if i % 3 != 0:
                profile(
                    trim,
                    [
                        rows[1],
                        (rows[1][0] + 0.018, rows[1][1] - 0.002, rows[1][2] - 0.002, rows[1][3]),
                    ],
                    64,
                    0.067,
                    15,
                    i,
                    0.025,
                )
            if i % 2 == 1:
                profile(m, [rows[2], rows[4], rows[7], rows[9]], 64, 0.079, 16, i, 0.019)
        skirt = flush("Silk skirts")
    upper = []
    fore = []
    for a in [-1, 1]:
        r = 0.069 if not fem else U(0.064, 0.082)
        profile(
            m,
            [
                (-0.305, 0.052, 0.051, 0.005),
                (-0.285, 0.059, 0.056, 0.007),
                (-0.242, 0.05, 0.055, 0),
                (-0.16, 0.051, 0.057, 0),
                (-0.103, r * 0.96, r, 0),
                (-0.058, r * 1.06, r * 1.05, 0),
                (0.018, r, r, 0),
                (0.052, r * 0.63, r * 0.68, 0),
                (0.062, 0, 0, 0),
            ],
            20,
            0.034,
            7,
            i,
            0.018,
        )
        upper.append(flush("Sleeve"))
        profile(
            m,
            [
                (-0.258, 0.043, 0.045, -0.005),
                (-0.248, 0.049, 0.049, -0.005),
                (-0.198, 0.047, 0.044, 0),
                (-0.14, 0.045, 0.049, 0),
                (-0.087, 0.051, 0.052, 0),
                (-0.042, 0.054, 0.057, 0.012),
                (-0.006, 0.056, 0.058, 0.009),
                (0.035, 0.042, 0.04, 0.004),
                (0.042, 0, 0, 0),
            ],
            18,
            0.035,
            6,
            i,
            0.026,
        )
        lathe(l, 0, 0, -0.274, [(0, 0.041), (0.022, 0.043)], 14)
        glove = l if fem and i % 2 else sk
        ball(glove, 0, -0.01, -0.31, 0.03, 0.065, 9, 1.35)
        for j in range(4):
            beam(
                glove,
                (0, -0.038 + 0.017 * j, -0.337),
                (-a * 0.018, -0.035 + 0.015 * j, -0.385 - 0.011 * (j % 2)),
                0.009,
                6,
                0.007,
            )
        beam(glove, (-a * 0.012, -0.031, -0.302), (-a * 0.03, -0.057, -0.353), 0.012, 7, 0.009)
        fore.append(flush("Cuff and hand"))
    leg = pick(coats) if i % 3 else m
    profile(
        leg,
        [
            (-0.463, 0.065, 0.063, 0),
            (-0.423, 0.072, 0.077, -0.006),
            (-0.393, 0.076, 0.079, 0),
            (-0.28, 0.072, 0.084, 0),
            (-0.18, 0.083, 0.091, 0),
            (-0.066, 0.093, 0.099, 0),
            (0.02, 0.094, 0.103, 0.005),
            (0.062, 0.072, 0.085, 0.005),
        ],
        18,
        0.017,
        8,
        i,
        0.021,
    )
    thigh = flush("Upper leg")
    profile(
        leg,
        [
            (-0.432, 0.057, 0.068, 0),
            (-0.413, 0.066, 0.072, 0),
            (-0.382, 0.07, 0.079, 0.009),
            (-0.356, 0.065, 0.066, -0.004),
            (-0.276, 0.061, 0.065, 0.005),
            (-0.163, 0.065, 0.079, 0.014),
            (-0.101, 0.068, 0.077, 0.017),
            (-0.031, 0.07, 0.066, 0),
            (0.013, 0.068, 0.064, 0.005),
            (0.043, 0.032, 0.044, 0.006),
        ],
        18,
        0.026,
        7,
        i,
        0.019,
    )
    shin = flush("Lower leg")
    profile(
        clothblack,
        [
            (-0.069, 0.058, 0.129, -0.054),
            (-0.054, 0.063, 0.135, -0.062),
            (-0.029, 0.059, 0.125, -0.064),
            (-0.008, 0.053, 0.094, -0.035),
            (0.041, 0.048, 0.068, 0.004),
            (0.108, 0.048, 0.063, 0.013),
        ],
        16,
    )
    box(wood, 0, 0.018, -0.069, 0.094, 0.087, 0.016)
    foot = flush("Boot")
    return fem, sh, torso, h, skirt, upper, fore, thigh, shin, foot


# Cast with keyed gaze, shoulder motion and two-bone stride
def asset(o, loc, parent):
    t = copy(o, *loc)
    t.parent = parent
    return t


def poses(o, r, f=None):
    o.rotation_euler = r
    if f != None:
        o.keyframe_insert("rotation_euler", frame=f)


def position(o, xyz, f=None):
    o.location = xyz
    if f != None:
        o.keyframe_insert("location", frame=f)


def programme():
    for a in [-1, 1]:
        quad(paper, (0, 0, 0), (0.193 * a, 0.032, 0), (0.193 * a, 0.032, 0.26), (0, 0, 0.26))
        for j in range(14):
            z = 0.03 + j * 0.014
            beam(coal, (0.021 * a, 0.005, z), (0.161 * a, 0.028, z), 0.0014)
    return flush("Guidebook")


book = programme()


def visitor(model, x, y, base, angle, pose="chat", time=(0, 0), speed=0, scale=None):
    fem, sh, torso, head, skirt, upper, fore, thigh, shin, foot = model
    seated = pose in ["read", "sit", "seat"]
    walk = speed != 0
    scale = scale or (U(0.903, 1.008) if fem else U(0.95, 1.104))
    hip = 0.931 if not seated else 0.509 / scale
    root = obj("Visitor", None, (x, y, base + hip * scale))
    root.scale = (scale,) * 3
    root.rotation_euler.z = angle
    root.empty_display_size = 0.05
    body = asset(torso, (0, 0, 0), root)
    face = asset(head, (0, -0.002, 0.526), body)
    skirt = asset(skirt, (0, 0, 0), root) if skirt else None
    arms = []
    legs = []
    for i, a in enumerate([-1, 1]):
        up = asset(upper[i], (a * sh, 0, 0.397), body)
        low = asset(fore[i], (0, 0, -0.286), up)
        arms.append((up, low))
        if not fem:
            th = asset(thigh, (a * 0.092, 0, 0), root)
            calf = asset(shin, (0, 0, -0.436), th)
            shoe = asset(foot, (0, 0, -0.431), calf)
            legs.append((th, calf, shoe))
        elif walk:
            legs.append((None, None, asset(foot, (0, 0, 0), root)))
    lean = U(0.02, 0.21) if seated else U(0.008, 0.068)
    if pose == "read":
        lean = 0.28
    shift = U(-0.078, 0.078)
    gaze = U(-0.25, 0.25)
    if pose == "read":
        prog = asset(book, (0, -0.373, 0.124), body)
        prog.rotation_euler.x = 1.12
    if pose == "point":
        gaze = U(-0.18, 0.12)
    couple = walk and abs(y + 27) < 0.48 and x > 1
    if couple:
        inward = 1 if x < 3.1 else -1
        gaze = 0.145 * inward
    phase = U(0, tau)
    cycle = 1.25 * scale / max(0.1, speed) * 24
    frames = (
        [None]
        if time == (0, 0)
        else list(range(time[0], time[1] + 3, 2 if walk else 27)) + [time[1]]
    )
    for f in frames:
        t = (f or 0) - time[0]
        theta = t * tau / cycle + phase
        noise = sin((f or 0) * 0.047 + phase)
        breath = cos((f or 0) * 0.026 + phase)
        if walk:
            dist = ((f or 0) - (time[0] + time[1]) * 0.5) * speed / 24
            sway = 0.027 * sin(theta + 0.69)
            lift = -0.029 - 0.027 * cos(theta * 2 - 0.35)
            position(
                root,
                (
                    x + sin(angle) * dist + cos(angle) * sway,
                    y - cos(angle) * dist + sin(angle) * sway,
                    base + scale * (hip + lift),
                ),
                f,
            )
            poses(body, (0.046 + 0.008 * breath, 0.016 * cos(theta), 0.104 * sin(theta + 1.5)), f)
            if skirt:
                poses(
                    skirt,
                    (-0.016 + 0.038 * cos(theta), 0.029 * sin(theta + 0.3), -0.065 * cos(theta)),
                    f,
                )
        else:
            poses(
                body,
                (
                    lean + 0.019 * noise,
                    shift + 0.02 * breath,
                    0.126 * noise + (0.12 if pose == "point" else 0.042),
                ),
                f,
            )
        poses(
            face,
            (
                (
                    0.33
                    if pose == "read"
                    else -0.41
                    if pose == "look"
                    else -0.236
                    if pose == "point"
                    else -0.032
                )
                + 0.054 * noise,
                0.064 * breath,
                gaze + 0.235 * breath
                if not couple
                else gaze + inward * (0.29 + 0.32 * sin(0.056 * f - 1.2)),
            ),
            f,
        )
        for i, a in enumerate([-1, 1]):
            up, low = arms[i]
            u = 0.064 if not fem else 0.11
            el = -0.22
            spread = 0.119
            swivel = 0
            if walk:
                u = -0.254 * a * cos(theta - 0.14) + 0.142
                el = -0.39 + 0.102 * a * cos(theta)
                if couple and a == inward:
                    u = -0.196 + 0.05 * noise
                    el = -1.03 + 0.17 * breath
                    swivel = -a * 0.32
                    spread = 0.266
                if fem and not couple and (i == 0 or x < 0):
                    u = -0.21 + 0.044 * noise
                    el = -1.12 + 0.116 * breath
                    swivel = -a * 0.69
                    spread = 0.24
            elif pose in ["read", "seat", "sit"]:
                u = -0.36 if pose == "read" else -0.47 + 0.092 * noise
                el = -0.77 if pose == "read" else -0.44 + 0.15 * breath
                spread = 0.18
                swivel = -a * 0.3
                if i == 1 and pose == "seat":
                    u = 0.58
                    el = -0.43
                    swivel = 0.16
            elif pose == "point" and a == -1:
                u = -1.71 + 0.104 * noise
                el = -0.39 - 0.18 * noise
                spread = 0.088
                swivel = 0.18
            elif pose == "look" and a == 1:
                u = -0.83 + 0.126 * breath
                el = -1.85
                swivel = -0.63
            elif pose == "chat" and a == 1:
                u = -0.22 + 0.148 * noise
                el = -1.13 + 0.45 * breath
                spread = 0.181
                swivel = -0.38
            elif pose == "hold":
                u = -0.231
                el = -1.26 + 0.096 * noise
                swivel = -a * 0.71
            elif pose == "rest" and a == -1:
                u = 0.24
                el = -0.96
                spread = 0.51
                swivel = 0.91
            else:
                u += 0.094 * breath
                el -= 0.093 * noise
            poses(up, (u, -a * spread, swivel), f)
            poses(low, (el, a * 0.053, a * 0.026), f)
            if not legs:
                continue
            th, ca, shoe = legs[i]
            if walk:
                u = (theta / tau + i * 0.5) % 1
                if u < 0.55:
                    dy = 1.25 * (u - 0.275)
                    dz = 0
                else:
                    r = (u - 0.55) / 0.45
                    dy = 0.34375 * cos(pi * r) + 0.067 * sin(2 * pi * r)
                    dz = 0.141 * sin(pi * r) ** 1.54
                vert = hip + lift - 0.078 - dz
                ang = atan2(dy, vert)
                bend = acos(min(0.99999, hypot(dy, vert) / 0.867))
                if fem:
                    position(shoe, (a * 0.081, 0.64 * dy + 0.04, -vert), f)
                    poses(shoe, (0.12 * sin(2 * pi * u), 0, a * 0.073), f)
                    continue
                thighrot = ang - bend
                knee = 2 * bend
            elif seated:
                thighrot = -1.54 + a * 0.052
                knee = 1.378 + a * 0.142
            else:
                thighrot = -0.114 + a * shift * 1.54
                knee = 0.197 + a * 0.047
            poses(th, (thighrot, (-a * 0.058 if not walk else 0), 0), f)
            poses(ca, (knee, 0, 0), f)
            poses(shoe, (-thighrot - knee, 0, 0.106 * a), f)
    return root


def bench():
    for j in range(5):
        box(wood, 0, -0.21 + j * 0.11, 0.454, 2.81, 0.103, 0.058)
    for j in range(4):
        box(wood, 0, 0.249 + 0.021 * j, 0.65 + 0.106 * j, 2.81, 0.055, 0.097)
    for x in (-1.16, 1.16):
        for a in (-1, 1):
            beam(iron, (x, a * 0.242, 0.013), (x, a * 0.129, 0.45), 0.043, 8)
        beam(iron, (x, 0.19, 0.41), (x, 0.334, 1.041), 0.041, 8)
        beam(iron, (x, -0.25, 0.418), (x, 0.25, 0.418), 0.059, 8)
        beam(iron, (x, -0.22, 0.45), (x, -0.22, 0.69), 0.031, 8)
        beam(iron, (x, -0.22, 0.69), (x, 0.31, 0.69), 0.031, 8)
        ball(gold, x, 0.332, 1.052, 0.054, n=8)
    return flush("Cast iron bench")


seat = bench()
print("Anatomy loaded", flush=True)


def dispose(model):
    for o in model[2:]:
        for part in o if isinstance(o, list) else [o]:
            if part:
                b.data.objects.remove(part, do_unlink=True)


def build():
    R.seed(1154)
    men = [outfit(i, False) for i in range(14)]
    women = [outfit(i, True) for i in range(14)]
    people = men + women
    print("Wardrobe finished", flush=True)

    def talk(x, y, ang, t=(0, 0), size=2):
        for k in range(size):
            a = ang + tau * k / size
            px = x + 0.74 * cos(a)
            py = y + 0.74 * sin(a)
            visitor(
                pick(people),
                px,
                py,
                0.003,
                a - pi * 0.5 + U(-0.31, 0.31),
                pick(["chat", "rest", "hold", "look", "chat", "rest"]),
                t,
            )

    def stroll(x, y, ang, tm, speed=None, kind=None):
        visitor(kind or pick(people), x, y, 0.001, ang, "walk", tm, speed or U(0.82, 1.27))

    def resting(x, y, ang, tm):
        copy(seat, x, y, 0, ang)
        for j in [-0.63, 0.65]:
            visitor(
                pick(men),
                x + j * cos(ang),
                y + j * sin(ang) - 0.051,
                0.012,
                ang + U(-0.12, 0.12),
                pick(["read", "seat", "sit"]),
                tm,
                scale=U(0.965, 1.022),
            )

    # exhibit groups face across one another
    for sign in [-1, 1]:
        for side in [-1, 1]:
            for j in range(13):
                x = sign * (26 + j * 10.1)
                y = side * U(15.45, 16.4)
                visitor(
                    pick(people), x, y, 7.5, 0 if side == 1 else pi, pick(["chat", "hold", "look"])
                )
                if j % 2:
                    visitor(pick(people), x + 1.1, y, 7.5, 0.66 if side == 1 else pi - 0.58, "rest")
            for j in range(9):
                x = sign * (32 + 13 * j)
                t = (193, 709) if sign > 0 and x < 123 else (0, 0)
                if j % 3 == 0:
                    resting(x, side * 8.14, 0 if side > 0 else pi, t)
                else:
                    talk(x, side * U(6.25, 7.42), U(-1, 1), t, pick([2, 3]))
            if sign < 0:
                for j in range(7):
                    talk(U(-111, -26), side * U(2.3, 4.1), j)
        for j in range(9):
            x = sign * (23 + 7 * j)
            y = U(-87, -83)
            visitor(pick(people), x, y, 0, pick([-pi / 2, pi / 2]), "rest")
            if j % 2:
                visitor(pick(people), x + 0.64, y - 0.91, 0, 1.6, "chat")
        for i in range(8):
            visitor(
                pick(people),
                sign * (0.65 + 1.61 * i),
                -76 + U(-2, 2),
                0,
                pi + U(-0.4, 0.4),
                "rest",
                (1, 192),
                U(0.61, 1.0),
            )
        for i in range(6):
            visitor(pick(people), sign * U(4, 76), -103 + U(-1, 1), -4.145, U(-pi, pi), "rest")
        for j in range(7):
            visitor(pick(people), sign * 22, -58 + j * 7.5, 7.48, -pi * 0.5 * sign, "look")
        for j in range(4):
            talk(sign * U(9.2, 10.2), j * 11 + 5, pi * 0.22, (709, 1200), pick([2, 3]))
        for j in range(3):
            resting(sign * 10.15, -32.7 + j * 10.8, -sign * pi * 0.5, (385, 1200))
        for j in range(4):
            talk(sign * U(9.94, 10.66), -37.6 + j * 10.46, 0.69, (385, 1200))
        for j in range(3):
            talk(sign * U(3, 6), U(18, 36), U(-pi, pi), (0, 0))
    # deliberately open crossing places, paired strolling lanes
    for lane, y in enumerate([-4.88, -3.77, -2.37, 2.58, 3.91, 5.07]):
        ang = pi / 2 if lane in (0, 1, 4, 5) else -pi / 2
        v = (1.034, 1.02, 0.942, 1.24, 0.927, 0.918)[lane]
        for x in [32, 51, 73, 97] if lane not in (1, 5) else [32.32, 73.3, 97.06]:
            if x > 62 and y < 0 and lane in (0, 1):
                continue
            f = (193, 384) if x > 62 else (553, 708)
            stroll(x, y, ang, f, v)
    for x, y in [
        (66, 5),
        (70, 5.9),
        (94, -5.11),
        (104, -4.97),
        (81, -4.3),
        (44, 4.85),
        (36, -4.96),
    ]:
        if x in (66, 70, 44):
            continue
        talk(x, y, 0.3, (193, 708))
    # approaching the cascade
    for x, y in [
        (-6.4, -23),
        (-5.21, -23.18),
        (-3.02, -14.62),
        (-1.86, -14.9),
        (2.57, -27),
        (3.453, -27.18),
        (6.38, -16.25),
        (7.64, -16.13),
    ]:
        stroll(x, y, pi if x < 0 else 0, (385, 552), 1.016 if x < 0 else 0.785)
    for x, y in [
        (5, -11),
        (-7.4, -30.61),
        (7.01, -19.95),
        (-2, -28.07),
        (2, -15.05),
        (-4.2, -10.1),
    ]:
        talk(x, y, 0.36, (385, 552), 2)
    for x, y in [
        (-0.8, -8.82),
        (0.32, -8.93),
        (1.36, -9.07),
        (-5.28, -7.54),
        (-6.5, -6.58),
        (7.88, -4.46),
    ]:
        visitor(
            pick(people), x, y, 0, atan2(-x, y), pick(["point", "hold", "rest", "look"]), (385, 552)
        )
    for x, y in [(-9.12, 1.45), (9.11, -2.8), (-9.21, 10.72), (9.16, 6.31)]:
        stroll(x, y, pi if x > 0 else 0, (709, 876), 1.023)
    for y in [9.5, 10.62, 14.11]:
        for x in [-6.7, 3.1, 12.4]:
            stroll(x, y, pi / 2 if y < 11 else -pi / 2, (709, 876), 1.11)
    for x in [-6.0, -4.86, 1.64, 5.0, 6.17]:
        stroll(x, U(-25, -19), pi if x < 0 else 0, (1033, 1200), 0.937)
    for model in people:
        dispose(model)
    b.data.objects.remove(seat, do_unlink=True)
    b.data.objects.remove(book, do_unlink=True)
    print("Cast", len(col.objects), flush=True)


build()
exec(open("finishing.py").read())
