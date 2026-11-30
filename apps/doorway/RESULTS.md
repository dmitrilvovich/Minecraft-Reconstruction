# Doorway Part 1 · synthetic results

**The model identified both air cells without being told where the doorway was.** In the open image, it recovered the two oak posts and stone-brick lintel, identified oak behind the lintel, and correctly left the rear cube vs bottom slab unresolved. Filling the middle of the opening made all 13 rear states indistinguishable. Nearest and footprint recovered exactly those sets. No genuine doorway screenshot has been analyzed.

![Open doorway: observation, footprint prediction, first-hit owner and residual](evidence/open-footprint.png)

## Scene and image accuracy

| Location | Open target: states among optimal scenes | Blocked control |
|---|---|---|
| A/B/C (lintel) | Stone bricks full cube, each | Same |
| D/F/G/I (posts) | Oak planks full cube, each | Same |
| E (upper opening) | Air | Stone full cube |
| H (lower opening) | Air | Air |
| J (rear) | Oak full cube **or** oak bottom slab | **All 13 legal states** |

One open witness is A…J = stone bricks, stone bricks, stone bricks, oak, air, oak, oak, air, oak, oak (all listed blocks are full cubes). Changing just J to an oak bottom slab gives the only other optimum. In the blocked control J is completely unobservable. The built synthetic rear top slab is one possible hidden state; a displayed rear-air witness does not identify it.

| Same independently painted target | Sampler | Best `cost2`* | Optima | Gap to cheapest non-optimal world | Result |
|---|---|---:|---:|---:|---|
| Open | Nearest | 32,280 | 2 | 445,722 | PARTIAL: rear oak MAE 2.6425 |
| Open | Footprint | 0 | 2 | 473,187 | PASS |
| Blocked | Nearest | 0 | 13 | 1,441,975 | PASS |
| Blocked | Footprint | 0 | 13 | 1,441,975 | PASS |
| Conflicting, non-doorway arrangement | Nearest | 535,191 | 2 | 350,117 | Objective certified; deliberately inconsistent image |
| Same conflicting arrangement | Footprint | 505,376 | 2 | 376,317 | Objective certified; deliberately inconsistent image |

*`cost2` is **twice** the sum of RGB8 Huber losses (δ=8), not the square of a cost. The oracle painted synthetic south faces using area averages. The clean zero footprint costs check implementation agreement; they do not establish superiority on real screenshots. Methods used the same plate, image, geometry support, independent near-oak fit and unit ray weights. No atmospheric correction, recoloring or learned weights.

Of 307,200 full-viewport pixels, 291,446 are scored; 15,754 (5.13%) are explicitly guarded. The guard also masks some rays whose actual first hit would be known if the true states were supplied. It is determined for **all** candidates before inference. J alone has 1,200 eligible pixels on its south face; the lintel hides 800, leaving 400. The blocked control exposes zero. On both clean footprint fixtures the complete scored image, background included, is bit-exact. The guarded area is not included in that claim. There is no untested side-face shader in the reconstruction.

## What was certified

Every cell had all 13 states in the main experiment: **13¹⁰ = 137,858,491,849** legal assignments. The branch-and-bound result covers all of them. A separate geometric oracle found one connected group (B,E,J) and seven singleton groups. It exhausted **13³ + 7×13 = 2,288** local tuples per target/method; their independent products cover the full domain. This is an exact certificate, not a random sample or an explicit render of 137.9 billion worlds. Full exhaustive enumeration of the Cartesian product was not run. The eight groups came from pixel incidence, not from recognizing a doorway. The full ten-variable production search ran without these component tables.

- Verified complete optimal sets, marginals, first-hit owner/depth, rescored witness RGB, residual and exact runner-up gap using independent forward rasterization. Audited all **760 visited node bounds and 648 prunes** across the six unrestricted traces. Replayed each branch partition; checked each recorded lower bound against the independent minimum inside that box, each non-singleton closure for constant cost, and each prune for strict inequality.
- Exhausted **128 complete ten-cell restricted worlds** directly, choosing one coherent variant over all visible pixels and bypassing component factorization. Every direct cost matched the independent tables; the restricted optimizer produced the one optimum at 505,376. A separate connected five-variable, non-unit-weight test exhausted all **243** assignments and checked 79 trace nodes. This matters because the doorway's longest connected group happens to contain only three variables.
- Compared **320** cell/state/variant layers across both samplers, including even-depth center/texel-boundary cases with reversed UV; the 32 central layers also matched the frozen former projector. Changing every guarded RGB value left the tested optimum unchanged. Corrupt lower bounds, equality pruning and an incorrect evidence seal were rejected.
- On the inconsistent image, picking stone's orientation per pixel could score **0** for E, but the best coherent stone variant costs **500,464** on E. A separate two-material test gives a relaxed root bound of 0 while the two actual legal scene costs are **2,406,608** and **2,402,288**. No per-pixel sequence of incompatible states can be returned as a witness.
- Unchanged earlier **synthetic** regressions also passed: 285,610 four-cell full-scene score comparisons, then 114,244 footprint/nearest score comparisons and 96 legacy variant layers per sampler. The footprint regression output matched the committed reference. No real-image or larger-volume historical experiments were run.

## Performance (empirical)

Linux x86-64 container; Intel Xeon Platinum 8573C, GCC 14.2, C++20 `-O2`, Python 3.12.14, NumPy 2.3.5. Median of three sequential fresh CLI processes per target/method, run on identical independently generated fixture files. Scores, boxes, counters and traces were identical across repeats. Process times are not a machine-independent guarantee.

| Target / sampler | Nodes | Complete scenes evaluated | Branches pruned | Factor prep (ms) | First optimum (ms) | All ties certified (ms) | End-to-end (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Open / nearest | 131 | 14 | 108 | 41.42 | 0.335 | 0.418 | 1.499 |
| Open / footprint | 131 | 14 | 108 | 50.77 | 0.366 | 0.446 | 1.438 |
| Blocked / nearest | 118 | 2 | 108 | 44.03 | 0.309 | 0.376 | 1.427 |
| Blocked / footprint | 118 | 2 | 108 | 46.31 | 0.344 | 0.409 | 1.456 |
| Conflicting / nearest | 131 | 14 | 108 | 43.91 | 0.325 | 0.425 | 1.377 |
| Conflicting / footprint | 131 | 14 | 108 | 43.14 | 0.416 | 0.487 | 1.540 |

First-optimum and certification clocks start **after factor preparation**. End-to-end includes process launch, PNG reads, generating the candidate images, preparing factors, certifying ties, writing the result/trace and encoding the diagnostics. From the start of the application solve operation (excluding interpreter startup), the first optimum took a median of 1.149 s for open/footprint and 1.179 s for blocked/footprint. The one-time oak calibration was measured separately: 1.202 s median. Search avoided complete evaluations; most wall time was outside search. The independent component cost tables took 0.10–0.15 s to build per case after the reference painter was available. These are different workloads; no end-to-end speedup over a full ten-cell exhaustive renderer was measured or claimed.

## Evidence and replay

- [Original synthetic frames](examples/) · [nearest comparison](evidence/open-nearest.png) · [blocked footprint comparison](evidence/blocked-footprint.png).
- [All three runs' times and checks](evidence/synthetic-checks.json) · [independent audit](evidence/audit.json) · [legacy synthetic regression summary](evidence/legacy-regressions.json).
- [Compact complete first-run evidence](evidence/synthetic-evidence.zip): originals, single oak fit, six complete optimal sets and search traces, scoreable masks, images, timings, reference audit and restricted proof. The SHA-256 of the archive is `c50efaf159445fb1ebeab29aa92fc16211fe5f00b92bae42e3aa09e900bd8e86`. Extract and run `sha256sum -c --quiet SHA256SUMS`. The first pre-audit prediction seal is `e20b44489751dcef7163c8ab59829cae217ac6ebd95a333af9c42c5d58ba224f`. Other rounds have fresh timings/seals, not different decisions.
- [Run and reproduce](README.md) · [frozen future experiment](CAPTURE.md). Freeze manifest SHA-256: `c6d09bc2e7db49a1ca97e9584f3e301ef08a08bb6eb7a44eae3c56434f978880`.
