# Four directions on the complete house: frozen Part 2 capture card

**Prospective Java 26.3 experiment.** Photograph the same 5 × 5 × 6 house twice from the published elevated camera, changing only the two entrance cells. A is open; B fills both with full stone bricks. The objective is to test what one image identifies, including the entrance, three windows and stepped roof. The earlier three-direction house and four-direction gate results keep their original verdicts.

## What to capture

Save **14 required original F2 PNGs**, plus **one recommended roof-control PNG**. Use newly taken, unedited files from the Minecraft screenshots folder. Rename files without opening and re-saving them. Use one ZIP, with the role names below at its root. No subfolder, desktop captures, crops, WebP conversions or preview downloads. Optional plain-text `settings.txt`: record the session, release/resource pack, video settings, resolution, and whether any command or setting differed. Declare any known departure before running the evaluator.

Use the same stable outdoor vanilla default-resource profile: 640 × 480 game viewport, first person, standing Creative flight, vertical FOV 90°, FOV effects 0%, F1 (no HUD/crosshair/debug), no shaders, mods, motion, crouch or zoom. Keep graphics, brightness, smooth lighting, mipmap/filter, render distance and backend unchanged throughout. Use a disposable, unobstructed plot and no other nearby blocks, mobs or particles that change the frames. Set `/weather clear`. **Before every F2**, including repeats, use `/time set noon`, close chat, let motion and lighting settle, and keep still. Repeats are separate F2 exposures, not copies.

Every teleport below specifies **feet**. After each teleport verify both `/data get entity @s Pos` and `/data get entity @s Rotation`. A standing eye is 1.62 above the listed feet. Yaw +180 and −180 are equivalent. Enter the decimals exactly: integer X/Z coordinates in a teleport can center a player half a block away.

| Direction photographed | Exact teleport | Expected eye | Empty, then oak |
|---|---|---|---|
| South | `/tp @s 0.5 79.88 4.0 180.0 0.0` | (0.5, 81.5, 4.0) | `empty_south.png`, `oak_south.png` |
| East | `/tp @s 4.0 79.88 0.5 90.0 0.0` | (4.0, 81.5, 0.5) | `empty_east.png`, `oak_east.png` |
| Down (look up) | `/tp @s 0.5 76.38 0.5 180.0 -90.0` | (0.5, 78.0, 0.5) | `empty_down.png`, `oak_down.png` |
| Up (look down) | `/tp @s 0.5 83.38 0.5 180.0 90.0` | (0.5, 85.0, 0.5) | `empty_up.png`, `oak_up.png` |

For **each** row: clear the volume with `/fill -2 80 -2 2 85 2 minecraft:air`. Capture the empty. Then `/setblock 0 81 0 minecraft:oak_planks` and capture oak without moving. Check that the oak face covers the same centered 80 × 80 square in every direction; stop if the pose is wrong. Only these eight control images can determine the four gains.

Now teleport **once**: `/tp @s 8.5 84.88 12.5 146.0 15.0`. Verify feet **(8.5, 84.88, 12.5)**, eye **(8.5, 86.5, 12.5)**, yaw **146°**, pitch **+15°**. Keep this pose through the remaining frames, including construction and demolition. This is exactly the earlier house camera.

| Step | Capture | Commands before resetting noon and taking F2 |
|---|---|---|
| 1 | `empty_house.png` | Clear: `/fill -2 80 -2 2 85 2 minecraft:air`. |
| 2 | `a.png` | Build the open house, using the 19 commands below. |
| 3 | `a_repeat.png` | Leave all blocks and camera untouched. |
| 4 | `b.png` | Only `/fill 0 81 2 0 82 2 minecraft:stone_bricks`. |
| 5 | `b_repeat.png` | Leave all blocks and camera untouched. |
| 6 (recommended) | `roof_control.png` | Clear the whole volume. Then `/setblock 1 84 2 minecraft:spruce_planks` and `/setblock 2 84 2 minecraft:spruce_slab[type=bottom,waterlogged=false]`. |
| 7 | `empty_end.png` | Clear the whole volume again with `/fill -2 80 -2 2 85 2 minecraft:air`. |

Open house, one command per chat line. These expand to the original 98 occupied cells. Existing function users can also use [open](open.mcfunction), [fill entrance](fill-entrance.mcfunction) and [roof control](roof-control.mcfunction).

```mcfunction
/fill -2 80 -2 2 85 2 minecraft:air
/fill -2 80 -2 2 80 2 minecraft:stone_bricks
/fill -2 81 -2 2 83 -2 minecraft:oak_planks
/fill -2 81 2 2 83 2 minecraft:oak_planks
/fill -2 81 -1 -2 83 1 minecraft:oak_planks
/fill 2 81 -1 2 83 1 minecraft:oak_planks
/fill -2 81 -2 -2 83 -2 minecraft:spruce_planks
/fill -2 81 2 -2 83 2 minecraft:spruce_planks
/fill 2 81 -2 2 83 -2 minecraft:spruce_planks
/fill 2 81 2 2 83 2 minecraft:spruce_planks
/fill 0 81 2 0 82 2 minecraft:air
/setblock 0 83 2 minecraft:stone_bricks
/setblock 0 82 -2 minecraft:air
/setblock -2 82 0 minecraft:air
/setblock 2 82 0 minecraft:air
/fill -2 84 -2 -2 84 2 minecraft:spruce_slab[type=bottom,waterlogged=false]
/fill 2 84 -2 2 84 2 minecraft:spruce_slab[type=bottom,waterlogged=false]
/fill -1 84 -2 1 84 2 minecraft:spruce_planks
/fill 0 85 -2 0 85 2 minecraft:spruce_slab[type=bottom,waterlogged=false]
```

## What is frozen

- **Intake:** exact required names; optional roof image and settings file only. Validate ZIP CRCs and PNG signature/chunks/CRCs, noninterlaced 640 × 480 RGB8/opaque RGBA8, complete decode and no trailing bytes. Hash archive and original members. Encoding checks do not authenticate F2 provenance; retain the operator's originals. Opening/closing backgrounds, A and its repeat, B and its repeat must each agree exactly in decoded RGB. A declared profile departure, missing mandatory file, invalid PNG or failed calibration/repeat = **INVALID SETUP**, before inference. If omitted, the roof control is NOT CAPTURED; if present its format is checked on intake, its colors only after sealing.
- **Calibrate independently** on the four isolated oak faces. Each silhouette must equal x = 280…359, y = 200…279 (6,400 changed pixels). Fit RGB gains through the origin independently by least squares on x = 282…357, y = 202…277 (5,776 pixels); require each gain in (0,3), MAE ≤1 in each channel and lower squared error than the plate, using the locked fitter. Same south/east/down gains for both masks; only the four-direction mask gets the measured up gain. No synthetic fallback, fog, exposure transfer, or material correction. North and west are unsupported.
- **Identical board and score:** [camera and 150 unlabeled candidate positions](../house_scale/capture/board.json), all 13 block states at every cell, including air. Coordinates are X/Z = −2…2, Y = 80…85. First hit on each eligible center; one coherent texture/model variant per cell; integer twice-Huber RGB8 channel loss with delta 8, summed over retained centers including background. The legal material families are oak, spruce, stone and stone bricks (each full cube, bottom slab, top slab). No structural prior. The two samplers run separately.
- **Candidate-only masks** are computed over all legal geometries without any observations. Exclude any center that could expose an unsupported normal or ambiguous edge/horizon even if the actual house would present an easier face there. Outside the enclosed working rectangle the plate is scored. [Three](masks/three.png) scores 297,884, byte-equivalent in eligibility to the original house; [four](masks/four.png) scores 307,200 for this board and pose. The 9,316 added centers are not all up or even foreground. Row-major Boolean digests and all parameters: [protocol.json](protocol.json), [source freeze](freeze.json). The 569 predicted spruce roof-top pixels and 490 changed entrance first hits are geometry hypotheses, not real appearance or identification results.
- **Independent targets:** each search sees only its single target, plate, fixed candidate board and control-derived gains. No mate, target difference, repeat, roof control, known occupancy or previous witness enters its score, seed or pruning. One unrestricted solve of 13¹⁵⁰ legal state worlds per target/mask/sampler. Then nine separate lower/upper entrance-class solves: A = air, B = full stone bricks, X = all other 11 states. This partitions all 169 entrance pairs. All other 148 cells and all coherent variants reoptimize every time. **30,000 node entries or 90 elapsed search seconds per call**, checked at the original node boundaries; no pooling time, reruns, warm starts, extensions or narrowed domains. Eight unrestricted + 72 conditional searches. One BLAS/OMP thread. Preparation and verification are timed separately.
- **Freeze before auditing.** Keep exact original bytes and a new output tree; record code, assets, binary hashes and timings. Seal both masks, gains, diagnostics, witnesses/variants, global and conditional optima/boxes or unresolved frontiers, traces and times. Record the blind SHA-256 and external command runtime **outside** the tree before reading placements or running the audit. Publish a dated or Git-committed receipt before grading the genuine submission. An independent polygon renderer verifies masks, gains, predictions, integer scores and variants. The checker proves strict lower-bound exclusions, disjoint branches, universal uniform-box scores and exact volume accounting, including the frontier on exhaustion. It also checks equality of the unrestricted optimal set and the union of all tying class-optimal sets. A seal, source or proof mismatch stops grading. A missing certificate is **UNRESOLVED** for the affected combined result: report bounds, feasible witnesses/frontier and any independently completed components; do not infer a margin or uniqueness from unfinished searches.

## Outcomes, fixed before collecting house images

1. **Structural outcome (each target × sampler × mask).** Report generating-world membership and the *complete* symbolic optimum, exact counts, per-cell support and unique/partial/unrestricted totals. An exact entrance requires both unrestricted supports to equal the correct singleton (A: air/air, B: full bricks/full bricks) and the best of the eight wrong class minima minus the correct class minimum to be ≥1 integer loss unit. Publish all nine optima/sets, best wrong witnesses, occupancy-only margin, and opposite *fixed*-scene score separately. Recognition passes if membership and the exact entrance both pass. Report the named north (0,82,−2), west (−2,82,0) and east (2,82,0) window supports, every occupied roof and roof-air site in Y=84…85, and which became or ceased to be uniquely correct. A window is identified only if every optimal world has air there. A zero-hit air cell is not automatically hidden: report whether even a full cube could own any scored ray with the generating neighbors fixed. Tie counts retain all correlations, not just products of marginals. Report exact intersections and differences of the complete sets across masks, samplers and targets. Windows, roof and hidden interiors are measured outcomes, not priors or extra overall pass conditions.
2. **Appearance outcome.** On **retained** centers, and independently on **newly admitted** centers for four directions, compare observations to the generating scene rendered with its coherent score-minimizing variants. Within each subset, require MAE **≤1 RGB8 averaged over RGB samples in each individual nonempty cell × world face**, and separately background if present. Require zero silhouette mismatches against the observed empty plate. Four-direction added evidence must include a spruce roof-up sample. Report exact sample counts, signed mean observed-minus-predicted RGB, absolute errors, failing regions and roof-top detail. Empty regions are unmeasured, never passes. No pooling across cells, faces or retained/added centers can erase a failure. The optional eave uses the same camera, masks, gains, two samplers and regional/silhouette checks; assess the two spruce top shapes individually. If both tops are not exposed on the newly admitted centers, record NOT EXPOSED rather than an appearance pass for the transfer control. Its result is **secondary** and never fits a correction, changes the house verdict, or gates a valid recognition measurement.

**Overall for this new entrance experiment** (same joint rubric as the gate): FAIL if a certified optimum excludes the generator; PARTIAL if the generator is optimal but the entrance or applicable appearance/silhouette check fails; PASS only if all pass. Also report the original house membership-plus-appearance grade separately (it did not require entrance identification). No historic run is regraded. Publish any mixed outcomes. Claim improved entrance identification for a sampler only if both generating targets are optimal under both masks, both four-direction entrances are exact and neither baseline entrance is exact. Report added-appearance success on both targets separately; a joint success requires both outcomes. A positive entrance margin must never be described as proof of accurate roof shading.

## Running the genuine evaluation later

Use a clean checkout of the commit containing this card, Python with assertions enabled, NumPy, SciPy, Pillow, C++20, and the pinned vanilla Java 26.3 client JAR or locked assets. The proof checker is separate from the unchanged house solver. From the repository root, choose new paths for the originals ZIP, blinded output, external manifest, command time, receipt and audit.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sh apps/house_opening/build.sh
/usr/bin/time -p -o "$NEW_TIME" python3 apps/house_opening/predict.py \
  --assets "$ASSETS" --raw "$ORIGINAL_ZIP" --out "$NEW_BLIND" --seal "$NEW_MANIFEST" > "$NEW_RECEIPT"
# If a setup departure is known, supply --deviation "..." to predict.py.
# Preserve the printed SHA-256, original ZIP identity, commit and command time before the audit.
python3 apps/house_opening/grade.py --assets "$ASSETS" --blind "$NEW_BLIND" \
  --manifest "$NEW_MANIFEST" --sha256 "$(cat "$NEW_RECEIPT")" --out "$NEW_AUDIT"
```

For the independent synthetic rehearsal instead, see the [Part 1 report and reproduction command](README.md). Do not substitute rehearsal PNGs or gains in a genuine evaluation.
