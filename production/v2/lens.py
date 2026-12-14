"""Continuity through exposure intervals and shot-specific Cycles optimizations."""

from theatre import *
from foyer import curves


def buffer_cuts(s, handheld=True):
    # The entire shutter exposure of a shot lives within its own camera move.
    # Derive the subframe guard keys from the motion of the lens, never the preceding cut.
    for owner in (s.camera, s.camera.data, D.objects["June sunlight"]):
        for fc in list(curves(owner)):
            key = fc.data_path
            samples = []
            idx = fc.array_index
            for i, (a, z) in cuts.items():
                t = np.arange(a, z + 1).astype(float)
                u = (t - a) / (z - a)
                f = t
                if owner != D.objects["June sunlight"] and i != 6:
                    # Gentle changes in dolly speed.
                    f = t - (z - a) * 0.0093 * np.sin(u * tau)
                data = np.array([fc.evaluate(float(x)) for x in f])
                if owner == s.camera and handheld and key in ["location", "rotation_euler"]:
                    # Smooth, damped operator drift in millimetres and radians.
                    strength = [0.0, 0.31, 0.55, 0.917, 0.787, 0.701, 0.552, 0.48, 0.293][i]
                    sigma = (0.0068 if key == "location" else 0.000416) * strength
                    F = t / 24.0
                    r = idx * 4.154 + (1.78 if key == "location" else 0.0)
                    data += sigma * (
                        np.sin(2.21 * F + r)
                        + 0.38 * np.cos(4.61 * F - r)
                        + 0.171 * np.sin(6.87 * F + 3 * r)
                        + 0.062 * np.sin(12.144 * F + r)
                    )
                samples += (
                    [(a - 0.33, data[0] - 0.33 * (data[1] - data[0]))]
                    + list(zip(t, data))
                    + [(z + 0.33, data[-1] + 0.33 * (data[-1] - data[-2]))]
                )
            k = fc.keyframe_points
            k.clear()
            k.add(len(samples))
            k.foreach_set("co", np.asarray(samples, "f").ravel())
            k.foreach_set("interpolation", np.ones(len(samples), "i"))
            fc.update()
    s.render.motion_blur_shutter = 0.414
    s.render.use_motion_blur = True


def streamline(s, shot, steady=True):
    # Cull decoration well behind the camera but retain the continuous hall and its direct/indirect light.
    outside = shot in (1, 8)
    for col in D.collections:
        if col.name.startswith(("16  ", "19  ")):
            col.hide_render = not outside
    for o in D.objects:
        name = o.name
        if name.startswith(("Garden pansies", "tree_small_02_LOD0")):
            o.hide_render = True
        if not outside:
            if name.startswith(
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
            if name.startswith(("English oak", "Lime grove", "Copper beech")) and (
                abs(o.location.x) > 238 or o.location.y < 0
            ):
                o.hide_render = True
        if name.startswith("Spray •"):
            if shot not in (3, 4, 5, 7):
                o.hide_render = True
            elif shot != 5 and not name.startswith("Spray • Suds"):
                o.hide_render = True
        if name.startswith("Cascade •") and shot not in (3, 4, 5, 7):
            o.cycles.use_deform_motion = False
            if outside and "filaments" in name:
                o.hide_render = True
        if name.startswith(("Visitor ",)):
            if shot in (1, 8):
                o.cycles.use_deform_motion = False
        if name.startswith(
            (
                "Conservatory •",
                "Palm •",
                "Phoenix •",
                "Wedgwood •",
                "Cased goods",
                "Table •",
                "Campanula •",
                "Case glass",
            )
        ):
            x, y, z = o.location
            hide = False
            if shot == 2:
                hide = x > 143.0 or x < -133.0
            if shot == 3:
                hide = abs(x) > 87.0 or y < -56
            if shot == 4:
                hide = x > 89 or x < -74
            if shot == 5:
                hide = abs(x) > 67 or y < -23
            if shot == 6:
                hide = x > 108.0 or x < -67
            if shot == 7:
                hide = x > 137.0 or x < -68.0 or y < -42
            if outside:
                if o.users_collection[0].name.startswith("15  "):
                    hide = y > 13.0 or (
                        y > -33 and name.startswith(("Conservatory •", "Palm • sword"))
                    )
            if hide:
                o.hide_render = True
        if name.startswith("Cast from the antique"):
            x, y, z = o.location
            if not outside:
                if y < -68 or (y < -53 and abs(x) > 20.0):
                    o.hide_render = True
                if shot in (5, 3, 7) and abs(x) > 128.0:
                    o.hide_render = True
                if shot in (4, 6) and (x > 108.0 or x < -117.0):
                    o.hide_render = True
            elif y > 13.0:
                o.hide_render = True
        if name.startswith(("British oaks", "Woodland fringe", "Hill •")):
            x, y, z = o.location
            if not outside and (abs(x) > 223.0 or y < 0):
                o.hide_render = True
    s.render.use_persistent_data = steady
    s.render.motion_blur_shutter = 0.414
    print("Active objects", sum(not o.hide_render for o in D.objects), len(D.objects), flush=True)


def economical(s, shot, setting=1):
    # Sharp background, with full motion on individual guests and a lower deformation cost away from the fountain.
    limit = shot != 5
    if limit:
        for o in D.objects:
            if o.name.startswith(("Spray •", "Cascade •")):
                o.cycles.use_deform_motion = False
            if o.name.startswith("Spray •") and shot not in (7,):
                o.hide_render = True
            if o.name.startswith("Phoenix • crown"):
                # Tiny movements outside the plane of focus do not need three BVH time steps.
                o.cycles.use_motion_blur = False
            if o.name.startswith("Visitor ") and o.get("detail_level", 3) < 3:
                o.cycles.use_deform_motion = False
    if setting:
        s.cycles.min_transparent_bounces = 3
        s.cycles.transparent_max_bounces = 9
        s.cycles.adaptive_threshold = 0.093
        s.cycles.adaptive_min_samples = 3
        s.cycles.denoising_prefilter = "FAST"
        s.cycles.denoising_quality = "HIGH"
        s.cycles.use_light_tree = True
    if setting >= 2:
        s.cycles.max_bounces = 1
        s.cycles.use_adaptive_sampling = False
        s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    if setting >= 3:
        s.render.use_persistent_data = False
    if setting in [4, 5]:
        s.cycles.use_auto_tile = True
        s.cycles.tile_size = 1920
        s.render.use_persistent_data = True


def focus(s):
    # An assistant pulls focus to the approaching couple, then lets the statue come back into focus.
    d = s.camera.data.dof
    for f, focus0, n in [
        (385, 24.4, 1.959),
        (416, 21.0, 2.178),
        (460, 16.82, 2.325),
        (481, 15.11, 2.26),
        (501, 13.91, 2.353),
        (513, 14.22, 2.247),
        (536, 25.8, 2.143),
        (552, 35.8, 2.36),
    ]:
        d.focus_distance = focus0
        d.aperture_fstop = n
        for k in ["focus_distance", "aperture_fstop"]:
            d.keyframe_insert(k, frame=f)


def budget(s, shot, level=1):
    # Discard unreachable ornament in the in-memory render copy. The editable project retains it.
    hide = []
    for ob in list(D.objects):
        name = ob.name
        if ob.type in ("CAMERA", "LIGHT", "ARMATURE") or name.startswith(
            ("Visitor ", "SOMA ", "Fan •")
        ):
            continue
        if ob.hide_render or any(c.hide_render for c in ob.users_collection):
            hide.append(ob)
            continue
        x, y, z = ob.location
        if name.startswith(
            (
                "Cased goods",
                "Arcade •",
                "Panelled doors",
                "Mahogany •",
                "Signboard",
                "Gilt capitals",
            )
        ):
            if (
                (shot == 5 and (abs(x) > 32 or y < 0))
                or (shot == 3 and abs(x) > 84)
                or (shot == 4 and (x < -72 or x > 86))
                or (shot == 6 and (x > 85 or x < 0 or y > 0))
                or (shot in (1, 8) and y > 0)
                or (shot == 2 and (x > 137 or x < -82))
            ):
                hide.append(ob)
                continue
            if shot in (1, 8) and name.startswith(
                ("Cased goods", "Arcade •", "Panelled doors", "Mahogany •")
            ):
                hide.append(ob)
        if name.startswith("Phoenix • crown") and shot not in (1, 8):
            ob.cycles.use_motion_blur = False
        if (
            not name.startswith(
                ("Visitor", "Cascade •", "Spray •", "Wing", "Swallow", "Flag ", "Flight", "Bunting")
            )
            and not ob.animation_data
        ):
            ob.cycles.use_motion_blur = False
    if hide:
        D.batch_remove(hide)
    b.data.orphans_purge(do_recursive=True)
    hero = shot in (3, 6)
    for v in D.images:
        fp = v.filepath.lower()
        if not fp:
            continue
        # Limit texture resolution on background objects with low screen coverage.
        if ("skies/" in fp or "kloppenheim_" in fp) and shot in (1, 8):
            continue
        cap = 4096
        if v.file_format == "HDR" or fp.endswith(".hdr"):
            if "kloppenheim_" not in fp:
                cap = 1024 if shot not in (1, 8) else 2048
            elif shot not in (1, 8):
                cap = 2048
        elif "/cast/skins" in fp or "diffuse" in fp and ("caucasian" in fp or "young_" in fp):
            cap = 1536 if hero and "caucasian" in fp else 768
        elif any(
            k in fp for k in ("atelier/hair/", "/eyebrows/", "/shoes", "/eyelashes/", "/eyes/")
        ):
            cap = 512
        elif "/resources/" in fp and ("herringbone_parquet" not in fp):
            cap = 1024 if shot in (2, 3, 4, 6, 7) else 512
        if not cap or max(v.size) <= cap:
            continue
        if v.size[0]:
            k = cap / max(v.size)
            v.scale(round(v.size[0] * k), round(v.size[1] * k))
    # Report actual resident textures and topology for sizing.
    imgs = sum(x.size[0] * x.size[1] * (16 if x.is_float else 4) for x in D.images) / 1.0e6
    polys = sum(len(m.polygons) for m in D.meshes)
    print(
        "Resident objects",
        len(D.objects),
        "Poly",
        polys,
        "Texture estimate",
        round(imgs),
        "MB. Free RAM for Cycles.",
        flush=True,
    )
