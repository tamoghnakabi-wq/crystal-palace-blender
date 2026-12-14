"""Common stage loader for Cycles look development and the self-contained .blend."""

from cast import *
import random
from math import atan2, sqrt, tau, exp


def collection(name, parent=None):
    c = D.collections.new(name)
    (parent or b.context.scene.collection).children.link(c)
    return c


def open_scene():
    b.ops.wm.open_mainfile(filepath=str(here.parent / "Final.blend"), load_ui=False)
    s = b.context.scene
    audience = next(c for c in D.collections if c.name.startswith("08 "))
    doomed = [o for o in audience.objects if not o.name.startswith("Cast iron bench")]
    D.batch_remove(doomed)
    audience.name = "08  •  Promenade seating"
    b.data.orphans_purge(do_recursive=True)
    b.context.preferences.filepaths.save_version = 0
    setup(s, 12, 1280, 720)
    s.render.use_motion_blur = False
    s.render.use_persistent_data = False
    s.render.motion_blur_shutter = 0.43
    s.render.use_border = False
    s.render.use_crop_to_border = False
    s.cycles.min_transparent_bounces = 5
    s.cycles.transparent_max_bounces = 13
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 2
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.volume_bounces = 0
    s.cycles.adaptive_min_samples = 5
    s.cycles.use_animated_seed = False
    s.cycles.sample_clamp_direct = 42
    s.cycles.sample_clamp_indirect = 6.5
    s.cycles.blur_glossy = 0.695
    s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    s.cycles.filter_width = 1.41
    s.render.resolution_percentage = 100
    return s


def aim(s, p, t, lens, focus=None, aperture=2.0, frame=None, cam=None):
    cam = cam or s.camera
    cam.location = p
    cam.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    dof = cam.data.dof
    dof.use_dof = True
    dof.focus_distance = focus or (V(t) - V(p)).length
    dof.aperture_fstop = aperture
    dof.aperture_blades = 9
    if frame is not None:
        for k in ["location", "rotation_euler"]:
            cam.keyframe_insert(k, frame=frame)
        cam.data.keyframe_insert("lens", frame=frame)
        for k in ["focus_distance", "aperture_fstop"]:
            dof.keyframe_insert(k, frame=frame)


def freshcam(s):
    cam = object3("Test • 35 mm", s.collection, D.cameras.new("View"))
    s.camera = cam
    cam.data.clip_end = 3500
    cam.data.clip_start = 0.055
    return cam


def actors(s, f=480, lane=0):
    col = collection("Fitting room")
    rig = make_rig(col, "tests/bake0.npz")
    if lane == 0:
        chairs = [
            (2.6, -31, 0, 0.064),
            (3.64, -31.22, 0, 0.052),
            (-4.24, -25, 0, 0.95),
            (-2.84, -24.44, 0, 5.58),
            (-10.15, -32.08, 0.003, 1.57),
            (7.1, -23.9, 0, 3.01),
            (6.7, -13.91, 0, 3.16),
            (5.8, -14.15, 0, 2.008),
        ]
    else:
        chairs = [
            (62, -4.1, 0, 1.68),
            (61.86, -5.17, 0, 1.61),
            (53, 1, 0, 1.236),
            (54.18, 1.5, 0, -1),
            (71.63, -8.14, 0, 3.14),
            (49, 5.74, 0, -1.47),
            (60, -6.94, 0, -0.4),
            (59.17, -7.55, 0, 1.83),
        ]
    for k, (x, y, z, a) in enumerate(chairs):
        r = rig.copy()
        col.objects.link(r)
        ob = mesh("tailoring/test%d.npz" % k, "Visitor " + str(k), col)
        attach(ob, r)
        animate(r, "tests/bake%d.npz" % k, f - 96)
        r.location = (x, y, z)
        r.rotation_euler.z = a
        r.scale = ([1.0, 0.941, 1.03, 0.956, 0.993, 0.936, 1.0, 0.937][k],) * 3


def vm(t, op, *args):
    n = node(t, "VectorMath", operation=op)
    for j, k in enumerate(args):
        plug(t, n, j, k)
    return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0]


def noise(t, pos, scale, det=3):
    q = node(t, "TexNoise")
    plug(t, q, 0, pos)
    plug(t, q, "Scale", scale)
    plug(t, q, "Detail", det)
    return q.outputs["Fac"]


def shader(t, op, *args):
    n = node(t, op)
    for i, v in enumerate(args):
        plug(t, n, i, v)
    return n.outputs[0]


def get(t, typ):
    return next(n for n in t.nodes if n.type == typ)


def materialnodes(label):
    return D.materials[label].node_tree


def blank(label):
    t = materialnodes(label)
    t.nodes.clear()
    out = node(t, "OutputMaterial")
    return t, out


def tracked(thing, key, values):
    for f, d in values:
        setattr(thing, key, d)
        thing.keyframe_insert(key, frame=f)


def timeline(x, y, z):
    return [(1, x), (192, x), (193, y), (1200, y), (1201, z), (1440, z)]


def ramps(t, value, a, b):
    return mathN(
        t,
        "MAXIMUM",
        0.0,
        mathN(t, "MINIMUM", 1.0, mathN(t, "MULTIPLY_ADD", value, 1 / (b - a), -a / (b - a))),
    )


def correction(s, opt):
    if opt == 0:
        return
    # Reduce the legacy self-lit shading. Most of the fill is now from sunlit architecture and actual bounce.
    for mat in D.materials:
        if not mat.node_tree or mat.name.startswith(
            ("Wardrobe", "Crown", "Opaline", "Distant", "Sunlit", "Woodland", "Slate", "Basin")
        ):
            continue
        for n in mat.node_tree.nodes:
            if n.type == "EMISSION" and not n.inputs[1].is_linked:
                n.inputs[1].default_value *= 0.19 if opt != 2 else 0.085
    sun = D.objects["June sunlight"]
    sun.data.energy = 12.25
    sun.data.color = (1, 0.657, 0.391)
    sun.data.angle = 0.015
    s.view_settings.exposure = -0.60
    if opt == 2:
        s.cycles.diffuse_bounces = 2
        s.world.cycles.sampling_method = "AUTOMATIC"
    if opt >= 3:
        s.cycles.diffuse_bounces = 2
        sun.rotation_euler = V((-0.74, 0.68, 0.379)).to_track_quat("Z", "Y").to_euler()
        t = materialnodes("Crown glass • sky reflection")
        tr = get(t, "BSDF_TRANSPARENT")
        rgb = tr.inputs[0].links[0].from_socket
        # Crown glass has an amber tint and a higher transmission toward the bright sky.
        plug(t, tr, 0, blend(t, "ADD", 1.0, rgb, (0.186, 0.141, 0.103, 1)))
        cam = node(t, "LightPath")
        plug(
            t,
            tr,
            0,
            blend(
                t,
                "MIX",
                cam.outputs["Is Shadow Ray"],
                tr.inputs[0].links[0].from_socket,
                (0.82, 0.846, 0.875, 1),
            ),
        )
