# Two-cell reconstruction · Java Edition 26.3

Which block is in front, and how much of the block behind it can one screenshot establish? This executable ranks **all 169 ordered pairs** of the 13 vanilla states in the [single-face diagnostic](../vanilla_face/README.md). It reads an original 640×480 PNG, an empty exposure and an independently fitted oak calibration. The target goes only to the ranking step. **The two examples here are synthetic.** The prior genuine F2 result validates a single spruce face; it is not evidence for real two-cell occlusion.

![Synthetic split view: observed, predicted, first-hit owner, and absolute residual times six](example/split/comparison.png)

## Run the example

From `apps/two_cell` on Linux, with a C++20 compiler, Python 3, NumPy and Pillow:

```sh
sh build.sh
ASSETS=/path/to/26.3.jar
python3 joint.py calibrate --assets "$ASSETS" --camera capture.json \
  --empty example/empty.png --oak example/oak.png --out /tmp/two-cell-fit.json
python3 joint.py rank --assets "$ASSETS" --camera capture.json \
  --empty example/empty.png --fit /tmp/two-cell-fit.json --image example/split.png --out /tmp/two-cell-split
```

Substitute `example/hidden.png` for the full-occlusion control. An extracted directory with the original `assets/minecraft` tree also works. The existing 32-file Java 26.3 asset lock is checked in both steps. No downloads during matching. Build outputs are not versioned.

`ranking.json` includes all 169 complete scenes in score order, every optimal **pair**, each cell's alternatives, the minimum total cost with each state forced, and one deterministically chosen witness. Alternatives for two cells should not be freely recombined. A tie is exact equality of the integer objective. A low loss measures appearance fit, not probability or SAT. `observed.png`, `prediction.png`, `ownership.png`, `residual.png` and `comparison.png` describe the displayed witness. Orange = front, cyan = rear, dark blue = empty plate. `depth.png` stores axial depth in blocks at original crop pixels (0 = background, 3 = front, 5 = rear); the ownership image is its human-readable counterpart.

## What a ray costs

The front cell is (0,81,0), the rear (0,81,-2), and the gap (0,81,-1) is known air. At the fixed camera each block is seen square-on. The gap gives 5 screenshot pixels per front texel and 3 per rear texel; no pixel center lands on a texel boundary on either face. Camera rays and AABB entry points come from the existing rational C++ geometry. The two positions share block models, face UVs and textures from the single-face app but have different projection caches. Misses carry no color. Each ray takes the nearest positive depth and reads **only that surface's** predicted color; two misses take the corresponding empty-frame pixel.

Oak-only calibration uses the same per-channel gains, eroded 76×76 fit region, RGB rounding and clamp as the single-face app. It freezes the camera, empty exposure, asset and weight identities. Ranking reuses the fit for every scene. Each cell has a single state and coherent visual variant for the entire crop. As in the established profile, stone cube variants compete over the entire visible patch of that cell; the game's absolute-position selector remains unverified.

For RGB8 residual magnitude `d`, a channel contributes doubled Huber loss `d*d` for `d <= 8`, else `16*d - 64`. Sum the three channels, multiply by the ray's integer weight, and sum over rays in uint64. Rank by this integer `cost2`; reported mean Huber is `cost2 / (6 * sum(weights))`. The real capture protocol uses all 9,216 crop pixels with weight 1. An optional candidate-independent 96×96 grayscale PNG supplied with `--weights` **at both steps** fixes weights 0…255. Zero omits evidence; an all-zero map returns all 169 pairs tied and an undefined mean. Geometry/depth panels still show the chosen witness even at omitted pixels.

## Independent checks and results

```sh
python3 check.py "$ASSETS"
```

`reference.py` independently paints 5×5 and 3×3 pixel texels into analytically determined rectangles, rear first then front. It does not import the ray engine, its candidate enumerator, or its loss implementation. The tests compare every score, forced minimum and exact optimum set against separate enumeration; also compare RGB, ownership and depth across all 256 coherent variant pairs. They include noisy foregrounds, reverse layering, a mirrored rear-only stone cube, empty space, impossible mixtures of states and variants, masked rays, and sums exceeding 32 bits. Two equal runs must reproduce every output byte. [Recorded checks](example/checks.json). The unchanged single-face regression also passed, as did all 17 focused CTests (including the 1.21.1 capture tests). The original single-face holdout files still match their recorded hashes.

| Synthetic target | Front / rear / background pixels | Optimal complete scenes | Best / next distinct mean Huber |
|---|---:|---|---:|
| [Spruce top slab in front of stone bricks](example/split/ranking.json) | 3,200 / 1,152 / 4,864 | 2: same front; rear stone bricks cube or stone brick bottom slab | 0.1621 / 10.6739 |
| [Spruce cube in front of stone bricks](example/hidden/ranking.json) | 6,400 / 0 / 2,816 | 13: spruce cube with **any** rear state | 0 / 159.1291 |

The first case deliberately includes mild texture noise. Even noiseless geometry cannot distinguish the two rear shapes here: they show the same lower 24 rows behind the front top slab. In the second case the displayed witness happens to choose rear air, even though the fixture used stone bricks. [Full-occlusion comparison](example/hidden/comparison.png).

## Capture four original F2 PNGs

1. In an open area in a disposable **vanilla Java 26.3** Creative world, use default vanilla resources, no shaders/mods/flat-color pack, first person, a **640×480 game viewport**, **vertical FOV 90**, FOV Effects 0%, mipmaps 0, clouds off, smooth lighting off if available, and nearest filtering where configurable. Keep the same brightness/backend throughout; note their actual values and any unavailable options. No HUD, status effects, cursor, zoom, crouch, or sprint.
2. Hover upright in Creative flight. Run `/weather clear`, `/time set noon`, and `/tp @s 0.5 79.88 4.0 180 0`. This keeps the standing eye at Minecraft **(0.5,81.5,4.0)** looking north. Hide the HUD with **F1**. Keep this pose and window unchanged. Use a clear sightline; the entire row between target positions must be empty except for the two declared blocks.
3. Run each row of commands in order. Reset to noon for each frame, close chat, let the image settle, and press **F2** once per row. Do not break/place by clicking or move the camera.

| Original PNG to keep | Commands before taking it |
|---|---|
| `empty.png` | `/fill 0 81 -2 0 81 0 minecraft:air` |
| `oak.png` — calibration only | `/setblock 0 81 0 minecraft:oak_planks` |
| `split.png` — held-out partial view | `/setblock 0 81 -2 minecraft:stone_bricks` then `/setblock 0 81 0 minecraft:spruce_slab[type=top,waterlogged=false]` |
| `hidden.png` — held-out full occlusion | `/setblock 0 81 0 minecraft:spruce_planks`; leave the rear stone bricks untouched |

4. Supply all four **original uncropped F2 files** together, with graphics settings if known. Do not color-correct, resize, or align them. The front cube is expected at x=280…359, y=200…279; on the split board the visible lower part of the rear is x=296…343, y=240…263 (inclusive). An observed mismatch is evidence, not a reason to crop or refit a target.

## Freeze, rank, then audit the real frames

Calibrate on empty + oak only; save the fit and raw hashes. Rank split and hidden separately with that same fit, published camera, and unit weights; freeze their complete rankings and images **before** any truth audit. Use the commands above with the new PNGs. A missing or changed calibration/plate/weight input is not interchangeable with another exposure. For each frozen result, run this separate reader (replace `split` with `hidden` for the control):

```sh
python3 audit.py --assets "$ASSETS" --board split --empty empty.png --oak oak.png \
  --image split.png --result /tmp/two-cell-split
```

Before any real two-cell target: require exact agreement of all 169 scores with the independent reference and verification of the witness pixels, or stop on a discrepancy. **Pass** requires the full stated optimum set (2 or 13 as appropriate) and mean absolute error ≤1 RGB8 level on the oak fit region and each nonempty background/front/rear truth region separately. The latter is a deliberately strict engineering check, not a general noise estimate. **Partial** means generating truth is optimal but an expected distinction or absolute-fit check fails; **fail** means truth is not optimal. Report each board separately, plus ranking gaps. Real inter-block lighting, camera drift, mipmaps or backend differences could break this profile. Preserve negative results; make no adjustments on these targets. There is no branch-and-bound, arbitrary camera, learned lighting, or reconstruction of terrain outside the two unknown cells.
