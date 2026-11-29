# Isolated spruce: why do distant faces miss the RGB target?

[Capture card: eight F2 pictures with copyable commands](CAPTURE.md). The published Java 26.3 four-cell layered capture is **PARTIAL** and the hidden capture is **PASS**. The exact search recovered all expected alternatives on both. This diagnostic changes no optimizer, renderer, scoring API, calibration rule or previous assessment. No new isolated real capture was available when this protocol was published.

## Evidence so far

On the old layered board, the unmodified prediction had zero disagreement with the foreground outline relative to the empty plate. All 582 nonexact pixels fell on the three deeper faces. Errors persisted away from the outline. We verified the original pre-audit seal and reproduced the four visible patches' nearest-texel RGB byte for byte before comparing sampling hypotheses. The table below is **exploratory**: same archived pixels, recorded baseline, no new validation. Columns use the **same interior samples** within each row. These numbers do not replace the historical full-region scores.

| Visible face | Frozen full-region MAE | Interior samples for probes | Nearest | Level-0 bilinear | One screen pixel's footprint |
|---|---:|---:|---:|---:|---:|
| A · near spruce, 3 | 0 | 2,736 | 0 | 3.399 | 0 |
| B · middle stone bricks, 7 | 1.174 | 480 | 1.286 | 2.344 | 0.288 |
| C · far oak, 13 | 6.670 | 63 | 7.683 | 0.968 | 1.090 |
| D · far spruce, 13 | 4.421 | 63 | 5.021 | 1.667 | 1.646 |

![Absolute RGB error in the archived interior patches for the three sampling rules](evidence/archive-sampling.png)

**Demonstrated:** on B, nearest-texel MAE was 2.062 within ⅛ texel of a texture boundary and 0.207 at least ¼ texel away. On C it was 11.246 vs 1.111, and on D 7.070 vs 1.741; each far face had only nine samples in the latter bin. No single tested half-pixel coordinate shift rescued all three faces. At a concrete pixel on far oak, F2 (294,243), the predicted UV is (1.9,11.0333) in texels: nearest RGB was (82,64,36); observed (116,93,57); bilinear and footprint both (115,92,55). This example was selected for maximum summed nearest error in the common interior, not as a typical pixel.

**Hypothesis:** pixel footprints crossing texture boundaries matter. A constant bilinear sampler loses the exact near match. One screen pixel of area averaging stays exact there and helps all three deeper patches, but both far faces still exceed 1 under the footprint probe. We added the footprint probe **after** looking at nearest, bilinear and fixed-offset results on the archived board. It is fixed **before** the new diagnostic exposures. The final offset probes use exact rational boundary decisions (floor to the higher texel index at an exact boundary); all probe comparisons use a symmetric common interior. No fitted filter width, position-specific gain, camera correction or mip level was used. These measurements do not identify Minecraft’s actual shader, prove mipmapping, or rule out lighting. [All probe results, bin counts and signs](evidence/archive-probes.json).

## Capture, freeze, compare

All five targets have identical vanilla full spruce geometry, a south-facing texture, the same registered camera, near-oak channel gains and original empty plate. The locked spruce asset resolves to one recipe; no alternate material, rotation, mirror or position-specific variant is selected. Model parsing alone does not verify runtime rendering. Native rational ray/AABB projection is reused for A/B/C/D. For the added far-center full cube, the centered eye cannot see a side face; pixel-center intersection with its south plane is exact. All five use the original UV/texture/gain sampler. Independent forward projection of the 16×16 texture rectangles checks all five against it.

| Target | Axial depth | Pixels across one texel (240 / (16 × depth)) | Predicted full face pixels |
|---|---:|---:|---:|
| Near center | 3 | 5.000 | 6,400 (80×80) |
| Middle center | 7 | 2.143 | 1,156 (34×34) |
| Far center | 13 | 1.154 | 324 (18×18) |
| Far left / right | 13 | 1.154 | 342 each (19×18) |

Even at depth 13 a base texel is slightly wider than a screen pixel on this face. A change with depth alone does not establish that a lower mip was sampled. World location also changes along the centerline; the left/center/right control is not a pure test of absolute position or viewing angle.

Run on Linux from the repo root (C++20, Python 3 with NumPy and Pillow, same 32 locked assets as the four-cell study):

```sh
sh apps/four_cell/build.sh
python3 apps/distance_probe/baseline.py baseline --assets "$ASSETS" --captures "$FRAMES" --out "$RUN/baseline"
# Record the printed baseline SHA-256 before probing. Both output directories must be new.
python3 apps/distance_probe/baseline.py probe --assets "$ASSETS" --baseline "$RUN/baseline" --out "$RUN/probes"
```

`ASSETS` is the unmodified 26.3 JAR or locked extracted asset directory. `FRAMES` is the directory of eight original PNGs; add optional `settings.txt`. The known board is an appearance calibration experiment, not a search for scene states. **No solver runs.**

1. **Baseline first.** The only fit is the published RGB gain from the 5,776 near-oak interior pixels. Score all 9,216 pixels of every fixed central crop, all unit weights: original summed doubled Huber, RGB8 MAE, exact RGB count and signed channel bias. Report face and background separately (reference target MAE ≤1 each; oak must meet ≤1). Report silhouette false positives/negatives *relative to the changed RGB mask*, bounding boxes, outline vs interior and all prespecified texel-edge bins. The final empty frame is scored against the first and is never substituted. If it changes, an apparent silhouette disagreement against the opening plate is not by itself a camera error. Missing/malformed inputs fail explicitly; invalidate comparisons on mismatched settings or a moved camera rather than adjusting the input. Save inputs, fit, camera/source/asset/worker identities, visual diagnostics and per-pixel tables; seal before alternatives. Both stages refuse to overwrite a prior run.
2. **Inspect registered samples.** Each 9,216-row `pixels.csv.gz` includes original F2 (x,y), foreground/outline, continuous face UV in texels, nearest texel indices and raw RGB, predicted and observed RGB, signed channel residuals and original plate RGB. Phase bins are distance to the nearest U or V texel edge: <⅛, [⅛,¼), ≥¼, in texel units. The independent closing-plate test never masks target samples.
3. **Then compare the fixed probes.** Use identical samples for every method: discard a one-pixel visible outline *only for this comparison* and require at least half a texel from each face-UV outer edge. Nearest uses the frozen UV and gain. The four phase probes shift only a single coordinate of the texture lookup by ±½ screen pixel. Bilinear interpolates level-0 texel centers in decoded RGB8. The box integrates level-0 piecewise-constant RGB over **one physical output pixel's projected square**, width 16d/240 texels, different at each depth by geometry alone. Both round once after applying the same oak gain. All variants, positive and negative results, are retained. No offset search, best-of-probes rendering, mip fitting, color-space fitting or face exclusions in the main score. Fixed absolute/signed errors, predicted-source contrast, matched texel means across positions, exemplar RGBs and visual strips are saved.
4. **Interpret tests separately.** Boundary-local residuals and improved spatial probes favor sampling. A consistent signed bias on flat/low-contrast interiors, especially if it persists after accounting for sampling, motivates a light/color-space check. A signed UV probe that consistently improves one direction or a displaced silhouette with a stable plate motivates an independent camera/grid-origin check. A single global face-shading factor cannot by itself explain a location-specific pattern on identical south-facing spruce under otherwise identical lighting. Keep biome, block/sky light, environment, graphics mode, time and actual filtering settings on the list of possible differences. If far left/right differ after accounting for UV phase, translate both camera and test block together by the same whole-block offset to keep relative geometry identical; if needed hold the world block fixed and mirror the camera laterally. These are follow-ups, not requested runs now. A mipmap/filter setting A/B would likewise change only one documented setting in a later session, not mid-sweep.

## Decision and fresh validation

Do not change production from these old images. The first candidate is a **single projected-pixel footprint sampler**, applied only to the supported face pipeline, with no changes to gain, camera, optimizer or ties. Consider it only if the new sweep shows the improvement on centered middle/far and both far flanks wherever nearest misses the regional target, without losing a passing near control. If the sweep contradicts it, retain the negative result and use the relevant discriminating control. If primary nearest already passes throughout, no correction is justified by this sweep.

Even a favorable diagnostic result is not acceptance. Freeze any candidate and its settings **before** a new session: fresh empty and oak, a near spruce control, isolated centered spruce at (0,81,−6) (new face depth 9), isolated far-center stone bricks (different material), plus fresh layered and hidden targets. Compare frozen nearest and candidate on the full regions, including silhouettes, with the same backgrounds, fits, zero ranking tolerance and ≤1 RGB8 error rule on every nonempty region and the oak interior. Require the independent exact optimal sets on the two boards and no regression on near spruce. No new claims about hidden cells. No adjustment after opening the fresh targets; another implementation change needs another holdout.

## Validation and archival replay

```sh
python3 apps/distance_probe/check.py "$ASSETS"
# Optional: extracted original private four-cell evidence, read-only.
python3 apps/distance_probe/history.py --assets "$ASSETS" --archive "$FOUR_CELL_EVIDENCE" --out "$RUN/archived-probes"
```

The focused test independently paints every texel of each cube into the image, checks masks, UV bins and decoded RGB, exact nearest-prediction fixtures, an oak-only fit, empty-frame drift, and all 46,080 baseline rows. Independently injected bilinear sampling, pixel-footprint filtering and a half-pixel U shift are distinguished on synthetic far spruce. A constant brightness perturbation and a translated silhouette have distinct signatures. Tampered input and output reuse are rejected. The retrospective command checks the original pre-audit manifest and the exact bytes it uses, then verifies predicted RGB against the sealed image. Only aggregate results and a graph are included here; the optional `--private-image FILE.png` exports actual pixel strips outside the public bundle. No new isolated real run or fresh validation has occurred yet.
