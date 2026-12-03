# Native Java 26.3 camera, appearance and calibration — Stage 3

The C++23 executable reconstructed the two genuine house images from their original PNG buffers, the four fresh control pairs, known camera and ledger, and the original 32 locked game assets. All **eight objectives** were byte-identical to the published factors. All **80** searches were certified, and the unchanged independent checker reproduced its prior proof report byte for byte. No saved image layers, fitted gains, factors, incumbent or paired house target were supplied to a native search.

This compares implementations. It does not constitute a new capture or change any of the eight [historical PARTIAL appearance verdicts](../house-opening-real/attempt-02/). The three-direction model still cannot distinguish the entrance; the four-direction model recovers it with the original margins and hidden alternatives.

## Geometry and appearance

The earlier rational C++ camera uses upward rows and half-open boxes. The native calibrated camera preserves the historical downward screen rows, pixel centers, axial depths, parallel-axis rules, face tie order, interval tolerance and footprint horizon. The eight projected corners must enclose the box inside the working rectangle in front of the camera. Per-cell tangent (bit 1), horizon (bit 2) and unsupported-face (bit 4) exclusions are applied before color sampling; Stage 2 intersects the cell masks before scoring. Excluded or hidden geometry does not constrain a block to air.

The [geometry comparison](geometry.json) tested the full 256×256 crop across 150 cells and three shapes: **29,491,200 pixel/shape classifications**. The 63,929 candidate indices, all hit/miss classifications, face IDs, exclusion flags/reasons and the order on every eligible ray with multiple owners matched the frozen dense Python calculation. On this Linux build all **274,480 finite entry/exit depths** were bit-identical (maximum absolute difference **0**, maximum **0 ULP**). There were 1,262 eligible multi-owner rays in the three-direction model and 10,224 in the four-direction model. The only house exclusions were 9,316 crop centers admitting a possible uncalibrated face in the three-direction profile; none in the four-direction profile. Synthetic edge cases separately exercise tangency, ties, parallel rays, horizon crossings and geometry rejection.

Model preparation verifies the published lock, canonical JSON and decoded 16×16 opaque RGBA. It resolves model parents, inherited texture slots, per-face UV rectangles, mirrored models and the pinned Y=180° block variants. Stone's four cube appearances remain variants of one state. The projective nearest/footprint code is the [unchanged C++ sampling implementation](../../apps/faces/filter.cpp), directly linked. The historical south camera keeps its integer stencil; the other cameras keep quarter-texel stabilization before gain application and nearest-even RGB8 rounding. The render core has no file API, dynamic loader, Python or numerical framework.

| Direction profile | Sampler | Eligible pixels | Groups per target | Open optimum | Filled optimum |
|---|---|---:|---:|---:|---:|
| South/east/down | Nearest | 297,884 | 111 | 153,323 | 153,323 |
| South/east/down | Footprint | 297,884 | 111 | 23,250 | 23,250 |
| South/east/down/up | Nearest | 307,200 | 2,190 | 1,096,746 | 1,062,147 |
| South/east/down/up | Footprint | 307,200 | 2,190 | 211,345 | 205,119 |

With frozen gains **and again with independently fitted native gains**, all four complete binary layer dumps matched the [Stage 2 archives](../cxx23-house-factors/projected-layers.tar.xz), including every cell mask, index, depth, and all 16 appearance columns. Each pass compared **12,274,368 RGB8 channel values**, with **zero differences**. The supplementary [historical camera checks](small-views.json) cover both samplers on the ten-cell straight-south doorway and the three-cell oblique fixture with visible undersides. They compare layers only and do not regrade either experiment.

## Calibration

For each face, the model and the measured empty/oak difference had to cover exactly the centered 80×80 silhouette and expose the intended normal. The fit used only the inner 76×76 pixels (5,776 per direction) and its own oak/background pair. All twelve fitted gains, all channel MAEs, sample counts and original PNG hashes exactly matched the sealed Python diagnostics. Values below are rounded for readability; [full-precision values and input hashes](equivalence.json) are retained.

| Face | Fitted gain R / G / B | Control MAE R / G / B, RGB8 |
|---|---|---|
| South | 0.799609 / 0.803444 / 0.809714 | 0.100935 / 0 / 0 |
| East | 0.602374 / 0.603071 / 0.609637 | 0 / 0 / 0.141967 |
| Down | 0.500125 / 0.501407 / 0.505307 | 0.195637 / 0 / 0.242902 |
| Up | 1 / 1 / 1.004383 | 0 / 0 / 0.453947 |

No target enters the gain fit. North and west have no measured control and remain unsupported in both house profiles.

## Search, performance and portability

Each fresh native solve received the extracted game assets, camera/ledger, original control directory, one measured background, one target, and its legal starting domain. The optional conditional domain files were generated by the native adapter from the frozen protocol and checked against the published domain vectors. All 13 states were available at each of 150 cells in the unrestricted runs. The Stage 1 solver and Stage 2 factor compiler were unchanged.

All factor bytes, including every ordered group, hit mask, background, variant cost and constant, agreed. The independent pixel-space checker rebuilt its own geometry/appearance and verified **8,180 trace nodes** across eight unrestricted and 72 conditional searches. Every non-clock result field, ordered trace, witness, coherent variant, joint optimum box and marginal support matched. Three budget controls also reproduced the exact pending frontiers (one, ten, one) and correctly remained UNRESOLVED. [New traces and symbolic sets](native-searches.tar.xz) · [independent verification](proof-replay.json).

The 80 sequential, separate PNG-to-search command durations summed to **43.69 s** on this Linux host (median **0.500 s**, range **0.145–2.988 s**). Each invocation repeated calibration, preparation and input reads. Total instrumented time: **7.01 s** calibration, **0.36 s** house geometry, **24.56 s** appearance, **1.47 s** house frame decoding, **1.01 s** factors, **8.86 s** constructing the Problem, searching and writing its output. The external total also includes asset/config reads, process launch and cleanup; it excludes the independent audit and the three truncation runs. These measurements are not a speedup comparison. [Per-command and phase measurements](equivalence.json) · [test and archive inventory](validation.json).

The Windows and WebAssembly tests resolve the same real asset bytes and match the complete four-house-layer discrete fingerprints from the published references. Those fingerprints cover per-cell eligibility, every candidate index, the three shape hits and all RGB8 columns. They deliberately exclude binary64 depths: exact depth comparisons above are from Linux. The smoke test also checks four independently constructed oak controls and runs calibration through proof on synthetic PNG-sized buffers. WebAssembly runs under Node with filesystem support disabled; this does not certify all 80 genuine searches on every host. The [workflow](../../.github/workflows/ci.yml) retrieves just the pinned asset files for these tests. No capture, game texture or embedded asset header is redistributed here.

## Reproduce

To build and run from native PNG buffers without Python, see the [CLI and in-memory API](../../docs/cxx23-migration.md#run-directly-from-the-original-images-stage-3). The standalone native program needs only the extracted, locked Java 26.3 game assets and the declared originals. Capturing, restoring and verifying the published research evidence are separate operations.

For differential and independent verification, restore the [original blind run](../house-opening-real/attempt-02/#proof-runtime-and-reproduction); use an untouched checkout of `62fa0fdcafa9a6fafcc2dada16527ff1b193e2db` as `FROZEN` and run `sh apps/house_opening/build.sh` in that checkout. With Python assertions enabled, NumPy, SciPy and Pillow for the **test harness only**, set `CLI` to the native executable, `ASSETS` to the original asset directory, `BLIND` to the restored blind tree and `OUT` to a fresh scratch directory. From this checkout:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$OUT"
BOARD=apps/house_scale/capture/board.json
"$CLI" geometry "$BOARD" "$OUT/geometry.bin"
python3 tests/house_render/geometry.py --root "$FROZEN" --board "$BOARD" --native "$OUT/geometry.bin" --out "$OUT/geometry.json"
python3 tests/house_render/accept.py --binary "$CLI" --blind "$BLIND" --assets "$ASSETS" --out "$OUT/cases"
python3 tests/house_search/replay.py --root "$FROZEN" --blind "$BLIND" --manifest results/house-opening-real/attempt-02/blind-seal.json --assets "$ASSETS" --native "$OUT/cases/native" --out "$OUT/proof.json"
cmp "$OUT/proof.json" results/cxx23-house-render/proof-replay.json
python3 tests/house_render/small_views.py --root "$FROZEN" --assets "$ASSETS" --binary "$CLI" --gains "$BLIND/four/gains.json" --out "$OUT/small"
```

The native child processes in the Linux acceptance driver run with an empty PATH and no Python or library path. The harness gives archived layer/factor files only to the comparison code. For the optional portable test, generate the test-only include with `python3 tests/house_render/portable_inputs.py --assets "$ASSETS" --out "$OUT/embed/assets.inc"`, configure CMake with `-DMCR_HOUSE_TEST_EMBED="$OUT/embed"`, and run `house_render_portable` via CTest (or use the same directory as the `MCR_HOUSE_TEST_EMBED` environment variable for the Wasm smoke script). The test embeds raw game file bytes, never resolved recipes or expected pixel colors. The independent fingerprint computation is in [layers.py](../../tests/house_render/layers.py).
