# Doorway · proposed Part 2 capture card (frozen in synthetic Part 1)

**Preparation only. No real doorway frame has been used to choose the camera, scoring mask, search settings or thresholds.** This card describes a future fresh session after review. Preserve failures and raw files. No image from an earlier Minecraft trial substitutes for a doorway frame.

**Fixed profile.** Vanilla Minecraft Java Edition 26.3, default vanilla textures, no shaders/mods, first person standing in Creative flight, 640×480 game viewport, vertical FOV 90°, FOV effects 0%, HUD/debug hidden (F1). Use the same disposable Creative test world and lighting/graphics profile as the previous vanilla tests; retain the actual brightness, clouds, smooth lighting, mipmap/filtering, render distance and backend. Record these or “unknown” in `settings.txt`. Do not change a setting solely to improve a result. Keep unrelated objects/particles out of the sightline. The background plate measures the exterior. The small cubes can float; no base or backing wall is part of the test.

Fixed commands once:

```mcfunction
/weather clear
/time set noon
/tp @s 0.5 79.88 4.0 180 0
```

Eye = (0.5,81.5,4.0); standing yaw 180°, pitch 0°. Camera, window and mouse stay still. Before **each** of the five rows, clear the volume with `/fill -1 80 -3 1 82 0 minecraft:air`. Run the listed placement commands, then `/time set noon`. Close chat, allow lighting/transitions to settle, press F2 with HUD hidden. Save the original under the indicated filename; no cropping, resizing or editing.

| Order | File | Placement after clearing |
|---:|---|---|
| 1 | `empty.png` | None |
| 2 | `oak.png` | `/setblock 0 81 0 minecraft:oak_planks` |
| 3 | `open.png` | Build the three front sections below; then `/setblock 0 82 -3 minecraft:oak_planks` |
| 4 | `blocked.png` | Rebuild the same three front sections; then `/setblock 0 81 0 minecraft:stone` and `/setblock 0 82 -3 minecraft:stone_brick_slab[type=top,waterlogged=false]` |
| 5 | `empty_end.png` | None; independent final background control |

The three front-section commands, one per chat entry:

```mcfunction
/fill -1 80 0 -1 81 0 minecraft:oak_planks
/fill 1 80 0 1 81 0 minecraft:oak_planks
/fill -1 82 0 1 82 0 minecraft:stone_bricks
```

**Blind inference.** Nine front cells at z=0 in screen order: A/B/C at y=82, D/E/F at y=81, G/H/I at y=80; each row has x=−1,0,+1. Rear J = (0,82,−3). Every one of the ten cells always starts with all 13 legal states, including air. The commands above and the expected answers below are for the builder and post-seal auditor only.

**Fixed scoring support.** The known camera projects the front surface to x=200…439 and y=120…359. Outside the 256×256 working rectangle all states predict the background and any error there still counts. From 307,200 pixels, 15,754 are omitted because *some* legal state can expose an unsupported non-south face or tangency; 291,446 are scored with unit weight, independent of image/truth. No further silhouette erosion, ownership-edge exclusions or color correction. Gray stripes in the diagnostics mean no prediction. Show the complete originals and report omitted coverage alongside scored errors. No claim about renderer fidelity on omitted pixels.

**Calibration, freeze, audit.** Use `paired.py` and `audit.py` as documented in [README.md](README.md). Only the opening empty plate and center oak fit the renderer; the oak fit is reused for both methods and targets. If a setup deviation is already known, record it via `--setup-deviation` at prediction time. Seal originals, fit, both methods' complete optimal sets, witnesses, traces, timings, masks and images **before** checking the generating scenes. The coverage proof plus local exhaustive oracle recovers the full optimal set and exact gap without ranking 137.9 billion assignments. No tuning, reranking or new method is admitted in Part 2.

**Predeclared tests, separately per sampler and target:**

- Integrity: independently match geometry guard, witness cost/RGB/ownership/depth, best cost, all optimal scenes/marginals, every visited bound and strict prune, full domain coverage. Mismatch = stop/report integrity failure.
- Setup: strict original dimensions/format; opening and closing background must agree across the full frame; the original 5,776-pixel oak fit must have MAE ≤1 separately per RGB channel, and oak's changed-from-empty silhouette must match its projected 80×80 rectangle. Known setting/camera departure or failed control = INVALID SETUP, no alignment/refit. Calibration rejection may stop prediction; retain originals/error.
- Open: A/B/C = stone bricks cubes; D/F/G/I = oak cubes; E/H = air. J = oak full cube **or** oak bottom slab. Expect exactly these two complete worlds. Scored owners in A…J order: 5,100 / 3,890 / 5,100 / 5,090 / 0 / 5,090 / 5,100 / 0 / 5,100 / 400; background 256,576.
- Blocked: same front except E = stone cube. J is fully hidden: every legal state is allowed, for exactly 13 complete worlds. Scored owner counts change only at E (3,486), J (0) and background (253,490). Do not claim to identify the actual hidden block.
- Appearance: on the fixed scoring mask, changed-from-empty must have zero silhouette disagreements; mean absolute RGB8 error (sum over three channels divided by 3×pixels) ≤1 **separately on each nonempty truth-owner region including background**. Include all supported edges. Report raw integer cost and gap to the best complete scene outside the exact optimum set. An optimal fit need not be an accurate image.
- PASS = generating truth optimal, exact expected alternative set, and all applicable silhouette/appearance criteria pass. PARTIAL = truth optimal but a distinction or appearance criterion fails. FAIL = truth not optimal. These do not change older results. The synthetic contradictory-texture fixture is not a Part 2 capture.
