# Genuine Java 26.3 gate: recognition passes with four directions; appearance does not

Both samplers correctly identified the open and the filled entrance when permitted the independently calibrated up direction. Neither could distinguish them under the three-direction baseline. The complete generating scene was globally optimal in all eight runs, and all 80 search certificates verified. **All eight overall verdicts are PARTIAL.** On the 2,054 newly admitted spruce roof-top pixels, footprint had MAE **1.01347** and nearest **5.00957** on each target. Three of the five individual roof faces failed the limit of 1 with footprint; all five failed with nearest.

These are results on the original F2 PNGs, under the [preregistered gate protocol](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/ba7aabb7631b8827cad4ce1a908688f146167809/apps/up_opening/CAPTURE.md). The [synthetic rehearsal](../../../apps/up_opening/) and [genuine 150-cell house Attempt 02](../../house-real/attempt-02/) are separate, unchanged experiments. No gain came from a target, another direction or a synthetic fixture.

![Genuine open and filled targets, original scoring mask, actual newly admitted first-hit faces, and RGB error maps for both samplers.](comparison.png)

## Exact entrance decisions

Scores are integer twice-Huber RGB8 loss. The margin is **best wrong entrance minus best correct entrance**, each minimized over every other cell and coherent variant. A positive margin means every unrestricted optimal scene has the required pair of block states. Do not compare loss totals directly *between* masks of different sizes.

| Mask | Sampler | Target | Global minimum = generator | Best wrong entrance | Exact margin | Optimal block-state scenes | Entrance identified? | Overall verdict |
|---|---|---|---:|---:|---:|---:|---|---|
| Three | Footprint | Open | 13,032 | 13,032 | 0 | 6,627,812,108,125 | No | PARTIAL |
| Three | Footprint | Filled | 13,032 | 13,032 | 0 | 6,627,812,108,125 | No | PARTIAL |
| Three | Nearest | Open | 18,398 | 18,398 | 0 | 6,627,812,108,125 | No | PARTIAL |
| Three | Nearest | Filled | 18,398 | 18,398 | 0 | 6,627,812,108,125 | No | PARTIAL |
| Four | Footprint | Open | 52,864 | 411,867 | **359,003** | 1 | Both air | PARTIAL |
| Four | Footprint | Filled | 49,787 | 314,715 | **264,928** | 13 | Both full stone bricks | PARTIAL |
| Four | Nearest | Open | 667,153 | 1,003,111 | **335,958** | 1 | Both air | PARTIAL |
| Four | Nearest | Filled | 651,089 | 898,675 | **247,586** | 13 | Both full stone bricks | PARTIAL |

On the open gate, the closest wrong pair for both four-direction samplers was lower air and upper **top stone-brick slab**. On the filled gate, footprint's closest competitor had lower **full stone** and upper full stone bricks; nearest's had a lower **top stone-brick slab** and upper full stone bricks. If only air versus nonair matters, the filled margins increase to **553,753** and **526,063**, respectively. Occupancy is an easier question than recovering both exact states.

Each column below reoptimizes independently. Class order is **lower, upper**; A = air, B = full stone bricks, X = any of the other 11 states. These disjoint classes exhaust all 169 ordered state pairs. Under the baseline every class tied, for both targets. The [class table](tables/entrance-classes.csv) includes each class's witness entrance and exact number of minimizing worlds.

| Class | Four: footprint open | Four: footprint filled | Four: nearest open | Four: nearest filled |
|---|---:|---:|---:|---:|
| AA | 52,864 | 1,206,444 | 667,153 | 1,781,394 |
| AB | 652,454 | 603,540 | 1,235,233 | 1,177,152 |
| AX | 411,867 | 853,394 | 1,003,111 | 1,424,474 |
| BA | 972,757 | 828,240 | 1,571,518 | 1,437,333 |
| BB | 1,211,324 | 49,787 | 1,778,772 | 651,089 |
| BX | 1,076,093 | 324,726 | 1,664,292 | 923,838 |
| XA | 648,116 | 1,097,517 | 1,261,731 | 1,684,919 |
| XB | 866,505 | 314,715 | 1,442,053 | 898,675 |
| XX | 731,274 | 589,654 | 1,327,573 | 1,171,424 |

**Hidden alternatives.** All unrestricted solution sets are single Cartesian products; every combination of the listed states is realized. With four directions, the open target fixes all 19 cell states, including the rear full stone at (0,81,−1), seen on 467 scored rays. The filled target fixes the same gate with both openings bricked up, but the rear cell owns zero pixels. It may be air or any of the 12 nonair states (oak, spruce, stone or stone bricks, each full, bottom slab or top slab). Independently substituting each one changed zero scored RGB pixels. These are 13 distinct block-state scenes; coherent texture variants are optimized, not counted as additional block states.

With three directions, the two targets and both samplers have the same state set: six fixed cells, four cells with five choices, and nine unrestricted, for **5⁴ × 13⁹** scenes. In particular all 169 entrance pairs are possible even with the other 17 cells held at their generating states. The four partial cells are (0,81,1) and (1,81,1): air or any top slab; (−1,83,0) and (1,83,1): air or any bottom slab. The [19-cell tables for every run](tables/cell-states.csv) list the exact states and coordinates of every fixed, partial and unrestricted cell. The full symbolic boxes for the conditional searches are also in the evidence bundle.

## Where the color predictions worked

The three-direction mask scored 297,645 centers, including just **195 foreground** pixels (125 south, 70 east). The four-direction mask scored all 307,200 centers for **this view and board**. Of the 9,555 added centers, 7,060 were genuine foreground on the open target and 7,475 on the filled target. North/west remained unsupported. Down was calibrated but no scored generating foreground hit it.

| Scored region | Pixels open / filled | Footprint MAE open / filled | Nearest MAE open / filled |
|---|---:|---:|---:|
| Retained south | 125 / 125 | 1.115 / 1.115 | 2.491 / 2.491 |
| Retained east | 70 / 70 | 6.348 / 6.348 | 6.695 / 6.695 |
| Retained foreground | 195 / 195 | 2.993 / 2.993 | 4.000 / 4.000 |
| Added south | 4,126 / 5,012 | 0.668 / 0.616 | 3.346 / 3.197 |
| Added east | 787 / 409 | 1.699 / 2.055 | 4.560 / 3.736 |
| Added up, all materials | 2,147 / 2,054 | 1.007 / 1.013 | 4.976 / 5.010 |
| **Added spruce roof tops** | **2,054 / 2,054** | **1.01347 / 1.01347** | **5.00957 / 5.00957** |
| Added foreground | 7,060 / 7,475 | 0.886 / 0.804 | 3.977 / 3.725 |
| Retained background | 297,450 / 297,450 | 0 / 0 | 0 / 0 |
| Added background | 2,495 / 2,080 | 0 / 0 | 0 / 0 |

The additional 93 open-target up hits are on the rear **stone**, not the spruce roof. The table below separates the five actual spruce tops. Both targets have the same values on these regions. Positive signed error means Minecraft was brighter than the prediction: across spruce tops the mean signed R,G,B residual was **(+0.495,+0.905,+1.267)** for footprint and **(+0.619,+1.001,+1.520)** for nearest.

| Spruce roof top (x,y,z) | Pixels | Footprint MAE | Nearest MAE |
|---|---:|---:|---:|
| (−1,83,0), bottom slab | 273 | 1.243 | 5.618 |
| (0,83,0), full lintel | 339 | 1.272 | 5.828 |
| (1,83,0), bottom slab | 402 | 1.019 | 5.216 |
| (−1,83,1), bottom slab | 465 | 0.956 | 4.516 |
| (1,83,1), bottom slab | 575 | 0.794 | 4.493 |

The frozen limit is MAE ≤1 on **every nonempty generating cell × world-face region** and on background, with zero silhouette disagreement. All silhouettes agreed. Footprint failed **4/5** retained foreground regions on each target and **11/22** added regions on open, **9/20** on filled. Nearest failed all five retained regions, all 22 added regions on open and all 20 on filled. Pooling all added foreground under footprint would misleadingly suggest a pass. The per-region failures include three spruce tops and also east-facing surfaces: for example, the east face of the right upper oak jamb had MAE 6.569 on 34 added pixels. The [per-cell, per-face absolute and signed errors](tables/cell-face-errors.csv) and [weighted region totals](tables/appearance-summary.csv) preserve the different sample sizes.

Filling the entrance changed **1,258 observed RGB pixels on the added mask and zero on the retained mask**. Independent geometry found 1,260 changed first hits: 415 background→south and 845 block→block (378 east→south, 93 up→south and 374 south→south with a new owner). This is evidence for enabling the four-direction **mask**: its added pixels include many south- and east-face observations that were previously excluded because a legal alternative could expose up. It is not an attribution of recognition to roof-top colors alone.

## Intake, blind seal and verification

The operator's ZIP SHA-256 was `6bff6b4e2bcc1d60846172003d27c9572ed9393db7ff61a37faef6ae69cd9406` (3,761,707 bytes). It contained precisely the 14 role-named files. All passed signature, IHDR, ZIP/PNG CRC, complete decode and alpha checks: 640 × 480, noninterlaced RGBA8, wholly opaque. Each staged file was byte-identical to its ZIP member. The two empty view frames and both target/repeat pairs were also byte-identical. The operator supplied the F2 provenance; the bytes verify format and continuity, not independent authorship or editing history. No optional settings record was present or departure declared. See the [input inventory](input-integrity.json) and [original frozen setup](controls.json).

Every oak silhouette had exactly the expected 6,400 changed pixels in x=280…359, y=200…279, with none missing or extra. All four direction-specific fits passed on the 5,776-pixel interior:

| Direction | Measured R,G,B gain | Interior R,G,B MAE |
|---|---|---|
| South | 0.799609, 0.803444, 0.809714 | 0.100935, 0, 0 |
| East | 0.602374, 0.603071, 0.609637 | 0, 0, 0.141967 |
| Down | 0.500125, 0.501407, 0.505307 | 0.195637, 0, 0.242902 |
| Up | 1.000000, 1.000000, 1.004383 | 0, 0, 0.453947 |

The fresh S/E/D gains were identical between the two profiles. Only the four-direction model received the measured up gain. The held-out A and B targets were solved independently; repeats were controls. All 13 states were legal everywhere in the unrestricted searches. The pinned 26.3 resources, camera, masks, calibration, score, pruning and per-call budgets (30,000 nodes / 90 seconds) were unchanged.

The [receipt](pre-audit-seal.json) was [published before the independent truth audit](https://github.com/dmitrilvovich/Minecraft-Reconstruction/commit/bb5f09dedbb7c16816e4d41e827d3571477bacc9). Blind SHA-256: `74b811a481262ffdda1aa45a227c7564e9443d36784fd66ca097bbfbfaf4c8eb`. It hashes 76 files, including all originals, measured gains, masks, predictions, witnesses, coherent variants, residuals, unrestricted and conditional results, traces, exact scene boxes, bounds and timings. External intake and command logs are separately hashed in the same receipt.

The [independent proof records](proofs.json) cover 8 unrestricted searches over **13¹⁹ = 1,461,920,290,375,446,110,677** worlds each, plus 72 entrance-class searches. The checker refit the controls, rebuilt first-hit geometry and texel predictions, rescored witnesses and coherent variants, replayed strict removals, lower bounds and prunes, verified uniform optimal boxes, and matched winning class counts to the unrestricted count. It rechecked the seal at the start and end. **124 proof nodes, 12,803 strict state exclusions and 36 node prunes** were verified across the 80 certificates; no unresolved frontier. This was a proof over the whole space, not enumeration of 13¹⁹ worlds.

The build took 8.36 s, the full blind command 35.98 s, and the independent audit command 16.03 s. All 80 searches together consumed 0.210 s of internal search time; proof replay alone took 2.465 s. There were 16,516 complete score evaluations and 536 bound calls. The [per-call performance table](tables/search-and-proof.csv) includes first-witness, first-optimum and certification times, shared preparation and complete per-target timings. The [unmodified audit output](audit.json) records both primary endpoints independently.

## Decision for the house

**Do not yet adopt the four-direction model as appearance-validated for a full-house rerun.** The preregistered recognition-improvement endpoint passed for both samplers; the added-appearance endpoint failed for both. Footprint is the better candidate for the next prospective test. Use fresh isolated oak calibration, then a held-out spruce cube and bottom-slab eave at the intended house distance and pitch. Include adjacent south/east faces, where this trial also missed tolerance; freeze per-face error and silhouette criteria before capture. That test can distinguish a repeatable material/face discrepancy from a problem specific to the gate view, without inferring its cause from these held-out data or applying a correction to them. A separately frozen house experiment can test **recognition** as an explicitly exploratory endpoint; this gate does not justify claiming the house roof or its entrances are already recovered.

## Replay

The [evidence bundle](evidence.tar.xz) ([digest](bundle.json)) contains the blind outputs, independent audit, original manifests, command logs and intake record. Original PNGs are restored from the operator's unchanged ZIP. Set `ORIGINALS` and `ASSETS` (pinned Java 26.3 JAR or extracted resources) and use new directories:

```sh
RESULT=results/up-opening-real/attempt-01
RUN=/tmp/mcr-real-gate-restored
SRC=/tmp/mcr-real-gate-pinned
python3 "$RESULT/restore.py" --originals "$ORIGINALS" --out "$RUN"
git worktree add --detach "$SRC" ba7aabb7631b8827cad4ce1a908688f146167809
sh "$SRC/apps/house_scale/build.sh"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 "$SRC/apps/up_opening/audit.py" \
  --assets "$ASSETS" --blind "$RUN/blind" --manifest "$RUN/blind-seal.json" \
  --sha256 74b811a481262ffdda1aa45a227c7564e9443d36784fd66ca097bbfbfaf4c8eb \
  --out /tmp/mcr-real-gate-new-audit
python3 "$RESULT/tables.py" --run "$RUN" --source "$SRC" --out /tmp/mcr-real-gate-tables
python3 "$RESULT/figure.py" --run "$RUN" --out /tmp/mcr-real-gate-comparison.png
```

Restoring into a fresh directory reproduced all 76 sealed files and the archived independent audit byte for byte. Replaying the audit on another machine can produce different timings. No real image was used to tune the renderer or amend the acceptance criteria.
