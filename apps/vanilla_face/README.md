# First vanilla face diagnostic · Java 26.3
Executable native camera/geometry projector plus Python asset loading, appearance scoring and visual output. This profile ranks a single isolated block seen from the south. All thirteen states compete on the same 96×96 crop; missed rays predict the corresponding pixel from an empty background exposure. It does not infer a multi-block scene.

## Reproduce the example
From this folder, on Linux with a C++20 compiler, Python 3, NumPy and Pillow:
```sh
./build.sh
ASSETS=/path/to/26.3.jar
python3 match.py --assets "$ASSETS" --camera capture.json --image example/input.png --empty example/empty.png --calibration example/calibration.png --out my-result
python3 check.py "$ASSETS"
```
The client jar must contain its original version.json and assets. Alternatively pass a directory containing the assets/minecraft tree from [the version-pinned asset mirror](https://github.com/misode/mcmeta/tree/26.3-assets). The 32-file lock checks canonical JSON and decoded RGBA content, including texture size, rather than ZIP compression metadata. No downloads during matching. The included Linux binary can be rebuilt. The example frames are independently rasterized **synthetic fixtures**, not F2 captures. Regenerate them with `python3 fixture.py "$ASSETS" example`.

## Obtain three real frames (no code or local tests required)
1. Launch unmodified **Java 26.3** in a Creative single-player world with commands enabled; disable the MCR flat pack and all other optional packs/mods/shaders. Use a clear area above terrain; the view north at y=81 should be unobstructed. Use a 640×480 **game viewport** (check the saved PNG dimensions), FOV 90, first person, FOV Effects 0%, mipmaps off/0, nearest filtering where configurable, smooth lighting off if available, clouds off, no night vision or other effects. Record actual graphics backend, brightness, filtering/lighting settings and any option unavailable. Keep them identical.
2. Enable Creative flight, hover standing upright, no movement, crouching, sprinting or zoom. Run `/weather clear`, `/time set noon`, then `/tp @s 0.5 79.88 4.0 180 0`. This assumes standing eye offset 1.62, giving eye (0.5,81.5,4.0). Preserve decimal coordinates. Hide HUD with F1. Do not move the mouse after teleport.
3. Run the commands below in order. Close chat and wait for visual transitions to finish before each F2. Avoid moving or changing the view; reset time to noon before each frame if necessary. Use the same camera every time. Target south face should span x=280..359, y=200..279 on the full cube. If it does not, preserve the originals and report the discrepancy rather than cropping or resizing.
   
   | Command | Name of original F2 PNG |
   |---|---|
   | `/setblock 0 81 0 minecraft:air` | empty.png |
   | `/setblock 0 81 0 minecraft:oak_planks` | calibration.png |
   | `/setblock 0 81 0 minecraft:spruce_slab[type=top,waterlogged=false]` | input.png |

4. Upload the three original PNGs and the settings. The material and half in the third command are **audit truth only**; match.py takes no target-state argument. The matcher does not adjust pose, UV, gain or variant per pixel to match the third image. The known camera is a capture declaration, not data authenticated by PNG metadata.

## Scoring and limits
Model parents, texture slots, explicit/mirrored face UVs, slab bounds and 0/180-degree stone variants come from the release assets. Native mcr::PinholeCamera and rational AABB intersection supply hit coordinates per distinct box; a second native first-hit solver is unnecessary for this isolated projection. Only the south-facing view in capture.json is implemented. Default UVs are supported for the locked assets; this is not a general model baker.

Fit one multiplicative gain per RGB channel to interior pixels of the separate oak reference, shared by every state. Check that the fitted calibration face improves on predicting empty sky. Score the full crop in 8-bit channel units with uncalibrated MSE, calibrated MSE and calibrated mean Huber (delta 8). Lower is better. Stone is ranked by the best single coherent vanilla variant over the entire patch; ranking.json also reports all variant scores. This is optimistic until the game's absolute-position selector is validated. Residual PNG is absolute channel error magnified 6×. A first place does not establish good absolute fit. Texture filtering, face lighting, real sky drift and pose error still require F2 checks. No real-image acceptance threshold has been validated.

## Validation evidence
check.py checks independently painted spruce top, stone-brick bottom, mirrored stone cube and empty frames; deterministic output, 13 distinct states, wrong camera rejection, and changed-asset rejection (directory mode). Fixtures use analytically known 5×5 pixel texels, an independently imposed color gain and a small perturbation. Existing PNG E2E, capture compatibility and interpretation regression suites passed unchanged (141, 88, 60 checks respectively). No scaling workloads or global optimizer were run for V1.
