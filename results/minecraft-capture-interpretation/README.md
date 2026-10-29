# Executed first-real-capture integration

The [implementation guide](../../docs/minecraft-capture-interpretation.md) documents
the fixed policy, reproducible command, exact supported states and limitations.
This is same-image exploratory calibration, not independent real-game validation.

- `real/`: complete output of the published CLI invocation: original PNG, unchanged
  raw crop, actual camera/context/calibration, RGB/omission records, submitted
  observations, conditional inference, admission mask, logs and per-file hashes.
- `validation.json`: final 60-check adapter suite, five independent exhaustive
  references (6,561 worlds each), and all 36 feasible real-capture worlds.
- `ctest.log`, `ctest.xml`: all 17 focused suites passed; no benchmark or historical
  acceptance/scaling collection was selected.
- `ctest-final.log`, `ctest-final.xml`: targeted rerun after adding the full
  material-swap UNSAT fixture; the final adapter suite passes.
- `build*.log`, `build-identity.json`: compiler/toolchain/application hashes and
  preserved core/reference identities. Tests and the demo ran in the development
  environment; no user-side test was required.
- `checkpoint-manifest.json`: exact bytes/SHA-256 for files added or changed in
  this checkpoint, excluding the manifest itself.

Admitted: **2,798** (2,366 background, 219 stone, 213 oak). Omitted: **1,298**.
The admitted constraints are **SAT**, with **36** feasible worlds. The generating
scene remains feasible; all eight cells are ambiguous. Every cell's legal geometry is intersected
by at least one admitted ray, and no cell is freely variable over all three
states. Exactness applies to admitted labels and declared camera, not every raw
Minecraft RGB pixel. The complete marginal supports do not imply independent
per-cell choices.

Original first-capture diagnostic evidence is separately preserved in
[`../minecraft-first-capture-review/`](../minecraft-first-capture-review/), including
its unchanged report, pixel table, images, source review and archive. Statements
there about no implementation or solver calls describe that earlier review only.
