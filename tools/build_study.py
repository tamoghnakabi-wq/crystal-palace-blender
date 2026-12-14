"""Build the film's architecture and a short camera move using Blender alone."""

from pathlib import Path
import argparse
import os
import runpy
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]


def main():
    if not bpy.app.background:
        raise RuntimeError("Run in a fresh Blender background process, as shown in README.md")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "palace-study.blend")
    parser.add_argument("--still", action="store_true", help="Also render a small Cycles preview")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    output = args.output.resolve()
    if output.suffix != ".blend":
        parser.error("--output must end in .blend")
    preview = output.with_suffix(".png")
    if output.exists() or (args.still and preview.exists()):
        parser.error("Choose an unused output path to keep the previous study")
    output.parent.mkdir(exist_ok=True, parents=True)
    os.chdir(ROOT / "production")
    # The same generators construct the vaults, glazing, trusses, galleries and flooring.
    stage = runpy.run_path("palace.py", init_globals={"ARCHITECTURE_ONLY": True})
    scene = stage["s"]
    scene.name = "Sydenham | Architecture study"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.max_bounces = 2
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 192
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    camera = bpy.data.objects.new("Nave dolly", bpy.data.cameras.new("24 mm"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.lens = 24
    camera.data.clip_end = 1500
    for frame, position, aim in [
        (1, (125.64, 4.61, 8.855), (50, -3.61, 9.46)),
        (192, (125.85, -4.45, 8.94), (50, 4.1, 9.1)),
    ]:
        camera.location = position
        camera.rotation_euler = (Vector(aim) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_euler", frame=frame)
    scene.frame_set(96)
    scene.render.filepath = "//study-"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.clip_end = 1500
    assert bpy.data.objects.get("Grand transept") and bpy.data.objects.get("Long nave")
    assert not bpy.data.libraries
    assert not any(
        image.source == "FILE" and image.users and not image.packed_file
        for image in bpy.data.images
    )
    assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print(f"Built {len(scene.objects)} objects in {output}", flush=True)
    if args.still:
        scene.render.filepath = str(preview)
        bpy.ops.render.render(write_still=True)
        if not preview.is_file():
            raise RuntimeError("Missing Cycles still")


if __name__ == "__main__":
    main()
