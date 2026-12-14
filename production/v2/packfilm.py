"""Executed at the end of negative.py for the fully editable project."""

s.name = "The Crystal Palace • Sydenham Hill"
s.camera.name = "Promenade • motion-picture camera"
s.camera.data.name = "Promenade • nine-bladed iris"
s.render.filepath = "//frames/Crystal-"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.color_depth = "16"
s.cycles.samples = 48
s.cycles.preview_samples = 16
s.cycles.adaptive_threshold = 0.037
s.cycles.use_auto_tile = True
s.cycles.tile_size = 1920
s.render.use_persistent_data = False
s.cycles.denoising_quality = "HIGH"
s.cycles.denoising_prefilter = "ACCURATE"
s.cycles.max_bounces = 3
s.cycles.glossy_bounces = 2
s.cycles.transparent_max_bounces = 12
s.render.use_motion_blur = True
s["Film"] = "The Crystal Palace"
s["Location"] = "Sydenham Hill, London"
s["Duration"] = "60 seconds • 24 fps • 3840 × 2160"
s["Visitor motion"] = "MotionBricks SOMA • 30 Hz source • 24 fps baked rigs"
s["Notes"] = "See the text block named The Crystal Palace."
titles = [
    "The garden terraces",
    "The long nave",
    "Through the palm court",
    "The bronze horse",
    "The cascade",
    "A turn on the gallery",
    "The grand transept",
    "A palace of glass",
]
for m in list(s.timeline_markers):
    s.timeline_markers.remove(m)
for i, (a, z) in cuts.items():
    s.timeline_markers.new("%02d  •  " % i + titles[i - 1], frame=a)
    people = [o for o in D.objects if o.name.startswith("Visitor ") and o.parent.get("Shot") == i]
    assert people
    print("Reel", i, a, z, len(people), flush=True)
for ob in D.objects:
    if ob.type == "ARMATURE":
        ob.hide_set(True)
    elif not ob.animation_data and ob.hide_render and ob.type == "MESH":
        ob.hide_viewport = True
for sc in D.screens:
    for area in sc.areas:
        if area.type != "VIEW_3D":
            continue
        sp = area.spaces.active
        sp.clip_start = 0.075
        sp.clip_end = 4800.0
        sp.region_3d.view_perspective = "CAMERA"
        sp.region_3d.view_camera_zoom = 10.0
        sp.shading.type = "SOLID"
        sp.shading.color_type = "MATERIAL"
        sp.shading.light = "STUDIO"
        sp.overlay.show_overlays = False
s.camera.data.show_passepartout = True
s.camera.data.passepartout_alpha = 1.0
b.ops.object.select_all(action="DESELECT")
b.context.view_layer.objects.active = s.camera
s.frame_set(899)
b.context.view_layer.update()
b.data.orphans_purge(do_recursive=True)
note = D.texts.new("The Crystal Palace")
note.write("""THE CRYSTAL PALACE
Sydenham Hill, London

An architectural interpretation of an evening at the Palace. The garden
front, displays and crowd are a reconstruction for the film. The markers
on the timeline start each shot. Press Numpad 0 to return to the camera.

01      1 – 192    The garden terraces
02    193 – 384    The long nave
03    385 – 552    Through the palm court
04    553 – 708    The bronze horse
05    709 – 876    The cascade
06    877 – 1032   A turn on the gallery
07   1033 – 1200   The grand transept
08   1201 – 1440   A palace of glass

The evening promenade holds one subcollection per shot. Each visitor
mesh follows a baked SOMA performance. Expand its parent armature
in the Outliner and enable it for editing. Rigs are initially hidden for
a clear view. The featured pairs are numbered 30000, 30001, 60000 and
60001. Their expressions and clothing follow animated shape keys.
The characters, camera and environment run without a script or add-on.

The project is set to render high quality stills with Cycles. The film uses
per-shot visibility, sampling and texture limits to fit the render device.
The finishing pass and stereo environmental sound are separate from
the 3D scene. The camera starts on the upper gallery. The film begins on
frame 1 and ends on frame 1440.

Performance source    NVIDIA MotionBricks SOMA
https://github.com/NVlabs/motionbricks
Human base meshes and skins    MakeHuman
https://www.makehumancommunity.org/
Surface scans, plants, statuary and sky    Poly Haven
https://polyhaven.com/
""")


def linked_assets():
    return [q for q in D.user_map().keys() if q.library]


def sources():
    print(
        "Links",
        [(lib.name, lib.filepath, lib.users, len(lib.users_id)) for lib in D.libraries],
        len(linked_assets()),
        [o.name for o in linked_assets()[:12]],
        flush=True,
    )


sources()
if linked_assets():
    b.ops.object.make_local(type="ALL")
    b.data.orphans_purge(do_recursive=True)
    sources()
assert not linked_assets()
if D.libraries:
    D.batch_remove(ids=list(D.libraries))
assert len(D.libraries) == 0
assert not len(D.sounds)
assert sum(1 for o in D.objects if o.name.startswith("Visitor ")) == 677
b.ops.file.pack_all()
files = [v for v in D.images if v.source == "FILE" and v.users]
lost = [v.filepath for v in files if not v.packed_file]
print("Packed", len(files), "missing", lost, flush=True)
assert not lost, lost
target = outdir / "Crystal-Palace-MotionBricks.blend"
tmp = target.with_name(".packing-Crystal-Palace.blend")
b.ops.wm.save_as_mainfile(filepath=str(tmp), compress=True, relative_remap=True)
os.replace(tmp, target)
status("PACKED", len(files), "images", len(D.objects), "objects", target, target.stat().st_size)
