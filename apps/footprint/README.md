# Experimental texture sampling for Java 26.3

The original four-cell command and its default nearest-texel sampler are unchanged. The opt-in `footprint` sampler changes only the RGB for a center ray that already hit a supported opaque south face (cube, upper slab or lower slab, including coherent stone mirrors). The existing first-hit compositor, four-cell optimizer, bounds, legal domains, shared gain and integer RGB8 Huber loss (δ=8) are used verbatim.

**Status:** frozen for the [seven-frame fresh capture](CAPTURE.md), independently tested on synthetic data. No new real acceptance result yet. The old genuine layered verdict remains PARTIAL and the hidden verdict PASS. The diagnostic on isolated real spruce motivated this filter but did not validate full-face accuracy, and its far color bias was not used to fit a correction.

## What one pixel samples

The fixed camera has focal length 240 pixels. For a fronto-parallel plane at axial depth `d`, the square between consecutive screen pixel corners maps to a square `d/240` blocks wide on that plane. Map its corners through the actual face dimensions, slab height and signed asset UV rectangle. Clip at the face's limits, intersect each texel, average **level-0 decoded RGB8** by exact overlap area, and renormalize over the clipped face. Integer area sums precede the original calibrated multiplication, rounding-to-nearest-even and clipping. There are no fitted filter widths, mips, offsets or brightness terms.

The center ray still decides whether this pixel belongs to a particular surface or to the original empty plate. A miss stays a miss even when the pixel square overlaps a silhouette. A hit uses texture only from its own face; partial coverage does not fade the color into sky or sample the other half of a slab. At occlusion edges filtering is a per-face texture lookup, not subpixel visibility/antialiasing: if the center hits the rear face, the texture footprint stays on that face even if another block covers a corner of the screen pixel. No prediction blends colors of different owners or makes a rear color depend on a foreground material. This preserves the existing first-hit factors. Other camera orientations, visible side faces, cutouts and general polygon filtering are outside this version.

## Run

From the repository root on Linux with C++20, Python 3.9+ (NumPy and Pillow), and the same [locked 26.3 assets](../vanilla_face/asset-lock.json) in a client JAR or extracted directory:

```sh
sh apps/four_cell/build.sh
ASSETS=/path/to/26.3.jar
# Standalone board: FIT is an ordinary four.py near-oak calibration, using this session's EMPTY.
python3 apps/footprint/experiment.py board --sampler footprint --assets "$ASSETS" \
  --empty "$EMPTY" --fit "$FIT" --image "$TARGET" --out /tmp/board-footprint
```

Use `--sampler nearest` (the default) as the baseline. For the paired fresh validation below, one command creates the fit on the fresh empty and oak frames only; neither the fit nor the original assets are redistributed.

```sh
FRAMES=/path/to/seven-originals
RUN=/path/to/new-run
mkdir "$RUN"
python3 apps/footprint/experiment.py predict --assets "$ASSETS" --captures "$FRAMES" \
  --out "$RUN/sealed" > "$RUN/seal.sha256" || exit 1
cat "$RUN/seal.sha256"    # save this digest before opening the audit
python3 apps/footprint/evaluate.py --assets "$ASSETS" --sealed "$RUN/sealed" \
  --seal "$(cat "$RUN/seal.sha256")" --out "$RUN/audit"
```

`predict` copies the originals, calibrates once using the unchanged nearest/oak procedure, and applies both samplers without importing the target truth. For each isolated pose it ranks all 13 states. For each board it saves an ordinary branch-and-bound result, trace, images, and the 13×13×13×13 full native cost tensor. Ascending (cost, scene ID) gives a complete deterministic ranking without breaking equal-cost ties. Both samplers and both boards are sealed **before** auditing. New output folders are required. The run records the source-freeze, native library, assets, camera, fit and input identities.

`evaluate` independently checks the seal and fit and scores every state with a separate forward screen-space rasterizer. At the declared depths each texel occupies exactly 15×15 units on a grid with `d` units per screen pixel. Painting the texels first and summing only covered units gives an independent exact area oracle, including clipped silhouettes. The original exhaustive reference evaluates all 28,561 worlds per board and method; the proof checker verifies every bound/prune, optimum, witness and ownership map. No truths enter the production search. `audit/comparison.json` separates:
- whole target regions, outlines and interiors (absolute and signed error), including a separate far-distance signed RGB report;
- the full optimal sets, truth costs and gaps to wrong alternatives, including all 2,197 hidden completions;
- separate accuracy/decision verdicts under the [frozen criteria](CAPTURE.md). An accuracy gain with identical winners is reported as such.

## Verification

```sh
python3 apps/footprint/check.py "$ASSETS"
python3 apps/four_cell/check.py "$ASSETS"
```

The [original distance-transfer study](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/distance_probe) includes its standalone check and evidence; run it from the [archive checkout](../../docs/history.md).

[Source and protocol freeze](freeze.json) · [Synthetic results](synthetic-checks.json). The rehearsal uses independently painted PNGs and deliberately adds a known RGB difference to far stone bricks; it must report PARTIAL there. Those files are not real validation data. No historical captures, game assets or compiled binaries are required in version control.
