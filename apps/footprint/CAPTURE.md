# Seven fresh F2 frames · Java Edition 26.3 · sampler comparison

Take all seven in **one new session**, after the sampler freeze. Files from the diagnostic sweep or the first four-cell trial are not substitutes. Empty and oak are the only calibration inputs. The two methods use the same original screenshots, near-oak fit and unit-weight 96×96 crop. Only texture sampling changes.

1. Open the **same disposable vanilla Creative test world**, with cheats and the same profile and open sightline as before. Default vanilla textures; no shaders, flat-color pack or mods. Use a **640×480 game viewport**, first person, standing in Creative flight (not crouching, sprinting or swimming), **vertical FOV 90**, FOV Effects 0%, HUD/debug hidden (F1). Keep the last session's actual brightness, backend, graphics mode, filtering, mipmaps, smooth lighting and render distance. The original profile requested clouds off, mipmaps 0, nearest filtering and smooth lighting off where available. Don't silently change a previously unknown option. Record actual settings or “unknown”.
2. In chat run, once, in order:

   ```mcfunction
   /weather clear
   /time set noon
   /tp @s 0.5 79.88 4.0 180 0
   ```

   The standing eye is (0.5,81.5,4.0), yaw 180°, pitch 0°. Do not walk, move the mouse, resize the window or change camera/FOV between shots.
3. **Before each row including the last**, run `/fill -1 81 -10 1 81 0 minecraft:air` to clear this test strip. Run each placement listed in the row in order, then `/time set noon`. Close chat, wait for lighting and transitions to settle with the HUD hidden, press **F2 once**, and save the original under the indicated name. An “already empty” message on the first clear is fine in an otherwise empty strip.

| # | Original filename | Commands after clearing (one per chat entry) |
|---|---|---|
| 1 | `empty.png` | None. |
| 2 | `oak.png` | `/setblock 0 81 0 minecraft:oak_planks` |
| 3 | `near.png` | `/setblock 0 81 0 minecraft:spruce_planks` |
| 4 | `depth9.png` | `/setblock 0 81 -6 minecraft:spruce_planks` |
| 5 | `far_bricks.png` | `/setblock 0 81 -10 minecraft:stone_bricks` |
| 6 | `layered.png` | `/setblock -1 81 -10 minecraft:oak_planks`<br>`/setblock 1 81 -10 minecraft:spruce_planks`<br>`/setblock 0 81 -4 minecraft:stone_brick_slab[type=bottom,waterlogged=false]`<br>`/setblock 0 81 0 minecraft:spruce_slab[type=top,waterlogged=false]` |
| 7 | `hidden.png` | `/setblock -1 81 -10 minecraft:oak_planks`<br>`/setblock 1 81 -10 minecraft:spruce_planks`<br>`/setblock 0 81 -4 minecraft:stone_brick_slab[type=bottom,waterlogged=false]`<br>`/setblock 0 81 0 minecraft:spruce_planks` |

4. Attach the **seven untouched full-resolution F2 PNGs** (or a ZIP), plus any settings note. Rename only; no cropping or resaving. If a camera/graphics setting changed, keep the original and tell us what changed. No analysis needs to run on the Minecraft computer.

## Frozen acceptance rules

Use the two stages in [README.md](README.md). Seal all originals, the one fit, all isolated rankings, both complete four-cell score tables per method, exact optimal sets, traces and diagnostics before the truth audit. Preserve failures. A mismatched proof, identity, or full score tensor is an integrity error: stop rather than interpret it as a visual result. A known invalid capture setup is reported separately; do not realign it.

- **Image accuracy:** mean absolute error (MAE) per RGB8 channel ≤1 separately on the 5,776 oak interior samples and each nonempty truth-owner region, background included. Every visible pixel of each target counts, including silhouettes, slab seams and occlusion edges; there is no interior exemption. Report outline, interior, exact pixels, signed observed-minus-predicted RGB and brighter-pixel counts, including the complete far-center face. Absolute bias is not corrected.
- **Decisions:** rank all 13 coherent isolated hypotheses. Expect the single generating state on each isolated cube. On layered expect 8 complete exact optima: A spruce top; B stone bricks cube/bottom; C oak cube/bottom; D spruce cube/bottom. Expected counts A/B/C/D/background: 3,200/578/99/99/5,240. On hidden expect A spruce cube and **all 2,197** B/C/D combinations, with 6,400 foreground and 2,816 background pixels. The identities of hidden blocks are not inferred. An independent enumeration must agree on all 28,561 scores per board and method, on the optimal sets, witness and prunes. Compare paired optimum sets, truth costs and gaps to incorrect alternatives separately from appearance accuracy.
- **Verdicts per target and method:** PASS = truth optimal, exact expected set and all applicable regional limits pass; PARTIAL = truth optimal but a distinction or error limit fails; FAIL = truth not optimal. The candidate additionally requires no increase in near-spruce full-face MAE. Zero score tolerance; no refitting, brightness offset, weighting changes or follow-up tuning using these targets. A smaller error or a wider gap alone is not a better reconstruction decision.
