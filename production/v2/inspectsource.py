"""Reopen packed film, check actual motion and visibility at both sides of every cut."""

import bpy as b, numpy as np, os, sys

sys.path.insert(0, os.getcwd())
from ensemble import cuts
from cast import here, setup

path = here.parent.parent / "outputs/Crystal-Palace-MotionBricks.blend"
b.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
s = b.context.scene
d = b.data
print(
    "Scene",
    s.name,
    s.render.engine,
    s.render.resolution_x,
    s.render.resolution_y,
    s.render.fps,
    flush=True,
)
assert s.render.engine == "CYCLES" and (
    s.render.resolution_x,
    s.render.resolution_y,
    s.render.fps,
) == (3840, 2160, 24)
assert (s.frame_start, s.frame_end) == (1, 1440)
assert not list(d.libraries) and not list(d.sounds)
print(
    "Resources",
    sum(bool(im.packed_file) for im in d.images),
    "embedded images",
    len(s.timeline_markers),
    "markers",
    len(d.objects),
    "objects",
    len(d.actions),
    "actions",
)
assert not [
    im.filepath for im in d.images if im.source == "FILE" and im.users and not im.packed_file
]
assert len(s.timeline_markers) == 8
visitors = [o for o in d.objects if o.name.startswith("Visitor ")]
assert len(visitors) == 677
fan = next(o for o in d.objects if o.name.startswith("Fan •"))
for k, (a, z) in cuts.items():
    count = sum(1 for o in visitors if o.parent.get("Shot") == k)
    motion = []
    lenses = []
    for f in (a, (a + z) // 2, z):
        s.frame_set(f)
        b.context.view_layer.update()
        cur = [o for o in visitors if not o.hide_render]
        assert len(cur) == count and all(o.parent.get("Shot") == k for o in cur)
        assert all(o.visible_get() for o in cur)
        # In this rig the face and hem controls have absolute transforms.
        # A skipped channel leaves weighted vertices at the bind position.
        for visitor in cur:
            bones = visitor.parent.pose.bones
            for anchor, controls in (
                ("Head", ("Jaw", "LeftEye", "RightEye", "Lid")),
                ("Hips", ("Vent.L", "Vent.R")),
            ):
                for name in controls:
                    distance = (bones[name].head - bones[anchor].head).length
                    assert distance < 0.15, (visitor.name, f, name, distance)
        assert fan.hide_render == (k != 6)
        motion.append(np.array(cur[0].parent.pose.bones["LeftHand"].matrix))
        lenses.append(tuple(round(c, 3) for c in s.camera.location))
        assert s.camera.data.dof.focus_distance > 0
    delta = np.abs(np.diff(motion, axis=0)).max()
    print("CHECK", k, count, round(delta, 5), lenses, flush=True)
    assert delta > 1e-5 and len(set(lenses)) == 3
print("All cuts and dependencies passed", flush=True)
if "--" in sys.argv:
    setup(s, 9, 1152, 648)
    s.cycles.use_animated_seed = False
    for j in sys.argv[sys.argv.index("--") + 1 :]:
        f = int(j)
        s.frame_set(f)
        s.render.filepath = str(here / "tests/live" / ("archive_%d.jpg" % f))
        b.ops.render.render(write_still=True)
