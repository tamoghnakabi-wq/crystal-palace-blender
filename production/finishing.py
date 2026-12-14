group("13  •  Finishing iron and planting")
# observation bridge
box(wood, 126, 0, 7.28, 2.91, 28, 0.28)
for x in [124.58, 127.44]:
    beam(wood, (x, -14.95, 8.412), (x, 14.95, 8.412), 0.046, 14)
    beam(gold, (x, -14.95, 8.451), (x, 14.95, 8.451), 0.02, 12)
    for j in range(-72, 73):
        y = j * 0.189
        beam(iron, (x, y, 7.36), (x, y, 8.36), 0.016, 5)
        if j % 12 == 0:
            lathe(
                iron,
                x,
                y,
                7.37,
                [
                    (0, 0.105),
                    (0.11, 0.101),
                    (0.18, 0.055),
                    (0.882, 0.046),
                    (0.96, 0.075),
                    (1.11, 0.064),
                ],
                12,
            )
            ball(gold, x, y, 8.531, 0.066, n=16)
flush("Viewing bridge")
# trailing foliage
leaf = [mat("Foliage %s" % i) for i in range(7)]
flowers = [mat("Petals " + n) for n in ["ba3227", "fbebc1", "983249", "db9941"]]


def almost():
    for k in range(126):
        a = U(0, tau)
        x = cos(a)
        y = sin(a)
        leng = U(0.43, 1.27)
        height = U(0.26, 0.82)

        def path(t):
            return V((x * t * leng, y * t * leng, (1.7 * t - t * t) * height - 0.61 * t**3 + 0.29))

        m = pick(leaf)
        v = V((y, -x, 0)) * U(0.033, 0.099)
        for j in range(4):
            u = j / 4
            z = u + 0.25
            q = path(u)
            e = path(z)
            quad(
                m,
                q - v * sin(pi * u),
                q + v * sin(pi * u),
                e + v * sin(pi * z),
                e - v * sin(pi * z),
            )
        if k % 3 == 1:
            c = path(0.68)
            ma = pick(flowers)
            ball(ma, *c, 0.052, 0.043, 7)
            for ca, sa in ring(5):
                ball(ma, c.x + 0.045 * ca, c.y + 0.045 * sa, c.z + 0.035, 0.041, 0.052, 7)
    return flush("Garden pansies")


sprig = almost()
for sign in [-1, 1]:
    for side in [-1, 1]:
        for j in range(12):
            x = sign * (29 + 15 * j)
            for dx in [-2.25, 2.25]:
                copy(sprig, x + dx, 10.1 * side, 1.15, U(0, 6), 0.775)
            for dx in [-0.6, 0.6]:
                copy(sprig, x + dx, 10.1 * side, 1.25, U(0, 6), 1.32)
            for dx in [-2.6, -1.76, -1.0, -0.25, 0.53, 1.28]:
                copy(sprig, x + dx, 14.94 * side, 8.48, U(0, 6), U(0.55, 0.81))
    for j in range(10):
        for dx in [-0.62, 0.51]:
            copy(sprig, 13 * sign + dx, -58 + 15 * j, 1.63, U(0, 6), 1.32)
    for j in range(15):
        x = sign * (16 + 6 * j)
        if j % 3 == 0:
            for y, z in [(-91.31, 2.5), (-125.31, -1.64)]:
                copy(sprig, x, y, z, U(0, 6), 0.98)
b.data.objects.remove(sprig, do_unlink=True)
exec(open("landscape.py").read())
# dressed stage lighting
sky = D.images.load(os.path.abspath("sunset.hdr"), check_existing=True)
sky.pack()
t = s.world.node_tree
tex = next(n for n in t.nodes if n.type == "TEX_ENVIRONMENT")
tex.image = sky
rot = next(n for n in t.nodes if n.type == "VECTOR_ROTATE")
plug(t, rot, "Angle", -2.84)
x = rot.outputs[0]
q = vector(t, "ADD", vector(t, "MULTIPLY", x, (1, 1, 0.88)), (0, 0, -0.079))
plug(t, tex, 0, q)
bg = next(n for n in t.nodes if n.type == "BACKGROUND")
vc = mix(t, "MULTIPLY", 1, tex.outputs[0], (1.03, 0.822, 0.61, 1))
height = vector(t, "DOT_PRODUCT", q, (0.0, 0.0, 1.0))
az = vector(t, "DOT_PRODUCT", q, (0.586, 0.81, 0))
sides = az
bend = N(t, "VectorRotate", rotation_type="Z_AXIS")
plug(t, bend, "Vector", q)
strength = N(t, "Value").outputs[0]
for f, d in [(1, 0.0), (192, 0.0), (193, -0.697), (1200, -0.697), (1201, -0.53), (1440, -0.53)]:
    strength.default_value = d
    strength.keyframe_insert("default_value", frame=f)
plug(t, bend, "Angle", op(t, "MULTIPLY", strength, sides))
lateral = vector(t, "DOT_PRODUCT", bend.outputs[0], (0, -1, 0))
# smoothly stay above the local horizon
hill = op(t, "MAXIMUM", 0.0, op(t, "MINIMUM", 1.0, ramp(t, lateral, 0.792, 0.983)))
hill = op(t, "MULTIPLY", hill, op(t, "MULTIPLY", hill, op(t, "MULTIPLY_ADD", hill, -2.0, 3.0)))
tower = op(t, "MULTIPLY_ADD", lateral, 1.0, -0.196)
tower = op(t, "EXPONENT", op(t, "MULTIPLY", op(t, "MULTIPLY", tower, tower), -104.0))
safe = op(t, "MULTIPLY_ADD", hill, 0.206, op(t, "MULTIPLY_ADD", tower, 0.085, 0.008))
delta = op(t, "SUBTRACT", safe, height)
# soft maximum
offset = op(
    t,
    "MULTIPLY",
    0.5,
    op(t, "ADD", delta, op(t, "SQRT", op(t, "MULTIPLY_ADD", delta, delta, 0.00077))),
)
zvec = N(t, "CombineXYZ")
plug(t, zvec, 2, offset)
plug(t, tex, 0, bend.outputs[0])
blend = op(t, "MINIMUM", 1, op(t, "MAXIMUM", 0, ramp(t, height, 0.022, 0.119)))
sunpos = op(t, "EXPONENT", op(t, "MULTIPLY", op(t, "MULTIPLY", az, az), -9.0))
blend = op(
    t,
    "MAXIMUM",
    blend,
    op(
        t,
        "MULTIPLY",
        sunpos,
        op(t, "MINIMUM", 1.0, op(t, "MAXIMUM", 0.0, ramp(t, height, 0.013, 0.038))),
    ),
)
fadeout = op(t, "MINIMUM", 1.0, op(t, "MAXIMUM", 0.0, ramp(t, az, 0.42, 0.65)))
blend = op(
    t,
    "MULTIPLY",
    blend,
    op(
        t,
        "SUBTRACT",
        1.0,
        op(
            t,
            "MULTIPLY",
            fadeout,
            op(t, "MINIMUM", 1.0, op(t, "MAXIMUM", 0.0, ramp(t, height, 0.172, 0.086))),
        ),
    ),
)
veil = mix(t, "MIX", sunpos, (0.683, 0.546, 0.49, 1), (1.15, 0.69, 0.42, 1))
plug(t, bg, 0, mix(t, "MIX", blend, veil, vc))
for f, c in [
    (1, (0.586, 0.771, 1.05, 1)),
    (192, (0.586, 0.771, 1.05, 1)),
    (193, (1.04, 0.802, 0.572, 1)),
    (1200, (1.04, 0.802, 0.572, 1)),
    (1201, (1.21, 0.789, 0.58, 1)),
    (1440, (1.21, 0.789, 0.58, 1)),
]:
    vc.node.inputs[2].default_value = c
    vc.node.inputs[2].keyframe_insert("default_value", frame=f)
# filter the crown glass reflection
tree = mat("Crown glass • sky reflection").node_tree
e = next(n for n in tree.nodes if n.type == "EMISSION")
for f, val in [(1, 0.49), (192, 0.49), (193, 0.345), (1200, 0.345), (1201, 0.22), (1440, 0.22)]:
    e.inputs[1].default_value = val
    e.inputs[1].keyframe_insert("default_value", frame=f)

for f, d in [
    (1, -2.635),
    (192, -2.635),
    (193, -2.873),
    (1200, -2.873),
    (1201, -2.82),
    (1440, -2.82),
]:
    rot.inputs["Angle"].default_value = d
    rot.inputs["Angle"].keyframe_insert("default_value", frame=f)
for f, z in [(1, 0.04), (192, 0.04), (193, -0.035), (1200, -0.035), (1201, 0.014), (1440, 0.014)]:
    q.node.inputs[1].default_value = (0, 0, z)
    q.node.inputs[1].keyframe_insert("default_value", frame=f)
sun = D.objects["June sunlight"]
sun.data.energy = 10.6
sun.data.color = (1, 0.695, 0.43)
sun.data.angle = 0.016
# Slightly reflective wax on worn floor, softer shadow contact
ft = mat("Parquet").node_tree
out = next(n for n in ft.nodes if n.type == "OUTPUT_MATERIAL")
geom = next(n for n in ft.nodes if n.type == "NEW_GEOMETRY")
oc = N(ft, "AmbientOcclusion", samples=2)
plug(ft, oc, "Distance", 0.84)
grain = noise(ft, geom.outputs["Position"], 0.29, 3)
spec = N(ft, "BsdfAnisotropic")
plug(ft, spec, "Roughness", op(ft, "MULTIPLY_ADD", grain, 0.23, 0.115))
plug(ft, spec, "Color", (0.044, 0.038, 0.029, 1))
bump = next(n for n in ft.nodes if n.type == "BSDF_DIFFUSE").inputs["Normal"].links[0].from_socket
plug(ft, spec, "Normal", bump)
combo = N(ft, "AddShader")
plug(ft, combo, 0, out.inputs[0].links[0].from_socket)
plug(ft, combo, 1, spec.outputs[0])
mixn = N(ft, "MixShader")
plug(
    ft,
    mixn,
    0,
    op(
        ft,
        "MULTIPLY",
        op(ft, "MULTIPLY_ADD", oc.outputs[1], 0.88, 0.12),
        op(ft, "MULTIPLY_ADD", grain, 0.62, 0.572),
    ),
)
plug(ft, mixn, 2, combo.outputs[0])
plug(ft, out, 0, mixn.outputs[0])
for metal in [gold, mat("Patinated bronze")]:
    mt = metal.node_tree
    out = next(n for n in mt.nodes if n.type == "OUTPUT_MATERIAL")
    gg = next(n for n in mt.nodes if n.type == "NEW_GEOMETRY")
    spec = N(mt, "BsdfAnisotropic")
    grain = noise(mt, gg.outputs["Position"], 4.8, 4)
    plug(mt, spec, "Roughness", op(mt, "MULTIPLY_ADD", grain, 0.32, 0.061))
    plug(mt, spec, "Color", (0.126, 0.081, 0.046, 1))
    comb = N(mt, "AddShader")
    plug(mt, comb, 0, out.inputs[0].links[0].from_socket)
    plug(mt, comb, 1, spec.outputs[0])
    plug(mt, out, 0, comb.outputs[0])
# broken afternoon light
m, t, out = new("Sunlight through passing cloud")
po = N(t, "NewGeometry").outputs["Position"]
shift = N(t, "VectorMath", operation="ADD")
plug(t, shift, 0, po)
for f, x in [(1, 0.0), (1440, 43.0)]:
    shift.inputs[1].default_value = (x, -0.44 * x, 0)
    shift.inputs[1].keyframe_insert("default_value", frame=f)
bands = noise(t, shift.outputs[0], 0.018, 3)
tr = N(t, "BsdfTransparent")
plug(
    t,
    tr,
    0,
    op(t, "MINIMUM", 1.0, op(t, "MAXIMUM", 0.09, op(t, "MULTIPLY_ADD", bands, 3.46, -0.94))),
)
plug(t, out, 0, tr.outputs[0])
quad(m, (-640, -160, 100), (260, -160, 100), (260, 420, 100), (-640, 420, 100))
shade = flush("Cloud shadows")
shade.visible_camera = False
shade.visible_glossy = False
shade.visible_transmission = False
cam = s.camera


def setcam(f, p, aim, lens, stop=1.4, focus=None):
    cam.location = p
    cam.rotation_euler = (V(aim) - V(p)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.aperture_fstop = stop
    cam.data.dof.focus_distance = focus or (V(aim) - V(p)).length
    for k in ["location", "rotation_euler"]:
        cam.keyframe_insert(k, frame=f)
    cam.data.keyframe_insert("lens", frame=f)
    for k in ["focus_distance", "aperture_fstop"]:
        cam.data.dof.keyframe_insert(k, frame=f)


setcam(193, (125.64, 4.61, 8.855), (50, -3.61, 9.46), 24)
setcam(384, (125.85, -4.45, 8.94), (50, 4.1, 9.1), 24)
setcam(385, (8.2, -50, 2.09), (-4.7, 1, 8.6), 30, 1.16)
setcam(552, (1.6, -44, 2.02), (-2.3, -2, 9.1), 30, 1.16)
setcam(553, (72, -5.3, 3.48), (58, 0, 3.75), 47, 1.03, 13.6)
setcam(708, (70, 2.1, 3.19), (57, 0, 3.76), 45, 1.03, 11.4)
setcam(709, (5.6, -9.5, 1.232), (-1, -1, 2.1), 35, 1.22, 8.8)
setcam(876, (-1.76, -8.59, 1.054), (0.3, -0.8, 2.25), 35, 1.22, 6.5)
setcam(1201, (77, -90, 37), (0, -49, 36), 31)
setcam(1440, (91, -196, 58), (-24, -25, 41), 29)
for action in b.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation = "LINEAR"
s.frame_set(1)
s.view_settings.exposure = -0.623
p = b.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"
p.metalrt = "ON"
p.refresh_devices()
for d in p.devices:
    d.use = d.type == "METAL"
s.cycles.device = "GPU"
s.cycles.samples = 32
s.cycles.use_denoising = True
s.cycles.denoising_use_gpu = True
s.cycles.denoising_quality = "BALANCED"
s.cycles.denoising_prefilter = "NONE"
b.context.preferences.filepaths.save_version = 0
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("Final.blend"))
