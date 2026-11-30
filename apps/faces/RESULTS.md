# Additional faces / Part 1 synthetic acceptance

**On the fixed ten-cell doorway, the renderer gained 15,628 scored pixels without dropping a previously scored pixel.** Both implementations agreed on all newly admitted RGB8 values in the footprint-rendered doorway fixtures. The open doorway retained both optimal rear oak states; the blocked doorway retained all 13. These are synthetic findings. No genuine Minecraft screenshots were opened or evaluated in this milestone.

![Independently painted scenes, nearest residual, footprint prediction, face owner and footprint residual](evidence/face-comparison.png)

## Coverage is not accuracy

| Candidate board / camera | Original or south-only control | Extended | Newly eligible | Still withheld |
|---|---:|---:|---:|---:|
| Ten-cell doorway, original camera | 291,446 | 307,074 | 15,628 | 126 |
| Three cells, below and southeast | 304,070 | 307,200 | 3,130 | 0 |
| Same three cells, above and northwest | 302,891 | 307,200 | 4,309 | 0 |

Counts are out of 307,200, including background. First row uses the actual frozen doorway mask; other rows use a south-only control computed at their respective cameras. Each board uses the full legal domains. The 126 remaining doorway exclusions are tangent/edge cases. A separate near-coplanar fixture with a corner ray on the plane horizon withheld 68 such pixels; changing withheld RGB did not change the cost, optimal boxes, or trace.

![Source, old mask, extended mask and the actual first hit of every newly supported pixel](evidence/coverage-comparison.png)

The newly eligible doorway pixels break down as follows. “Possible” is over **all** legal hypotheses, not just the depicted doorway. Mixed entries count once. The [added-direction bit map](evidence/added-directions.png) and the [old](evidence/old-mask.png) and [new](evidence/extended-mask.png) masks give exact coordinates.

| Possible non-south normals that previously forced exclusion | Pixels |
|---|---:|
| East only / west only | 1,490 / 1,490 |
| Up only / down only | 5,690 / 5,798 |
| East+up / west+up | 290 / 290 |
| East+down / west+down | 290 / 290 |

| Actual first hit on those 15,628 pixels | Open doorway | Blocked doorway |
|---|---:|---:|
| Background | 1,800 | 1,200 |
| South | 10,270 | 13,138 |
| East / west | 1,380 / 1,380 | 645 / 645 |
| Underside | 798 | 0 |

Some rays that really show south faces or sky used to be excluded because a different legal assignment could have shown another direction. All added regions above had zero RGB error for the footprint render against the independent same-exposure synthetic painter. This excludes the 126 withheld pixels; it does not validate any genuine shading.

## Independent pixel and geometry checks

- **512** cell/state/variant layers across two samplers and three views; **1,883,888** eligible foreground candidate pixel predictions compared. Zero differences in RGB8, face identity or scoring support. Largest absolute axial-depth difference: **1.03 × 10⁻¹⁴ blocks** (rounded up).
- A high-contrast texel grid with independent U/V color ramps tested the oblique filter before RGB8 rounding. Across **14,349** center-owned pixel footprints, including **1,632** clipped by a face boundary, the largest channel difference between the inverse and forward integrators was **8.28 × 10⁻¹¹ RGB levels**. Separately, **144** hand-anchored asymmetric texel probes checked six normals, coherent stone model rotations and mirroring, both samplers.
- The below/southeast view has **1,538** rays that can hit more than one candidate cell and **1,513** with shape-dependent entry depths. The opposite view has **2,708** and **1,563**, respectively. Up to three cells compete per ray. The independent check uses physical depths for each legal shape, not the production search's byte ranks.
- On the reverse-view mixed structure there are **four**, not one, optimal assignments with both methods. B is stone; A is oak full or bottom and C is spruce full or top. On a deliberately inconsistent oblique stone face, choosing a variant per pixel would cost zero on that stone, but the best legal footprint scene costs **92,513**. These outcomes check that hidden distinctions are preserved without allowing impossible texture combinations.

## Held-out synthetic rehearsal

Only the designated synthetic south/east/down oak controls provided exposure. The two held-out images were forward-painted with the generator's original directional exposure; the estimator sees RGB8-quantized controls. This is a separate accuracy test from equality of two implementations given identical gains. All four decisions were unique, with zero silhouette disagreements. The tolerance was **MAE ≤1 separately per nonempty cell × face and background**. These fixtures use a one-pixel area target, not Minecraft's backend.

| Target / sampler | Best cost2 | Gap to best non-optimum | Worst region MAE (RGB8) | Synthetic assessment |
|---|---:|---:|---:|---|
| Isolated bricks / nearest | 79,888 | 444,320 | 2.5370 (underside) | PARTIAL |
| Isolated bricks / footprint | 979 | 443,552 | 0.2236 (underside) | PASS |
| Mixed overhang / nearest | 168,003 | 406,140 | 4.6584 (front underside) | PARTIAL |
| Mixed overhang / footprint | 1,296 | 390,500 | 0.2600 (rear underside, 50 pixels) | PASS |

Both methods recover exactly (stone bricks, air, air) on the first image and (oak bottom slab, stone, spruce top slab) on the second. Footprint improved synthetic image accuracy; it did **not** change either reconstruction decision or uniformly increase the score gap. [All per-region errors and signed RGB residuals](evidence/results.json) include old vs newly supported pixels.

## Search certificates and compatibility

The primary four solves and six additional three-cell solves each used independent exhaustive enumeration of **all 2,197 state vectors**, including coherent variants. Four unrestricted ten-cell solves used independent branch-partition certificates for **13¹⁰ = 137,858,491,849** assignments each; the Cartesian product was not explicitly enumerated. For each visited node the recorded bound had to be no greater than the independent per-ray relaxation, and every prune had to be strictly above a legal incumbent. All terminal boxes were independently enumerated to verify that their cost was constant. Exhaustive cases also checked the relaxation against the exact minimum inside every visited box. A 64-world ten-cell restriction was directly exhausted, and 15 native singleton scores, including nonoptimal scenes, were independently rescored.

Across these four primary, ten additional, and one restricted certificate: **937 visited bounds, 674 strict prunes**, 22,034 independently enumerated complete assignment scores in the explicitly exhaustive cases. The ten-cell open / blocked optima remain exactly **2 / 13** with either sampler. The expanded-mask nearest costs were 249,467 / 94,146; the footprint costs were zero on these same-exposure synthetic fixtures.

The south-only extension reproduced all **320** legacy doorway layers under both calibrated and rounding-stress checks. On the original open, blocked, and contradictory synthetic PNGs, the old and new south-only paths matched **cost, complete optimum boxes, counters, and full trace** with both samplers. The unchanged legacy checks also passed for isolated block recognition, 1,690 two-cell scene scores, 285,610 four-cell scores, 114,244 footprint/control scores, and all six doorway cases. [Historical regression log](evidence/legacy-regressions.json). No historical code, calibration, classifications or images were replaced.

## Performance

Intel Xeon Platinum 8573C, GCC 14.2 C++20 `-O2`, Linux x86-64, Python 3.12.14, NumPy 2.3.5. Three fresh sequential paired CLI processes; table entries are medians. “Build layers” includes projection, mask construction, sampling and loading models. First optimum and certification start **after** native factor preparation. “Solve” includes layers, native search, witness rescore, and writing all diagnostics, within the paired process.

| Target / sampler | Nodes / exact scenes / prunes | Build layers (s) | Factor prep (ms) | First optimum (ms) | Certify ties (ms) | Solve (s) |
|---|---:|---:|---:|---:|---:|---:|
| Bricks / nearest | 40 / 14 / 24 | 0.246 | 4.18 | 0.138 | 0.158 | 0.326 |
| Bricks / footprint | 40 / 14 / 24 | 0.266 | 3.31 | 0.074 | 0.094 | 0.336 |
| Overhang / nearest | 40 / 14 / 24 | 0.247 | 4.95 | 0.109 | 0.122 | 0.328 |
| Overhang / footprint | 40 / 14 / 24 | 0.303 | 3.57 | 0.091 | 0.104 | 0.385 |

The **full command took 7.072, 6.324 and 6.905 s** (median 6.905 s), including calibration (median 3.291 s), all four solves, I/O and sealing. All three runs produced identical costs, winner sets, traces, predicted RGB, masks and depths. Layer generation and calibration dominate these fixtures. The ten-cell extension visited 131/118 nodes and evaluated 14/2 complete scenes for open/blocked; both pruned 108 branches. This is not an end-to-end speedup measurement against exhaustive search.

## Replay and limits

- [Complete paired evidence](evidence/paired-evidence.zip): synthetic originals, independent oak fits, all sealed outputs, times, depth arrays and post-seal audit. The first pre-audit seal is `26dca9b7074fb32a709dbf173fd16f1777f04aaab80cf53287db684b2c65df82`.
- [Additional fixtures, traces and proof rows](evidence/extended-proofs.zip). Both archives carry a SHA-256 inventory; extract and use `sha256sum -c --quiet SHA256SUMS`. To repack a completed check: `python3 apps/faces/pack_evidence.py /tmp/faces-synthetic /tmp/faces-evidence`.
- [Source and capture freeze](freeze.json), SHA-256 `379be5770e2beb00b4d7bbd2f7ae0229036d267a868224c8452925f8ac8b2d08`. [Future genuine validation](CAPTURE.md) tests south/east/down only. North/west/up have synthetic coverage and require their own independent genuine tests before any real accuracy claim.

The result establishes geometric and sampling correctness for this pinned palette and these fixtures. A single exposure per normal may fail to capture actual vertex lighting, directional shading variation between adjacent blocks, ambient occlusion, or the game's filter. No such effect was fitted here. Retain missing directions as unsupported and keep the original south profile until fresh data tests transfer.
