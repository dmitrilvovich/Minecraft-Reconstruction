# Research records and reproduction

The [complete Stage 4 tree](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb) is the archive for material retired from the active checkout. The revision includes source, datasets, raw and failed runs, original relative paths, manifests, documentation and recorded limitations together. It is an ancestor of this cleanup; no history was rewritten. Use a separate checkout to run an original command:

```sh
git worktree add --detach ../mcr-history 5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb
cd ../mcr-history
```

| Study | Where to find the record | How to reproduce or inspect it |
|---|---|---|
| Rational A0/A1/A2 inference | Live [frozen Python oracle](../reference/), [regression checkers](../tests/oracle/); original [designs and correctness gates](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/docs), [A1 benchmark dataset](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results/milestone-2d1-benchmarks) | Run the full development suite on main. At the archive revision run `python3 experiments/verify_benchmark_artifacts.py results/milestone-2d1-benchmarks` to check the saved exhaustive records. |
| A2 scaling, deployment and recovery | [Eight-cell study and raw parts](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results/a2-scaling-8cell), [larger-board protocol series](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/experiments), [stable-host record](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results/a2-scaling-larger-stable-host), [all results, including suspended attempts](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results) | From the archive, `python3 experiments/pack_a2_scaling.py unpack results/a2-scaling-8cell/raw /path/to/new-directory`. Each study's original README explains its inputs and budget. A deployment record is not a completed search. |
| PNG demo and early real capture | Live [demo fixtures](../examples/a2-png/) and [capture fixtures](../examples/minecraft-capture/); archived [executable demo and validation](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results/png-reconstruction-demo) and [first capture review](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results/minecraft-first-capture-review) | Use the full development suite for the PNG regressions. Use the archive for the original installer, interpreted capture and supplementary graphics. |
| One, two and four cells; distance and neutral color | Original [single-face](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/vanilla_face), [two-cell](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/two_cell), [four-cell proofs and timings](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/four_cell/evidence), [distance](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/distance_probe) and [neutral-color](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/neutral_color) studies | Use their capture cards and check commands **in the archive**. Modules imported by the later house/oracle chain and all live freezes still use their published paths on main. |
| Doorway, additional faces and scaling to 150 cells | [Doorway evidence](../apps/doorway/), [face validation](../apps/faces/), [small-house preflight](../experiments/small_house_preflight/), [synthetic house certificates](../apps/house_scale/evidence/), [three-direction real house Attempt 02](../results/house-real/attempt-02/) | The real-house record gives the original ZIP restoration, frozen predictions, audit and proof commands. The INVALID SETUP record stays alongside it. |
| Independent up calibration and entrance evidence | [Gate](../results/up-opening-real/attempt-01/), [real house with open and filled entrance](../results/house-opening-real/), [structure export](../apps/house_export/), [native export and pack](../results/cxx23-house-native/) | Each experiment retains its own freeze, outcomes and restore procedure. The house procedure is below. |
| C++ migration | [Stage guide](cxx23-migration.md), [search](../results/cxx23-house-search/), [factors](../results/cxx23-house-factors/), [rendering](../results/cxx23-house-render/), [native host](../results/cxx23-house-native/) | Original pinned commands remain in the [pre-cleanup guide](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/docs/cxx23-migration.md). The current replay binaries are opt-in development tools. |

## Reproduce the genuine house

Use the operator's original **as-received** ZIP (`$RECEIVED`) and a local extracted Minecraft Java 26.3 asset directory (`$ASSETS`). The [published restore script](../results/house-opening-real/attempt-02/restore.py) checks the original archive, recreates only the recorded filename correction, and verifies the restored PNGs, blind tree and audit. This operation is specific to historical Attempt 02; ordinary native intake must reject the misnamed ZIP. The official experiment is the [pre-capture revision](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/62fa0fdcafa9a6fafcc2dada16527ff1b193e2db) and its eight appearance verdicts remain PARTIAL.

From the current repository root, choose new absolute directories for `$RESTORED`, `$BATCH` and `$AUDIT`:

```sh
python3 results/house-opening-real/attempt-02/restore.py --originals "$RECEIVED" --out "$RESTORED"
cmake --preset production
cmake --build --preset production
build/production/mcr_house_native campaign "$RESTORED/mcr-house-attempt-02.zip" "$ASSETS" apps/house_opening/protocol.json "$BATCH"
sh apps/house_opening/build.sh
python3 tests/house_native/accept.py --run "$BATCH" --historical "$RESTORED" --frozen "$PWD" --assets "$ASSETS" --out "$AUDIT"
```

Only restoration and independent verification use Python; the independent export check also uses Java. The Stage 4 [test isolation helper](../tests/house_native/isolate.sh) runs production with a read-only input and executable. The acceptance driver compares integer objectives, timing-independent results, ordered traces and decoded rasters, replays the mathematical checker, and independently decodes and reprojects the exported structures. Its report describes a retrospective equivalence check, not a new experiment. See the [cleanup validation record](../results/repository-cleanup/validation.json).

The repository does not redistribute the operator's private original ZIP or the game's asset files. A clean checkout can run native and oracle tests without them. The full genuine-capture check requires the matching originals. Keeping a link to a bundle does not make a missing input reproducible on its own.

To check the reported working-tree sizes, count tracked blobs at the two revisions (not the object database, ignored build output, private captures or local assets):

```sh
old=5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb
for ref in "$old" HEAD; do
  git ls-tree -lr "$ref" | awk '{n++; bytes += $4} END {print n, bytes}'
done
git diff --exit-code "$old" HEAD -- README.md reference/python third_party apps/house_export apps/house_opening apps/house_scale results/house-opening-real
```
