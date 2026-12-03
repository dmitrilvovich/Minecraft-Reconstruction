# C++23 migration checkpoints

The native migration is complete. [Production architecture, build and usage](architecture.md) · [scientific history and reproduction](history.md) · [original migration guide at Stage 4](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/docs/cxx23-migration.md).

## Run the native stage

Stage 1 moved exact first-hit scoring, bounds, budget handling and disjoint optimal sets to C++. [Published oracle, factors, results and traces](../results/cxx23-house-search/). For diagnostic replay:

```sh
cmake -S . -B build/replay -DMCR_BUILD_REPLAY_TOOLS=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build/replay --config Release --target mcr_house_search mcr_house_render
tar -xJf results/cxx23-house-search/prepared-factors.tar.xz -C "$NEW_FACTOR_DIR"
build/replay/mcr_house_search "$NEW_FACTOR_DIR/four/footprint/a/factors.txt" - result.json trace.json
```

## Run from projected layers (Stage 2)

Stage 2 replaced Python factor compilation with `compile_image`, taking projected layers, measured background and one target. [Layer format, differential results and replay instructions](../results/cxx23-house-factors/). `mcr_house_search` remains available for those inputs.

## Run directly from the original images (Stage 3)

Stage 3 resolved pinned assets, camera/geometry, coherent appearance layers and calibration from isolated oak controls. [Raster/depth equivalence, independent checks and replay commands](../results/cxx23-house-render/). `mcr_house_render` exposes these intermediate checkpoints; use production for complete capture ZIPs.

## Native screenshot to Minecraft

Stage 4 connected intake, calibration, rendering, factor construction, certified search, sealed diagnostics and supported-only/complete-witness export. [Build and run the production command](architecture.md#build-and-run). [Published pack, measurements and independent Java/proof verification](../results/cxx23-house-native/). No Python or Java is required for this path.
