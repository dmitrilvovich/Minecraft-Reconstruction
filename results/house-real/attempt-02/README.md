# Genuine Java 26.3 house, attempt 02: original PNG retry

**PARTIAL for both samplers.** The two independent searches each certified an exact set of global optima containing the generating house. The scored silhouette was correct in both. Footprint identified six more full stone-brick floor blocks than nearest and more than halved the foreground color error. Neither method met the published color tolerance across the house, or distinguished the entrance or windows from filled openings.

| Frozen result | Footprint | Nearest (control) |
|---|---:|---:|
| Optimal score = generating score (integer twice-Huber, lower is better) | 23,250 | 153,323 |
| Unique / partly constrained / unrestricted cells | 41 / 14 / 95 | 35 / 20 / 95 |
| Exact number of optimal **block-state scenes** | 2⁴ × 5¹⁰ × 13⁹⁵ | 2¹⁰ × 5¹⁰ × 13⁹⁵ |
| Scored occupied blocks uniquely identified, out of 31 | 27 | 21 |
| Scored silhouette mismatches | 0 | 0 |
| Foreground mean absolute RGB8 error | 1.635 | 4.004 |
| Cell-face regions exceeding MAE 1, out of 33 | 29 | 33 |

The [frozen protocol](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/3f0ed41f67658eb048592fc11780bdf581316881/apps/house_scale/capture/CAPTURE.md) requires an optimal generating scene, zero scored silhouette mismatches, and MAE ≤1 on background **and separately on every nonempty generating cell × face** for PASS. These are complete, independently checked searches; neither timed out. The [earlier WebP attempt](../attempt-01/) remains INVALID SETUP. Its evidence and the [opening record for this retry](intake-request.md) are unchanged.

![Original house, scored footprint witness and two spatial error maps. Hatching in the error maps denotes excluded pixels.](comparison.png)

## Intake, calibration and sealing

The operator's original ZIP was 1,589,842 bytes, SHA-256 `7a9b36ed029c4909158f277ee46c16277ab1ad1abffab4c9520bc0de8f3461b2`. It contained exactly the ten required PNGs. Every member passed ZIP CRC, PNG signature and IHDR checks, chunk verification and full decoding: 640 × 480, 8-bit RGBA, fully opaque. Unmodified bytes were passed to the frozen reader. The two house frames were byte-identical, as were the opening and closing empty frames (zero RGB drift). The operator reported use of the frozen profile; the archive contained no separate settings record. Image bytes cannot independently attest to in-game settings.

Only the fresh empty/oak pair for each direction was used to fit its gains. Each silhouette contained exactly the expected 6,400 pixels at x=280…359, y=200…279, with zero missing or extra pixels. All three fits passed the limit of 1 per channel on the 5,776 interior pixels.

| Oak control | Fitted gain (R, G, B) | Interior MAE (R, G, B), RGB8 |
|---|---|---|
| South | 0.799609, 0.803444, 0.809714 | 0.100935, 0, 0 |
| East | 0.602374, 0.603071, 0.609637 | 0, 0, 0.141967 |
| Down | 0.500125, 0.501407, 0.505307 | 0.195637, 0, 0.242902 |

The clean inference checkout was `3f0ed41f67658eb048592fc11780bdf581316881`. The source manifest and all 32 pinned Java 26.3 model/texture resources were verified. Both methods used the frozen eye (8.5, 86.5, 12.5), yaw 146°, pitch 15°, vertical FOV 90°, 150-cell board and 13 legal states per cell. The search used first-hit rendering, coherent variants per cell and the unchanged integer twice-Huber RGB8 score (threshold 8). North, west and up stayed unsupported. No generating placement was supplied to either solver.

Each method ran once in a fresh process with its own 30,000-node / 90-second budget. The [pre-audit receipt](pre-audit-seal.json) was [committed before running the truth audit](https://github.com/dmitrilvovich/Minecraft-Reconstruction/commit/a6cf288f25f5ffd6aad4253aea7ceb3f64a9fd48). It names and hashes every file, including the original PNGs, masks, witnesses, owners, symbolic sets, complete traces, gains and timings:

| SHA-256 manifest | Sealed contents |
|---|---|
| `d284fc2963a1dacfe5aead2f8fd34963e8c285402ee27819223483624f16168d` | 34 files in the frozen run |
| `4dff00f0c34c2bb78c915fe405151e7f7b09ad1334e40c0856f4bcb3e98fb3bd` | Six supplemental blind diagnostics: control measurements, error maps, witness checks and provenance |

## Which blocks does the image identify?

The [footprint cell table](tables/footprint-cells.csv) and [nearest cell table](tables/nearest-cells.csv) give coordinates, generator, witness, scored first-hit count and **every supported state** for each of the 150 cells, including air. For each sampler the optimal set is a **single Cartesian product** of the 150 table rows: pick one listed state from each row and the resulting scene is optimal. Every optimal scene is represented this way. The displayed witness is only one such choice.

| Uniquely fixed by the image and model | Footprint | Nearest |
|---|---:|---:|
| Full stone-brick floor blocks | 9 | 3 |
| Full spruce planks (six corner-post cells and one roof cell) | 7 | 7 |
| Bottom spruce roof slabs | 6 | 6 |
| Full oak wall planks | 5 | 5 |
| Air above the structure (y=85) | 14 | 14 |

All uniquely fixed states agree with the generator. Of 98 occupied generating blocks, 31 own at least one scored pixel. Both witnesses match all 31 block states there, but four of those states are ambiguous under footprint and ten under nearest. Both methods allow full oak or an oak top slab at (2,83,0), and full spruce or a spruce top slab at (1,84,−2), (1,84,−1) and (0,84,2). Nearest also allows either full stone bricks or a bottom stone-brick slab at (2,80,0), (2,80,1), (−1,80,2), (0,80,2), (1,80,2) and (2,80,2). At another ten cells, both allow air or any of the four bottom slabs. The remaining 95 cells admit all 13 states. The footprint set is contained in the nearest set, which is exactly 64 times larger.

**Entrance and windows:** the lower and upper entrance (0,81,2), (0,82,2), and the north, west and east windows (0,82,−2), (−2,82,0), (2,82,0) are among those 95. All **371,293 = 13⁵** assignments to these five cells are simultaneously optimal even holding the other 145 at their generating values. In a post-audit check, filling all five with full stone bricks changed **zero scored RGB pixels** under either sampler. Parts of the outer floor, walls, posts and roof sides are identifiable. The complete stepped roof, interior and openings are not.

## Where the image agrees and disagrees

The target-independent mask retained 297,884 / 307,200 pixels (96.97%), of which 295,993 were background. Of the 10,589 pixels that changed between the genuine empty and house frames, only **1,891 (17.86%)** contributed foreground evidence; the other 8,698 were among the 9,316 excluded centers. A single legal alternative exposing an unsupported normal is enough to exclude a ray, even if the actual block shows a supported face. Down was calibrated but had no scored foreground in this elevated view. North/west/up had no eligible evidence.

| Generating region | Pixels | Footprint MAE | Nearest MAE | Footprint signed R, G, B | Nearest signed R, G, B |
|---|---:|---:|---:|---|---|
| South | 1,215 | 1.452 | 4.057 | +1.104, +1.249, +1.618 | +0.422, +0.765, +1.247 |
| East | 676 | 1.962 | 3.907 | +1.078, +1.609, +1.979 | +0.607, +1.163, +1.490 |
| All scored foreground | 1,891 | 1.635 | 4.004 | +1.095, +1.378, +1.747 | +0.488, +0.907, +1.334 |
| Scored background | 295,993 | 0 | 0 | 0, 0, 0 | 0, 0, 0 |

Signed values are observed minus predicted, in RGB8 units. The independent grader found no errors in foreground/background silhouette. Across the complete optimum sets there were no disagreements about first-hit owner or normal on scored rays. Nonetheless, 1,841 footprint pixels and 1,860 nearest pixels differed from the observation in at least one channel. Footprint exceeded the region threshold on 11/14 south and 18/19 east regions; nearest exceeded it on all 14 south and all 19 east. The largest footprint region MAE was 2.867 on 10 east pixels at (2,84,0); nearest's largest was 5.005 on 140 south pixels at (2,80,2). Calibration success on isolated oak did not establish the required color accuracy on the house. These measurements do not identify a physical cause.

The [per-cell errors](tables/appearance-by-cell.csv), [per-cell and face errors](tables/appearance-by-cell-and-face.csv) and [face totals](tables/appearance-by-face.csv) include counts, absolute and signed channel errors for both generator and witness. Regions with no eligible observations have no error estimate. The error image above shows the maximum channel error for visualization; the acceptance decision uses regional mean absolute error.

## Search, certificate and timing

The mask contained 3,039 rays with a possible block owner, in 111 groups; 389 rays had more than four possible owners, with a maximum of nine. The independent checker rebuilt projected coverage, first-hit depths and sampled appearances; it refit calibration, checked coherent variants, rescored the witness and generator, replayed each strict exclusion and checked the remaining box. It accounted for **all 13¹⁵⁰** block-state scenes by counts, without enumerating them. The 1,804 complete scene evaluations per method include the solver's search for a witness; they are not the number of scenes covered by the certificate.

| Measured quantity | Footprint | Nearest |
|---|---:|---:|
| Initial all-air feasible score | 10,851,012 | 10,851,012 |
| Initial lower bound | 21,332 | 153,311 |
| Final lower = upper = witness = generator | 23,250 | 153,323 |
| Visited proof nodes / branch prunes / uniform boxes | 1 / 0 / 1 | 1 / 0 / 1 |
| Bound calls / strictly excluded state values / reduction rounds | 7 / 616 / 3 | 6 / 610 / 2 |
| Complete score evaluations / unresolved boxes | 1,804 / 0 | 1,804 / 0 |
| Prepare per sampler | 13.910 s | 13.239 s |
| First feasible witness / first ultimately optimal witness, from search start | 0.214 / 0.552 ms | 0.595 / 0.776 ms |
| Global certification from search start | 43.966 ms | 47.708 ms |
| Full solver command, wall clock | 14.30 s | 13.54 s |
| Peak resident memory | 76,084 KiB | 74,724 KiB |
| Independent proof replay / per-method audit | 0.114 / 5.317 s | 0.138 / 5.568 s |

The root tightened until all remaining assignments had the witness cost; no child branches were needed. No lower-bound tie was discarded. The exact integer counts, closed boxes, initial domains and empty frontiers are in the results and traces. Shared build and setup took 10.86 s and 15.14 s; the full two-method grading command took 24.50 s. Full commands were timed with Bash's POSIX `time -p` because the external time executable was absent; the frozen search clock and limits were unchanged. These are single measurements on the recorded host. Nearest's certified inclusion of the generator here is a genuine-image result; the distinct [synthetic nearest case](../../../apps/house_scale/RESULTS.md) remains unchanged.

## Smallest next experiment

Test **up** prospectively on a fresh roof over an opening. In a post-audit geometry-only calculation at the same camera, making up eligible could admit 9,316 centers: 618 background and 8,698 on the generating house (4,692 south, 3,307 east, 699 up). Of these, 2,695 hit roof blocks and 569 hit their top faces. Filling both entrance cells changes the first-hit block or normal on 490 newly eligible rays, versus zero on the frozen mask; the east window changes 124, west five, north zero. None of these opening substitutions changes foreground into background. Discrimination would have to come from predicting the color or texture of a different first hit. No up color, synthetic gain or new real-image score was used in this calculation.

First capture an isolated top-facing oak and its empty control to calibrate up. Then, from a fixed elevated view, capture a small spruce cube/slab roof over an entrance, both open and filled, with empty and repeat controls. Before seeing targets, freeze the old and proposed masks, eligible directions, regional tolerance and test of the two opening assignments. Test color accuracy on the newly scored regions separately from recognition of open versus filled. Keep north and west unsupported. This is a proposal for fresh images, not a correction or regrade of the house.

## Evidence and replay

The [evidence bundle](evidence.zip) (SHA-256 `13f454293d5083575852ddba7f4aa362a6265275a0fdfe8fbdb75fe07600f192`) contains the frozen outputs, both proofs, all measured timings, both original manifests, calibration, grading decisions and input hashes. It omits duplicate input image bytes; the [restore utility](restore.py) inserts byte-identical members from the operator's original ZIP. Restoration into a fresh directory reproduced both full manifests and every original audit file byte for byte. Java assets are supplied separately. The [post-audit calculations](analyze.py), [visualization script](figure.py) and [opening/geometry counts](tables/interpretation.json) are included.

To verify from the repository root, set `ORIGINALS` to the unmodified ZIP and `ASSETS` to the pinned Java 26.3 assets. All output paths below must be new:

```sh
RESULT=results/house-real/attempt-02
RUN=/tmp/mcr-house-02-restored
SOURCE=/tmp/mcr-house-02-frozen
python3 "$RESULT/restore.py" --originals "$ORIGINALS" --out "$RUN"
git worktree add --detach "$SOURCE" 3f0ed41f67658eb048592fc11780bdf581316881
sh "$SOURCE/apps/house_scale/build.sh"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 "$SOURCE/apps/house_scale/capture.py" grade \
  --assets "$ASSETS" --blind "$RUN/blind" --manifest "$RUN/blind-seal.json" \
  --sha256 d284fc2963a1dacfe5aead2f8fd34963e8c285402ee27819223483624f16168d \
  --out /tmp/mcr-house-02-replayed-audit
python3 "$RESULT/analyze.py" --source "$SOURCE" --assets "$ASSETS" --run "$RUN" --out /tmp/mcr-house-02-tables
python3 "$RESULT/figure.py" --run "$RUN" --out /tmp/mcr-house-02-comparison.png
```

The frozen capture guide gives the separate commands to repeat inference from scratch; scientific scores and sets are comparable, but fresh wall-clock measurements will differ. Nothing in this retry changes the renderer, calibration algorithm, candidate domains, mask, thresholds or optimizer.
