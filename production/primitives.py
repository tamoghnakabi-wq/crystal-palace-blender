"""Parametric palace, shared by the film and the self-contained architecture study."""

ARCHITECTURE_ONLY = globals().get("ARCHITECTURE_ONLY", False)
import bpy as b, math, sys, os, random as R, numpy as np, time
from math import *
from mathutils import Vector as V, Matrix as M
from collections import defaultdict

R.seed(43)
U = R.uniform
pick = R.choice

s = b.context.scene
D = b.data


def group(name):
    global col
    col = D.collections.new(name)
    s.collection.children.link(col)


def obj(name, data, loc=(0, 0, 0)):
    o = D.objects.new(name, data)
    col.objects.link(o)
    o.location = loc
    return o


def N(t, name, **kw):
    n = t.nodes.new("ShaderNode" + name)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def plug(t, n, key, x):
    if isinstance(x, b.types.NodeSocket):
        t.links.new(x, n.inputs[key])
    else:
        n.inputs[key].default_value = (
            (x, x, x, 1) if isinstance(x, (float, int)) and n.inputs[key].type == "RGBA" else x
        )


def op(t, kind, *xs):
    n = N(t, "Math", operation=kind)
    for i, x in enumerate(xs):
        plug(t, n, i, x)
    return n.outputs[0]


def mix(t, kind, f, a, c):
    n = N(t, "MixRGB", blend_type=kind)
    for i, x in enumerate((f, a, c)):
        plug(t, n, i, x)
    return n.outputs[0]


def rgb(c):
    if isinstance(c, str):
        return tuple((int(c[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)
    return c


def value(t, k, v):
    n = N(t, "Value", name=k)
    n.outputs[0].default_value = v
    return n.outputs[0]


def new(name):
    m = D.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    t = m.node_tree
    t.nodes.clear()
    out = N(t, "OutputMaterial")
    return m, t, out


def noise(t, v, scale, detail=3):
    n = N(t, "TexNoise")
    plug(t, n, 0, v)
    plug(t, n, "Scale", scale)
    plug(t, n, "Detail", detail)
    return n.outputs["Fac"]


def combine(t, a, c, out):
    add = N(t, "AddShader")
    plug(t, add, 0, a.outputs[0])
    plug(t, add, 1, c.outputs[0])
    plug(t, out, 0, add.outputs[0])


def vector(t, kind, x, y):
    n = N(t, "VectorMath", operation=kind)
    plug(t, n, 0, x)
    plug(t, n, 1, y)
    return n.outputs[1 if kind == "DOT_PRODUCT" else 0]


def ramp(t, x, a, c):
    return op(t, "MULTIPLY", op(t, "SUBTRACT", x, a), 1 / (c - a))


def scanTex(t, pos, k, r):
    v = vector(t, "MULTIPLY", pos, (r, r, r))
    tex = N(
        t,
        "TexImage",
        image=D.images.load(os.path.abspath(k + "_Diffuse.jpg"), check_existing=True),
        projection="BOX",
        projection_blend=0.19,
    )
    plug(t, tex, 0, v)
    return tex.outputs[0]


def surface(name, c, tex=0, metal=0, ao=1, lit=0):
    m, t, out = new(name)
    base = rgb(c)
    m.diffuse_color = base
    g = N(t, "NewGeometry")
    pos = g.outputs["Position"]
    norm = g.outputs["Normal"]
    color = base
    if tex:
        grain = noise(t, pos, tex, 4)
        color = mix(t, "MULTIPLY", 1, base, op(t, "MULTIPLY_ADD", grain, 1.28, 0.32))
        bump = N(t, "Bump")
        plug(t, bump, "Strength", 0.22)
        plug(t, bump, "Distance", min(0.05, 0.021 / tex))
        plug(t, bump, "Height", grain)
        norm = bump.outputs[0]
    tx = {
        "Parquet": ("wood_floor_worn", 0.26, 0.84),
        "Fine gravel": ("gravelly_sand", 0.25, 0.87),
        "Portland stone": ("white_sandstone_blocks_02", 0.23, 0.43),
        "Fine carved limestone": ("marble_01", 0.47, 0.41),
        "Bark": ("palm_bark", 0.61, 1),
        "Patinated bronze": ("green_metal_rust", 0.64, 0.58),
        "Carrara marble": ("marble_01", 0.46, 0.26),
        "Brushed brass": ("concrete_floor_worn_001", 0.4, 0.16),
    }
    if name in tx and not ARCHITECTURE_ONLY:
        k, r, w = tx[name]
        scan = scanTex(t, pos, k, r)
        if name == "Parquet":
            scan = mix(t, "MULTIPLY", 1, scan, (0.96, 1.26, 1.62, 1))
        color = mix(t, "MIX", w, color, scan)
        bump = N(t, "Bump")
        plug(t, bump, "Strength", 0.48)
        plug(t, bump, "Distance", 0.023 if name != "Portland stone" else 0.078)
        plug(t, bump, "Height", scan)
        plug(t, bump, "Normal", norm)
        norm = bump.outputs[0]
    shade = N(t, "BsdfDiffuse")
    plug(t, shade, 0, color)
    plug(t, shade, "Normal", norm)
    sky = op(t, "MULTIPLY_ADD", vector(t, "DOT_PRODUCT", norm, (0, 0, 1)), 0.115, 0.195)
    if ao and name not in ["Silver fillets", "Sunlit spray", "Opaline gas mantle"]:
        oc = N(t, "AmbientOcclusion", samples=1)
        plug(t, oc, "Distance", 3.5)
        sky = op(t, "MULTIPLY", sky, op(t, "MULTIPLY_ADD", oc.outputs[1], 0.83, 0.17))
    amb = mix(t, "MULTIPLY", 1, color, mix(t, "MULTIPLY", 1, (0.84, 0.95, 1.16, 1), sky))
    if name == "Parquet":
        incidence = op(
            t,
            "POWER",
            op(t, "SUBTRACT", 1, vector(t, "DOT_PRODUCT", g.outputs["Incoming"], norm)),
            4,
        )
        gleam = op(t, "MULTIPLY", incidence, op(t, "MULTIPLY", sky, grain))
        amb = mix(t, "ADD", 1, amb, mix(t, "MULTIPLY", 1, (0.81, 0.79, 0.67, 1), gleam))
    if metal:
        rr = vector(t, "REFLECT", vector(t, "MULTIPLY", g.outputs["Incoming"], (-1, -1, -1)), norm)
        l = vector(t, "DOT_PRODUCT", rr, unitSun)
        l = op(t, "POWER", op(t, "MAXIMUM", l, 0), 95 if metal != 0.11 else 380)
        refl = op(t, "MULTIPLY_ADD", l, metal * 6, 0.11 * metal)
        amb = (
            mix(t, "ADD", refl, amb, (1.0, 0.68, 0.32, 1))
            if False
            else mix(t, "ADD", 1, amb, mix(t, "MULTIPLY", 1, (1.0, 0.69, 0.35, 1), refl))
        )
    if lit:
        amb = mix(t, "ADD", 1, amb, lit)
    dist = N(t, "CameraData").outputs["View Distance"]
    fog = op(t, "SUBTRACT", 1, op(t, "EXPONENT", op(t, "MULTIPLY", dist, -0.00109)))
    amb = mix(t, "MIX", fog, amb, (0.31, 0.319, 0.326, 1))
    plug(t, shade, "Color", mix(t, "MULTIPLY", 1, color, op(t, "SUBTRACT", 1, fog)))
    em = N(t, "Emission")
    plug(t, em, 0, amb)
    combine(t, shade, em, out)
    return m


def env(t, v, strength=1):
    rot = N(t, "VectorRotate", rotation_type="Z_AXIS")
    plug(t, rot, "Vector", v)
    plug(t, rot, "Angle", -0.628 - angle)
    if ARCHITECTURE_ONLY:
        # Analytic sky for the public demo, including window reflections.
        z = vector(t, "DOT_PRODUCT", rot.outputs[0], (0, 0, 1))
        colour = mix(
            t, "MIX", op(t, "MAXIMUM", 0.0, z), (1.17, 1.02, 0.85, 1), (0.13, 0.35, 0.73, 1)
        )
        return mix(t, "MULTIPLY", 1, colour, strength)
    n = N(t, "TexEnvironment", image=hdri)
    plug(t, n, 0, rot.outputs[0])
    return mix(t, "MULTIPLY", 1, n.outputs[0], strength)


def pane():
    m, t, out = new("Crown glass • sky reflection")
    g = N(t, "NewGeometry")
    q = noise(t, g.outputs["Position"], 0.65, 2)
    a = N(t, "Bump")
    plug(t, a, "Height", q)
    plug(t, a, "Strength", 0.5)
    plug(t, a, "Distance", 0.025)
    view = vector(t, "MULTIPLY", g.outputs["Incoming"], (-1, -1, -1))
    rr = vector(t, "REFLECT", view, a.outputs[0])
    fr = N(t, "Fresnel")
    plug(t, fr, "IOR", 1.47)
    # panes receive slightly different sky colours
    snapped = N(t, "VectorMath", operation="SNAP")
    plug(t, snapped, 0, g.outputs["Position"])
    plug(t, snapped, 1, (1.25, 1.25, 1.85))
    paneTint = noise(t, snapped.outputs[0], 0.36, 1)
    var = op(t, "MULTIPLY_ADD", paneTint, 1.43, 0.38)
    reflected = env(
        t, rr, op(t, "MULTIPLY", var, op(t, "MULTIPLY_ADD", fr.outputs[0], 0.67, 0.094))
    )
    em = N(t, "Emission")
    plug(t, em, 0, mix(t, "ADD", 1, reflected, (0.001, 0.006, 0.009, 1)))
    tr = N(t, "BsdfTransparent")
    plug(
        t,
        tr,
        0,
        mix(
            t,
            "MIX",
            N(t, "LightPath").outputs["Is Shadow Ray"],
            mix(
                t, "MULTIPLY", 1, (0.38, 0.47, 0.48, 1), op(t, "MULTIPLY_ADD", paneTint, 0.67, 0.62)
            ),
            (0.94, 0.94, 0.94, 1),
        ),
    )
    combine(t, tr, em, out)
    return m


def lake():
    m, t, out = new("Basin • wind on water")
    g = N(t, "NewGeometry")
    p = g.outputs["Position"]
    o = N(t, "VectorMath", operation="ADD")
    plug(t, o, 0, vector(t, "MULTIPLY", p, (1, 2.6, 1)))
    for f, d in [(1, 0), (1440, 24)]:
        o.inputs[1].default_value = (d, d * 0.45, d * 0.5)
        o.inputs[1].keyframe_insert("default_value", frame=f)
    w = noise(t, o.outputs[0], 1.2, 4)
    bump = N(t, "Bump")
    plug(t, bump, "Strength", 0.62)
    plug(t, bump, "Distance", 0.065)
    plug(t, bump, "Height", w)
    n = N(t, "BsdfAnisotropic")
    plug(t, n, "Color", (0.56, 0.67, 0.69, 1))
    plug(t, n, "Roughness", 0.027)
    plug(t, n, "Normal", bump.outputs[0])
    em = N(t, "Emission")
    plug(t, em, 0, (0.016, 0.057, 0.054, 1))
    combine(t, n, em, out)
    return m


# Batched construction
verts = []
faces = []
mids = []
mats = {}
smooth = []


def flush(name, loc=(0, 0, 0)):
    global verts, faces, mids, mats, smooth
    if not verts:
        return
    me = D.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.array(mids, "i"))
    me.polygons.foreach_set("use_smooth", np.array(smooth, bool))
    me.update()
    o = obj(name, me, loc)
    verts = []
    faces = []
    mids = []
    mats = {}
    smooth = []
    return o


def add(m, vs, fs, sm=False):
    i = len(verts)
    verts.extend(vs)
    j = mats.setdefault(m, len(mats))
    faces.extend(tuple(i + k for k in face) for face in fs)
    mids.extend([j] * len(fs))
    smooth.extend([sm] * len(fs))


cube = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, x, y, z, w, d, h):
    l = x - w * 0.5
    r = x + w * 0.5
    a = y - d * 0.5
    c = y + d * 0.5
    q = z - h * 0.5
    u = z + h * 0.5
    add(
        m,
        [(l, a, q), (r, a, q), (r, c, q), (l, c, q), (l, a, u), (r, a, u), (r, c, u), (l, c, u)],
        cube,
    )


def quad(m, *v):
    add(m, v, [(0, 1, 2, 3)])


rings = {}


def ring(n):
    if n not in rings:
        rings[n] = [(cos(t * tau / n), sin(t * tau / n)) for t in range(n)]
    return rings[n]


sides = {}


def wall(n):
    if n not in sides:
        sides[n] = [(j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n)]
    return sides[n]


def beam(m, a, c, r, n=4, r2=None):
    a = V(a)
    c = V(c)
    v = (c - a).normalized()
    u = v.cross((0, 0, 1) if abs(v.z) < 0.9 else (0, 1, 0)).normalized()
    w = v.cross(u)
    vs = [
        tuple(pt + u * (r0 * xx) + w * (r0 * yy))
        for pt, r0 in [(a, r), (c, r if r2 == None else r2)]
        for xx, yy in ring(n)
    ]
    add(m, vs, wall(n), n > 5)


def lathe(m, x, y, z, p, n=12, sy=1, fold=0):
    vs = [
        (x + r * xx * (1 + (j % 2) * fold), y + r * yy * sy * (1 + (j % 2) * fold), z + h)
        for h, r in p
        for j, (xx, yy) in enumerate(ring(n))
    ]
    add(
        m,
        vs,
        [
            (a + k * n, c + k * n, d + k * n, e + k * n)
            for k in range(len(p) - 1)
            for a, c, d, e in wall(n)
        ],
        fold == 0,
    )


def ball(m, x, y, z, r, h=None, n=10, sy=1):
    lathe(
        m,
        x,
        y,
        z,
        [
            (sin(a * pi / (n // 2) - pi / 2) * (h or r), cos(a * pi / (n // 2) - pi / 2) * r)
            for a in range(n // 2 + 1)
        ],
        n,
        sy,
    )


def copy(o, x, y, z, rot=0, scale=1):
    a = obj(o.name.split(".")[0], o.data, (x, y, z))
    a.rotation_euler.z = rot
    a.scale = (scale,) * 3
    return a
