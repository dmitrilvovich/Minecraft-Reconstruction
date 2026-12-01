# Part 2 preregistration: does seeing the top distinguish the entrance?

Prospective Minecraft Java 26.3 experiment. **No genuine screenshot is needed for Part 1.** Use a new session and fresh controls after review. The 150-cell house is not a target. This 3-wide, 3-high gate has two oak jambs, a spruce lintel and projecting slab eaves. A stone block one cell behind the entrance makes some rays see another material through the opening. Only the positions in the [board](board.json) are candidates: the whole 3 × 3 × 2 gate volume and that rear cell. Air, four full cubes and eight slab states are legal at **all 19 cells**, including both entrance cells. The build below describes what to photograph, not a constraint given to the solver.

## Capture 14 original PNGs

Use the same stable outdoor vanilla Java 26.3 default-resource profile as the preceding genuine tests. Use a disposable clear area, 640 × 480 game viewport, first-person standing Creative flight, vertical FOV 90°, FOV effects 0%, HUD/debug hidden (F1), no shaders, mods, bobbing in motion, crouching or zoom. Keep graphics, brightness, mipmap/filtering, smooth lighting, render distance and backend fixed; record actual settings or “unknown” in optional `settings.txt`. Do not change a setting to improve a target. Retain the in-game screenshots from the screenshots folder, not chat previews or desktop captures.

Run `/weather clear` once. Before **each** exposure run `/time set noon`, close chat, wait for lighting to settle, then press **F2**. Do not move the camera within a pose. On each change of pose, enter the teleport exactly as written, then verify **feet** with `/data get entity @s Pos` and yaw/pitch with `/data get entity @s Rotation`. Yaw +180 and −180 are equivalent. The standing eye is 1.62 above the stated feet. Keep the decimals, including `4.0`, to avoid integer-coordinate centering. With top calibration, pitch **+90** looks down and photographs the block's **up-facing** surface.

| Pair | Teleport (feet x y z, yaw pitch) | Expected eye | Save in order |
|---|---|---|---|
| South | `/tp @s 0.5 79.88 4.0 180.0 0.0` | (0.5,81.5,4.0) | `empty_south.png`, `oak_south.png` |
| East | `/tp @s 4.0 79.88 0.5 90.0 0.0` | (4.0,81.5,0.5) | `empty_east.png`, `oak_east.png` |
| Down | `/tp @s 0.5 76.38 0.5 180.0 -90.0` | (0.5,78.0,0.5) | `empty_down.png`, `oak_down.png` |
| Up | `/tp @s 0.5 83.38 0.5 180.0 90.0` | (0.5,85.0,0.5) | `empty_up.png`, `oak_up.png` |

For each row first run `/fill -1 81 -1 1 83 1 minecraft:air` and capture the empty frame. Then place exactly `/setblock 0 81 0 minecraft:oak_planks` and capture the oak frame. Keep the camera steady and reset noon for both. No other direction or image is used to fit the up gain.

For the last six frames, teleport **once** with `/tp @s 2.5 84.88 7.5 164.0 31.0`. Verify feet (2.5,84.88,7.5), eye (2.5,86.5,7.5), yaw 164°, pitch +31°. Keep this exact pose even while building. Reset noon, close chat and wait before each F2:

1. Clear with `/fill -1 81 -1 1 83 1 minecraft:air`. Capture **empty_view.png**.
2. Build the open gate using these nine commands (also [open.mcfunction](open.mcfunction)). Capture **a.png**.
3. Leave all blocks untouched. Capture **a_repeat.png** independently.
4. Add the two bricks using the commands below ([close.mcfunction](close.mcfunction)); leave all other blocks in place. Capture **b.png**.
5. Leave all blocks untouched. Capture **b_repeat.png** independently.
6. Clear again with `/fill -1 81 -1 1 83 1 minecraft:air`. Capture **empty_end.png**.

Open gate, one line per chat command:

```mcfunction
/fill -1 81 -1 1 83 1 minecraft:air
/fill -1 81 0 -1 82 0 minecraft:oak_planks
/fill 1 81 0 1 82 0 minecraft:oak_planks
/setblock -1 83 0 minecraft:spruce_slab[type=bottom,waterlogged=false]
/setblock 0 83 0 minecraft:spruce_planks
/setblock 1 83 0 minecraft:spruce_slab[type=bottom,waterlogged=false]
/setblock -1 83 1 minecraft:spruce_slab[type=bottom,waterlogged=false]
/setblock 1 83 1 minecraft:spruce_slab[type=bottom,waterlogged=false]
/setblock 0 81 -1 minecraft:stone
```

Fill only the two entrance cells:

```mcfunction
/setblock 0 81 0 minecraft:stone_bricks
/setblock 0 82 0 minecraft:stone_bricks
```

Rename the originals to these 14 role names without re-saving. Put them at the root of a ZIP (no subfolder, no WebP conversion), optionally with `settings.txt`. Record any known profile departure before inference and pass it with `--deviation`; invalid setup is retained, not corrected using the targets.

## Frozen inputs and scoring

- **Intake:** strict opaque RGB8/RGBA8, noninterlaced 640 × 480, valid PNG signature and CRCs. The two empty view frames and each target/repeat must independently agree in decoded RGB, pixel for pixel. Repeats never enter the objective. The four fresh controls must each differ from their empty in exactly the 80 × 80 rectangle x=280…359, y=200…279. Fit a gain per RGB channel by least squares through the origin on the 76 × 76 interior x=282…357, y=202…277. Require gain in (0,3), per-channel MAE ≤1, and improvement over the plate by the existing squared-error check. A missing/bad up pair invalidates the paired experiment; there is no borrowed or synthetic fallback.
- **Baseline = south/east/down, extended = those identical gains plus measured up.** No north/west. Use one known camera, the unmodified pinned Java 26.3 models, coherent variants, first-hit and integer twice-Huber RGB8 with threshold 8. Two samplers per target per mask; each receives only its own target, the empty plate, board and control-derived gains.
- **Mask:** include all frame centers outside the enclosed working rectangle. Inside, exclude a center for all assignments if any legal shape may expose an unsupported face, graze an edge/tie or cross the projection horizon. No target or generating state determines eligibility. Fixed [three](masks/three.png) = 297,645, [four](masks/four.png) = 307,200; added = 9,555. A full eligible mask is specific to this camera and board. The [card](protocol.json) pins row-major Boolean mask digests.
- **Search:** initial domain 8191 at every cell, 13¹⁹ worlds. First run unrestricted, retaining exact boxes or the frontier. Separately partition the lower and upper entrance into nine ordered pairs of classes A = air, B = full stone bricks, X = any of the other 11 legal states. Reoptimize **all other cells and coherent variants** for every class, including one-cell plugs and slabs. Use the unchanged house solver with 30,000 node entries or 90 search seconds **per call**, one call for each declared domain. These diagnostic subdomains cover the entire board, do not constrain the unrestricted inference and use neither target label nor truth. Include root bounds, incumbent, traces, boxes, counts and timings. Preserve ties.
- **Seal before audit:** use new output paths, the commit containing this card, assertions enabled, pinned assets, C++20, Python/NumPy/SciPy/Pillow, one OpenBLAS/OMP thread. Record the printed blind SHA-256 outside the output tree before invoking the truth audit. No placement or inter-target difference is used to infer a scene. The audit refits controls, rebuilds a separate pixel/geometry/variant scorer, and checks every completed global and class proof. A seal/source/proof mismatch stops grading; a failed intake/control is INVALID SETUP. An exhausted required search is UNRESOLVED (no invented margin, no uniqueness claim).

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sh apps/house_scale/build.sh
python3 apps/up_opening/blind.py --assets "$ASSETS" --raw "$ORIGINAL_ZIP" \
  --out "$NEW_BLIND" --seal "$NEW_MANIFEST"
# Record the printed digest before opening any truth comparison.
python3 apps/up_opening/audit.py --assets "$ASSETS" --blind "$NEW_BLIND" \
  --manifest "$NEW_MANIFEST" --sha256 "$RECORDED_SHA256" --out "$NEW_AUDIT"
```

## Two separate primary outcomes (per sampler)

1. **Appearance on added pixels.** On each target, score observed minus independently rendered generating RGB (one coherent best variant per cell). Require ≥1 newly admitted spruce roof-top hit, zero foreground-versus-empty silhouette disagreements, and mean absolute RGB8 error ≤1 separately for background (if present) and **every nonempty generating cell × world face on added centers**. Report signed RGB and counts for all; tiny regions remain in the test. Report the same metrics separately on retained centers, including background. Never average the full sky into a foreground pass.
2. **Entrance identification.** On A require that all unrestricted optimizers have (air,air); on B require (full stone bricks,full stone bricks). For each target require the best of the other eight entrance-class scores minus the minimum for the correct class to be ≥1 integer loss unit. A tie, or merely different rendered pixels, does not establish identification. Report all nine minima, exact alternative boxes, occupancy-only gap (air/nonair regardless of material), and the cost of the opposite *fixed* generating scene as a separate comparison. Other cells may remain hidden. Claim **improved identification from adding up** only if the generating scenes are optimal under both masks, both four-direction targets pass this entrance endpoint, and neither three-direction target passes it. Report both masks even if predictions contradict the synthetic rehearsal.

**Overall per mask/method/target:** FAIL if the independent certificate excludes the generator; PARTIAL if truth is optimal but an entrance or applicable appearance/silhouette test fails; PASS if truth is optimal, the entrance is exact and all applicable appearance/silhouette tests pass (retained for three, retained and added for four). Preserve INVALID SETUP, integrity stops and UNRESOLVED separately. Report the appearance and recognition endpoints even if they disagree. The pair supports adopting up for this task only if additional appearance passes on both targets and the improvement criterion passes. No real result is known yet. Do not change profile, camera, board, scores, gains, thresholds or budgets after seeing genuine targets; do not regrade the previous house.
