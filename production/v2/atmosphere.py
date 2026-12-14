from lumiere import *


def air(s, opt, density=0.0028):
    # Fine particles in the air, in a single homogeneous medium for Cycles.
    b.ops.mesh.primitive_cube_add(size=2, location=(0, -7.5, 25.7))
    a = b.context.object
    a.name = "Fine summer air • glasshouse"
    a.scale = (239.0, 60.0, 25.76)
    a.display_type = "WIRE"
    fog, t, bs = basic("Sunlit air")
    out = get(t, "OUTPUT_MATERIAL")
    t.nodes.remove(bs)
    vol = node(t, "VolumeScatter")
    plug(t, vol, "Color", (0.879, 0.917, 0.993, 1))
    plug(t, vol, "Anisotropy", 0.273 if opt in (7, 9) else 0.485)
    plug(t, vol, "Density", density)
    plug(t, out, "Volume", vol.outputs[0])
    a.data.materials.append(fog)
    if hasattr(fog.cycles, "homogeneous_volume"):
        fog.cycles.homogeneous_volume = True
    s.cycles.volume_bounces = 1
    a.visible_shadow = False
    a.visible_diffuse = False
    a.visible_glossy = False
    a.visible_transmission = False
    layout(t)


def paint(s, opt):
    restage(s, 6 if opt in (7, 8, 9) else 4)
    sun = D.objects["June sunlight"]
    for f in [193, 384]:
        v = [
            (-0.751, 0.56, 0.589),
            (-0.448, 0.67, 0.693),
            (-0.567, 0.541, 0.42),
            (-0.483, 0.726, 0.693),
        ][(opt - 7) % 4]
        sun.rotation_euler = V(v).to_track_quat("Z", "Y").to_euler()
        sun.keyframe_insert("rotation_euler", frame=f)
    for f in [385, 552]:
        v = [(-0.38, 0.89, 0.353), (-0.43, 0.89, 0.39), (-0.326, 0.95, 0.406)][(opt - 7) % 3]
        sun.rotation_euler = V(v).to_track_quat("Z", "Y").to_euler()
        sun.keyframe_insert("rotation_euler", frame=f)
    for f in [553, 708]:
        v = [(-0.786, 0.543, 0.475), (-0.43, 0.89, 0.39), (-0.846, 0.418, 0.424)][(opt - 7) % 3]
        sun.rotation_euler = V(v).to_track_quat("Z", "Y").to_euler()
        sun.keyframe_insert("rotation_euler", frame=f)
    for f in [709, 876]:
        sun.rotation_euler = V((-0.216, 0.82, 0.306)).to_track_quat("Z", "Y").to_euler()
        sun.keyframe_insert("rotation_euler", frame=f)
    for f in [877, 1200]:
        sun.rotation_euler = V((0.328, 0.912, 0.309)).to_track_quat("Z", "Y").to_euler()
        sun.keyframe_insert("rotation_euler", frame=f)
    s.cycles.diffuse_bounces = 1
    if opt in (7, 8, 10):
        air(s, opt, 0.00268 if opt == 7 else 0.00196)
    s.view_settings.exposure = -0.425
    # Cooler light from the overhead vault.
    t = s.world.node_tree
    bg = get(t, "BACKGROUND")
    rt = bg.inputs[0].links[0].from_socket
    v = node(t, "LightPath").outputs["Is Diffuse Ray"]
    plug(t, bg, 0, add(t, rt, mult(t, (0.44, 0.586, 0.763, 1.0), v)))
    t = materialnodes("Parquet")
    bs = get(t, "BSDF_PRINCIPLED")
    p = get(t, "NEW_GEOMETRY").outputs["Position"]
    tex = get(t, "TEX_IMAGE").outputs[0]
    rough = bs.inputs["Roughness"].links[0].from_socket
    col = bs.inputs["Base Color"].links[0].from_socket
    # Mix fresh and dull areas of wax, preserve joints at grazing angles.
    dark = part(t, tex, 0)
    bright = val(t, dark, 4.42, -0.237)
    plug(t, bs, "Base Color", mult(t, col, calc(t, "MAXIMUM", 0.465, bright)))
    plug(t, bs, "Specular IOR Level", 0.326)
    plug(t, bs, "Roughness", calc(t, "ADD", rough, val(t, dark, 0.28, -0.035)))
    plug(t, bs, "Coat Weight", 0.161 if opt != 9 else 0.107)
    plug(t, bs, "Coat Roughness", val(t, noise(t, p, 0.523, 3), 0.218, 0.124))
    for n in t.nodes:
        if n.type == "BUMP" and n.inputs["Normal"].is_linked:
            plug(t, n, "Strength", 0.461)
            plug(t, n, "Distance", 0.0231)
    layout(t)
    # Practical fill from luminous windows on the visitors' walk.
    for i, (p, aim, energy, color, size) in enumerate(
        [
            ((-3.0, -51.0, 9.0), (4.0, -26.0, 1.0), 1230.0, (0.70, 0.829, 1.0), 18.0),
            ((74.0, -10.0, 13.0), (58.0, 0.0, 3.0), 1830.0, (0.705, 0.827, 1.0), 14.0),
            ((12.0, 14.0, 19.0), (1.0, 0.0, 3.0), 2810.0, (1.0, 0.697, 0.369), 16.0),
            ((-8.0, -12.0, 7.11), (-1.0, -1.0, 1.6), 767.0, (0.745, 0.818, 1.0), 14.0),
        ]
    ):
        ob = object3(
            "Rebound through upper gallery",
            D.objects["June sunlight"].users_collection[0],
            D.lights.new("Diffuse windowlight", "AREA"),
        )
        ob.data.energy = energy
        ob.data.color = color
        ob.data.size = size
        ob.location = p
        ob.rotation_euler = (V(aim) - V(p)).to_track_quat("-Z", "Y").to_euler()
        ob.visible_glossy = False
        ob.visible_transmission = False
        ob.data.use_shadow = False
