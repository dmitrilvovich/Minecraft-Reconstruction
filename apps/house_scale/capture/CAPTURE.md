# Frozen future Java 26.3 house capture

**Proposal only. This milestone has no genuine house screenshot.** The question is whether a forest of alternatives containing the generating house fits the eligible surfaces. A unique interior, roof, or entrance is not an acceptance condition. No part of a genuine capture is used for choosing cameras, block candidates, masks, gains for another orientation, thresholds or search budgets.

Use the verified vanilla Java 26.3 default resources and the same stable, unobstructed exterior test world, brightness, lighting/graphics, mipmaps/filter, render distance and backend as the preceding oblique trial. Original 640×480 F2 images, first person standing Creative flight, vertical FOV 90°, FOV effects 0%, no HUD/debug, shaders, mods, zoom, motion or edited images. Record actual settings and any known departures. Clear weather, same daylight, disposal-safe test volume. Positions below are **feet**; verify `/data get entity @s Pos`. Keep the explicit decimals, especially `4.0`. Keep the camera still within each pose.

Before each empty or isolated oak, clear using `/fill -2 80 -2 2 85 2 minecraft:air`. Oak placement is `/setblock 0 81 0 minecraft:oak_planks`. Set clear weather once, use `/time set noon` after construction/clearing, close chat, wait for lighting to settle, then F2. Preserve original file bytes; record filenames in the following order.

| Pose | Exact teleport | Frames |
|---|---|---|
| South oak control | `/tp @s 0.5 79.88 4.0 180 0` | empty_south.png, oak_south.png |
| East oak control | `/tp @s 4.0 79.88 0.5 90 0` | empty_east.png, oak_east.png |
| Down oak control | `/tp @s 0.5 76.38 0.5 180 -90` | empty_down.png, oak_down.png |
| House, eye (8.5,86.5,12.5) | `/tp @s 8.5 84.88 12.5 146 15` | empty_house.png; house.png; house_repeat.png; empty_end.png |

For empty_house clear the volume. For house use [the exact placement list](place-house.mcfunction), which clears then places 98 occupied blocks; use as a function or prepend a slash to each executable line in chat. For the repeat, leave the house and camera untouched, reset noon, wait and capture. Then clear, reset noon, wait and take empty_end. The operator knows the blocks; the blind solver receives only [the 150-cell board](board.json), background, target and measured directional gains. All 13 states start legal everywhere. No placements, score after seeing truth, or wall-to-house restrictions enter the optimizer.

**Controls and mask.** Only fresh measured south/east/down oak gains may enter the paired inference. No synthetic gains; no transfer to north/west/up. Every calibration must have exactly 6,400 changed pixels in x=280…359, y=200…279 and ≤1 mean absolute RGB8 error **per channel** in its 5,776-pixel interior. Opening/closing empty frames and the two unchanged targets must agree exactly in decoded RGB. Strict PNG decoding and freeze/source checks apply. Failed controls or a declared profile departure are retained as INVALID SETUP. A different lighting setting, cropped photo or mismatched calibration does not entitle a rerender with a fitted correction.

The frozen three-direction conservative mask scores 297,884/307,200 centers. A ray is excluded if **any** candidate's legal box may expose an uncalibrated normal or an ambiguous/grazing intersection, even if the generating scene visually shows a south face or an opening there. Up is especially consequential at this elevated camera. North/west/up remain unvalidated on genuine images. Any proposal to add those normals needs a separate prospective experiment; this protocol never counts them. Frozen 13-state first-hit score: integer twice-Huber RGB8, threshold 8, coherent variant per cell.

**Run once per sampler.** Use the commit containing this card and its source manifest, a clean output tree, pinned 26.3 assets, C++20, Python with assertions enabled, NumPy/SciPy and Pillow. Set `BLIND`, `RAW`, `ASSETS`, `SEAL` (a new file outside BLIND) and `AUDIT` (a new separate directory). Preserve terminal logs/timings under BLIND. Both methods get 30,000 search node entries or 90 elapsed search seconds, checked at node boundaries with preparation and audit reported separately. Do not pass reduced domains.

```sh
sh apps/house_scale/build.sh
python3 apps/house_scale/capture.py prepare --assets "$ASSETS" --raw "$RAW" --out "$BLIND"
for mode in footprint nearest; do
  /usr/bin/time -p -o "$BLIND/$mode.time" python3 apps/house_scale/solve.py \
    --assets "$ASSETS" --input "$BLIND/input" --method "$mode" --out "$BLIND/$mode" \
    --nodes 30000 --seconds 90 > "$BLIND/$mode.log" 2>&1 || exit 1
done
python3 apps/house_scale/seal.py "$BLIND" "$SEAL"
```

Record the printed SHA-256 **before** invoking truth or examining scores against placement records. Keep all originals, control diagnostics, board and gains, search traces, complete symbolic sets or frontier, witnesses, masks, owner indices and timings. Do not claim a full 13^150 ranking. Audit with `python3 apps/house_scale/capture.py grade --assets "$ASSETS" --blind "$BLIND" --manifest "$SEAL" --sha256 "$RECORDED_SHA" --out "$AUDIT"`. The checker independently refits controls, projects texels, verifies state sets and measurements, and rechecks the seal.

**Predeclared verdicts per sampler.** Integrity mismatch stops grading. Budget exhaustion is UNRESOLVED, with its witnessed upper bound and frontier; never infeasible or uniquely reconstructed. For a complete independently checked result, PASS requires the generating state world to be in the optimal set, zero foreground-vs-empty silhouette disagreements on scored pixels, and RGB MAE ≤1 separately on background and every nonempty generating cell × world-face region. PARTIAL means truth is optimal but appearance/silhouette fails; FAIL means a certified optimum excludes truth. Report signed observed-minus-predicted channels, the optimal count/boxes and each cell's supported states. Ambiguity, including a blocked entrance if supported, is a valid result. Report negative results without changing the renderer or optimizer in response to these images.
