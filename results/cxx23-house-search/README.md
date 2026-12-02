# Native C++23 house search — stage 1 equivalence evidence

The C++ search reproduced **all 80** previously certified genuine house searches: eight unrestricted and 72 independently reoptimized entrance classes. It matched every non-timing result field, including scores, variants and witnesses, both root bounds, all reductions and node counts, exact symbolic boxes, counts, supported masks and the entire ordered trace. The only excluded fields were the four measured clock readings; the budgets themselves matched. This compares implementations on the same images; it is not a new capture, a speedup claim or a change to the previous [PARTIAL assessments](../house-opening-real/attempt-02/).

| Directions / sampler | Target | Optimum | Fixed / partial / unrestricted cells | Lower / upper entrance | Exact margin over best wrong entrance |
|---|---|---:|---|---|---:|
| Three / footprint | Open and filled (each) | 23,250 | 41 / 14 / 95 | Both permit all 13 | 0 |
| Three / nearest | Open and filled (each) | 153,323 | 35 / 20 / 95 | Both permit all 13 | 0 |
| Four / footprint | Open | **211,345** | **80 / 8 / 62** | Air / air | **67,502** |
| Four / footprint | Filled | **205,119** | **74 / 3 / 73** | Stone bricks / stone bricks | **89,951** |
| Four / nearest | Open | 1,096,746 | 76 / 12 / 62 | Air / air | 53,505 |
| Four / nearest | Filled | 1,062,147 | 70 / 7 / 73 | Stone bricks / stone bricks | 84,544 |

The four-direction footprint optimum contains exactly 2⁴ × 5⁴ × 13⁶² open scenes or 2 × 5² × 13⁷³ filled scenes. The native code recovered the same **joint** sets, so the generating scenes retain their original membership. No assignment was seeded from a known building or an earlier search result.

## What was checked

1. A test fixture adapter used the frozen Java 26.3 Python renderer, original sealed plate, one target at a time, that profile's sealed control gains and candidate mask. It separately checked the input hashes and calculated eight sets of aggregated ordered-ray factors. Domain files contain only the prospectively declared masks. The native search subprocesses received the factors and domains only; on Linux their PATH, PYTHONPATH and LD_LIBRARY_PATH were empty.
2. The unchanged *independent* verifier rebuilt physical depths and screen-projected texels from the pixels/assets. It did not consume the prepared factor files. It checked feasible witnesses/variants, lower bounds, simultaneous domain reductions, strict node prunes, upper bounds for uniform leaves, exact disjoint partitions and the union of winning entrance classes. All **8,180** native trace nodes across 80 searches verified. No frontier remained. Three additional interrupted runs were replayed to their exact frontiers: zero nodes (one pending box), one node (ten pending boxes), and zero seconds (one pending box). None reported complete support or an optimum count.
3. A standalone C++ test literally enumerated full coherent variant choices in independent first-hit scoring and compared every scene, including **2,197** full 13-state assignments, **243** assignments on a five-owner fixture, and a small case where two optimal joint worlds have the same marginals as four combinations. It checked root and restricted conditional bounds, equality retention, strict trace steps, exact hidden counts `2 × 13^150`, and invalid inputs.
4. Linux GCC 14.2, CMake 4.1.3: **37/37** Release CTest tests passed; the vendored PNG/JSON dependencies and all existing native targets built in C++23 mode. The standalone and CMake no-Python binaries both solved the open-house fixture. The new core tests passed ASan/UBSan. LeakSanitizer could not run under this host's process tracer; only leak detection was disabled for that separate rerun, and no leak-check pass is claimed. The saved Linux build/test evidence does not by itself establish Windows or WebAssembly compatibility. See the [portability commands and CI](../../docs/cxx23-migration.md).

## Reproduce

- [Native inputs](prepared-factors.tar.xz): eight prepared problems, ten domain files, original target/factor identities, and SHA-256 inventory. **No Python, assets or screenshots required** to run these with the [C++23 CLI](../../docs/cxx23-migration.md#run-the-native-stage).
- [Native outputs](native-searches.tar.xz): 83 result/trace pairs including the three budget checks, measured command durations, and SHA-256 inventory.
- [Independent proof replay](proof-replay.json): per-case certified scores, volumes, bound and prune verification, deterministic structural/result digests; retains all three unfinished partitions. The exact boxes and frontier arrays are in the native output archive.
- [Build/test checks](validation.json) · [Archive identities](inventory.json) · [Prior pre-audit seal](../house-opening-real/attempt-02/blind-seal.json).

For the independent pixel-to-proof test, restore the original capture as described in the [frozen evaluation](../house-opening-real/attempt-02/). Build its historical checker and projection libraries in a **separate checkout** at `62fa0fdcafa9a6fafcc2dada16527ff1b193e2db` with `sh apps/house_opening/build.sh`. Use the locked Java 26.3 assets, Python with assertions enabled, NumPy, SciPy and Pillow for this verification only. From the new checkout:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
MANIFEST=results/house-opening-real/attempt-02/blind-seal.json
# FROZEN = historical checkout; BLIND = restored blind/; ASSETS = locked assets.
python3 tests/house_search/prepare.py --root "$FROZEN" --blind "$BLIND" --manifest "$MANIFEST" --assets "$ASSETS" --out /tmp/mcr-prepared
python3 tests/house_search/run_cases.py --binary "$NATIVE_CLI" --prepared /tmp/mcr-prepared --out /tmp/mcr-native-results
python3 tests/house_search/replay.py --root "$FROZEN" --blind "$BLIND" --manifest "$MANIFEST" --assets "$ASSETS" --native /tmp/mcr-native-results --out /tmp/mcr-proof-replay.json
```

The comparison uses the old solver's **sealed results**, not a transliteration as its only oracle. No renderer, calibration, historical result or frozen source changed. Stage 2 should generate the exact same per-group factors from projected layers in C++.
