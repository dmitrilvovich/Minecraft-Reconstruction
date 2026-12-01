# Can the top of a roof help identify an entrance?

**Part 1 — synthetic result and frozen genuine capture protocol.** With the original three-direction mask, the open entrance and the filled entrance are exactly tied. Adding an independently calibrated up direction allowed both samplers to identify the two entrance cells on both synthetic targets. Only **footprint** also met the appearance tolerance. No genuine images were used for this experiment; the [genuine house Attempt 02](../../results/house-real/attempt-02/) stays PARTIAL for both samplers.

The [capture guide](CAPTURE.md) gives the exact 14 F2 frames, commands, camera checks and preregistered endpoints for Part 2. The [machine-readable card](protocol.json), [board](board.json) and [source and mask freeze](freeze.json) are part of the same revision. There is no change to the previous renderer, optimizer, historical masks, gains or results. The new experiment opts into the pinned renderer's existing world-up UV and filter code by supplying a **fourth, independent** oak gain. A missing or failed up control is not replaced. North and west stay unsupported.

![Synthetic gate images and evidence under the two masks, with footprint and nearest residuals.](evidence/comparison.png)

## What is reconstructed

The fixed elevated camera looks at two oak jambs, a spruce plank lintel and four bottom-slab eaves. Target A has a two-block-high opening; B fills its lower and upper cells with full stone bricks. A rear stone is visible through A and fully hidden in B. Every cell in the 3 × 3 × 2 volume plus that rear site is a candidate: **13¹⁹ = 1,461,920,290,375,446,110,677** possible legal block-state worlds. There are no wall, roof, doorway or occupancy constraints. Each target and sampler receives one observation and an empty plate. The partner target and repeats are not used to solve it.

| Mask and sampler | Target | Certified best (= generator) | Best scene with an incorrect entrance | Exact margin | Complete optimal scenes | Synthetic verdict |
|---|---|---:|---:|---:|---:|---|
| Three, footprint | Open | 45 | 45 | 0 | 6,627,812,108,125 | PARTIAL |
| Three, footprint | Filled | 45 | 45 | 0 | 6,627,812,108,125 | PARTIAL |
| Three, nearest | Open | 27,590 | 27,590 | 0 | 6,627,812,108,125 | PARTIAL |
| Three, nearest | Filled | 27,590 | 27,590 | 0 | 6,627,812,108,125 | PARTIAL |
| Four, footprint | Open | 1,457 | 371,676 | **370,219** | **1** | **PASS** |
| Four, footprint | Filled | 1,415 | 263,998 | **262,583** | **13** | **PASS** |
| Four, nearest | Open | 650,204 | 998,085 | **347,881** | **1** | PARTIAL |
| Four, nearest | Filled | 631,967 | 888,553 | **256,586** | **13** | PARTIAL |

Scores are integer twice-Huber RGB8 sums (threshold 8); compare alternatives **within the same mask, sampler and observation**. A higher total on the larger mask is not a loss of accuracy. The margin is the minimum over *all* wrong assignments to the entrance, allowing every other cell and its coherent variant to change. The independent certificate covers the unrestricted search plus a disjoint nine-way partition: at each entrance cell A = air, B = full stone bricks, X = any of the other 11 states. This includes partial plugs and alternative materials, not only the other photographed build. For example, on the filled footprint target the opposite fixed open build scored 2,410,515; the best world with both entrance cells air cost 1,931,731 after reoptimization, and a different, closer wrong entrance cost 263,998. The [nine class optima per run](evidence/entrance-scores.csv) and [audit](evidence/audit.json) give exact-state and occupancy-only gaps separately.

All eight unrestricted optima contain the generator. With three directions, both entrance cells allow **all 169 ordered state pairs**, and both targets have the same single Cartesian optimal box (six fixed, four with five choices, nine unrestricted). With four directions every cell is fixed on A. On B, 18 are fixed and the rear stone admits **all 13 states**, including air; substituting any of them changes zero scored RGB pixels. This is a complete set, not a sample of likely interiors. See [every cell and supported state](evidence/cells.csv).

## Which additional pixels matter?

The [three-direction mask](masks/three.png) scores 297,645/307,200 centers. The [four-direction mask](masks/four.png) scores all 307,200 **for this particular board and camera**. The 9,555 newly admitted centers were withheld because at least one legal geometry could present up there. They do not all actually see up. Both masks are independent of the target and all photographed placements. At most six candidate cells can own one ray.

| Actual first hit | Retained, open or filled | Added, open | Added, filled |
|---|---:|---:|---:|
| South | 125 | 4,126 | 5,012 |
| East | 70 | 787 | 409 |
| Up | 0 | 2,147 | 2,054 |
| Background | 297,450 | 2,495 | 2,080 |
| Total | 297,645 | 9,555 | 9,555 |

Of the added up pixels, **2,054 see spruce roof tops** on each target. Filling the entrance changes the first visible block or normal on **1,260 added rays and zero retained rays**. Of these, 415 switch from background to the brick front and 845 switch between blocks (378 east→south, 93 up→south, 374 south→south with a different owner). Of the 1,260 changed first hits, 1,252 actually change the independently generated PNG's RGB. A change in first hit or color alone would not establish recognition: the positive margins above provide that evidence.

![Added-pixel changes: blue marks background becoming a block; orange marks a change between blocks; pale means unchanged added pixels; dark means retained.](evidence/entrance-changes.png)

## Appearance is a separate test

Synthetic targets were painted by projecting individual texels into the image and integrating covered screen area. This reference never calls production ray-box intersection, UV mapping, sampling or search. Synthetic incident gains are deliberately different per direction; the generator used them directly, and the solver **estimated** gains from separate isolated oak controls. It did not receive generator gains. The synthetic up fit was (0.960731, 0.910522, 1.031113). Neither these values nor the low synthetic errors are measurements of Minecraft lighting. Footprint observations are a test of correct implementation and calibration transfer under that specific synthetic model; nearest is a deliberately different control.

| Added region | Open footprint MAE | Filled footprint MAE | Open nearest MAE | Filled nearest MAE |
|---|---:|---:|---:|---:|
| South | 0.0625 | 0.0601 | 3.0388 | 2.9174 |
| East | 0.1097 | 0.0937 | 4.8069 | 4.0717 |
| Up | **0.0588** | **0.0570** | **4.6937** | **4.7217** |
| Background | 0 | 0 | 0 | 0 |

Footprint passed **every** nonempty generating cell × face and background region on both the added and retained centers. Under nearest, all 22 added foreground regions on A and all 20 on B exceeded MAE 1; five retained foreground regions per target also failed. There were zero silhouette errors for either sampler on either mask. Down had a separate control but no visible generating pixels in this elevated view. The [full audit](evidence/audit.json) gives the constituent sample counts, signed RGB errors, overlap transitions, best counterfactuals and per-target endpoints. **Successful recognition with nearest did not make its added colors accurate.**

## Independent checks and reproducibility

- **Orientation and filtering:** 24 analytic landmark checks exercise both axes of the up texture and all four mirrored/rotated stone recipes with both samplers. An asymmetric test texture on the oblique full cube and both slabs independently checks clipped one-pixel areas against forward-projected texels (Green's theorem). It includes the south/east/up boundaries; 152 partially covered top footprints were checked. The largest raw channel discrepancy across these three normals was below 4.1 × 10⁻¹¹ RGB8 before calibration/rounding.
- **Visibility and unchanged baseline:** for each sampler, production and reference agreed on every retained face and depth (maximum discrepancy 6.8 × 10⁻¹⁴ block units) and all 341,931 foreground variant-layer RGB samples. All old-mask predictions stayed bit-identical when up was added, including 19,228 foreground variant samples per sampler. The projected board contains 7,628 rays with multiple possible owners. The earlier independent synthetic bricks/overhang experiment reproduced its published four scores and optimal sets. No genuine historical frame was reopened or regraded.
- **Exhaustion and proofs:** an independent four-cell subproblem gives every site all 13 states. All **28,561 complete costs**, both masks, both samplers and both targets (228,488 comparisons), matched native scoring, including coherent stone variants. Winner sets, conditional lower bounds and uniform upper bounds were checked against enumeration. The bundle includes the signed 64-bit little-endian score of every world in lexicographic state-ID order. The full 19-cell board was **certified, not enumerated**: the screen-space checker replayed all 80 unrestricted and class proofs, verified strict state removals and node prunes and checked complete symbolic sets and counts. No search budget was exhausted.
- **Intake controls:** original ZIP round trip; missing up, an extra silhouette pixel, a bad interior fit and target/repeat drift are rejected. Both placement command files were independently expanded and checked against the audit scenes.
- [Independent check results](evidence/checks.json), [all search and proof timings](evidence/performance.csv), [full command timings](evidence/timings.json), [pre-audit synthetic seal](evidence/seal-record.json) and [complete synthetic evidence bundle](evidence/synthetic-evidence.zip) ([SHA-256/inventory summary](evidence/bundle.json)). The bundle includes the exact synthetic input ZIP, every blind prediction, raw mask, per-cell support, witness, global and conditional trace, diagnostic, independently checked score vector and proof. Its `SHA256SUMS` covers every other member.

The clean synthetic command took 118.08 s on the recorded host: 13.13 s to build, 1.34 s to generate the controls and targets, 31.03 s for intake, calibration and all 80 searches with diagnostics, 17.75 s for the independent audit and 54.46 s for separate correctness tests. Each unrestricted search certified at one node. Across all 80 searches the verifier checked 166 nodes, 13,149 strictly removed domain values and 75 branch prunes. These are single-run timings, not a throughput benchmark.

From the repository root, set `ASSETS` to the pinned vanilla Java 26.3 client JAR or extracted resource tree. This single command builds the original C++ libraries, creates **only synthetic images**, executes the blind runner, records its seal, runs the independent audit/checks, and produces the figure. Use a new output directory; the runner will not overwrite existing evidence.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 apps/up_opening/rehearse.py \
  --assets "$ASSETS" --out /tmp/mcr-up-opening-synthetic
python3 apps/up_opening/package.py --run /tmp/mcr-up-opening-synthetic --out /tmp/mcr-up-opening-evidence
```

Use Python with assertions enabled, NumPy, SciPy, Pillow, C++20 and DejaVu Sans (figure only). Different measured runtimes produce different blind seals; canonical masks, images, integer scores and state sets should agree. For genuine Part 2 use the separate [capture and blind/audit instructions](CAPTURE.md). The house predictions of 8,698 potentially newly admitted foreground pixels, including 569 roof-top pixels and 490 entrance-sensitive rays, remain **geometry-only hypotheses for that other board**.
