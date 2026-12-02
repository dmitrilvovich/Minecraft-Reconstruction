# Genuine Minecraft Java 26.3 house entrance — Attempt 02

**All 80 searches were certified. The generating house is globally optimal in all eight unrestricted runs.** Four independently calibrated directions identify both entrance cells in both photographs with both samplers. The three-direction baseline identifies neither entrance. **All eight official grades are PARTIAL**: the strict per-region appearance test fails even where geometry is identified. The original house Attempt 02, gate results and this trial's [as-received Attempt 01](../attempt-01/) retain their published grades.

![Actual photographs, sealed open witness, 490 entrance-sensitive pixels, appearance residuals and layer-by-layer identification](comparison.png)

## Intake and seal

The operator confirmed that `b_png.png` was a separate F2 exposure of the unchanged filled house. The [correction ledger](correction.json) verifies every member against the original Attempt 01 inventory. Only its name changed to `b_repeat.png`: the 15 PNG payloads, their hashes, ZIP metadata other than required name/length/offset fields, and even the compressed streams are unchanged. No resaving, substitution or synthetic inputs. Both archives pass CRC; all images have valid PNG signature, chunks, CRC and decoding, 640 × 480 RGBA8 with opaque alpha. F2 provenance is the operator's attestation. No settings file was supplied.

| Identity | SHA-256 |
|---|---|
| As-received ZIP | `4354eb994df54074f53ff7842b6b82d1168c042d9a504f11ee5f73251826b858` |
| Corrected ZIP | `23e3a9ca403ba04b36161811e721c0b7439f9f2b9773efa29ff1d66151f0a38c` |
| Independent filled repeat (identical bytes to filled target) | `62ba075e672c07837cbed7ffe7b79e7a570129be80b1a38cf4a6aa11badceaeb` |
| Pre-audit manifest, 93 files | `eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d` |

[Original frozen protocol](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/62fa0fdcafa9a6fafcc2dada16527ff1b193e2db/apps/house_opening/CAPTURE.md) · [Permanent blind receipt](https://github.com/dmitrilvovich/Minecraft-Reconstruction/commit/4e8f48df648ff4c66845927cbb678898ebc1aee4) · [Four fresh control fits](controls.json). The independent audit was started only after the remote seal commit was read back and verified. All four oak silhouettes were precisely the central 80 × 80 pixels; fits on 5,776 interior pixels each had maximum per-channel MAE 0.454. Empty/end, open/repeat and filled/repeat were each byte-identical with zero RGB differences. Each target was fitted from its own single image, the common measured background and its profile's corresponding isolated oak controls. The optional spruce frame was evaluated separately after sealing; it never fitted a gain. No new north/west calibration, other exposure correction, paired-target inference or architectural prior.

## Recognition and complete alternatives

A/B are open/filled photographs. All 13 states were available at all 150 cells in each unrestricted run. In the nine conditional problems only the two ordered entrance domains change: A = air, B = full stone bricks, X = any of the remaining eleven states. Every other cell and coherent variant is reoptimized. Scores and margins below are integer units of the frozen robust RGB objective (not MAE); comparisons are within a row.

| Directions | Sampler | House | Global = generator | Best incorrect entrance | Margin | Exactly correct entrance? | Fixed / partial / free | Grade |
|---|---|---|---:|---:|---:|---|---|---|
| 3 | Footprint | Open | 23,250 | 23,250 | 0 | No | 41 / 14 / 95 | PARTIAL |
| 3 | Footprint | Filled | 23,250 | 23,250 | 0 | No | 41 / 14 / 95 | PARTIAL |
| 3 | Nearest | Open | 153,323 | 153,323 | 0 | No | 35 / 20 / 95 | PARTIAL |
| 3 | Nearest | Filled | 153,323 | 153,323 | 0 | No | 35 / 20 / 95 | PARTIAL |
| 4 | Footprint | Open | 211,345 | 278,847 | **67,502** | Air / air | 80 / 8 / 62 | PARTIAL |
| 4 | Footprint | Filled | 205,119 | 295,070 | **89,951** | Bricks / bricks | 74 / 3 / 73 | PARTIAL |
| 4 | Nearest | Open | 1,096,746 | 1,150,251 | **53,505** | Air / air | 76 / 12 / 62 | PARTIAL |
| 4 | Nearest | Filled | 1,062,147 | 1,146,691 | **84,544** | Bricks / bricks | 70 / 7 / 73 | PARTIAL |

In the four-direction fits the nearest incorrect class was AX for the open house and XB for the filled house, in lower/upper order. For footprint an optimal wrong witness has lower air and an upper spruce top slab in the open case; it substitutes full stone for the lower bricks in the filled case. The filled footprint margin against a different *occupancy* is 258,874, much greater than the 89,951 margin against a wrong legal state. In the baseline every one of the nine classes ties and both entrance cells permit all 13 states. [All 72 conditional optima and witnesses](tables/entrance-classes.csv).

Each unrestricted result is **one certified Cartesian product** of per-cell state masks, not a single house. Here are its exact sizes in factored form. A factor of 13 corresponds to an unrestricted cell; the other factors are partially constrained cells. Each singleton is correct.

| Directions / sampler | Open optimal scenes | Filled optimal scenes |
|---|---|---|
| Three / footprint | 2⁴ × 5¹⁰ × 13⁹⁵ | 2⁴ × 5¹⁰ × 13⁹⁵ |
| Three / nearest | 2¹⁰ × 5¹⁰ × 13⁹⁵ | 2¹⁰ × 5¹⁰ × 13⁹⁵ |
| Four / footprint | 2⁴ × 5⁴ × 13⁶² | 2 × 5² × 13⁷³ |
| Four / nearest | 2⁸ × 5⁴ × 13⁶² | 2⁵ × 5² × 13⁷³ |

The open and filled optimal sets are identical in each three-direction baseline and disjoint in each four-direction experiment. Every four-direction set is a strict subset of its corresponding three-direction set. [Set intersections and newly fixed cells](tables/set-comparisons.json); [complete joint boxes, supports, witnesses, variants and counts for all 80 searches](tables/all-scene-sets.json.gz). [All 1,200 cell records](tables/cells.csv) give world coordinates, observed-state support including every alternative, witness, audited generating state, first hits and hidden status. Cell IDs order Y, then Z, then X (X fastest). Fully hidden here means even a full cube with the other generating cells fixed cannot own a scored ray. All 95 such cells on three directions, 62 on four/open and 73 on four/filled, remain unrestricted. A zero first-hit count alone does not establish invisibility; uniquely identified air never owns a first hit.

- **Entrance and windows:** Four directions uniquely fix both entrance cells at (0,81,2) and (0,82,2), and the east window (2,82,0) as air on both houses. The west window (−2,82,0) on the open house permits air or a top slab of any of the four materials. On the filled house it permits all 13 states. The north window (0,82,−2) always permits all 13; in the three-direction baseline all three windows do. [Window supports](tables/windows.csv).
- **Roof:** Of 30 occupied roof cells, three directions identify 7; four identify 18 with footprint or 14 with nearest, on both targets. At Y=84, four/footprint recovers the entire south row Z=2 and the X=1 and X=2 strips for Z=−2…1. The two outer eave cells in the south row and the X=2 strip are spruce bottom slabs; the other fixed blocks in this layer are spruce planks. Four/nearest fixes the same roof except for the four planks at X=1, Z=−2…1. Both fix every ridge bottom slab at X=0, Y=85, Z=−2…2 and all 20 roof-level air cells. The sets do not certify the rest of the roof. [Roof census by coordinate](tables/roof.csv).
- **Footprint floor and walls:** Four directions fix nine stone-brick floor cells on both targets. The open house fixes 15 oak wall blocks, nine spruce post cells and the single full stone-brick lintel across Y=81…83, plus eight air cells there. The filled house fixes 14 oak wall blocks, the same nine post cells and three full stone-brick cells at those heights (lintel and entrance), plus one air cell. The number of fixed cells drops when the camera can no longer see through the entrance.

## Appearance is a separate outcome

The frozen three-direction mask scores 297,884/307,200 centers; the four-direction mask scores 307,200/307,200 *at this camera*. North and west remain unsupported; neither occurs as a possible first face on this view. Retained centers include 1,891 foreground pixels (1,215 south, 676 east). The 9,316 added centers include 8,698 foreground and 618 background. Actual foreground normals are south/east/up: 4,692/3,307/699 open and 5,182/2,926/590 filled; no down-facing pixels were measured. Of these, 569 are up-facing spruce roof pixels on each house. The two photographs differ at exactly 490 added centers and zero retained centers. All 490 change first hit (381 east→south, 109 up→south); none changes silhouette. This explains why entrance recognition improves without silhouette mismatches or accurate roof color.

| Sampler | Retained failing regions, both houses | Added failures, open | Added failures, filled | Spruce roof-up MAE (569 pixels each) |
|---|---|---|---|---:|
| Footprint | 29 / 34 | 82 / 87 | 75 / 81 | 6.881664 |
| Nearest | 33 / 34 | 86 / 87 | 80 / 81 | 7.798477 |

These are counts of **nonempty individual cell-face regions plus background**. Each must meet MAE ≤1 RGB8 independently. Background residuals and all silhouette mismatches are zero. The four setups with three directions have retained regions only. The four-direction structural endpoint passes for both targets and samplers; retained and added appearance fail for both, so the joint endpoint does not pass. The original membership-plus-appearance rubric also yields PARTIAL on all eight runs. No threshold or renderer was changed. [Per-cell-face MAE, exact RGB sums and signed means](tables/cell-face-errors.csv) · [Face totals and signed errors](tables/face-errors.csv) · [Pixel coverage](tables/coverage.csv).

The optional spruce transfer control fails independently: four/footprint up-face MAE was 7.759 on the full plank (47 pixels) and 5.559 on the bottom slab (71); four/nearest gives 7.411 and 7.873. Three-direction top control: NOT EXPOSED. This prevents treating successful entrance or roof-state identification as proof of accurate up-face photometry. [Control regions](tables/transfer.json).

## Proof, runtime and reproduction

A separate projected-texture/depth implementation recomputed gains, first-hit predictions, coherent variants and integer witness scores, then replayed each bound, split, strict prune and uniform-leaf certificate. Rejected, closed and pending world counts sum exactly to the relevant initial domain in every proof; pending is zero in all 80. Each unrestricted proof covers 13¹⁵⁰ assignments symbolically, not by enumerating that many worlds. The nine disjoint conditional domains partition that space. At the global score their optimal boxes have exactly the same union as the unrestricted optimum. [Independent proofs](proofs.json) · [All timings, evaluations, prunes, bounds and first-optimum times](tables/performance.csv).

One thread for OMP/OpenBLAS, same 30,000-node/90-second budget per call. All 80 calls total 8,180 nodes, 6,801 strict node closures/prunes, 342,460 strict value removals, 210,400 exact evaluations and 13,824 bound calls. The slowest individual search took 4.173 s; the largest tree had 3,109 nodes. All eight unrestricted calls closed in a single search node after domain reduction (first-best 0.0003–0.0608 s, certification 0.0378–0.1301 s). Rays had up to 9 possible cell owners on three directions and 11 on four. Sum of reported search times was 17.06 s. External command times: build 12.04 s; full prediction including 25.47 s setup, preparation, diagnostics and sealing **103.82 s**; post-seal truth/proof audit **58.48 s**. Independent proof replay accounted for 10.40 s within the audit. Bash POSIX `time -p` supplied the external measurement.

The [evidence archive](evidence.tar.xz) includes every non-input sealed file, all 80 traces and symbolic optima, masks, witness RGB/ownership/normal/error images, command transcripts, full audit and independent proofs. Use the as-received ZIP (still named `b_png.png` inside) to restore all 93 sealed files byte-for-byte:

```sh
python3 results/house-opening-real/attempt-02/restore.py --originals /path/to/mcr-house.zip --out /tmp/house-02-restored
```

Restore checks the archive inventory, every PNG and compressed stream, the blind manifest, audit and proof hashes. To rerun the frozen programs independently, use the [capture card](../../../apps/house_opening/CAPTURE.md), a clean checkout of its pinned commit, the locked 26.3 assets, the corrected ZIP from that restore, and fresh output paths. [Artifact identities](bundle.json); [data tables](tables/).
