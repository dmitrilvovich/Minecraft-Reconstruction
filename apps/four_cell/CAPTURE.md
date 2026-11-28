# Real four-cell capture · frozen before any four-cell F2 evaluation

One 640×480 screenshot is the reconstruction input. Empty and oak exposures establish the exterior and one shared RGB gain in a separate step. Make the following **four original F2 exposures in one session**. Two of these are reconstruction targets: one where all four cells contribute to the same image, and one control where only the nearest cell is visible. Unlike the example fixture, the layered target uses stone bricks in the middle and oak at the left.

1. Open a clear, disposable Creative world in unmodified **Minecraft Java Edition 26.3**. Use vanilla textures, no mods/shaders/flat pack; first-person standing flight, a **640×480 game viewport**, **vertical FOV 90**, FOV Effects 0%, mipmaps 0, clouds off, nearest filtering and smooth lighting off where configurable. Keep brightness, lighting, rendering backend and window unchanged; record their actual settings if known.
2. Use `/weather clear`, `/time set noon`, then `/tp @s 0.5 79.88 4.0 180 0`. Keep the fractional coordinates: the declared eye is (0.5,81.5,4.0), looking north. Hide the HUD with F1 and keep the camera still. Ensure the sightline above the terrain is clear. The four unknown positions, in result order, are A=(0,81,0), B=(0,81,-4), C=(-1,81,-10), D=(1,81,-10); the spaces between them are known air.
3. Run each command in the row. Reset to noon, close chat, wait for visual transitions to finish, then press F2 once. Do not place blocks by clicking or move the camera.

| Save as | Commands (in order) |
|---|---|
| `empty.png` | `/fill -1 81 -10 1 81 0 minecraft:air` |
| `oak.png` | `/setblock 0 81 0 minecraft:oak_planks` |
| `layered.png` | `/setblock -1 81 -10 minecraft:oak_planks` · `/setblock 1 81 -10 minecraft:spruce_planks` · `/setblock 0 81 -4 minecraft:stone_brick_slab[type=bottom,waterlogged=false]` · `/setblock 0 81 0 minecraft:spruce_slab[type=top,waterlogged=false]` |
| `hidden.png` | `/setblock 0 81 0 minecraft:spruce_planks`; leave B, C and D unchanged. |

4. Supply the four untouched PNGs. **No local code execution is needed to submit the captures.** Do not crop, recolor or realign an image. If the capture differs, retain it and record the difference.

## Frozen analysis order and acceptance

Use `four.py calibrate` with only the new empty and oak originals and the published `capture.json`. Use default **unit weights on all 9,216 pixels**. Run `four.py solve --trace` once for each held-out target with the same frozen fit. Neither invocation accepts the board identity or true states. Save and hash all originals, fit, both rankings/optimal sets, decision traces and diagnostic images **before either truth audit** (example below). Use the independent reference to check all 28,561 legal worlds, every reported bound and every pruning decision, witness image and exact optimal set. On any internal disagreement, stop and preserve all evidence.

```sh
# APP = absolute apps/four_cell checkout; ASSETS = locked 26.3 JAR or asset directory
(cd "$APP" && sh build.sh)
mkdir -p review
python3 "$APP/four.py" calibrate --assets "$ASSETS" --camera "$APP/capture.json" --empty empty.png --oak oak.png --out review/fit.json
for b in layered hidden; do
  python3 "$APP/four.py" solve --assets "$ASSETS" --camera "$APP/capture.json" --empty empty.png --fit review/fit.json --image "$b.png" --trace --out "review/$b"
done
sha256sum empty.png oak.png layered.png hidden.png review/fit.json review/layered/* review/hidden/* > review/pre-audit.sha256
for b in layered hidden; do
  python3 "$APP/audit.py" --assets "$ASSETS" --empty empty.png --oak oak.png --fit review/fit.json --image "$b.png" --result "review/$b" --board "$b" > "review/$b-audit.json" || exit 1
done
sha256sum -c review/pre-audit.sha256
```

- **Layered prediction:** the spruce top at A covers the upper halves of all deeper blocks. B owns the central lower strip and clips the inner portions of the C and D faces. C and D still expose two separate lower patches. Expected front-to-back ownership counts A/B/C/D: **3,200 / 578 / 99 / 99**; background: **5,240**. Expected **8** exact complete optima: A fixed spruce top; B stone bricks cube or stone brick bottom slab; C oak cube or bottom slab; D spruce cube or bottom slab. This product is a prediction for this particular board; the optimizer does not reconstruct complete alternatives from marginal sets.
- **Hidden control:** A is uniquely a spruce cube; **all 2,197** assignments to B/C/D must tie. Only A (6,400 pixels) and the empty plate (2,816) contribute. The selected rear states are not observations.
- **Pass, separately per board:** exact expected optimum set at tolerance zero, truth optimal, independently verified witness and score, and mean absolute error ≤1 RGB8 level **separately** on the 5,776 oak interior pixels and on each nonempty truth-owner region (including background). Report actual regional errors and the objective gap when a cell is forced outside its expected alternatives. **Partial:** truth optimal but a distinction or absolute fit test fails. **Fail:** generating truth not optimal. No post-hoc changes to camera, texture/light gains, masks, weights, tolerance or scoring. In particular, tiny far faces may expose real sampling/lighting differences even though the search is exact for its declared model.
