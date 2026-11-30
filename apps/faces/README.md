# Additional faces for Java 26.3 / experimental

Render the sides, top and underside of the existing 13 legal states. This is a separate opt-in path with a known camera and calibrated directions. A missing direction, an ambiguous center-ray intersection or an unbounded inverse footprint is explicitly **unscored**, not assigned a guessed color. The prior doorway executable, calibration, native search and evidence are unchanged. **Only synthetic scenes were evaluated here.**

[Measured coverage, accuracy and time](RESULTS.md) · [Synthetic diagnostics](evidence/face-comparison.png) · [Before/after mask](evidence/coverage-comparison.png) · [Frozen future capture card](CAPTURE.md)

## Run

Linux, C++20, Python 3.10+, NumPy, SciPy (independent sparse texel painter), Pillow. Use the vanilla 26.3 JAR or a directory of matching extracted assets. No game code, raw texture pack or real screenshots are bundled.

```sh
sh apps/faces/build.sh
python3 apps/faces/check.py --assets /path/to/26.3.jar --out /tmp/faces-synthetic --rounds 3
```

This creates synthetic face calibration frames and held-out fixture images with an independent forward painter, runs three clean paired CLI processes, records their seals, and checks the first seal against truth. It also exercises the opposing view, inconsistent-stone fixture, grazing geometry, and the ten-cell board. Output paths must be new. The same blinded pair and audit commands run on the generated originals:

```sh
python3 apps/faces/faces_run.py --assets /path/to/26.3.jar --captures /tmp/faces-synthetic/synthetic-originals --out /tmp/faces-pair
# Record the printed pre-audit SHA-256, then:
python3 apps/faces/faces_audit.py --assets /path/to/26.3.jar --sealed /tmp/faces-pair --seal PRINTED_SHA256 --out /tmp/faces-audit
```

For another supported board use `render.Atlas(assets, board, gains_by_world_normal, "nearest" or "footprint")` then `render.search(atlas, plate, target)`. Pass only measured directions. The same camera representation is used: standing eye XYZ, Java yaw/pitch in degrees, viewport, vertical FOV and enclosing working rectangle. The board must be wholly in front of the camera and inside a 256×256 working rectangle in a 640×480 viewport. Background outside still pays loss. The existing native solver permits at most 16 cells (subject to 64-bit world-count capacity) and four possible owners on any scored ray. No catalog extension, structural prior, or optimization algorithm change.

## Geometry and sampling contract

- Resolve actual pinned blockstate variants, model inheritance, texture slots, element box and **each face's own UV** from the [asset lock](../vanilla_face/asset-lock.json). Cubes default to the Java face net. Slab caps use a full texture; slab walls use the correct vertical half. World normals are transformed into local model space, including stone's y=180 variants; the mirrored model reverses U. On the caps, rotating a cube through 180° reverses both texture axes before mirroring. One variant serves the entire visible block, not a separate choice per face. The pinned face descriptors have no local quarter-turn UV rotation; arbitrary pack rotations/UV-lock, overrides, tints, translucent blocks, rotated elements and multipart geometry are not supported.
- The center ray intersects the closed full or half-height box. A unique first intersection identifies physical axial depth, owner and world face. Any possible legal shape grazing a tie/edge, running along a surface, or possible hit whose pixel-corner inverse reaches the plane horizon is withheld for **all** assignments. Any possible hit with no calibrated direction is also withheld, even when the truth would show sky. Mask reasons are bit 1 = tangent/edge, 2 = horizon, 4 = missing exposure. No target analysis participates.
- **Nearest** samples the level-zero texel at the perspective-correct center (half-open UV bin; integer-boundary tolerance 1e-9 texel). **Footprint** maps the four screen corners through the owning plane's homography, intersects that UV polygon with the face rectangle and crossed texel bins, and measures the pieces back in screen space. It normalizes by the covered *screen* area. Equal UV areas do not, in general, subtend equal screen areas obliquely. No foreground/background mixtures or neighboring-face colors; the whole pixel uses its center owner even at an occlusion boundary. Numerical noise near an exact quarter RGB level is removed *before* applying the frozen ties-to-even calibration. The original front-on south projector is directly reused for its frozen pose.
- To retain the unchanged branch-and-bound ABI, feed it the **order** of possible occupied grid cells per ray, not rounded metric distances. The actual physical box/slab depths remain available separately. Distinct grid-cell intervals cannot interleave; both production and independent tests check this. Coherent-variant cost, integer doubled-Huber loss (threshold 8), pruning rule and ties are unchanged.
- Output: full-frame observed/predicted RGB; saturated absolute residual ×6; index and display maps for faces; owner indices, explicit mask/reasons; physical axial depth as float64 NPY (NaN for background/unsupported). Face indices: 0 background, 1–6 south/north/east/west/up/down, 255 unsupported. World coordinates use Minecraft axes; PNG rows increase downward. Predictions on withheld pixels are striped, never scored.

## Shading: what is known and what is assumed

The [26.3 release notes](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-3) describe directional shading and the per-element shade-direction override; no locked palette element uses an override. The pinned [terrain vertex shader](https://github.com/misode/mcmeta/blob/79962f2b091fb6213b425b277a8725d737f3def8/assets/minecraft/shaders/core/terrain.vsh) combines vertex color and sampled lightmap. The [fragment shader](https://github.com/misode/mcmeta/blob/79962f2b091fb6213b425b277a8725d737f3def8/assets/minecraft/shaders/core/terrain.fsh) modulates sampled texture color by that result and has configurable sampling and fog stages. The asset's UVs alone therefore do **not** specify the final RGB, and the area filter is an experimental predictor, not a claim to reproduce the exact GPU filter.

Use a separate front-on isolated oak/empty pair per world normal. The estimator is the original independent RGB least squares fit with the original 2-pixel erosion, quantization and channel error check. A face with no measured gain remains unsupported; a bad supplied calibration stops the paired experiment. No canonical directional multiplier, south-to-side transfer, AO approximation or distance/fog correction is used. Synthetic test exposures are intentionally different per direction, including opposite normals; these are generator inputs only. The hypothesis for Part 2 is that a measured orientation-specific exposure transfers across materials and short distances under stable lighting. Spatial skylight gradients, contact shading and smooth-light effects could disprove it. Nothing in Part 1 enables a new orientation in the historical real-image profile.

## Independent verification

`screen_oracle.py` does not import production geometry, UV parsing, filtering or search. It builds an explicit texture net for the locked states, projects face and individual texel quads forward, determines center hits by oriented 2D polygon edges, and interpolates inverse depth. Green's theorem integrates each projected texel over each screen pixel. This deliberately differs from inverse-projected ray/box intersections and UV clipping. Tests compare raw floating-point filter output, asymmetric marker texels, first-hit face/depth, masks, and final RGB8 layers. `proof.py` independently rescores physical first hits and a single coherent variant per cell. For three cells it enumerates all 2,197 worlds. For ten cells it replays the complete partition, checks the independent admissible relaxation at every visited node and exhausts each terminal box; this is an exact certificate of the winning set, **not** an unrestricted exhaustive ten-cell ranking.
