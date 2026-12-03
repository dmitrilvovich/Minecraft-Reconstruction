# Native image factor construction — Stage 2

All eight 150-cell house objectives produced from projected layers in C++23 match the frozen Python implementation **field for field and byte for byte**. The native solver then certified all 80 original searches from those layers. The unchanged independent image-space checker verified all 8,180 trace nodes. The proof report itself has the [same SHA-256](validation.json) as in [Stage 1](../cxx23-house-search/). This is a migration result on the original observations; the eight [official PARTIAL grades](../house-opening-real/attempt-02/) are unchanged.

## What matched

Each row is one target and sampler. An owner entry contains a cell ID, a 13-state hit mask and 16 integer appearance costs. Group counts exclude the background-only constant. “Active” means an eligible pixel with at least one possible owner; many eligible pixels can only see the measured background.

| Directions | Sampler | Target | Eligible / active pixels | Ordered groups | Owner entries | Variant costs | Unrestricted optimum |
|---|---|---|---:|---:|---:|---:|---:|
| Three | Footprint | Open | 297,884 / 3,039 | 111 | 398 | 6,368 | 23,250 |
| Three | Footprint | Filled | 297,884 / 3,039 | 111 | 398 | 6,368 | 23,250 |
| Three | Nearest | Open | 297,884 / 3,039 | 111 | 398 | 6,368 | 153,323 |
| Three | Nearest | Filled | 297,884 / 3,039 | 111 | 398 | 6,368 | 153,323 |
| Four | Footprint | Open | 307,200 / 12,355 | 2,190 | 16,135 | 258,160 | 211,345 |
| Four | Footprint | Filled | 307,200 / 12,355 | 2,190 | 16,135 | 258,160 | 205,119 |
| Four | Nearest | Open | 307,200 / 12,355 | 2,190 | 16,135 | 258,160 | 1,096,746 |
| Four | Nearest | Filled | 307,200 / 12,355 | 2,190 | 16,135 | 258,160 | 1,062,147 |

Across the eight comparisons: **9,204 groups, 66,132 ordered owner entries, 1,058,112 variant costs**, and eight identical constants (zero on these captures). The three-direction mask sees up to nine possible owners on one ray; the four-direction mask sees up to eleven. The two three-direction targets produce identical factor bytes within each sampler. The four-direction targets do not. Full-factor and mask digests are recorded [per input](equivalence.json).

1. **Before grouping:** the test intercepts the historical renderer at its per-cell layer boundary. Each of four layer buffers has 150 cells and 63,929 projected samples. The fixture writer cannot call the reference factor compiler. The plate, each individual target, directional gains and freeze identities come from the [original seal](../house-opening-real/attempt-02/blind-seal.json). No hit masks, costs, owner order or search result enter the C++ builder.
2. **Exact objective:** the C++ intersection matches the frozen candidate mask at every crop coordinate. The test separately rehydrates the raw layers into the original Python compiler and compares every ordered group, background, cell, hit mask and cost. It also compares the entire native factor serialization against the eight *previously published* Stage 1 files. The three checks catch different failures: coordinate drift, reduction/ordering errors and unintended changes in fixture generation.
3. **Direct solve and independent proof:** each call to `--image` reads one target, its plate, projected layers and its declared domain; constructs a Stage 1 `Problem` in memory; and invokes the unchanged solver. No reference factor file or incumbent is passed. The independent checker reconstructs the projection and appearance from the original images/assets. It verifies all eight unrestricted and 72 conditional optima, coherent witnesses, reductions, bounds, strict pruning, exact disjoint boxes and the union of winning entrance classes. Every ordered trace and every non-clock result field matches. The three pre-existing interruption controls also reproduce their exact frontiers: one pending box at zero nodes, ten at one node, and one at zero seconds. They do not report a certified count or marginal supports.
4. **Edge cases:** hand-specified fixtures independently check the two sides of the Huber threshold, all 16 cost columns, nonzero constant and active background, crop stride, intersection of two different masks, excluded overlaps, touching/tolerated and rejected intervals, equal-depth rejection, lexicographic prefix order and repeated owners. A two-ray case where independent texture choices would score zero scores **96** with a coherent variant; its hidden cell still admits all 13 states. Another accumulates a background cost of **4,819,212,048** with zero active groups. An unscored pixel or absent/occluded owner never fixes a cell to air.

The 80 native command times summed to **9.47 s** (median **0.043 s**, range **0.019–2.527 s**) on this Linux host. These are separate process measurements including input reads, factor construction, search and output writes. The three intentional interruptions are excluded from that summary. [Individual command timings](equivalence.json) and [solver clocks](native-searches.tar.xz) are retained. These times do not include the upstream renderer or the independent audit and are not a speedup comparison.

Linux Release: **39/39 CTest** passed with the Python regression oracles enabled. The two new factor tests also passed ASan/UBSan (leak detection disabled; no leak-check claim). A separate CMake build without Python discovery solved the genuine four-direction footprint/open input under an empty PATH, with the same non-clock fields and trace as the standalone CLI. The Windows job exercises both the in-memory builder and the file adapter; the Emscripten/Node job exercises the builder and solver with the filesystem disabled. See [build evidence](validation.json) and the [Actions workflow](../../.github/workflows/ci.yml) for the run on the publishing commit.

## Reproduce

- [Projected inputs](projected-layers.tar.xz): four pre-grouping layer buffers, input identities, ten domain vectors and member SHA-256 values. The game assets and original screenshots are not redistributed here.
- [Native outputs](native-searches.tar.xz): all 83 result/trace pairs and their SHA-256 values. [Proof replay](proof-replay.json) is the report emitted by the independent verifier in this run.
- [Equivalence and timings](equivalence.json) · [archive hashes, totals and build details](validation.json) · [memory API, interchange format and CLI](../../docs/cxx23-migration.md#run-from-projected-layers-stage-2).
- [Layer capture](../../tests/house_factors/capture_layers.py) · [field comparison and native searches](../../tests/house_factors/accept.py) · [unchanged checker driver](../../tests/house_search/replay.py).

For a native house search **without rerendering**, extract the projected inputs and decode the sealed PNG plate and target to unpadded RGB8. The following example uses Pillow only for the one-time PNG conversion; the native process needs only the resulting bytes. Set `BLIND` to the restored blind directory and `NATIVE_CLI` to the executable built as in the [migration guide](../../docs/cxx23-migration.md#run-the-native-stage). Use fresh output paths.

```sh
mkdir /tmp/mcr-layers
tar -xJf results/cxx23-house-factors/projected-layers.tar.xz -C /tmp/mcr-layers
(cd /tmp/mcr-layers && sha256sum -c SHA256SUMS)
python3 - "$BLIND" /tmp/mcr-layers <<'PY'
from hashlib import sha256
from pathlib import Path
from PIL import Image
import json, sys
blind, out = map(Path, sys.argv[1:])
for name, ids in json.loads((out / 'inputs.json').read_bytes())['images'].items():
    png = blind / 'originals' / (name + '.png')
    assert sha256(png.read_bytes()).hexdigest() == ids['png_sha256']
    with Image.open(png) as im:
        assert im.size == (640, 480)
        rgb = im.convert('RGB').tobytes()
    assert sha256(rgb).hexdigest() == ids['rgb_sha256']
    (out / (name + '.rgb')).write_bytes(rgb)
PY
R=/tmp/mcr-layers
"$NATIVE_CLI" --image "$R/four/footprint.mcrl" "$R/empty_house.rgb" "$R/a.rgb" - /tmp/mcr-open.json /tmp/mcr-open-trace.json
```

To regenerate the intermediates, compare every factor and replay all proofs, restore the [as-received capture](../house-opening-real/attempt-02/#proof-runtime-and-reproduction). Build `sh apps/house_opening/build.sh` in an unmodified separate checkout at `62fa0fdcafa9a6fafcc2dada16527ff1b193e2db` (`FROZEN`); use the locked Java 26.3 assets (`ASSETS`), restored `BLIND`, and Python with NumPy, SciPy and Pillow, **with assertions enabled**. From this checkout:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
MANIFEST=results/house-opening-real/attempt-02/blind-seal.json
python3 tests/house_factors/capture_layers.py --root "$FROZEN" --blind "$BLIND" --manifest "$MANIFEST" --assets "$ASSETS" --out /tmp/mcr-raw
python3 tests/house_factors/accept.py --root "$FROZEN" --raw /tmp/mcr-raw --golden results/cxx23-house-search/prepared-factors.tar.xz --binary "$NATIVE_CLI" --out /tmp/mcr-check
python3 tests/house_search/replay.py --root "$FROZEN" --blind "$BLIND" --manifest "$MANIFEST" --assets "$ASSETS" --native /tmp/mcr-check/native --out /tmp/mcr-proof.json
cmp /tmp/mcr-proof.json results/cxx23-house-factors/proof-replay.json
```

Alternatively use the extracted, hash-verified layer archive and decoded frames as `--raw` to skip only layer generation. Factor bytes, masks, traces and the proof report are reproducible; fresh clock measurements are expected to differ.
