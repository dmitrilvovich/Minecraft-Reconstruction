# Capture card: eight isolated-block F2 frames

Use **Minecraft Java Edition 26.3**, the same disposable vanilla Creative world, game profile, open sightline and graphics settings as the earlier four-cell session. The goal is to change only the position of a single **full spruce-plank cube**. Do not use the flat-color resource pack, mods or shaders. No local analysis software is required.

1. Use a 640×480 **game viewport**, first-person standing in Creative flight, vertical FOV 90°, FOV Effects 0%, HUD/debug off (F1). Keep brightness, rendering backend, texture filtering, mipmaps, smooth lighting, render distance, graphics mode and display scale unchanged throughout. The earlier guide requested mipmaps 0, nearest filtering and smooth lighting off **where configurable**, and clouds off. Reuse what actually produced the original captures; do not guess or toggle an unknown setting to produce a better fit.
2. Run `/weather clear`, `/time set noon`, then **`/tp @s 0.5 79.88 4.0 180 0`**. The standing eye is (0.5,81.5,4). Do not move the mouse/camera, walk, sprint or crouch between images. Empty sky should be visible behind the board.
3. For **each row**, first enter **`/fill -1 81 -10 1 81 0 minecraft:air`** to remove all previous blocks. Then run the listed placement, if any. Run `/time set noon`, close chat, wait briefly for the scene/lighting to settle, and press **F2**. Leave the background and camera alone. These commands clear the capture strip: use your test world.
4. Rename the original PNGs as below. Attach all eight; do not crop, resize, or re-save. A ZIP containing the originals is fine. Include a short note with the actual graphics settings above (or “unknown”). No need to capture the settings menus.

| File | Placement after clearing the board | Purpose |
|---|---|---|
| `empty.png` | none | Original background plate |
| `oak.png` | `/setblock 0 81 0 minecraft:oak_planks` | Only calibration cube |
| `near.png` | `/setblock 0 81 0 minecraft:spruce_planks` | Center, 3 blocks to visible face |
| `middle.png` | `/setblock 0 81 -4 minecraft:spruce_planks` | Center, 7 |
| `far_center.png` | `/setblock 0 81 -10 minecraft:spruce_planks` | Center, 13 |
| `far_left.png` | `/setblock -1 81 -10 minecraft:spruce_planks` | Original C position, 13 |
| `far_right.png` | `/setblock 1 81 -10 minecraft:spruce_planks` | Original D position, 13 |
| `empty_end.png` | none | Independent background-drift check; never used for fitting |

The three centered pictures hold the viewing direction to the face center fixed. The three far pictures hold axial depth and face orientation fixed while changing lateral position, viewing direction to the block center, and the alignment of texels with screen pixels. Compare each picture to its own UV prediction, not to a translated or mirrored neighbor. An isolated block needs no supporting block. Collect **only this sequence now**. Subsequent validation will use fresh images after any proposed change is frozen.
