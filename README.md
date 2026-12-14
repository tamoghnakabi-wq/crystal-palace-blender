# The Crystal Palace at Sydenham

A one-minute reconstruction of London's Crystal Palace, from the garden terraces to the glass roof at sunset. I used GPT-6.3 Astra in Codex to write and refine the Python and C++ behind the film. Blender Cycles rendered every frame. NVIDIA MotionBricks supplied the body motion for the visitors.

![The palm court in the finished film, with visitors crossing the sunlit floor under the glass vault](docs/palm-court.jpg)

**60 seconds · 3840 × 2160 · 24 fps · 8 shots · 677 visitor performances**

## Open the full film scene

**[Download Crystal-Palace-MotionBricks.blend (582 MiB)](https://github.com/tamoghnakabi-wq/crystal-palace-blender/releases/download/v1.1.0/Crystal-Palace-MotionBricks.blend)** · [Release notes and SHA-256](https://github.com/tamoghnakabi-wq/crystal-palace-blender/releases/tag/v1.1.0)

**Updated in v1.1.0** — The new file fixes stretched faces and detached eye geometry in the crowd, restores dress movement and gives pinned hair more room above the collar. If you downloaded the first release, download the file again. Background visitors still use simplified meshes for wide shots.

Open it in **Blender 5.2 LTS**. The release contains the editable production set, camera animation, rigged visitors and all 82 packed images. No add-ons, script permissions or model downloads are needed. The film's final colour pass, temporal filtering and sound mix are separate.

- **Explore** — The file opens at frame 899. Switch to frame 1 to start at the terraces. Use Numpad 0 to toggle the camera and use Solid shading for faster navigation.
- **Edit** — Expand a visitor's parent armature in the Outliner and unhide it to inspect the baked animation.
- **Inspect a close-up** — At frame 12, select `Visitor 10034` on the terrace. In Object Data Properties (green triangle), switch the mesh from `F18_promenade • 0` to `F18_promenade • 3` to see the same pose with the full-detail model. The two meshes are already packed. Use Undo to return to the lighter version.
- **Export** — Select a mesh such as `Entrance` in Object Mode, choose **File → Export → Wavefront (.obj)** and enable **Selection Only** for that object. Complex Cycles shaders may need to be recreated in other applications.

The Git checkout and source ZIP contain the code, data and two examples below. The full scene is a separate release download. For a lighter scene without the visitors, try the study below.

## Try the architecture in Blender

Run from the repository root with Blender 5.2 LTS. No add-ons, network access or Python package installs are needed for the study.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/build_study.py
```

On macOS you can replace `blender` with `/Applications/Blender.app/Contents/MacOS/Blender`.

Open **`build/palace-study.blend`** and press Numpad 0 for the camera. Scrub frames 1–192 to move through the nave. The study builds the vaults, ironwork, glazing, gallery and floor with a procedural sky. The crowd, statuary, planted courts and film grade are omitted. For a small Cycles still, append `-- --still` to the first run. To keep a previous build, use `-- --output build/second.blend`.

## Inspect the crowd without Blender

```sh
python3 tools/check.py
```

This checks the eight cuts, regenerates the visitor IDs from the blocking code, and checks all 593 recorded footfalls against the cast. It uses the Python standard library. In [the blocking data](production/v2/blocking.json), look up visitor `60000` to follow a featured gallery performance through [the choreography](production/v2/choreography.py), [the costume fitting](production/v2/personal.py) and [the sound cues](production/v2/field/contacts.tsv).

## Where the work happens

| Question | Start here |
| --- | --- |
| How are the glass vaults and iron arches built? | [Palace geometry](production/palace.py) · [materials and mesh helpers](production/primitives.py) · [galleries](production/interiors.py) |
| How do the visitors avoid one another? | [Blocking](production/v2/ensemble.py) · [path checks](production/v2/traffic.py) |
| How does a pose become a moving character? | [MotionBricks adapter](production/v2/bricks.py) · [foot planting](production/v2/performance.py) · [rig transfer](production/v2/retarget.py) |
| Where did the statues come from? | [Poly Haven assets](docs/assets.md) · [shared meshes and placement](production/decor.py) · [garden layout](production/gardens.py) |
| How were faces, garments and hands animated? | [Tailoring](production/v2/atelier.py) · [faces](production/v2/presence.py) · [hand props](production/v2/manners.py) · [hair fitting and animation](production/v2/theatre.py) |
| How do the camera and light change? | [Gallery camera](production/v2/foyer.py) · [shutter and focus](production/v2/lens.py) · [sky](production/v2/evening.py) |
| How did rendering resume across machines? | [Local queue](production/v2/rolls.py) · [per-frame checks](production/v2/negative.py) · [NVIDIA worker](production/v2/render_packed.py) |
| How was the final image made? | [Temporal filter](production/v2/shutter.hpp) · [colour grade](production/v2/grade.cpp) · [export](production/v2/printfilm.sh) |
| How are steps synced to shoes? | [Contact detection](production/v2/timing.py) · [spatial mix](production/v2/location.py) · [final mix](production/v2/dub.py) |

## The eight shots

![Eight finished frames, from the terrace and nave to the fountain, gallery and sunset](docs/shots.jpg)

| Shot | Frames | Performances |
| --- | ---: | ---: |
| The garden terraces | 1–192 | 70 |
| The long nave | 193–384 | 128 |
| Through the palm court | 385–552 | 92 |
| The bronze horse | 553–708 | 65 |
| The cascade | 709–876 | 67 |
| A turn on the gallery | 877–1032 | 33 |
| The grand transept | 1033–1200 | 141 |
| A palace of glass | 1201–1440 | 81 |

This is an artistic reconstruction. The exhibitions, planting, clothing and signs are interpretations. See the [production walkthrough](docs/production.md) for the build order and the [asset notes](docs/assets.md) for dependencies and credits.
