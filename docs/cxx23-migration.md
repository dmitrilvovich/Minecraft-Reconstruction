# C++23 migration: the calibrated house engine

**All four production stages are native.** The supported Java 26.3 house workflow accepts the original F2 ZIP, the declared protocol and pinned assets. It validates, calibrates, reconstructs, seals predictions and exports Minecraft structures without Python or Java. Independent proof replay and independent structure decoding are separate acceptance jobs. The normal command runs one unrestricted search. The retrospective campaign runs the original 80.

[Stage 4: screenshot-to-Minecraft commands](#native-screenshot-to-minecraft) · [Sealed Stage 4 evidence and data pack](../results/cxx23-house-native/) · [Stage 3: pixel-to-proof equivalence](../results/cxx23-house-render/) · [Stage 2: factor comparisons](../results/cxx23-house-factors/) · [Stage 1: search](../results/cxx23-house-search/) · [Rendering/calibration API](../include/mcr/house/render.hpp) · [Factor API](../include/mcr/house/image_factors.hpp) · [Search API](../include/mcr/house/search.hpp). The eight historical PARTIAL grades stand.

## Historical implementation and native replacements

Audit starting points: the [frozen house entry point](../apps/house_opening/predict.py), [post-seal audit](../apps/house_opening/grade.py), and [native-template exporter](../apps/house_export/). Inspected the imports, call sites and locked source manifests and traced the imported project modules in a clean Python process. The table distinguishes code used by the blind job from modules pulled in only for helpers or historical checks.

| Responsibility | Published Python implementation | Disposition |
|---|---|---|
| Read, validate, identify and seal inputs | `apps/house_opening/predict.py` uses standard-library ZIP, filesystem, hashes and repeat checks. `doorway/project.py:frame` reaches `tools/capture_common.py:png_read` through `four.FACE`. Pillow/NumPy supply RGB buffers, masks and diagnostics. `house_opening/trial.py` handles JSON board/ledger, domain classes, eligibility and freeze hashes; `house_scale/seal.py` builds/verifies the inventory. | Stage 4 validates stored/deflated ZIPs, strict PNG streams and exact repeats in memory. The host checks frozen identities, writes original bytes, seals new trees and produces separate receipts. |
| Calibration | `faces/faces_run.py:fit` projects an isolated oak model at each world normal, checks its silhouette and fits the three gains on the interior. Uses `faces/render.py:Atlas`, NumPy arrays, the measured plates and the assets. | Implemented in Stage 3: four independent fits and their geometry, silhouette, loss and gain rejection checks. North/west never receive gains from other directions. |
| Models, camera and appearance | `faces/models.py` resolves block variants, parent models, face bases, UV orientation and pinned texture slots via `vanilla_face/match.py:Assets`. `faces/render.py` computes camera rays, face/shape depth, eligibility, nearest/footprint layers and gained RGB. `faces/filter.cpp` already performs projected sampling (currently loaded by ctypes). The preserved south view has a shortcut in `doorway/project.py:layer` and `footprint/sampler.py:axis_weights`. | Stage 3 resolves those same 32 locked assets in memory, calculates geometry and local exclusion bits, links the unchanged sampler directly, and preserves the historical south integer stencil. Both samplers match the four complete archived house layers. |
| Prepare the objective | `house_scale/problem.py:Geometry.compile` orders possible owners, groups rays, computes background and per-state/variant costs (integer twice-Huber, delta 8). `Factors` flattens arrays for ctypes. `kernel.cpp` computes first hits, exact coherent-variant costs and conditional/global bounds. | Stage 2 supplies the native equivalent of `Geometry.compile`: `compile_image` intersects the per-cell eligibility masks, sorts possible owners, rejects overlapping intervals and reduces RGB costs into Stage 1 groups. The resulting `Problem` uses the **unchanged** kernel. Absent owners and excluded pixels do not constrain a cell to air. |
| Search and proof production | `house_scale/solve.py:search` previously owned all heuristics, propagation, DFS, tie retention, strict pruning, symbolic boxes, unbounded counts and budget handling. `house_opening/predict.py:one_target` launches one unrestricted and nine entrance-class jobs per image/profile/sampler. | Stage 1 moves the entire per-problem search and certificate bookkeeping to C++23. The original script stays unchanged. Stage 3 also reads the nine conditional domain definitions natively; Stage 4 runs those calls against eight reusable objectives and seals their diagnostics. |
| Diagnostics and optional control | `up_opening/blind.py:diagnostics`, reached via `up_opening/common.py`, saves RGB, owner, face and maximum error for a witness. `up_opening/make_masks.py` supplies the digest/geometry helper. `house_opening/transfer.py` predicts the optional spruce control separately. | Stage 4 draws the exact witness using its existing layers, per-cell variants and physical depths. The transfer prediction receives only the background and prepared view. |
| Minecraft export | `house_export/export.py` checks proof identity and joint-witness membership and writes native compressed NBT; `pack.py` packages it in a data pack. Standard-library struct/gzip/zip/json; kept as a pinned historical exporter. | Stage 4 exports from an in-process certified unrestricted result, checks counts, joint membership, support and identity, and writes both modes. The old proof-gated exporter remains unchanged. |
| Independent mathematical and image verification | `house_scale/independent.py`, `faces/screen_oracle.py`, `faces/faces_audit.py`, `two_cell/reference.py`, `house_opening/certificate.py` with its **separate** `checker.cpp`, `outcomes.py` and `grade.py`. The image-space oracle uses NumPy/SciPy/Pillow; the hash verifier, interval replay and exact integer box arithmetic have a different trust boundary from the solver. `house_export/verify.py` and `ReadStructure.java` decode the pack independently. | Keep as external development/acceptance oracles. They do not link into the C++ engine. Native proof generation need not share formulas or code with its independent verifier. |
| Import-only history, development, experiments | For metadata, assets, helpers or historical locks the house code imports `doorway/doorway.py`, `footprint/experiment.py`, `four_cell/four.py`, `two_cell/joint.py` and `up_opening/common.py`. Their legacy small-board solvers are **not** used to optimize the 150-cell house. `reference/`, `tests/oracle/`, synthetic generators, `house_scale/test_scale.py`, `house_opening/{rehearse,synthetic,validate,package}.py`, `experiments/`, report/figure scripts, and scripts under `results/` belong to research, replay or testing. | Keep, do not translate wholesale. Preserve any specific helper reached at runtime; drop incidental imports from the native architecture. SciPy belongs to the independent oracle, not this blind search. |

The A0/A1/A2 C++ geometry, rational camera, renderer and constraint solvers in `include/mcr` and `src` stay usable for their own models. The calibrated Java 26.3 objective differs from their material/occupancy constraints. In particular, the fixed-size doorway C++ search is not a replacement for the 150-cell kernel. No working geometry or kernel was rewritten for this migration.

## Migration checkpoints

1. **Search and proof records (implemented).** `mcr_house` owns validated ordered factor arrays, 13-state domain boxes, coherent scores/variants, conditional and global bounds, search records, exact counts and supported-state masks. It uses standard C++ types and a monotonic clock. `mcr_house_search` separately handles files, parsing, budgets and serialization. Exact decisions must match the old search; timings need not.
2. **Build factors from projected layers (implemented).** Variable-length owner lists and grouping, all 16 cost columns, group backgrounds and the constant exactly match the eight published house objectives. All 80 new image-path searches reproduce the original proofs. Native clients can inspect the ordered groups or pass the result directly to the Stage 1 solver.
3. **Render and calibrate (implemented).** The new [renderer](../src/house/appearance.cpp) feeds native layers directly to Stage 2. Camera/face/depth checks preceded the frozen-gain raster comparison. Only then were native gains substituted. All 80 traces and complete optimal sets survived independently verified screenshot-to-search replay.
4. **Finish intake, orchestration, evidence and export (implemented).** The fresh, interpreter-free execution reproduced all eight objectives, all 80 traces/optimal sets and all 46 diagnostic rasters. The external checker and Java decoder independently validated the sealed execution and exported templates.

Platform I/O belongs in the native adapter, not the optimizer. The core receives arrays and returns typed results, so a later WebAssembly binding can supply memory buffers without a browser API, dynamic library loader, ZIP reader or virtual filesystem in the mathematical core. Historical Python uses Unix `resource`, `.so` names and ctypes. The older standalone experiments use POSIX shells, `-shared` and `-fPIC`; the new native CMake targets need none of these. Exceptions are enabled for Emscripten to preserve input-rejection behavior ([toolchain documentation](https://emscripten.org/docs/porting/exceptions.html)). No website, threading requirement or JavaScript API is introduced.

The active CMake configuration requires C++23 without silent standard fallback. The new [standalone build](../apps/house_search/build.sh) also uses C++23. Old experiment build recipes and their recorded C++20 flags remain byte-identical: the house/face protocols hash several scripts, and the earlier scaling studies retain their original build identities. Use the new CMake targets or standalone entry point for active development. The root README is outside the migration.

## Run the native stage

From the repository root on a machine with a C++23 compiler and CMake ≥3.20:

```sh
cmake -S . -B build/house-native -DBUILD_TESTING=OFF
cmake --build build/house-native --config Release --target mcr_house_search
mkdir stage1-inputs
tar -xf results/cxx23-house-search/prepared-factors.tar.xz -C stage1-inputs
build/house-native/mcr_house_search stage1-inputs/four/footprint/a/factors.txt - open-result.json open-trace.json
```

For a multi-configuration build on Windows, the executable is under `build/house-native/Release/mcr_house_search.exe`. Alternatively on Unix, `sh apps/house_search/build.sh /tmp/mcr_house_search` builds the same CLI. Neither command requires Python, and the archived problem is sufficient to run the example. To test a conditional entrance domain, substitute `stage1-inputs/AX.domains` for `-`. Two optional arguments set maximum nodes and wall seconds (defaults 30,000 and 90). The result says CERTIFIED or UNRESOLVED; no complete count or marginals are published for an unfinished search. Always specify two new output paths.

The temporary interchange format is plain whitespace-separated decimal integers: `MCRF1 cells groups constant`, then for each group `background owner_count`, followed by that many rows of `cell_id hit_mask cost[0] … cost[15]` in front-to-back order. The four stone variants share one legal state; they are not separate block placements. A domain file has one positive 13-bit mask per cell (bit 0 is air); `-` means every state at every cell. No witness, true shape or entrance label is encoded in a factor file. In-process clients call the [typed interface](../include/mcr/house/search.hpp) directly. The core checks the kernel's index and cost ranges before calling its frozen C ABI. The ceiling is conservative and well above the maximum physical RGB8 score for this experiment.

Search result and trace JSON follow the frozen checker schema. State/domain/score fields are integer-valued, including scores above JavaScript's exact integer range when applicable. World counts are decimal **strings** of arbitrary length. Optimum boxes represent joint scenes; their per-cell marginal masks are not a license to form arbitrary cross-box combinations. Time-budget checks occur at the same heuristic and tree-node boundaries as the original; wall time is machine-dependent and is not a real-time interrupt. A node budget gives a reproducible non-time-limited truncation.

## Run from projected layers (Stage 2)

The memory API needs no serialization. Supply one crop-sized eligibility mask per cell, the projected samples for that cell and two full-frame RGB8 buffers, each row-major. For example:

```cpp
auto factors = mcr::house::compile_image(window, cells, background, target);
auto problem = factors.problem();
auto result = mcr::house::search(problem, mcr::house::Box(factors.cells, mcr::house::all_states));
```

The CLI also reads these buffers. This complete two-pixel example requires neither Python nor game assets:

```sh
S=tests/house_factors/smoke
CLI=build/house-native/mcr_house_search
"$CLI" --image "$S/one.mcrl" "$S/plate.rgb" "$S/target.rgb" - result.json trace.json
# CERTIFIED, cost 80, only state 1 (oak planks) supported.
"$CLI" --dump-factors "$S/one.mcrl" "$S/plate.rgb" "$S/target.rgb" factors.txt crop.u8
```

`--image` constructs and searches the objective in one process; it does not read or write a factor file. `--dump-factors` is for inspection: it emits the canonical Stage 1 `MCRF1` and the crop intersection (one byte, 0 or 1, per pixel). The [full-house replay](../results/cxx23-house-factors/#reproduce) uses the same CLI.

The optional CLI layer format starts with the eight bytes `MCRLAY1\n` (LF), then seven little-endian unsigned 32-bit integers: frame width, height, crop x, y, width, height, cell count. In ledger order, each cell carries its row-major eligibility bits (low bit first, final byte padded), a little-endian unsigned 32-bit sample count, then 92 bytes per sample: crop pixel index (u32), full-cell entry and exit and the three entry depths for full/bottom/top (five little-endian IEEE binary64), then 16 RGB8 triplets in frozen appearance order. A nonfinite shape depth means that shape misses. Inputs from the renderer have at most one sample per cell/pixel and finite physical envelope intervals. Frames are unpadded row-major RGB8. No ownership ordering, hit mask, aggregated score, search domain, witness or scene label is supplied by the file. The format is a test/CLI interchange, not a requirement for a WebAssembly client.

On Windows, configure with `-DMCR_BUILD_RECONSTRUCT=OFF -DMCR_ENABLE_PYTHON_ORACLE=OFF`, build `mcr_house_search house_search_tests house_factor_tests` in Release, then run `ctest --test-dir build/house -C Release -R "^house_(search_tests|factor_tests|factor_cli)$" --output-on-failure`. The [CI workflow](../.github/workflows/ci.yml) also runs the Linux tests. With Emscripten, CMake and Node on PATH, `sh tests/house_search/wasm-smoke.sh` also runs the in-memory renderer, calibration, factor and search tests under Node with WebAssembly filesystem support disabled. The Windows and WebAssembly jobs verify all four full-house discrete layer fingerprints from the 32 pinned upstream assets; the private F2 images are not CI inputs.

## Run directly from the original images (Stage 3)

Use CMake ≥3.20 and a C++23 compiler. From this checkout, with an **extracted** vanilla Java 26.3 client asset directory in `ASSETS` (contains `assets/minecraft/...`) and the restored originals in `ORIGINALS`:

```sh
cmake -S . -B build/house -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build build/house --config Release --target mcr_house_render
CLI=build/house/mcr_house_render  # Windows multi-config: build/house/Release/mcr_house_render.exe
LOCK=apps/vanilla_face/asset-lock.json
BOARD=apps/house_scale/capture/board.json
"$CLI" calibrate "$ASSETS" "$LOCK" "$ORIGINALS" calibration.json
"$CLI" solve "$ASSETS" "$LOCK" "$BOARD" "$ORIGINALS" four footprint \
    "$ORIGINALS/empty_house.png" "$ORIGINALS/a.png" - open.result.json open.trace.json
```

The second command recalibrates from the eight named oak/empty PNGs; it does not read `calibration.json`. It loads only the explicitly supplied target and background for scoring. Select `three` or `four`, and `nearest` or `footprint`. To reproduce a conditional call, run `mcr_house_render domains BOARD apps/house_opening/protocol.json NEW_DIRECTORY` and substitute e.g. `NEW_DIRECTORY/AX.domains` for `-`. The optional node and time budgets and result/trace format are unchanged. `geometry`, `layers` and `factors` dump diagnostic intermediates; `reference-layers` is an explicit verification mode that admits supplied gains and cannot launch a search.

In memory: `prepare_catalog(lock, asset_bytes)` verifies the manifest, canonical JSON and decoded RGBA. `fit_oak` takes one directional pair at a time; `geometry` returns physical entry/exit, face and rejection flags for each candidate center; `project_layers` takes that geometry, a catalog, gains and sampler. Pass its result to `compile_image` and then `search`. Search has no access to calibration controls, game assets, filenames, truth or paired targets. This implementation is specific to the frozen camera conventions and legal full cubes/slabs; custom resource packs, automatic camera estimation and new materials are outside the interface.

## Native screenshot to Minecraft

From the repository root with a C++23 compiler, CMake and a native build tool:

```sh
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DMCR_BUILD_RECONSTRUCT=OFF
cmake --build build/native --config Release --target mcr_house_native
CLI=build/native/mcr_house_native  # multi-config Windows: build/native/Release/mcr_house_native.exe
CARD=apps/house_opening/protocol.json
# ASSETS contains the pinned 26.3 version.json and its assets/minecraft/... files.
# ZIP is an original capture in the format specified by apps/house_opening/CAPTURE.md.
"$CLI" reconstruct "$ZIP" "$ASSETS" "$CARD" open-run a four footprint
"$CLI" campaign "$ZIP" "$ASSETS" "$CARD" campaign-run
```

Use a **new** output directory for each command. The card is supplied in its published directory layout alongside the freeze, board and asset lock. Input filenames are exact; the CLI never repairs a ZIP. The normal command still validates the declared capture setup, but builds one view, one target objective and one unrestricted result. Its choices are target `a|b`, profile `three|four` and sampler `footprint|nearest`. The campaign builds geometry once, prepares four appearances, compiles eight objectives and makes ten fresh searches per objective (unrestricted plus the nine entrance classes). It exports the two unrestricted four-direction footprint results. No search receives a repeat, paired target, optional transfer observation, known house placements or an earlier incumbent. Optional `settings.txt` is retained verbatim; pass a known departure explicitly with `--deviation "description"`. An invalid setup produces a rejection receipt without a prediction seal or templates.

`prediction/` contains exact original bytes, identities, gains, masks, canonical MCRF1 objectives, per-target results/traces, prediction/owner/face/residual PNGs and timings. Zero in the owner map means measured background; 255 means excluded. When supplied, the optional control triggers a separate prediction with no observed control pixels as input. The host inventories all regular files by sorted relative path, refuses links, writes a new external SHA-256 seal and removes write permissions. Export follows a verification of that seal. The exported tree has its own seal. Keep both externally recorded digests; a local read-only bit or an unanchored hash is not authentication. To recheck without rerunning search:

```sh
"$CLI" verify campaign-run "$PREDICTION_SEAL_SHA256" "$EXPORT_SEAL_SHA256"
```

`exports/mcr-house-reconstruction-26.3.zip` is a passive Java 26.3 data pack (121.0). Templates also appear under `exports/open/` and/or `exports/filled/` alongside their coordinate, palette and ambiguity sidecars. Supported-only places every singleton, including explicit air, and leaves ambiguous positions untouched. The complete witness places the solver’s exact joint optimum, including its choice at hidden positions. Neither mode uses the generating house. DataVersion is 5023; texture variants are scoring metadata. An unresolved unrestricted result cannot be exported. If any campaign search is unresolved its sealed frontier is retained and the command exits 2; exit 1 means a rejection or execution error.

The [memory API](../include/mcr/house/pipeline.hpp) takes byte spans, prepared layers and typed results. `Reconstruction::solve` takes one immutable problem and domain. Only a live solve can create an exportable result: `export_structure` rechecks that the initial board was unrestricted, that disjoint joint boxes contain the witness, and that the exact count and marginal supports match. The solve checks its exact cost and variants. The filesystem adapter additionally compares the live result and ordered trace to their sealed files and checks target, ledger, board and factor identity. There is no command to import external result JSON or to mark it independently verified. Sidecars say **solver-certified**; only an external report matched to these prediction, proof and export hashes supports an independent-verification claim.

### Python after migration and entry points to review during cleanup

| Area | Status |
|---|---|
| Install/build/run the calibrated house production CLI, generate structures or verify an inventory | No Python, NumPy, ctypes, Pillow, SciPy, Java runtime, dynamic search plugin or generated intermediate required. The release build above disables development tests. |
| Independently certify or scientifically grade a run | The unchanged Python checker, independent geometry/bounds implementation, NumPy/SciPy/Pillow and separate checker kernel remain external. Java reads NBT independently. Their results neither seed reconstruction nor make a historical export hash a production prerequisite. |
| Historical reproduction and optional development | Frozen Python experiments, reference fixture generators, cross-language tests, asset fixture embedding and evidence packaging remain available. Some default development tests discover Python. |
| Overlapping entry points for later cleanup | Prefer `mcr_house_native` for production. Retain/relabel `mcr_house_render` (loose PNGs/calibration, layer dumps, single solve), `mcr_house_search` (layer/prepared-factor replay) and its standalone build script as differential/developer tools. Archive or clearly label the Python `house_opening/predict.py` campaign, `house_scale/{problem,solve}.py` orchestration and `house_export/{export,pack}.py` for historical use. Keep the old proof-gated exporter, independent checker/decoder and frozen manifests intact. The earlier A0/A1/A2 demonstration CLIs implement different models and are not drop-in house solvers. |
