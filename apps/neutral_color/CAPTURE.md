# Neutral-distance capture card · Minecraft Java Edition 26.3

Collect **eleven new, original F2 PNGs in one stationary session**. These known, isolated opaque cubes are measurement targets, not unknowns in a reconstruction. Dark = **gray concrete**, light = **white concrete** (not concrete powder, wool, terracotta, or light gray concrete). Their actual vanilla textures are not constant. Only the first empty frame and the oak frame may calibrate the renderer.

1. Use the same disposable Creative test world, camera profile, and graphics settings as the accepted footprint session. Default vanilla resource pack, no shaders or flat-color pack; first person, standing in Creative flight. Set the actual game viewport to **640×480**, vertical FOV **90**, FOV Effects **0%**, hide HUD/debug with F1. Keep brightness, backend, filtering/mipmap, smooth lighting, graphics mode, render distance, clouds, biome and sightline unchanged. Keep the strip clear of unrelated blocks, entities and particles. Use the same standing eye height: no crouching, moving, sprinting, bobbing, or swimming.
2. In chat run these three commands once, one at a time:

   ```mcfunction
   /weather clear
   /time set noon
   /tp @s 0.5 79.88 4.0 180 0
   ```

   The nominal standing **eye** is (0.5,81.5,4.0), facing south faces at yaw 180°, pitch 0°. Leave the camera, mouse and window alone from here on.
3. For **every** row below, including the two empty frames and both repeats:
   - First run `/fill -1 81 -10 1 81 0 minecraft:air`. An “already empty” message is fine if the strip is clear.
   - Run the one placement shown, if any. Then run `/time set noon`.
   - Close chat, keep the HUD hidden, let lighting/transitions settle, and press **F2** once. Rename the original file as shown. Do not reuse or duplicate earlier PNGs, even if two shots look identical.

| Order | Save as | Placement after clearing | Axial depth to visible face |
|---:|---|---|---:|
| 1 | `empty.png` | none | — |
| 2 | `oak.png` | `/setblock 0 81 0 minecraft:oak_planks` | 3 |
| 3 | `gray3.png` | `/setblock 0 81 0 minecraft:gray_concrete` | 3 |
| 4 | `white3.png` | `/setblock 0 81 0 minecraft:white_concrete` | 3 |
| 5 | `white13.png` | `/setblock 0 81 -10 minecraft:white_concrete` | 13 |
| 6 | `gray9.png` | `/setblock 0 81 -6 minecraft:gray_concrete` | 9 |
| 7 | `gray13.png` | `/setblock 0 81 -10 minecraft:gray_concrete` | 13 |
| 8 | `white9.png` | `/setblock 0 81 -6 minecraft:white_concrete` | 9 |
| 9 | `white3_repeat.png` | `/setblock 0 81 0 minecraft:white_concrete` | 3 |
| 10 | `gray3_repeat.png` | `/setblock 0 81 0 minecraft:gray_concrete` | 3 |
| 11 | `empty_end.png` | none | — |

The alternating middle/far order avoids a simple near-to-far sweep in time. The final three frames check repeatability and background drift; none is used to refit anything.

4. Attach the eleven original PNGs (one ZIP is fine), optionally with `settings.txt` listing brightness, backend and the graphics settings above. State any known change from the previous session, or mark the setting unknown. Rename only; do not crop, convert, rescale, or edit the screenshots. No analysis needs to be run on the Minecraft computer.

The [analysis and freeze rules](README.md) are fixed before this capture. No mechanism is presumed. A setting change, drift, silhouette discrepancy, clipping or failed oak control is reported, not compensated.
