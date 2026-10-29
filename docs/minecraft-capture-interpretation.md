# First real Minecraft capture: conditional exact reconstruction

The original user-provided Java Edition **1.21.1** F2 screenshot now runs through
a conservative, explicit appearance adapter into the unchanged exact A2 solver.
It was captured using **`setup_mixed`**, with air, oak bottom slabs and stone top
slabs. This is **exploratory same-image calibration**, not independently validated
real-game compatibility. The known generating scene is used only in the separate
validation test, never to classify pixels, select rays, or restrict solver domains.

The result is **SAT for 2,798 admitted observations**. Independent exhaustive
enumeration of all 6,561 legal worlds finds **36 feasible scenes**, including the
generating truth. Every cell remains ambiguous. The result does not claim to
reproduce all original RGB samples, resolve omitted pixels, or recover a unique
ground-truth scene.

## Run the complete file pipeline

Requirements: C++20 compiler, CMake 3.20+, Ninja and Python 3.10+ standard library.
The existing vendored PNG/JSON dependencies are unchanged. No new Python package
is required by the adapter or tests.

```sh
cmake --preset png-demo
cmake --build --preset png-demo --parallel 2
ctest --preset png-demo --parallel 2
python3 tools/reconstruct_capture.py \
  --image examples/minecraft-capture/first-real/original.png \
  --camera examples/minecraft-capture/first-real/camera.json \
  --context examples/minecraft-capture/first-real/capture-context.json \
  --calibration examples/minecraft-capture/first-real/calibration.json \
  --binary build/png-demo/mcr_reconstruct_observations \
  --output-dir reconstruction-real
```

Use a new output directory. A complete SAT **or UNSAT** result exits 0; invalid
input/execution failure exits nonzero and is never converted to UNSAT. The wrapper
has a 60-second safety timeout, not an experimental timing budget. No timing or
scaling study is run. `mcr_reconstruct --image ...` retains its exact-color contract
and still rejects this original crop. The new executable accepts only a strict
list of admitted pixel coordinates and labels; unknown entries must be absent.

## Two camera records, never substituted

The original kit at `0098f672b4796066420c1ad638354f5783bfa941` used integer
X/Z tokens in `teleport @s 1 79.38 14 180 0`. Java's coordinate parser adds 0.5
to those two coordinates. The source review is preserved in
[the first-capture evidence](../results/minecraft-first-capture-review/).

| Image/setup | Teleport tokens | Nominal world eye | Model eye |
| --- | --- | --- | --- |
| Existing screenshot | `1 79.38 14` | `(1.5,81,14.5)` | `(0.5,1,14.5)` |
| Corrected future kit | `1.0 79.38 14.0` | `(1,81,14)` | `(1,1,14)` |

Both `camera_on` and the repeating `tick` command, plus their generator and ZIP,
now use decimals. The kit regenerates byte-for-byte in its test. The corrected
commands have not yet been exercised in a second actual game capture. The resource
pack and block arrangement did not change.

The adapter validates the historical camera's SHA-256 against the capture context,
checks its center against the declared teleport semantics and world reflection,
and enforces the nominal axis basis, `fx=fy=240`, `cx=cy=32`, original 640x480 image
and exact central `[288,208,64,64]` crop. The historical context is also bound to
the original PNG hash. Future explicitly declared contexts can leave that source
hash null, but these checks do not prove what camera was actually used in a new
image. No camera fitting, FOV tuning, resampling or recentering occurs. The real
eye and GPU matrix remain floating approximations to these nominal rational rays.

## Appearance policy and uncertainty

`calibration.json` is a versioned **finite RGB allowlist with tolerance zero**:

- Oak: two observed brown triplets, plus the authored nominal oak color.
- Stone: two observed neutral-gray triplets, plus nominal stone.
- Background: the 56 observed sky triplets, plus nominal synthetic background.
- Everything else: unknown. Duplicate or overlapping class entries are rejected.

The foreground colors differ by at most four channel units from the authored
pack textures. The known controlled palette, texture identities, and distinct
raw histogram groups motivate the material interpretation; no predicted per-pixel
labels are consulted. Background classification assumes the declared empty scene
surroundings and excludes arbitrary blue colors. This is not a general sky detector.
No nearest-color assignment, adaptive threshold, fitted lighting transform or
automatic calibration is present. The exact allowlist, source image hash, required
resource-pack hash, calibration status and parameters are recorded in every result.
The tool cannot verify which resource pack was actually active in Minecraft.

This narrow policy deliberately generalizes poorly: an unlisted color remains
unknown even if it looks very similar. Conversely, an unrelated object with an
allowlisted color is not distinguishable by RGB alone. The no-extra-geometry,
flat-pack, known-palette capture assumptions are essential. The first image was
used for exploratory calibration; synthetic tests cannot turn it into an
independent real-game validation sample.

The rules and hashes were recorded in
`results/minecraft-first-capture-review/interpretation-policy-before-inference.json`
before the first integrated solver call. They were not relaxed after seeing SAT.

## Edge exclusion without truth

Two fixed criteria omit samples:

1. Pixel centers within one pixel of **any projected edge of either allowed slab
   state in any of the eight cells**, including hidden or absent candidates. This
   is a union of legal domain geometry, not a projection of the expected scene.
2. A radius-one image neighborhood containing a different appearance class or
   unknown sample, or crossing the crop border. This rejects class transitions,
   mixed/uncalibrated neighborhoods and incomplete edge context.

Uncalibrated RGB is independently an omission reason. All reasons are preserved
per pixel and can overlap. The known grazing pixel `(23,23)` in the crop is omitted
by the general geometric band; there is no coordinate exception. One-pixel guards
are an engineering precaution, not a certified error bound for arbitrary GPU
rasterization or camera errors. Dropping edge evidence costs identifiability;
the policy intentionally retains that ambiguity rather than forcing labels.

## Actual result

| Observation | Count |
| --- | ---: |
| Admitted background | 2,366 |
| Admitted stone | 219 |
| Admitted oak | 213 |
| Total admitted | **2,798** |
| Omitted | **1,298** |
| Original crop | 4,096 |

Omission flags: 1,046 geometric-edge pixels and 776 image-transition/incomplete-
neighborhood pixels, with overlap. All source colors are in this same-image
allowlist, so no real sample has the uncalibrated-RGB flag; omissions are edge/
neighborhood uncertainty. The mask and all original RGB values are preserved.

In cell-ID order `id=(x*2+y)*2+z`, one verified simultaneous witness is:

```text
[bottom_slab, top_slab, top_slab, top_slab,
 bottom_slab, bottom_slab, bottom_slab, top_slab]
```

Here bottom slab means **oak**, top slab means **stone**. This witness differs
from the generating scene in cells 3 and 4. It is a valid solution, not a recovery
claim. Independent reference evaluation checks every admitted label.

| IDs | Positions | Exact supported states for each cell |
| --- | --- | --- |
| 0, 1 | `(0,0,0)`, `(0,0,1)` | oak bottom slab or stone top slab |
| 2, 3 | `(0,1,0)`, `(0,1,1)` | air or stone top slab |
| 4, 5 | `(1,0,0)`, `(1,0,1)` | air or oak bottom slab |
| 6, 7 | `(1,1,0)`, `(1,1,1)` | oak bottom slab or stone top slab |

No cell is uniquely determined or completely unconstrained. Every cell is
intersected by an admitted ray; none allows all three states. The reference also
checks for cells freely variable over all three states in every feasible context
and finds none. **The marginal choices are coupled:** arbitrary combinations are
not necessarily feasible. The exhaustive evidence lists all 36 joint solutions.

## Evidence and validation

[`results/minecraft-capture-interpretation/`](../results/minecraft-capture-interpretation/)
contains the executed pipeline outputs, validation records, build identity and
hashes. `result.json` joins provenance and conditional inference; `pixels.jsonl`
records every source coordinate/RGB, appearance class, admitted label and omission
reason. `observations.json` is exactly the file received by the C++ application.
The application independently checks its witness using primitive AABB rendering.

All **17 focused CTest suites passed**. The final extended adapter suite passes
**60 checks**, including full file-pipeline execution and deterministic artifacts,
the real capture, an independently forward-rasterized synthetic fixture, swapped
materials yielding UNSAT, unknown images retaining all 6,561 worlds, overlapping
calibration rejection, unlisted/blended color rejection, incorrect camera/FOV
rejection, explicit grazing exclusion, malformed observation rejection, and exact
PNG-mode regression. Independent raw rational rays/AABBs exhaustively compare
the witness and every marginal support for five admitted-constraint cases.

The reference is test-only and imports no production traversal, adapter geometry
mask or frozen Python reference. Truth is read only after admission and solver
execution for the separate generating-scene feasibility check. Accepted solver
sources, frozen references and suspended scientific experiment artifacts remain
unchanged. The original review and raw screenshot are preserved, not rewritten.

## Remaining validation

A **second independent real screenshot is required** before claiming reliable
compatibility. Use the corrected kit and record actual settings, evaluate the
already-declared calibration without tuning against that image's truth or SAT
outcome, and disclose any unknown coverage. If the profile is insufficient, record
that failure and validate any revised calibration on a further held-out capture.
Independent physical camera/appearance calibration and coverage across renderer
settings remain open. Automatic camera recovery, arbitrary textures, larger
volumes, neural classification and scaling experiments remain out of scope.
