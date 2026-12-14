import os, sys, time, bpy as b
from mathutils import Vector as V

sys.path.insert(0, os.getcwd())
args = sys.argv[sys.argv.index("--") + 1 :]
if args[0] == "build":
    import palace as P

    s = P.s
    P.group("09   •   Camera")
    cam = s.camera = P.obj("Hand-ground lens", b.data.cameras.new("Cinematograph"))
    cam.data.clip_end = 2500
    s.frame_start = 1
    s.frame_end = 1440
    s.render.fps = 24
    s.render.resolution_x = 3840
    s.render.resolution_y = 2160
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = -0.04
    s.render.engine = "CYCLES"

    def pose(f, xyz, target, focal, focus=None):
        cam.location = xyz
        cam.rotation_euler = (V(target) - V(xyz)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = focal
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = 1.45
        cam.data.dof.focus_distance = focus or (V(target) - V(xyz)).length
        for x in ("location", "rotation_euler"):
            cam.keyframe_insert(x, frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.keyframe_insert("focus_distance", frame=f)

    def shot(f, end, name, a, c):
        s.timeline_markers.new(name, frame=f)
        pose(f, *a)
        pose(end, *c)

    exec(open("shots.py").read())
    for action in b.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = "LINEAR"
    s.frame_set(1)
    for m in b.data.materials:
        if not m.node_tree:
            continue
        for i, n in enumerate(m.node_tree.nodes):
            n.location = (i % 6 * 300, -(i // 6) * 490)
else:
    b.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]))
    s = b.context.scene
p = b.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"
p.metalrt = "ON"
p.refresh_devices()
for d in p.devices:
    d.use = d.type == "METAL"
s.cycles.device = "GPU"
s.cycles.samples = 32
s.cycles.max_bounces = 1
s.cycles.glossy_bounces = 1
s.cycles.diffuse_bounces = 0
s.cycles.transparent_max_bounces = 6
s.cycles.use_denoising = True
s.cycles.denoising_use_gpu = True
s.cycles.denoising_prefilter = "NONE"
s.cycles.denoising_quality = "BALANCED"
s.cycles.sample_clamp_direct = 12
s.cycles.sample_clamp_indirect = 5
s.cycles.min_transparent_bounces = 6
s.cycles.use_light_tree = False
s.cycles.use_adaptive_sampling = False
s.render.use_persistent_data = True
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 98
if args[0] == "build":
    b.context.preferences.filepaths.save_version = 0
    b.ops.file.pack_all()
    b.ops.wm.save_as_mainfile(filepath=os.path.abspath("Revision.blend"))
