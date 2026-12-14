"""Render a single cut from a packed, trusted film project on an NVIDIA GPU.

Adapted from the L40S pass. No provider API, network calls or account details.
"""

import argparse
import json
import os
from pathlib import Path
import sys
import time
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ensemble import cuts
from lens import streamline, economical, budget
from optimisation import thin
from theatre import select


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("shot", type=int, choices=cuts)
    parser.add_argument("--output", type=Path, default=HERE / "frames")
    parser.add_argument("--first", type=int)
    parser.add_argument("--last", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    shot = args.shot
    a, b = cuts[shot]
    first = a if args.first is None else args.first
    last = b if args.last is None else args.last
    if not a <= first <= last <= b:
        parser.error(f"Frame range must be within {a}–{b}")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    settings = json.loads((HERE / "reels.json").read_text())[str(shot)]
    bpy.ops.wm.open_mainfile(filepath=str(args.scene.resolve()), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    if s.render.engine != "CYCLES" or s.frame_end != 1440:
        raise ValueError("Expected the packed 1,440-frame Cycles scene")
    pref = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            pref.compute_device_type = kind
            pref.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        for d in pref.devices:
            d.use = d.type == kind
        if any(d.use for d in pref.devices):
            print(kind, [d.name for d in pref.devices if d.use])
            break
    else:
        raise RuntimeError("No OptiX or CUDA device available")
    s.cycles.device = "GPU"
    s.render.use_sequencer = False
    s.render.resolution_percentage = 100
    s.render.resolution_x = 3840
    s.render.resolution_y = 2160
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.quality = 98
    s.cycles.use_animated_seed = False
    s.frame_set(first)
    thin(s, shot not in (1, 8))
    select(s, shot)
    streamline(s, shot)
    economical(s, shot, settings[1])
    budget(s, shot)
    s.cycles.samples = settings[0]
    s.cycles.denoising_quality = settings[3]
    s.cycles.use_auto_tile = bool(settings[4])
    s.cycles.tile_size = settings[4]
    s.render.use_motion_blur = bool(settings[2])
    s.render.use_persistent_data = True
    if shot == 6:
        exec((HERE / "custom6.py").read_text(), {"s": s})
    for frame in range(first, last + 1):
        if (out / "hold.txt").exists():
            break
        dest = out / f"shot{frame:04d}.jpg"
        if dest.exists():
            if dest.stat().st_size < 220000:
                raise RuntimeError(f"Inspect incomplete frame {dest}")
            continue
        tmp = out / f".tmp{frame:04d}.jpg"
        start = time.monotonic()
        s.frame_set(frame)
        s.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        if tmp.stat().st_size < 220000:
            raise RuntimeError(f"Inspect incomplete frame {tmp}")
        os.replace(tmp, dest)
        print(f"Frame {frame} in {time.monotonic() - start:.2f}s", flush=True)


if __name__ == "__main__":
    main()
