# Four-cell reconstruction · Java Edition 26.3

One known camera, one RGB target, four unknown block states. The optimizer certifies the minimum weighted first-hit image cost and **every complete scene tied at that cost**. It does not assign ground truth to hidden cells. This app sits beside the [two-cell implementation](../two_cell/README.md); its appearance calibration, asset lock and sampler are reused unchanged.

![Independent synthetic layered board: observed, predicted, first-hit owner, residual, a witness and another optimal complete assignment](evidence/example/layered/comparison.png)

## Run

From `apps/four_cell` on Linux (C++20 compiler, Python 3, NumPy, Pillow):

```sh
sh build.sh
ASSETS=/path/to/26.3.jar
python3 four.py calibrate --assets "$ASSETS" --camera capture.json --empty evidence/example/empty.png --oak evidence/example/oak.png --out /tmp/four-fit.json
python3 four.py solve --assets "$ASSETS" --camera capture.json --empty evidence/example/empty.png --fit /tmp/four-fit.json --image evidence/example/layered.png --out /tmp/four-layered --trace
python3 audit.py --assets "$ASSETS" --empty evidence/example/empty.png --oak evidence/example/oak.png --fit /tmp/four-fit.json --image evidence/example/layered.png --result /tmp/four-layered
```

The asset directory accepted by the previous app works too. The known camera is still at (0.5,81.5,4), yaw 180°, pitch 0°, vertical FOV 90, 640×480, scored central 96×96. A=(0,81,0), B=(0,81,-4), C=(-1,81,-10), D=(1,81,-10). Rays can cross A, B and one flank, so the same choices for A and B constrain both flanks. At these specific depths (3, 7, 13 blocks), every hit at a sampled pixel center is on a south face; both the native rational AABB projector and an independent interval caster check this. The distant flank blocks are not baked into the background.

`result.json` records the input hashes, weight coverage, scene cost, certified equal bounds, witness states and coherent variants, all optimal scene IDs, per-cell alternatives, pixel ownership counts/errors, and counters. IDs use the supplied 13-entry ledger: `((A*13+B)*13+C)*13+D`. Marginals describe which states appear; **only the list of complete IDs describes which combinations tie**. All cell states are legal game states. An optional `--domains` JSON file contains four nonempty lists of state names; every split exactly partitions its parent. No top-K cutoffs. An optional fixed 96×96 grayscale `--weights` PNG must be passed to both calibration and solve; zero-weight pixels provide no evidence. With no scored pixels all allowed worlds tie and mean loss is undefined.

The output includes original crop, prediction, 6× absolute RGB residual, colored owner map, and axial depth PNG (0/3/7/13). The displayed witness is verified by composing its original per-pixel colors and rescoring; it is not a uniquely reconstructed world unless it is the sole optimum. Image fit is assessed separately. This tiny finite solve runs to completion without a time cutoff; interrupted work is not an optimality certificate. Use `--exhaustive` for the equal-output native comparator; `--dump-scores` additionally writes the complete score tensor in exhaustive mode. Full target labels never enter inference.

## Search and proof

1. **Feasible upper bound.** Score a real complete legal assignment (all air for the unrestricted problem). For a fixed scene the nearest actual hit owns each ray; misses use the corresponding empty pixel. Choose one coherent variant per cell over *all* its visible pixels. Four pinned stone-cube recipes compete as in the two-cell diagnostic, not per pixel. Its absolute-position variant selector is still unvalidated. The objective is the same integer sum of weights times twice the RGB8 Huber loss (δ=8); sums use uint64. Mean Huber is that numerator divided by six times the total ray weight.
2. **Optimistic lower bound.** For each ray, walk cells front to back. Admit the hit colors of every legal state in the domain that hits; continue to the next cell only if at least one allowed state misses. Admit the background only if every cell can miss. Take the cheapest eligible cost for that ray, then sum. Every completion uses one of those choices on every ray. Letting different rays pick mutually incompatible states or variants can lower the bound but cannot overestimate the true minimum. For speed, group rays by identical geometric hit/miss masks and cache repeated option sets; the **minimum is still taken separately per pixel**. Actual complete-scene scores instead sum per-owner costs before minimizing coherent variants.
3. **Branch and revisit.** Select the non-singleton cell that could own the most still-reachable weighted rays. Partition its legal bitmask into singleton branches; visit lower bounds first, retaining the complement. The heuristic orders the work only. Prune **strictly when lower > incumbent**. At singleton children an inherited bound suffices; exact evaluations are counted, not disguised as lookahead.
4. **Certified hidden domains.** If each scored ray has a fixed state at its first hit (or is necessarily background), no remaining non-singleton can affect its color or available variants. Score one representative; if optimal, emit every completion of that box. Nothing is declared hidden merely because a heuristic witness blocks it. A zero-weight ray may still display a different first hit between equally good scenes.

## Independent verification

```sh
python3 check.py "$ASSETS"
# Optional: save the synthetic examples, full score tensors and branch decision traces
python3 check.py "$ASSETS" --evidence /tmp/four-proof
```

`reference4.py` does not import the native search, projector, model resolver or scoring kernel. It casts independent ray/primitive intervals, computes texel indices with integer pixel-center arithmetic, paints depth layers rear-to-front and enumerates **every** assignment. Batching by the 256 shape tuples only shares identical ownership masks: it never discards any material assignment. A separate auditor compares all optimum IDs, marginal sets, witness RGB, ownership/depth and residual. It replays the live legal incumbent and disjoint branch partitions. For **each** lower bound it looks up the exact subtree minimum in the exhaustive tensor; for each prune it checks strict inequality, and for every compressed subtree it verifies **min = max** across all of its worlds.

[Validation JSON](evidence/validation.json) · [per-fixture score tensors and decision traces](evidence/proofs) · [layered result](evidence/example/layered/result.json) · [fully hidden result](evidence/example/hidden/result.json).

- Ten full-domain tests compared all **285,610** native scene costs with the independent oracle. Cases include empty, unique, four visible surfaces, complete occlusion, internally inconsistent materials and mirrored variants, spatially varying/zero weights, and an optimum exceeding 32-bit range. Six additional noncontiguous domain tests verify the bounds on restrictions. Deliberately corrupted bound and equality-prune records are rejected. A weight-255 test caught an overflow in the *new independent checker* during development; the corrected reference checks the hand-calculated single-channel value 1,024,080 before any comparisons.
- On the noisy layered board four cells own **3,200 / 578 / 99 / 99** pixels, plus 5,240 background. All eight genuine alternatives of this constructed objective survived: A is spruce top; B is oak cube/bottom, C stone bricks cube/bottom, D spruce cube/bottom. On the fully hidden board only A is identified; all 13³ = **2,197** B/C/D combinations tie. All-zero weights yield **28,561** ties after one exact representative.
- A restricted two-ray counterexample makes backtracking observable: a stone foreground can obtain a relaxed cost of **0** by using a different mirror per pixel, but its best coherent cost is **416**. The search visits it first, reconsiders A, and certifies **stone bricks at 68**, preserving all 2,197 hidden completions. A separate full-domain test makes the best front-only choice stone with all deeper cells fixed to air; the jointly optimal front is **air**.
- The ordinary 17 focused CTests, single-face regression and all 1,690 existing two-cell synthetic score checks passed unchanged. Earlier genuine two-cell files were checked against their frozen hashes; no real four-cell capture has been evaluated.

## Measured performance

Six paired repetitions per board, fresh serial CLI processes pinned to one exposed logical CPU, alternating which method went first; no warmups. Both methods used identical input, preparation, geometry caches, winner certification and image/JSON outputs. The exhaustive baseline is native and shares the fast full-scene evaluator; it is **not** a slow Python loop. Timing excluded the one-time fit/build and the independent audit on both sides. All timed optimal sets and witness images matched. The host was a shared Linux environment reporting Xeon Platinum 8573C, not a dedicated benchmark machine.

| Synthetic board | Nodes | Exact scenes / 28,561 | Branches pruned | Optimal ties | First optimal witness / certified (native B&B ms) | Native exhaustive cert. ms | End-to-end B&B / exhaustive s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Empty | 53 | 13 | 36 | 1 | 0.0004 / 0.0753 | 1.495 | 1.303 / 1.337 |
| Clear flanks | 53 | 14 | 36 | 1 | 0.0773 / 0.0787 | 1.563 | 1.303 / 1.285 |
| Four visible, noisy | 105 | 53 | 45 | 8 | 0.0818 / 0.0887 | 1.509 | 1.372 / 1.341 |
| Fully hidden rear | 14 | 2 | 12 | 2,197 | 0.0954 / 0.1011 | 1.732 | 1.291 / 1.311 |
| Conflicting materials | 105 | 53 | 45 | 8 | 0.0730 / 0.0803 | 1.608 | 1.299 / 1.305 |
| Misleading front-only fit | 53 | 14 | 36 | 1 | 0.0869 / 0.0887 | 1.437 | 1.307 / 1.279 |

Times are medians. “First optimal witness” means the first incumbent attaining the independently verified final optimum, identified retrospectively. Counters include the initial exact seed; a repeated lookup of the same world is not another evaluation. Native search clocks start *after* constructing the costs; CLI wall clocks run from before spawning the process to after it finishes writing every diagnostic. [Raw observations](evidence/timings.csv) include time to the first legal seed, first strict improvement, first optimum and certificate, plus approximate launch-to-event times. [Host, ranges and paired summaries](evidence/performance.json). Reproduce with `python3 measure.py "$ASSETS" --out /tmp/four-timings`.

The native search did substantially less work and certified these cases faster. **There was no consistent end-to-end speedup.** The four-visible case was slower end to end despite evaluating only 53 complete worlds. Common work before and after search dominates at this size. The lower bound is strong on the layered board (root 3,514; optimum 3,520) but weak on conflicting material rays (510 versus 2,325,639) and an impossible mix of stone variants (4,150 versus 915,300). With lower-half-only weights the search visited 469 nodes and scored 261 worlds. None of this establishes typical performance on larger structures, different viewpoints, or arbitrary screenshots.

**Next: [capture the genuine four-cell boards](CAPTURE.md).** Preserve both result sets before the independent truth audit. No new retrieval scheme, renderer tuning, or more elaborate bound is needed before that test.
