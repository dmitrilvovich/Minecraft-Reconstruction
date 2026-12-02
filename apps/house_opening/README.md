# Does four-direction evidence reconstruct more of the house?

**Part 1: synthetic rehearsal complete; genuine experiment frozen, not run.** The genuine trial will photograph the same 150-cell house in two configurations: its original open entrance and the same house with just its two entrance cells filled with stone bricks. In the independent synthetic rehearsal, adding up made both entrances exactly identifiable for both samplers. Footprint also passed the regional appearance checks; nearest did not. The real question is whether those gains in identification transfer to Minecraft despite the appearance failures already seen on the gate.

**For the capture operator:** [frozen Part 2 instructions, teleports and build commands](CAPTURE.md). There are 14 required fresh F2 PNGs and one recommended spruce roof control, all in one ZIP. No new genuine screenshots were inspected. The [previous genuine house](../../results/house-real/attempt-02/) remains PARTIAL for both samplers and the [genuine gate](../../results/up-opening-real/attempt-01/) remains PARTIAL on all eight comparisons.

![Two independently rendered house targets, new eligible evidence and the entrance-sensitive rays; footprint cell supports by height under each mask.](evidence/comparison.png)

## What the full-volume synthetic searches established

Every unrestricted solve starts with **13¹⁵⁰** legal worlds. For an absolute channel error d, the integer loss is d² through 8 and 16d−64 above 8; totals are comparable within the same image, mask and sampler. No walls, openings, occupancy, roof or interior are supplied. Each target is solved without its partner. The class comparisons partition the 169 possible entrance assignments into nine disjoint domains. In each one, the other 148 cells retain all 13 states and coherent variants reoptimize. A wrong entrance includes a one-cell change of shape or material, even when its occupancy matches the correct pair.

| Mask / sampler | Target | Generator optimal? | Best | Best incorrect entrance | Exact margin | Fixed / partial / free | Appearance | Overall |
|---|---|---|---:|---:|---:|---|---|---|
| Three / footprint | Open | Yes | 535 | 535 | 0 | 41 / 14 / 95 | Pass | PARTIAL |
| Three / footprint | Filled | Yes | 535 | 535 | 0 | 41 / 14 / 95 | Pass | PARTIAL |
| Three / nearest | Open | No | 150,610 | 150,610 | 0 | 35 / 20 / 95 | Fail | FAIL |
| Three / nearest | Filled | No | 150,610 | 150,610 | 0 | 35 / 20 / 95 | Fail | FAIL |
| Four / footprint | Open | Yes | 2,722 | 87,763 | **85,041** | **80 / 8 / 62** | Pass | **PASS** |
| Four / footprint | Filled | Yes | 2,670 | 97,142 | **94,472** | **74 / 3 / 73** | Pass | **PASS** |
| Four / nearest | Open | Yes | 1,096,885 | 1,164,361 | **67,476** | 76 / 12 / 62 | Fail | PARTIAL |
| Four / nearest | Filled | Yes | 1,058,811 | 1,148,707 | **89,896** | 70 / 7 / 73 | Fail | PARTIAL |

The margin is the best wrong class score minus the correct class minimum for the **same image, mask and sampler**. On four directions the closest wrong open entrance was **air below and a spruce top slab above**; for filled it was **full stone below and full stone bricks above**, for both samplers. Simply scoring the other fixed structure would exaggerate separation: for footprint that costs 531,091 on open and 530,591 on filled. The filled occupancy-only margins (allowing any two non-air materials) were 230,137 for footprint and 237,960 for nearest. On the three-direction mask every one of the 169 entrance pairs was possible on both images. The three-direction nearest optimum excluded the generator by 32 loss units: it fixed the full floor brick at (2,80,−1) incorrectly as a bottom stone-brick slab.

Every unrestricted optimum here is a **single** Cartesian box. The exact counts for footprint are 2⁴ × 5¹⁰ × 13⁹⁵ on either baseline target, 2⁴ × 5⁴ × 13⁶² on four-direction open and 2 × 5² × 13⁷³ on four-direction filled. Both four-direction footprint sets are strict subsets of their respective baseline sets. The nearest sets before and after adding up are **disjoint** for each target: comparing only their cardinalities or witnesses would conceal the change to the floor block. Conditional optimizers can require several disjoint boxes. The [complete symbolic sets and witnesses for all 80 calls](evidence/all-scene-sets.json.gz), [exact intersections and differences](evidence/set-comparisons.json), [all 150 cell states per trial](evidence/cells.csv) and [72 class minima](evidence/entrance-classes.csv) are published. In each box, cell mask bit *i* permits legal state *i* in the sealed block-state ledger; coherent rendering variants do not multiply state-world counts.

| Structural element | Three directions, both samplers | Four directions, both samplers unless specified |
|---|---|---|
| Entrance (0,81,2), (0,82,2) | Both cells unrestricted for both targets | Open forces air / air; filled forces full bricks / full bricks. |
| East window (2,82,0) | All 13 states | Uniquely air in both targets. |
| West window (−2,82,0) | All 13 states | Open: air or one of four top slabs. Filled: all 13 states. |
| North window (0,82,−2) | All 13 states | All 13 states on both images. |
| Stepped roof, Y=84…85 | 7 of 30 occupied roof cells and 14 of 20 roof-air cells uniquely correct | Footprint: 18/30 occupied; nearest: 14/30 occupied. Both fix 20/20 roof-air cells. |
| Completely hidden at fixed generating neighbors | 95 cells | 62 open, 73 filled. Every one retains all 13 states. |

A cell counts as completely hidden here only when **even a full cube at that site** could own no scored center with its neighbors held at their generating states. Air owns no pixels even in an identifiable opening, so a zero first-hit count alone is insufficient. The [cell table](evidence/cells.csv) gives both tests and the actual sets. The filled entrance occludes evidence farther back; it is reasonable for the more solid-looking image to leave more cells unknown. The paired “improved entrance” endpoint passes in the footprint rehearsal. Nearest identifies both four-direction entrances, but does not pass that formal paired criterion because its three-direction optima exclude the generators.

## Coverage is not image accuracy

The candidate-only mask grows from **297,884 to 307,200** eligible centers. On this board and camera the 9,316 added centers include 8,698 generating foreground pixels and 618 background pixels on each target. The two independent geometry calculations agree with the old planning estimate, including **569 spruce roof-top pixels** per target. Down remains calibrated but has no first-hit samples here. North and west remain unsupported; a full-frame mask is specific to this camera/volume.

| Actual first hit | Retained, either target | Added, open | Added, filled |
|---|---:|---:|---:|
| Background | 295,993 | 618 | 618 |
| South | 1,215 | 4,692 | 5,182 |
| East | 676 | 3,307 | 2,926 |
| Up | 0 | 699 | 590 |

The independently rendered targets differ at **490 added pixels and zero retained pixels**. All 490 are block-to-block changes: 381 east→south and 109 up→south. None changes the foreground/background silhouette. Most additional evidence does not look directly at up: validating up makes a center eligible if *any* legal state could present it, even when the actual scene shows a wall. A single hypothetical window plug at fixed generating neighbors changes 124 added first hits at the east window, zero at the north window and five at the west window on the open house (zero at west when the entrance is filled). Only the optimized state sets above establish identifiability.

The synthetic camera frames were made with the independent projected-texel polygon renderer and illustrative, distinct gains. The blind program re-estimated them from four **separate synthetic oak pairs**. The generator integrates projected texel areas without calling the production ray tracer, filter or search. This tests the same pinned assets under a known synthetic footprint model; it is not evidence that genuine Minecraft lighting or filtering matches it.

- **Footprint:** all 33 retained foreground regions and all 86 open / 80 filled added foreground regions passed MAE ≤1, as did background. Pooled spruce roof-top MAE was 0.074 RGB8, reported descriptively. No silhouette mismatch.
- **Nearest:** 32 of 33 retained and every added foreground region exceeded the same limit. On the 569 spruce roof-top pixels MAE was 10.005 RGB8. The appearance endpoint fails even though the four-direction entrance states are exact. No silhouette mismatch.
- **Single secondary exposure:** the optional plank and bottom slab at their actual house roof locations yielded 47 and 71 added top-face pixels. Per top, synthetic footprint MAE was 0.085 / 0.113 and nearest was 10.589 / 9.751. The three-direction mask scores **zero** foreground from this setup; it supplies no top transfer test. The control is held out of calibration and every house objective. Report it even when it fails, without changing either primary endpoint.

See [coverage and failure counts](evidence/coverage.csv), [every region including counts and signed RGB](evidence/cell-face-errors.csv), [separate eave results](evidence/transfer.json), and [paired endpoints](evidence/paired-endpoints.json). The overall grade here uses the gate's joint rule; the [summary table](evidence/summary.csv) also records the old house membership-plus-appearance rule without applying it to any historical screenshot.

## Proof, resources and reproduction

The solver, legal palette, renderer, filters, calibration estimator and candidate board are unchanged. The two masks were calculated without target pixels. Both production atlases and the independent screen-space checker matched the frozen masks; the three-direction mask also matched both archived *synthetic* house masks pixel for pixel. The reference found up to **11 possible owners on a scored ray** (nine with three directions); there were 2,190 distinct four-direction ray groups versus 111 on the baseline.

The independent audit renders coherent variants from screen-space texel polygons, not production factors. Its [conditional checker](checker.cpp) enumerates reachable first-hit alternatives and rescores each under a fixed cell variant; the original C++ kernel instead uses prefix/suffix minima. Strict state drops and node exclusions are replayed; closure requires an independently computed universal upper bound equal to a lower bound. The checker verifies the complete volume partition, symbolic supports and count, and exact intersection with the disjoint union of all tying entrance classes. A surviving frontier reports UNRESOLVED. A separate actual-camera three-cell challenge exhausts all **2,197** state worlds for each mask/sampler (8,788 full score comparisons), including incompatible local preferences for stone variants, a nonzero exterior loss, all 40 unrestricted/class optima and 1,536 conditional bound checks. The verifier rejected false counts and truncated frontiers. Missing up, a one-pixel repeat drift and a false calibration silhouette were rejected. Both the compact building commands and independent parametric generator reproduced the published 98-block open scene; B has exactly 100 occupied cells.

The final one-thread rehearsal independently verified all **80/80** certificates. Across the searches it checked 12,227 nodes, 681,659 strictly removed state values and 10,229 prune/empty terminals, including the wrong entrances. There were 171,762 complete-score calls and 22,048 bound calls. The largest search visited 3,528 nodes (four-direction nearest, filled, X/X), well below the untouched 30,000-node / 90-second per-call cap. The build took 9.53 s, generation 5.04 s, the full blind command 79.78 s, the independent audit 57.36 s and separate tests 14.28 s; total 166.01 s on the recorded host. All 93 blind files were sealed before the truth audit. Genuine images can produce different search difficulty; no unverified completion or margin will be promoted to a result.

[Search and proof timings for every call](evidence/performance.csv) · [command times](evidence/timings.json) · [independent tests](evidence/checks.json) · [synthetic pre-audit receipt](evidence/pre-audit.json) · [complete evidence archive](evidence/synthetic-evidence.tar.xz) · [archive SHA-256](evidence/bundle.json). The archive contains the exact synthetic input ZIP, all blind files, traces, masks, predictions, frontier fields, association of each target to its input digest, independent proof records, regional audit and logs. It contains no genuine screenshot or Minecraft asset distribution.

Run from the repository root with Python (assertions on), NumPy/SciPy/Pillow, C++20 and the pinned Java 26.3 assets. Use new output directories. No genuine image is required.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 apps/house_opening/rehearse.py --assets "$ASSETS" --out /tmp/mcr-house-opening-rehearsal
python3 apps/house_opening/package.py --assets "$ASSETS" --run /tmp/mcr-house-opening-rehearsal --out /tmp/mcr-house-opening-evidence
```

Alternatively unpack the published archive, verify `sha256sum -c SHA256SUMS` in the extraction directory, build with `sh apps/house_opening/build.sh`, and invoke [grade.py](grade.py) with its `blind/`, `blind-seal.json` and the SHA-256 in `pre-audit.json`. New timings make new seals, but integer scores, state sets and untimed masks should reproduce. For Part 2 use the separate [genuine capture and evaluation protocol](CAPTURE.md); it requires a new externally recorded seal before truth audit. The genuine house trial has no verdict yet.
