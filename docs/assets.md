# Assets and credits

The [inventory](asset-inventory.tsv) records relative paths under `production/`, file sizes and SHA-256 digests of external inputs from the working set. It includes some alternate materials and skies used during look development. It is a reference for matching assets, not a download script. The [packed Blender release](https://github.com/tamoghnakabi-wq/crystal-palace-blender/releases/tag/v1.1.0) can be opened directly. These external inputs are needed to rebuild the production from source.

## Architecture and landscape

[Poly Haven](https://polyhaven.com/) supplied HDR skies, scanned materials, plants, objects and sculpture. See its [asset terms](https://polyhaven.com/license). Most inventory paths retain the original asset slug. For example, [the bronze horse source](https://polyhaven.com/a/horse_statue_01) goes under `production/horse_statue_01/` with its glTF resources alongside it. The [set dressing script](../production/decor.py) imports four Poly Haven sculptures and places linked copies throughout the scene. The 16 horses, 48 marble busts, 65 Gothic statues and 8 lion heads share four meshes. The source folders are `horse_statue_01`, `marble_bust_01`, `gothic_statue` and `lion_head`.

The first sky uses [Qwantani Sunset (Pure Sky)](https://polyhaven.com/a/qwantani_sunset_puresky). The later sky rig uses [Kloppenheim 06](https://polyhaven.com/a/kloppenheim_06) at 4K and 8K.

The historical reference included [Historic England's photographic archive](https://historicengland.org.uk/images-books/photos/item/DP004606). The stills in this repository come from the Blender film. The production used Georgia Bold for lettering on macOS. No font files are included.

## Visitors

- [MakeHuman](https://www.makehumancommunity.org/) supplied the human base, skins, hair, eyes and clothing inputs. The project adds tailored geometry, accessories, facial details and secondary motion. The body loader expects `production/cast/base.obj`. The tailoring inputs go under `production/v2/atelier/`. The target files were drawn from [this MakeHuman revision](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482).
- [NVIDIA MotionBricks](https://github.com/NVlabs/motionbricks/tree/54fc563aeaaf819a753d72cc9fdc6713989cdd43) supplied the SOMA model and rest skeleton. The production used `mmm_v6_soma_fp32.onnx`, `soma_n1.json` and `soma_base_skel_minimal_no_root.usd`. Obtain those through the upstream project with its applicable terms, including the [NVIDIA Open Model Agreement](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-agreement/). A Git LFS pointer alone will not run inference.

### Inside the scene download

The release contains packed texture maps, 3D meshes and baked visitor animation. The minimal NVIDIA SOMA rest skeleton was adapted to Blender with additional controls for garments, faces and props. See the text block **SOMA rig credits and license** in the project for NVIDIA's rig attribution and the Apache 2.0 license. No ONNX weights are embedded. The MakeHuman core assets and Poly Haven inputs are credited above. See the [MakeHuman asset terms](https://static.makehumancommunity.org/about/license.html).

## Sound

The mix uses environmental recordings and Foley. See the [ten recordings and their contributors](recordings.md). The included contact table contains timing, pan and amplitude values only.

## Reuse

The repository provides source for inspection. No blanket software or asset license is granted here. Third-party materials retain their own terms.
