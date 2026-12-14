import bpy as b, os, sys, time, glob, math, numpy as np
from pathlib import Path
from mathutils import Vector as V, Matrix, Quaternion
from functools import lru_cache
from math import pi, sin, cos, radians

here = Path(__file__).resolve().parent
D = b.data
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], "f")


def rgb(v):
    if isinstance(v, (int, float)):
        return (float(v),) * 3 + (1.0,)
    return (
        tuple((int(v[k : k + 2], 16) / 255.0) ** 2.2 for k in (0, 2, 4)) + (1.0,)
        if type(v) == str
        else v
    )


def node(t, typ, **prop):
    n = t.nodes.new("ShaderNode" + typ)
    for k, v in prop.items():
        setattr(n, k, v)
    return n


def plug(t, n, k, source):
    if isinstance(source, b.types.NodeSocket):
        t.links.new(source, n.inputs[k])
    else:
        i = n.inputs[k]
        i.default_value = rgb(source) if i.type == "RGBA" else source


def mathN(t, op, *args):
    n = node(t, "Math", operation=op)
    for i, k in enumerate(args):
        plug(t, n, i, k)
    return n.outputs[0]


def blend(t, op, fac, a, b1):
    n = node(t, "MixRGB", blend_type=op)
    for j, k in enumerate([fac, a, b1]):
        plug(t, n, j, k)
    return n.outputs[0]


def sample(t, path, coord=None, limit=1024):
    im = D.images.load(str((here / path).resolve()), check_existing=True)
    if max(im.size) > limit and im.size[0]:
        k = limit / max(im.size)
        im.scale(round(im.size[0] * k), round(im.size[1] * k))
        im.pack()
    tex = node(t, "TexImage", image=im, interpolation="Linear")
    if coord is not None:
        plug(t, tex, "Vector", coord)
    return tex


def layout(t):
    # Layout a material graph according to its longest path
    depth = {}

    def branch(n, d):
        if depth.get(n, -1) >= d:
            return
        depth[n] = d
        for inp in n.inputs:
            for link in inp.links:
                branch(link.from_node, d + 1)

    for n in t.nodes:
        if n.type in ("OUTPUT_MATERIAL", "OUTPUT_WORLD"):
            branch(n, 0)
    rows = {}
    for n, dep in depth.items():
        r = rows.get(dep, 0)
        n.location = (450 - dep * 316, 610 - r)
        rows[dep] = r + (
            830
            if n.type == "BSDF_PRINCIPLED"
            else 417
            if n.type in ("TEX_IMAGE", "TEX_NOISE")
            else 270
        )


def basic(name):
    m = D.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    bs = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    m.cycles.emission_sampling = "NONE"
    return m, t, bs


def cloth(t, c, style, scale):
    tx = node(t, "TexCoord").outputs["UV"]
    v = node(t, "VectorMath", operation="MULTIPLY")
    plug(t, v, 0, tx)
    plug(t, v, 1, scale)
    sw = sample(t, "resources/" + style + "_Diffuse.jpg", v.outputs[0])
    lum = node(t, "RGBToBW")
    plug(t, lum, 0, sw.outputs[0])
    grey = lum.outputs[0]
    roughness = sample(t, "resources/" + style + "_Rough.jpg", v.outputs[0])
    roughness.image.colorspace_settings.name = "Non-Color"
    grey2 = roughness.outputs["Color"]
    k = {
        "quatrefoil_jacquard_fabric": 3.6,
        "poly_wool_herringbone": 3.0,
        "velour_velvet": 2.7,
        "rough_linen": 1.6,
    }[style]
    mean = 0.86 if style == "poly_wool_herringbone" else 0.718
    relief = mathN(t, "MULTIPLY_ADD", grey2, -k, 1.0 + k * mean)
    strength = mathN(
        t,
        "ADD",
        mathN(
            t,
            "MULTIPLY_ADD",
            grey,
            2.05 if style == "poly_wool_herringbone" else 0.85,
            -0.4 if style == "poly_wool_herringbone" else -0.072,
        ),
        relief,
    )
    return blend(t, "MULTIPLY", 1, c, mathN(t, "MAXIMUM", 0.25, strength)), grey2


palette = {
    "coat": "34333a 584134 383e46 3e3832 385056 686053 2a333d 39434b 382f29 615955 3e3932",
    "dress": "814938 22454a 374458 694143 967052 6a3936 39434c 4e6557 596c72 665264 5b303e 746252 826855 783e36",
    "trim": "b18451 2d3030 2f3437 bfad8f 493936 753f32 c6b69d 3a3028 26323b 59374a c9b89d 403527 844739",
    "hair": "352520 462f26 231a1b 937767 74452e 5f4336 2c1e19",
    "hat": "25242a 3c3532 262629 564131",
    "straw": "c59e68 dcc098 654134",
    "brocade": "7a623e 907c65 57504b 3f4e4d",
    "lapel": "27252a 4c352f 20272c 3c3534",
    "tie": "302731 712c24 303438 524337 36332c",
}
swatches = {
    "horn": "594433",
    "linen": "e6dbbd",
    "lace": "ddd2b0",
    "gilt": "bb8c42",
    "jet": "396358",
    "pearl": "d4cec3",
    "bud": "b64e39",
    "worsted": "3c4145",
    "edging": "30282a",
    "glove": "c6b391",
    "vellum": "d8c9ac",
    "printed": "53382e",
}


@lru_cache(None)
def material(name):
    exists = D.materials.get("Wardrobe | " + name)
    if exists:
        return exists
    m, t, bs = basic("Wardrobe | " + name)
    key = name.split(":")[0]
    root = key.rstrip("0123456789")
    color = "554839"
    metal = 0
    rough = 0.64
    spec = 0.28
    glow = 0.115
    sheen = 0.0
    alpha = None
    h = None
    if root in palette:
        n = int(name[len(root) :])
        color = palette[root].split()[n]
    elif key in swatches:
        color = swatches[key]
    elif key == "skin":
        path = glob.glob(str(here / "../cast/skins" / name.split(":")[1] / "*diffuse*.png"))[0]
        image = sample(t, path, limit=2048)
        color = blend(t, "MULTIPLY", 1.0, image.outputs[0], (0.864, 0.794, 0.747, 1))
        # natural pores and a more diffuse sheen at grazing angles
        spec = 0.31
        rough = 0.49
        glow = 0.192
        plug(t, bs, "Subsurface Weight", 0.072)
        plug(t, bs, "Subsurface Scale", 0.006)
        plug(t, bs, "Subsurface Radius", (1.0, 0.45, 0.24))
        tex = node(t, "TexNoise")
        plug(t, tex, 0, node(t, "TexCoord").outputs["UV"])
        plug(t, tex, "Scale", 1410.0)
        plug(t, tex, "Detail", 2.0)
        h = tex.outputs[0]
    elif key == "locks":
        _, kind, shade = name.split(":")
        image = sample(t, "atelier/hair/" + kind + "/" + kind + "_diffuse.png")
        color = blend(
            t,
            "MULTIPLY",
            1,
            image.outputs[0],
            [
                (0.59, 0.47, 0.43, 1),
                (0.92, 0.717, 0.56, 1),
                (0.4, 0.276, 0.24, 1),
                (0.983, 0.888, 0.865, 1),
                (1.82, 1.72, 1.62, 1),
            ][int(shade)],
        )
        if shade == "4":
            color = blend(t, "MIX", 0.34, color, "827668")
        alpha = mathN(t, "GREATER_THAN", image.outputs[1], 0.39)
        rough = 0.425
        spec = 0.34
        sheen = 0.076
        glow = 0.129
    elif key in ("brow", "lash", "iris", "boot"):
        k = name.split(":")[-1]
        if key == "brow":
            path = f"atelier/eyebrows/{k}/{k}.png"
        if key == "lash":
            path = "atelier/eyelashes/eyelashes01/eyelashes01.png"
        if key == "iris":
            path = "atelier/eyes/materials/" + k + "_eye.png"
            spec = 0.62
            rough = 0.127
            glow = 0.365
        if key == "boot":
            path = f"atelier/clothes/{k}/{k}_diffuse.png"
            spec = 0.437
            rough = 0.298
            glow = 0.069
        image = sample(t, path, limit=512)
        color = image.outputs[0]
        if key in ("brow", "lash"):
            alpha = mathN(t, "GREATER_THAN", image.outputs[1], 0.41 if key == "brow" else 0.265)
        if key == "iris":
            color = blend(t, "MULTIPLY", 1.0, color, (0.995, 0.961, 0.931, 1))
        if key == "boot":
            color = blend(t, "MULTIPLY", 1.0, color, (0.68, 0.58, 0.542, 1))
    if isinstance(color, str):
        m.diffuse_color = rgb(color)
    if root in (
        "coat",
        "dress",
        "brocade",
        "worsted",
        "straw",
        "trim",
        "hat",
        "lapel",
        "tie",
        "linen",
    ):
        style = {
            "coat": "poly_wool_herringbone",
            "dress": "quatrefoil_jacquard_fabric",
            "brocade": "quatrefoil_jacquard_fabric",
            "trim": "velour_velvet",
            "hat": "velour_velvet",
            "lapel": "velour_velvet",
            "tie": "velour_velvet",
            "worsted": "poly_wool_herringbone",
        }.get(root, "rough_linen")
        if root == "dress" and n % 4 == 3:
            style = "velour_velvet"
        coeff = {
            "coat": (1.61, 1.25, 1.0),
            "dress": (1.24, 0.88, 1.0),
            "worsted": (0.95, 1.41, 1.0),
        }.get(root, (0.98, 1.0, 1.0))
        color, h = cloth(t, color, style, coeff)
        if root in ("dress", "brocade", "trim", "lapel", "tie"):
            rough = 0.59
            spec = 0.23
            sheen = 0.134
        else:
            rough = 0.815
            spec = 0.16
            sheen = 0.064
        glow = 0.109
    if key in ("gilt", "horn", "jet", "pearl"):
        spec = 0.52
        rough = 0.257
        metal = 0.81 if key == "gilt" else 0.11
    if h is not None:
        bump = node(t, "Bump")
        plug(t, bump, "Strength", 0.162 if key == "skin" else 0.46)
        plug(t, bump, "Distance", 0.00024 if key == "skin" else 0.00174)
        plug(t, bump, "Height", h)
        plug(t, bs, "Normal", bump.outputs[0])
    plug(t, bs, "Base Color", color)
    plug(t, bs, "Metallic", metal)
    plug(t, bs, "Roughness", rough)
    plug(t, bs, "Specular IOR Level", spec)
    plug(t, bs, "Sheen Weight", sheen)
    if alpha is not None:
        plug(t, bs, "Alpha", alpha)
    if os.getenv("STUDIO") != "1":
        # supplement diffuse bounce in the galleries
        plug(t, bs, "Emission Color", color)
        plug(t, bs, "Emission Strength", glow * 0.67)
    layout(t)
    return m


def object3(name, collection, data):
    o = D.objects.new(name, data)
    collection.objects.link(o)
    return o


def mesh(path, name, collection, decimate=1.0):
    with np.load(path) as a:
        me = D.meshes.new(name)
        v = a["vertices"] @ C.T
        f = a["faces"]
        uv = a["uv"].reshape(-1, 2)
        mt = a["materials"]
        labs = a["labels"]
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", np.ascontiguousarray(v, "f").ravel())
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", np.ascontiguousarray(f, "i").ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype="i"))
        for label in labs:
            me.materials.append(material(str(label)))
        me.polygons.foreach_set("material_index", np.ascontiguousarray(mt, "i"))
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.update()
        layer = me.uv_layers.new(name="Tailoring")
        layer.data.foreach_set("uv", np.ascontiguousarray(uv, "f").ravel())
        ob = object3(name, collection, me)
        ids = a["indices"]
        weights = a["weights"]
        weights = np.rint(weights * 80).astype("i")
        for ind, joint in enumerate(a["bnames"]):
            vg = ob.vertex_groups.new(name=str(joint))
            p, q = np.where((ids == ind) & (weights > 0))
            if len(p) == 0:
                continue
            z = weights[p, q]
            for k in np.unique(z):
                vg.add(p[z == k].tolist(), float(k) / 80, "REPLACE")
    if decimate < 0.99:
        b.context.view_layer.objects.active = ob
        d = ob.modifiers.new("Dress LOD", "DECIMATE")
        d.ratio = decimate
        b.ops.object.modifier_apply(modifier=d.name)
    return ob


def make_rig(collection, filename):
    with np.load(filename) as a:
        bone = a["bones"]
        bind = a["bind"]
    arm = D.armatures.new("SOMA • 30 anatomical joints and secondary controls")
    ob = object3("MotionBricks • SOMA", collection, arm)
    b.context.view_layer.objects.active = ob
    b.ops.object.mode_set(mode="EDIT")
    for j, name in enumerate(bone):
        eb = arm.edit_bones.new(str(name))
        eb.head = bind[j]
        eb.tail = bind[j] + [0, 0.066, 0]
    b.ops.object.mode_set(mode="OBJECT")
    arm.display_type = "STICK"
    ob.hide_render = True
    return ob


def curve(bag, name, index, t, v, constant=False):
    fc = bag.fcurves.new(data_path=name, index=index)
    a = fc.keyframe_points
    a.add(len(t))
    a.foreach_set("co", np.column_stack((t, v)).astype("f").ravel())
    # Linear between samples. Discrete hide curves remain constant.
    a.foreach_set("interpolation", np.full(len(t), 0 if constant else 1, "i"))
    fc.update()


def action(obj, label):
    anim = obj.animation_data_create()
    act = D.actions.new(name=label)
    slot = act.slots.new(id_type="OBJECT", name="Performance")
    anim.action = act
    anim.action_slot = slot
    layer = act.layers.new("Baked motion")
    strip = layer.strips.new(type="KEYFRAME")
    return strip.channelbag(slot, ensure=True)


def animate(rig, path, start, step=1):
    with np.load(path) as a:
        loc = a["loc"]
        rot = a["quat"]
        bones = a["bones"]
        N = len(loc)
    fr = np.unique(np.r_[np.arange(0, N, step), N - 1])
    bag = action(rig, "MotionBricks  •  " + rig.name)
    for i, bone in enumerate(bones):
        pn = 'pose.bones["' + str(bone) + '"].'
        for k in range(3):
            curve(bag, pn + "location", k, start + fr, loc[fr, i, k])
        for k in range(4):
            curve(bag, pn + "rotation_quaternion", k, start + fr, rot[fr, i, k])


def attach(ob, rig):
    ob.parent = rig
    arm = ob.modifiers.new("NVIDIA SOMA • Skin", "ARMATURE")
    arm.object = rig
    arm.use_deform_preserve_volume = True


def setup(s, n, w, h):
    cp = b.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = "METAL"
    cp.metalrt = "ON"
    cp.refresh_devices()
    for d in cp.devices:
        d.use = d.type == "METAL"
    s.render.engine = "CYCLES"
    s.cycles.device = "GPU"
    s.cycles.samples = n
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 2
    s.cycles.transparent_max_bounces = 14
    s.cycles.min_transparent_bounces = 7
    s.cycles.use_denoising = True
    s.cycles.denoising_use_gpu = True
    s.cycles.denoising_prefilter = "ACCURATE"
    s.cycles.denoising_quality = "HIGH"
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.049
    s.cycles.sample_clamp_direct = 26
    s.cycles.sample_clamp_indirect = 6
    s.render.resolution_percentage = 100
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.fps = 24
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 98
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"


def shoot(s, k, f):
    s.frame_set(f)
    s.render.filepath = str(here / (k + ".jpg"))
    start = time.time()
    b.ops.render.render(write_still=True)
    print("Picture", k, round(time.time() - start, 3), flush=True)
