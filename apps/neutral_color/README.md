# What changes in RGB between a near and distant face?

This is a Java Edition 26.3 **measurement**, not a new recognition mode. A known gray or white concrete cube presents the same south face to the same camera at depths 3, 9 and 13 blocks. The [capture card](CAPTURE.md) resets the strip between exposures. The existing 13 candidate states, nearest control, experimental footprint sampler, oak calibration, appearance loss, optimizer and earlier assessments are unchanged. No neutral face is added to the candidate search and no estimated color transformation is applied to prediction.

## Why these two materials

We read the version-specific blockstate/model JSON and decoded the actual 16×16 RGBA tiles from [the 26.3 asset mirror, pinned by commit](https://github.com/misode/mcmeta/tree/79962f2b091fb6213b425b277a8725d737f3def8). Counts below refer to **source texels**, before oak calibration; all 256 texels of each tile are opaque. Channel min and max are reported separately.

| Candidate concrete | Distinct RGB | Min RGB | Max RGB | Mean RGB |
|---|---:|---|---|---|
| Black | 4 | 7, 9, 14 | 10, 12, 17 | 8.40, 10.40, 15.40 |
| **Gray (dark)** | **3** | **54, 57, 61** | **56, 59, 63** | **54.62, 57.62, 61.62** |
| Light gray | 3 | 124, 124, 114 | 126, 126, 116 | 125.03, 125.03, 115.03 |
| **White (light)** | **6** | **206, 211, 212** | **209, 214, 215** | **207.11, 213.08, 214.07** |

Gray avoids the black floor; white supplies much more contrast than light gray without reaching sensor code 255 in the source. Neither is perfectly neutral or constant. Each selected block uses a single unrotated variant inheriting `cube_all → cube → block`; the opaque south face has default full-tile UVs, no tint, no animation. [assets.json](assets.json) records every color and its count, model/decoded-RGBA digests, source Git blobs and the release metadata identity. Inputs must match these digests; use a local 26.3 client JAR or an unpacked root with `version.json` and `assets/`. Game assets are not redistributed.

## First seal the baseline

From the repository root with Python 3.10+, NumPy, Pillow and a C++20 compiler (the existing four-cell build):

```sh
sh apps/four_cell/build.sh
python apps/neutral_color/check.py /path/to/26.3.jar
python apps/neutral_color/probe.py --assets /path/to/26.3.jar --captures /path/to/f2 --out run/neutral-baseline
```

Record the **printed seal SHA-256** before examining explanations. Use a new output directory outside the inputs. Pass `--setup-deviation "details"` for a known camera/settings departure. Invalid PNGs or dimensions stop the run. A failed valid-image oak calibration is recorded and sealed without predictions. The seal covers originals (including optional settings notes), oak fit, protocol and camera identities in `baseline.json`, region statistics, RGB arrays, source texel IDs and masks. The protocol also checks the previous footprint freeze. Each exposure has its observed and predicted crop, a primary-mask overlay and a signed residual: level 128 = zero; each display channel is `clip(128 + 12 × [observed − predicted])`. `samples.npz` contains unamplified RGB and all masks; indices are local to the 96×96 crop (F2 origin x=272, y=192).

Only opening empty and oak determine the background and original three RGB gains (5,776 oak interiors). The neutral near shots measure proximity bias; they never change gains or any baseline prediction. Every baseline region reports observed/predicted means, signed residuals, MAE, signed extrema and exact pixels, separately by frame and RGB8 channel. The full face and outline are included even though they are inappropriate for identifying a uniform-color mechanism.

| Depth to south face | Full face | Primary (single texel) | Strict sensitivity | Plateau: gray / white |
|---:|---:|---:|---:|---:|
| 3 | 6,400 | 6,084 | 2,304 | 3,916 / 3,264 |
| 9 | 676 | 196 | 16 | 169 / 74 |
| 13 | 324 | 16 | 4 | 58 / 25 |

Masks depend only on the frozen geometry and asset, never on observed residuals. All three interior masks exclude the one-pixel silhouette ring. In texel units, the exact center on either axis is `(240 + (2i − 95)d)/30`, and the footprint extends `d/30` on each side. **Primary:** the whole positive-area footprint belongs to a single source texel (zero-area contact with its edge allowed). **Strict:** no edge contact; integer arithmetic gives at least 1/30 texel clearance. **Plateau sensitivity:** expand the footprint by 1/30 texel on every side, require all touched source texels to have identical RGB, even across UV bins. The far primary and strict regions are small; report counts, not pixel-as-independent confidence intervals.

Controls: compare opening and closing empty, full frame and crop; compare each late near-repeat with its earlier crop; compare each expected silhouette with the actual change from empty. For this contrasting deterministic setup, any crop drift, near-repeat change, missing/extra silhouette pixel, primary sample with a predicted or observed channel at 0/255, known setup change, or oak interior channel MAE >1 blocks explanation. Preserve the baseline and report **INCONCLUSIVE**; do not align, drop exceptions or adjust settings after seeing errors. Full-frame drift outside the crop is reported separately. Read the original settings note before interpreting a run: identical crops are not proof every graphics setting stayed fixed.

## Then compare explanations, without changing the renderer

```sh
python apps/neutral_color/explain.py --baseline run/neutral-baseline --seal PREVIOUSLY_RECORDED_SHA256 --out run/neutral-explanation
```

This separate command requires the recorded seal, checks every file, and refuses to overwrite output. It writes `explanation.json`. At each target pixel let X be the *observed near mean for its very same source texel and material* and Y its observed distant RGB. This removes near material bias and differences in which texels a distant mask samples. Only the original near exposures supply X; the repeats test stability. Absolute observed-minus-rendered RGB from stage one is always reported separately. Brightening produces positive signed residuals. All calculations are in **encoded screenshot RGB8**, not radiometric linear light.

For each depth (9, 13) and channel, use the material means of matched X and Y. Fit on gray and predict white, then reverse; give equal weight to each of the 12 held-out depth × channel × tone group means. Results include every transfer's parameters, predicted and observed RGB, signed errors, overall MAE and worst error. This tests transfer across tones **within one session**, not generalization to a fresh capture.

| Description | What must transfer from one material to the other |
|---|---|
| No distance change | Y = X |
| Additive offset | Y = X + a; same signed RGB offset for both tones at each depth |
| Multiplicative gain | Y = gX; same per-channel fractional change at each depth |
| Blend toward the measured plate | Y = X + α(B − X); B fixed to the opening empty frame's central 8×8 RGB mean (F2 x=316…323, y=236…243). One scalar α per depth across all three channels; least squares with 0 ≤ α9 ≤ α13 ≤ 1. The plate is a proxy, not a claimed atmospheric color. |

A description is **consistent** only if **every** held-out channel mean is within **1 RGB8 level**. This is a practical tolerance for encoded, quantized data, not a significance test. Report all compatible descriptions, including ties or none. If unchanged passes, depth effects are unresolved at that tolerance. Repeat the entire comparison on the strict and plateau regions. Disagreement with the primary mask makes attribution inconclusive; never select the mask with the most favorable result.

Separately test whether **any** common bounded target RGB plus two ordered scalar blend fractions can explain both tones and depths to the same tolerance. The solver eliminates the three color channels using interval inequalities in reciprocal blend fractions, including zero-blend cases. It reports feasibility and one example, **not** a held-out fit, a unique color or a fog measurement. Two tones cannot separate all physical mechanisms; e.g. blending toward black is a particular gain. Differences in illuminance at the distinct world positions, encoding, or a nonlinear or material-specific transformation remain possible. Neither a matching formula nor the sky's color establishes a Minecraft shader cause.

[Recorded synthetic checks](synthetic-checks.json) exercise an independent screen-space painter, an independent rational interior-mask construction, nonuniform-texel selection, planted offsets/gains/blends, failed controls and baseline tampering. They are not evidence about new Minecraft frames.

**Stopping rule.** Make no renderer change from this sweep. If an identifiable bias appears large enough to threaten recognition, preregister one candidate change and freeze it **before** a fresh session with a new material or position and a multi-cell target; compare absolute owner errors, score gaps to incorrect scenes, optimal scenes and ties against unchanged footprint. Otherwise keep the residual as a measured limitation and move on to a modest recognizable structure. Historic nearest/footprint and four-cell evaluations retain their original verdicts.
