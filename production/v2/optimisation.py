from atmosphere import *


def thin(s, gallery=True):
    # Keep the architecture continuous. Screen decorative objects outside the view.
    for o in D.objects:
        if o.name.startswith(("Garden pansies", "tree_small_02_LOD0")):
            o.hide_render = True
        if gallery:
            if o.name.startswith(
                (
                    "Ridge ",
                    "Wing",
                    "Swallow",
                    "Italian garden",
                    "Grand waterworks",
                    "Brunel towers",
                    "Topiary",
                    "Balusters",
                    "Parapet",
                    "Upper garden",
                    "Loggia",
                )
            ):
                o.hide_render = True
            if o.name.startswith("English oak") and (abs(o.location.x) > 213 or o.location.y < 0):
                o.hide_render = True
        if o.type == "MESH" and not o.name.startswith("Visitor"):
            o.cycles.use_deform_motion = False
    s.cycles.max_bounces = 2
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 1
    s.cycles.min_transparent_bounces = 4
    s.cycles.transparent_max_bounces = 11
    s.cycles.denoising_quality = "HIGH"
    s.cycles.denoising_prefilter = "FAST"
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_min_samples = 4
    s.cycles.adaptive_threshold = 0.061
    s.render.use_persistent_data = True


def perspective(s, amount=1.0):
    # Integrate a thin veil out to each surface in metres. Only primary, opaque hits get veiling glare.
    group = D.node_groups.new("Aerial perspective • late summer", "ShaderNodeTree")
    group.interface.new_socket(name="Surface", in_out="INPUT", socket_type="NodeSocketShader")
    group.interface.new_socket(name="Surface", in_out="OUTPUT", socket_type="NodeSocketShader")
    inp = group.nodes.new("NodeGroupInput")
    inp.location = (-690, 550)
    out = group.nodes.new("NodeGroupOutput")
    out.location = (1140, 250)
    t = group
    dist = node(t, "CameraData").outputs["View Distance"]
    d = calc(t, "MINIMUM", 280.0, dist)
    falloff = node(t, "Value").outputs[0]
    tracked(
        falloff,
        "default_value",
        timeline(-0.000412 * amount, -0.00131 * amount, -0.000765 * amount),
    )
    n = node(t, "NewGeometry")
    fog = val(t, calc(t, "EXPONENT", product(t, d, falloff)), -1.0, 1.0)
    view = dot(t, n.outputs["Incoming"], (0.224, -0.961, -0.13))
    illum = calc(t, "POWER", calc(t, "MAXIMUM", 0.0, view), 9.4)
    tint = node(t, "RGB").outputs[0]
    tracked(
        tint,
        "default_value",
        timeline(
            (0.361, 0.487, 0.668, 1.0), (0.521, 0.448, 0.382, 1.0), (0.543, 0.373, 0.309, 1.0)
        ),
    )
    a = shade(t, tint, (0.98, 0.677, 0.384, 1.0), illum)
    em = shader(t, "Emission", a, 1.0)
    w = product(t, fog, node(t, "LightPath").outputs["Is Camera Ray"])
    result = shader(t, "MixShader", w, inp.outputs[0], em)
    plug(t, out, 0, result)
    for i, n in enumerate(list(t.nodes)[2:]):
        n.location = (-1450 + int(i / 4) * 428, 630 - (i % 4) * 330)
    for mat in D.materials:
        if not mat.node_tree:
            continue
        if mat.name.startswith(
            (
                "Wardrobe | locks",
                "Wardrobe | lash",
                "Wardrobe | brow",
                "Crown",
                "Sunlight",
                "Woodland",
                "Distant",
                "Slate",
                "Basin",
                "Sunlit",
                "tree_small",
                "Gas lamp",
                "Fern",
                "Botany",
            )
        ):
            continue
        t = mat.node_tree
        out = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs[0].links:
            continue
        bs = out.inputs[0].links[0].from_socket
        x = node(t, "Group", node_tree=group)
        plug(t, x, 0, bs)
        plug(t, out, 0, x.outputs[0])
        x.location = out.location
        out.location.x += 270
    return group
