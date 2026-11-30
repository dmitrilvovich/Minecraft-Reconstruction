# Additional faces / Part 2 capture guide

**Protocol frozen in synthetic Part 1; capture-command erratum, 2026-11-30.** It tests transfer from isolated, front-on oak to different materials viewed obliquely, including an overhang. Only south, east and down are calibrated in this experiment; other directions remain unsupported. The doorway control and all its historical results retain their original mask.

> **Erratum — type the decimal in the south and east teleports.** The [original card](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/4b549c9195ed36814ad77ed0deae8fedbf8c4c24/apps/faces/CAPTURE.md) printed a bare `4` for south Z and east X. Java centers an absolute integer horizontal teleport coordinate in its block: `4` can put the camera at `4.5`; `4.0` puts it at the specified coordinate. The corrected commands appear in the table below. Check feet with `/data get entity @s Pos` before capturing. Both controls must give the full 80×80 oak silhouette (x 280–359, y 200–279, inclusive).
>
> The original integer-command attempt remains **INVALID SETUP**: both horizontal controls measured 68×68, so no target was scored. Record a fresh calibration as a separately identified protocol-correction retry and attach the hashes of any retained inputs. Use the [original manifest](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/4b549c9195ed36814ad77ed0deae8fedbf8c4c24/apps/faces/freeze.json) (SHA-256 `379be5770e2beb00b4d7bbd2f7ae0229036d267a868224c8452925f8ac8b2d08`) and commit `4b549c9195ed36814ad77ed0deae8fedbf8c4c24` to reproduce the historical experiment. Only the wording and corresponding document checksum change here; the numeric cameras, geometry, estimator, masks, thresholds and grading rules stay fixed.

**Fixed profile.** Vanilla Java Edition 26.3, default pinned resources, original 640×480 F2 PNG, vertical FOV 90, FOV effects 0%, first-person standing Creative flight; no HUD/debug, shaders or mods. Use the same stable, unobstructed outdoor Overworld test environment as the doorway, clear weather and noon. Preserve the established brightness, renderer/backend, clouds, shaders-off, graphics, smooth lighting, filtering/mipmaps and render distance; record actual values or “unknown” in an optional settings.txt. The model does not simulate AO, neighborhood light propagation, chunk transitions or fog. Record known departures before prediction; do not change a setting to improve a target. Solid test blocks and background are opaque. The area must be disposable.

Set the weather once with `/weather clear`. For **each row**, clear the whole test volume with `/fill -2 80 -2 1 83 1 minecraft:air`; apply the indicated placement, issue `/time set noon`, close chat, wait for lighting/transitions to settle, and press F2 with the HUD hidden. The coordinates below are **feet**, not eye height. Teleport when changing pose; keep the camera/mouse still within each pose. Do not crop, resize, edit, or take a desktop screenshot.

| Pose | Teleport command | Files in order and placement after clearing |
|---|---|---|
| South control | `/tp @s 0.5 79.88 4.0 180 0` | `empty_south.png` (nothing); `oak_south.png` (`/setblock 0 81 0 minecraft:oak_planks`) |
| East control | `/tp @s 4.0 79.88 0.5 90 0` | `empty_east.png` (nothing); `oak_east.png` (same oak command) |
| Down control | `/tp @s 0.5 76.38 0.5 180 -90` | `empty_down.png` (nothing); `oak_down.png` (same oak command; camera looks straight up) |
| Oblique target, eye (3.5,79.5,5.5) | `/tp @s 3.5 77.88 5.5 149 -18` | `empty_oblique.png` (nothing); `bricks.png` (single cube below); `overhang.png` (three blocks below); `empty_end.png` (nothing) |

Single-cube placement:

```mcfunction
/setblock 0 81 0 minecraft:stone_bricks
```

Overhang placements (one per chat entry):

```mcfunction
/setblock 0 81 0 minecraft:oak_slab[type=bottom,waterlogged=false]
/setblock -1 82 -1 minecraft:stone
/setblock 0 82 0 minecraft:spruce_slab[type=top,waterlogged=false]
```

**Roles and freeze.** Fit RGB gains independently per named face on its 76×76 interior from the original center oak/empty pair at that orientation. No target-specific fits; the oblique opening plate supplies background, not exposure. Both samplers use the same fit and the same full legal domains for A=(0,81,0), B=(-1,82,-1), C=(0,82,0). Run `faces_run.py` as in [README](README.md); pass any known departure through `--setup-deviation`. Record its seal **before** invoking `faces_audit.py`. Seal all originals, fit, build IDs, predictions, optimum boxes, traces, masks, face/owner/depth, residuals and timings. A replay obtains new timing-dependent hashes. No tuning camera, thresholds, shading or sampler after opening these images.

**Predeclared gates (each target, each sampler):**

1. Strict image decoding, dimensions, 80×80 center oak silhouette and per-channel calibration MAE ≤1 on 5,776 pixels for each direction. Reject/retain a failed calibration as invalid setup. Full-frame oblique opening/closing plates must agree. A declared departure or failed drift gate is INVALID SETUP.
2. The independent rasterizer must reproduce the mask, optimal set, witness RGB/coherent variant cost, owners, physical axial depths, residuals, score gap, every bound/prune and full 2,197-world domain coverage. A mismatch stops grading as an integrity failure.
3. Geometry fixes the mask before reading the target: at this specific oblique pose all 307,200 centers are eligible with the three measured directions (304,070 in the prospective south-only control); no extra silhouette erosion. Report scored appearance on old and newly eligible regions separately. All supported edges count. Zero scored changed-from-empty silhouette disagreements. MAE (absolute RGB8 summed over channels and divided by 3 × pixel count) ≤1 separately for background and every nonempty cell × world-face region; report signed channel residuals. No tests are passed by an empty region.
4. Expected exact scenes from independent synthetic validation, A/B/C: bricks = (stone bricks, air, air); overhang = (oak bottom slab, stone, spruce top slab). Each is one **state** scene. The coherent stone model variant is a nuisance parameter, not an extra block state or extra scene.
5. PASS = expected complete optimal set, all applicable appearance/silhouette and setup/integrity gates pass. PARTIAL = generating scene optimal but expected distinction or appearance/silhouette gate fails. FAIL = truth not optimal. The frozen nearest control may fail appearance; record it unchanged. Passing these views does not validate north, west, up or other lighting environments.
