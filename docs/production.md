# How the film was made

The source follows two generations of the scene. The first builds the site, glass and iron structure, gardens, exhibits, camera and temporary population. The second keeps the architectural work and benches, replaces the visitors with animated rigs and adds the final lighting and shot-specific detail.

For a first look, start with [the two self-contained examples](../README.md). The sequence below documents the original workstation build. These commands assume you have supplied the [external inputs](assets.md) in their recorded locations. The full sequence has **not** been rebuilt from a fresh checkout. Some intermediate scripts share a Blender namespace and depend on the order below.

## 1. Build the base

The local production used macOS, Blender 5.2.1 LTS and Metal. The NVIDIA pass used Blender 5.2.4 LTS and OptiX. The study runs on CPU. The local production scripts select Metal and use macOS fonts and power checks.

From the repository root in a macOS shell, with the assets in place, set up a Blender command for the production scripts.

```sh
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
run_blender() {
  "$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$@"
}
cd production
run_blender build_base.py -- build
run_blender castbuild.py
```

[build_base.py](../production/build_base.py) loads [palace.py](../production/palace.py), runs the first set of scene passes and saves `Revision.blend`. [castbuild.py](../production/castbuild.py) uses the early cast and [finishing.py](../production/finishing.py) to make `Final.blend`. Despite its name, this is the starting point for the second pass.

## 2. Fit and animate the cast

Run the external Python stages in a separate environment. The Blender stages use Blender's bundled Python. These commands continue from `production/`.

```sh
cd v2
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
mkdir -p performances wardrobe field tests/live frames
.venv/bin/python skeleton.py
.venv/bin/python choreography.py motion wardrobe
.venv/bin/python personal.py
.venv/bin/python groundcheck.py
run_blender wardrobe.py
run_blender crowd_library.py
```

- [skeleton.py](../production/v2/skeleton.py) derives the rest pose from the SOMA skeleton. [bricks.py](../production/v2/bricks.py) runs the ONNX model using the CPU provider.
- [ensemble.py](../production/v2/ensemble.py) defines deterministic groups and walking lanes. [performance.py](../production/v2/performance.py) shapes gestures and foot contacts. [retarget.py](../production/v2/retarget.py) maps motion into Blender coordinates.
- [traffic.py](../production/v2/traffic.py) compares paths against people and obstacles. Run it after baking to generate `blocking.generated.json`. Compare this with the shipped `blocking.json` before replacing any placements. Unbaked routes use a linear estimate.
- [wardrobe.py](../production/v2/wardrobe.py) builds `Atelier.blend` with four levels of detail. [crowd_library.py](../production/v2/crowd_library.py) builds `Company.blend`. The four closest visitors have separate fittings and additional animation.

## 3. Assemble and render

Continue in `production/v2/`. The assembly uses [study_stage.py](../production/v2/study_stage.py) for plants, spray, metalwork, the surrounding landscape and the sky. [lens.py](../production/v2/lens.py) adjusts the shutter around cuts so frames on either side stay within their own camera move.

```sh
run_blender negative.py -- master
run_blender inspectsource.py
```

If you already have the [release file](https://github.com/tamoghnakabi-wq/crystal-palace-blender/releases/tag/v1.1.0), you can skip the build and place it at `outputs/Crystal-Palace-MotionBricks.blend` from the repository root to run the inspection.

The first command packs a new film scene in `outputs/`. The second reopens it and checks the cameras, visitor visibility and motion at the cuts. It also checks that face and garment controls stay close to each visitor’s head and hips at the start, middle and end of each shot.

For a single local frame, use `run_blender negative.py -- 3 466`. To queue a complete shot, use `.venv/bin/python rolls.py 3`. The queue skips completed JPEGs. Create `hold.txt` in `production/v2/` to stop between frames. Move that file aside to resume. Start with an empty frame directory if you change a camera, asset or lighting setup.

### The NVIDIA pass

The film used 720 final frames from the Mac and 720 from one L40S. Frame 264 was also rendered on the L40S to check the handoff. The mean absolute brightness difference between the two copies was about 0.96 on an 8-bit scale. Only the local copy of that frame was used.

| Device | Final frame ranges, inclusive |
| --- | --- |
| Mac, Metal | 193–264 and 385–1032 |
| NVIDIA L40S, OptiX | 1–192, 265–384 and 1033–1440 |

[render_packed.py](../production/v2/render_packed.py) is the worker adapted for local paths and one shot at a time. It uses an existing NVIDIA device. It has no rental, transfer or billing code. For example, on a machine with the packed scene and Blender on the path, run this from `production/v2/`.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P render_packed.py -- ../../outputs/Crystal-Palace-MotionBricks.blend 2 --first 265 --last 384
```

The worker writes into `frames/` by default. Use `--output` to select another folder. If using a remote machine, bring those files back before finishing.

## 4. Sound, colour and export

[location.py](../production/v2/location.py) uses the [recordings](recordings.md) and joint contacts to place individual footsteps in stereo. [dub.py](../production/v2/dub.py) combines the stems into `field/print.wav`. [shutter.hpp](../production/v2/shutter.hpp) compares neighbouring frames within a shot to reduce shimmer. [grade.cpp](../production/v2/grade.cpp) applies per-shot colour, light diffusion, grain and fades.

The finishing pass needs a C++17 compiler, libjpeg-turbo with its development headers, FFmpeg, ffprobe and zsh. Run these from `production/v2/` after gathering all 1,440 native frames and the performance files.

```sh
.venv/bin/python location.py
.venv/bin/python dub.py
.venv/bin/python reelcheck.py 1 2 3 4 5 6 7 8
sh buildgrade.sh
zsh printfilm.sh
```

The export script writes the 4K and 1080p MP4 files and a contact sheet to `outputs/`. It replaces previous exports with the same names. [verifyfilm.py](../production/v2/verifyfilm.py) decodes the finished streams and checks duration, dimensions, frame count and stereo sample rate.
