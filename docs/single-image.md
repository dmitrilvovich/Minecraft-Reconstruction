# Reconstruct one configured observation

Use the existing `mcr_house_native` command with a [single-image configuration](../examples/single-image/config.json). The board declares **where blocks may be**, not what they are. Every listed cell starts with the same 13 legal Java 26.3 states. Each run uses one target and its measured empty background; it does not require a house, entrance, paired target, or truth file.

```sh
cmake --preset production
cmake --build --preset production
build/production/mcr_house_native reconstruct frames.zip "$ASSETS" examples/single-image/config.json new-run
```

Copy the example and edit it for the capture. `$ASSETS` is the extracted Java 26.3 asset root, including `version.json`; `asset_lock` locates the [unchanged pinned manifest](../apps/vanilla_face/asset-lock.json), relative to the configuration file or as an absolute path. Use a new, nonexistent run directory. Building and running the engine requires no Python or Java.

| Configuration field | Meaning |
| --- | --- |
| `schema`, `sampler` | `mcr.single-image.v1`; choose `nearest` or `footprint`. |
| `board.viewport` | Target PNG width and height. The principal point is at the image center; pixels are sampled at their centers. |
| `board.eye`, `yaw`, `pitch`, `vertical_fov` | Known eye position in world XYZ, **not player feet**. Angles are in degrees: Minecraft yaw 0 looks toward +Z, +90 toward −X; positive pitch looks down. Give the effective vertical field of view. An eye inside or on a candidate cube is unsupported. |
| `board.volume` **or** `board.cells` | `{"origin":[x,y,z],"size":[nx,ny,nz]}` in blocks, with positive sizes; ledger order is X fastest, then Z, then Y. Alternatively give a nonempty ordered list of distinct integer XYZ triples. Gaps in a sparse ledger are outside the model. Negative origins are allowed. |
| `board.working_rectangle`, `exclude_rectangles` | Optional crop (default: whole viewport); optional top-level list of exclusions. Each rectangle is `[x,y,width,height]` in **full-frame** pixels, left/top inclusive, with positive dimensions. Select the region before inspecting the target. |
| `capture` | Declare a distinct flat PNG filename for `background` and `target`. Optionally declare `background_repeat` and/or `target_repeat` for exact decoded RGB stability checks. If declared, they are required. |
| `capture.controls` | One or more of `south`, `east`, `down`, `up`. Each declares its own `empty` and `oak` filenames. Only those directions are scored. |
| `budget` | Optional `{"nodes":30000,"seconds":90}` (these are the defaults). A budget applies to this one unrestricted search. |

Put exactly the declared original files at the ZIP root. The target, background and their repeats must match the viewport. The **calibration controls** still use the published [640×480 isolated-oak camera poses](../apps/house_opening/CAPTURE.md): the observed change must be the central 80×80 face, with the existing fit over its 76×76 interior. Repeats, backgrounds from other poses and uncalibrated directions do not supply gains. The intake retains each original PNG and its SHA-256. It rejects duplicate or unsafe names, unexpected files, invalid noninterlaced RGB(A)8 frames and mismatched declared repeats. A passing calibration does not guarantee accurate appearance on another material or at another distance.

**What is scored.** The declared region is intersected with geometry-based eligibility across *all* possible owners and shapes. Rays with unsupported faces, tangent entry or grazing footprints are excluded. Within the resulting mask the first legal hit supplies its appearance; an eligible ray with no hit takes the measured background. Pixels outside the mask add zero cost, including their background residuals. This differs deliberately from the published house profile, which also accounts for the measured background outside its enclosed working rectangle. Anything that can occlude the measured background must be accounted for by the chosen candidate volume or the measured background itself. Off-screen and fully occluded alternatives stay in the optimization. North and west are unsupported; the calibrated appearance model, coherent variants and integer twice-Huber objective are unchanged. Capture frames are limited to 2²⁴ pixels and 16 MiB per PNG; board parsing also caps fixed per-cell workspace before expanding a volume. Neither limit guarantees certification within budget.

**What is returned.** `prediction/configuration.json` preserves the exact configuration. Under `prediction/calibrated/` are the full-frame eligibility mask and, under the sampler's `scene/`, the factors, complete optimum boxes or unresolved frontier, ordered trace, prediction and diagnostics. Owners are 1-based in ledger order (0 is background). Up to 254 cells, `owner.png` uses 255 for excluded pixels; above that, `owner.u32le` is a row-major, full-frame, unsigned little-endian 32-bit map with 0xffffffff for excluded pixels. The prediction and export trees have separate seals. `receipt.json` identifies them; solver certification alone never sets the independent-verification flag.

On certification, `exports/mcr-reconstruction-26.3.zip` contains `mcr:scene_supported` (cells fixed in every optimum) and `mcr:scene_witness` (one complete joint optimum). Both use the ledger's enclosing bounds and the world origin in `exports/scene/scene.json`. Neither writes sparse gaps. Explicitly listed air clears a position; an omitted position is not air. Exit 2 means the search is unresolved: the run preserves its frontier and emits no structures. Invalid setup is rejected before inference. This version does not estimate the camera or combine observations.

## Focused reproduction

The [test driver](../tests/house_native/single_image.py) generates its own ZIPs using the existing independent screen-space texel painter. With the pinned assets and optional Python, NumPy, SciPy and Pillow installed, run:

```sh
python3 tests/house_native/single_image.py --cli build/production/mcr_house_native --assets "$ASSETS" --out new-synthetic-check
```

| New observation | Scored pixels | Independent scores checked | Certified optimum | Fixed cells |
| --- | ---: | ---: | --- | ---: |
| Cropped 168×112 south view, sparse depth-aligned cells, nearest | 3,117 | 169/169 | 305; front spruce planks, all 13 rear states tied | 1/2 |
| 154×110 oblique view, negative-origin rectangular volume, south/up, footprint | 16,830 | 169/169 | 351; full stone and a top spruce slab, unique | 2/2 |

The first case excludes 18 predeclared pixels inside the crop; the second excludes 110 geometrically unsupported pixels. Both include an intentionally nonzero background residual on a selected, ownerless ray. The test checks the complete joint sets, calibrated gains, masks, witness RGB/owners/faces/residuals and both packed NBT payloads against independent expectations. Reusing the cropped observation also tests budget exhaustion and the owner-255 boundary with 254 extra off-screen candidates: it retains exactly 13²⁵⁵ optima.

The frozen house command and evidence remain separate. One genuine open-house, four-direction footprint replay on the corrected ZIP reproduced the frozen objective (`a469294af6f5ee48d415d8dc27c3fb62e05f1b1a40c2244ad3af3760f4fb99a7`, optimum 211345), complete symbolic result and ordered trace excluding clocks, mask, raster diagnostics and both exported NBT templates. This is a compatibility check; it does not regrade any genuine appearance verdict. See the [published native results](../results/cxx23-house-native/) and [historical reproduction instructions](history.md).
