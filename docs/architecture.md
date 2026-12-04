# Reconstruction engine

`mcr_house_native` is the production command. It takes a Java 26.3 capture ZIP, the matching game assets and a [general single-image configuration](single-image.md) or the frozen house protocol, reconstructs one observation, and exports the certified result into Minecraft. It needs a C++23 toolchain to build and no Python or Java to run. [Published data pack and independently checked results](../results/cxx23-house-native/) · [capture instructions](../apps/house_opening/CAPTURE.md) · [historical research and reproduction](history.md).

## Build and run

With CMake 3.20+ and Ninja, from the repository root:

```sh
cmake --preset production
cmake --build --preset production
CLI=build/production/mcr_house_native
CARD=apps/house_opening/protocol.json
"$CLI" reconstruct "$ZIP" "$ASSETS" "$CARD" new-run a four footprint
```

Plain `cmake -S . -B build/prod -DCMAKE_BUILD_TYPE=Release` and `cmake --build build/prod --config Release` also build only production. With Visual Studio's multi-config generator the executable is `build/prod/Release/mcr_house_native.exe`. The three small file-format dependencies are [vendored and pinned](../third_party/manifest.json); CMake does not download packages or look for interpreters.

Keep the card in its checked-in layout. `$ASSETS` supplies the release's `version.json` and locked Minecraft asset files. Supply **original** correctly named F2 PNGs in the ZIP. Normal intake checks all required roles and repeats, but only the named target and measured background enter its objective. Select target `a|b`, profile `three|four`, sampler `footprint|nearest`, and a new output directory. A declared departure (`--deviation "reason"`) fails setup. No renaming or target-based calibration occurs.

To reproduce the historical experiment, use `"$CLI" campaign "$ZIP" "$ASSETS" "$CARD" new-batch`. It calibrates once, prepares the geometry once and the four appearance configurations once each, then solves ten independent domains for each of eight objectives. Every run writes the prediction tree and an external seal; successful export also writes `exports/` and its seal. Check recorded identities with `"$CLI" verify new-batch "$PREDICTION_SHA256" "$EXPORT_SHA256"`. For independent scientific verification, use the external procedure below.

## Source map

| Responsibility | Owner and boundary |
|---|---|
| Public memory API | [include/mcr/house/](../include/mcr/house/): byte buffers, camera/board, layers, factors, search results and reconstruction/export interfaces. No filesystem, browser API or interpreter. |
| Capture and setup | [capture.cpp](../src/house/capture.cpp) validates ZIP/PNG bytes, original identities and repeat/background consistency. The [host](../src/host/main.cpp) validates the version, protocol, board and lock, then supplies isolated controls to the calibrator. |
| Geometry and appearance | [src/house/](../src/house/): `board.cpp`, `camera.cpp`, `assets.cpp`, `calibration.cpp`, `appearance.cpp`. They prepare full cubes/slabs, directional gains and coherent appearance variants before scoring. |
| Objective and certification | `image_factors.cpp` constructs ordered first-hit factors; `problem.cpp` exposes bounds and exact scores; `search.cpp` returns the optimum boxes or the unresolved frontier. `count.hpp` counts disjoint worlds without a 64-bit limit. |
| Diagnostics and Minecraft structures | `witness.cpp` renders the selected joint assignment; `structure.cpp` checks identity, joint membership, marginals and counts and encodes compressed NBT. `format.cpp` owns canonical factor/result/trace serialization shared by host and replay clients; it cannot open files. |
| Native filesystem and CLI | [src/host/](../src/host/): single-target and campaign orchestration, write-once inventories, live-result export checks and passive data-pack packaging. Only this adapter owns a production executable. |
| Two frozen translation units | CMake links [house_scale/kernel.cpp](../apps/house_scale/kernel.cpp) directly into `mcr_house` and [faces/filter.cpp](../apps/faces/filter.cpp) into `mcr_house_render_core`. The [private ABI declarations](../src/house/frozen_kernels.hpp) sit beside their callers. Configuration verifies both source hashes against their original manifests; historical build scripts use the same files. There is no second implementation or symlink. |
| Other mathematical models | Non-house directories under `include/mcr/` and `src/` implement the rational A0/A1/A2 geometry, traversal, rendering, propagation, feasibility and support queries. These exact discrete models are built and tested in development; they do not score calibrated screenshots. |
| Protocols, fixtures and oracles | [apps/](../apps/) preserves original paths for the live protocol, asset lock and independent house-grading chain. [reference/](../reference/) keeps the entire hash-locked Phase A oracle, including its data. [examples/](../examples/) and [tests/](../tests/) contain regression fixtures and checkers. |

The earlier PNG and partial-observation commands live in [tools/png_demo/](../tools/png_demo/). The Python capture-kit, PNG fixture and observation drivers in `tools/` still exercise those regressions; `capture_common.py` is also hash-locked by the scientific oracle. The A1 benchmark in [tools/benchmarks/](../tools/benchmarks/) serves its registered smoke test. [experiments/small_house_preflight/](../experiments/small_house_preflight/) remains because the house freeze includes its source.

The runtime card and freeze remain in `apps/house_opening/`, the board in `apps/house_scale/capture/` and the asset manifest in `apps/vanilla_face/`. Moving these files would break relative lookups or published identities. The renderer and search have no dependency on `tools/`, the archived experiment runners, or historical predictions.

## Development and verification

| Task | Command or starting point |
|---|---|
| Full development suite, including Python oracle, PNG demo and A0/A1/A2 acceptance | Install Python 3.10+ with NumPy. Run `cmake --preset release`, `cmake --build --preset release`, `ctest --preset release --parallel 2`. `a2-sanitize` runs the full sanitizer configuration. To include the optional real-asset memory fixture, run `python3 tests/house_render/portable_inputs.py --assets "$ASSETS" --out build/renderer-fixture/assets.inc` and configure with `-DMCR_HOUSE_TEST_EMBED="$PWD/build/renderer-fixture"`. |
| Native development tests only | Use configure/build/test preset `native-dev`. Its name explicitly selects native checks; the full `release` suite also runs cross-language and historical demo checks. |
| Replay and diagnostic CLIs without tests | Configure with `-DMCR_BUILD_REPLAY_TOOLS=ON`, build `mcr_house_render` and `mcr_house_search`. The [renderer replay tool](../tools/house_render/) can dump geometry/layers and compare frozen gains; the [search replay tool](../tools/house_search/) accepts prepared factors. Neither is a production intake/export route. |
| Independent house verification | [Stage 4 acceptance driver](../tests/house_native/accept.py) invokes the unchanged [scientific grader](../apps/house_opening/grade.py), separate bounds checker and [Java structure decoder](../apps/house_export/ReadStructure.java). See [inputs and commands](history.md#reproduce-the-genuine-house). Python/NumPy/SciPy/Pillow, the checker's native shared libraries and a JDK are external verification requirements only. |
| Filesystem-disabled WebAssembly | With Emscripten and Node, run `sh tests/house_search/wasm-smoke.sh`; supply `MCR_HOUSE_TEST_EMBED` for the locked full-house raster checks. [CI](../.github/workflows/ci.yml) also builds/tests Windows and the full Linux release configuration. |

## What an export establishes

The frozen house profile assumes the published 640×480 camera and 150 candidate cells, each admitting all 13 legal states. Three directions are south/east/down; four adds up. North and west remain unsupported. The mask is determined by possible geometry and directions. The objective is the eligible-pixel integer twice-Huber RGB loss with coherent variants. Individual searches retain their 30,000-node / 90-second budgets. An unresolved search retains its frontier; no unresolved unrestricted result is exported as certified.

Supported-only places a state, including explicit air, only if it is fixed in every joint optimum. A complete witness places the solver's selected optimum, including choices the image does not distinguish. Neither mode fills from the generating house. A solver certificate and an independent verification report are different artifacts. The genuine trials' **PARTIAL** appearance grades still apply; exact optimization does not establish a perfect color model.
