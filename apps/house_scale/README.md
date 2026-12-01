# Reconstructing the 150-cell synthetic house

This adapter solves the Java 26.3 [preflight house](../../experiments/small_house_preflight/) from a single 640 × 480 image with a known camera. The footprint run certifies a global minimum of zero and the complete set of optimal legal scenes. Only 41 of 150 cells have a unique state. [Measured results](RESULTS.md) · [All 150 cell domains](evidence/house-cells.csv) · [Evidence archive](evidence/certificates.zip) · [Frozen future Minecraft protocol](capture/CAPTURE.md).

![The generating house, one optimum, and another optimum with its entrance filled](evidence/house-comparison.png)

## The inverse problem

The solver takes a camera and candidate coordinates, a background plate, per-direction RGB gains and one target. Every candidate starts with the same 13 allowed states: air, or a full block, dry bottom slab or dry top slab in oak, spruce, stone or stone bricks. Only the generator and post-solve auditor read the known arrangement. Nothing from a smaller stage is used as a constraint or a seed at the next stage.

The [historical renderer](../faces/) still supplies intersections, Java model/UV variants, nearest or footprint sampling, and per-face exposure. The mask is the intersection of the safe-center masks for **all** candidates and their legal shapes. It does not depend on target RGB, the incumbent or the generating house. A potentially visible unsupported face or ambiguous intersection excludes the pixel for every scene. The background outside the working rectangle also pays loss. Only south, east and down are eligible here. The synthetic painter can illustrate every side using its own synthetic lighting; that is never evidence for a real exposure.

The objective is the historical sum of integer twice-Huber RGB8 losses (threshold 8) at the nearest occupied surface, with the background as the last possible owner. A cell uses one legal model/texture variant across **all** its observed faces and pixels. Variant choices realize the state score; they do not multiply the number of optimal block-state scenes.

## How the search scales

1. [Prepare the rays](problem.py). Stream the original face atlas one cell at a time and retain only its projection. On each scored ray, sort possible owners by physical depth and check that the candidate volumes do not overlap out of order. Group pixels only when they have identical ordered lists of cells and identical sets of shapes that hit each cell. Sum their integer losses for each recipe. The native input uses offsets into variable-length arrays; a group can have more than four owners. The 13-bit masks describe **one cell's legal states**, never its location or its ray length.
2. [Bound a product of domains](kernel.cpp). Groups with a forced owner contribute to one shared cost vector for that cell. On uncertain groups, allow each group its least expensive reachable first hit or background. This relaxation can only reduce the score. To condition on one cell and state, hold its variant fixed across all its affected groups; prefix/suffix minima give the alternatives before and after it. Minimize over that cell's legal variants only after accumulating the costs. Taking the largest of the unconditional and per-cell lower bounds remains admissible. The universal upper bound fixes one legal variant for each cell/state, then takes maxima over the feasible owners of uncertain groups. Every completion can be scored at least as well as this upper bound.
3. [Search and certify](solve.py). The all-air assignment is the first feasible bound. A speculative attempt to attain the root lower bound and, if needed, coordinate descent supply concrete incumbents. Neither can remove a domain from the proof. Start the proof again from all 13 states: remove a value or prune a node only if its lower bound is **strictly greater** than the incumbent. If the lower and universal upper bounds agree, every assignment in that box has exactly that score. Otherwise propagate again or branch into disjoint sets on a cell whose possible states affect the most evidence. A witness alone cannot certify the full set of ties.
4. Store the optimal leaves as a **disjoint union of Cartesian products**, not a list of assignments. Count each product and sum with arbitrary-precision integers. Per-cell supports are the union of its masks; multiplying those supports is generally wrong. An exhausted search reports `UNRESOLVED`, a feasible witness, a conservative lower bound and the remaining frontier; it never publishes incomplete supports as exact. RGB loss uses 64-bit integers; the number of worlds is never stored in that type.

The [independent verifier](independent.py) uses projected texel polygons and physical depths from the separate screen-space painter, not the production atlas, grouped C++ costs or search kernel. It recomputes the mask and witness RGB, first-hit owners and coherent variant choices, independently bounds every removed state/variant, checks every split and strict prune, proves the universal cost of retained boxes, and accounts for the entire initial domain by exact volume. Only then does it compare the known generating assignment to the optimal set. [Exhaustive tests](test_scale.py) additionally compare every state world on a real five-owner synthetic ray configuration and on small adversarial problems.

## Reproduce

Use Linux, C++20, Python 3.10+ (assertions enabled), NumPy, SciPy, Pillow and the pinned vanilla Java 26.3 JAR or extracted resources. The optional figure command uses DejaVu Sans. Run from the repository root; give the measurement and rehearsal commands **new** output directories. No genuine house screenshot or copy of the game assets is distributed.

```sh
ASSETS=/path/to/26.3.jar
sh apps/house_scale/build.sh
python3 apps/house_scale/test_scale.py --assets "$ASSETS" --out /tmp/house-checks.json
python3 apps/house_scale/measure.py --assets "$ASSETS" --out /tmp/house-run
python3 apps/house_scale/figures.py --assets "$ASSETS" --release /tmp/house-run --out /tmp/house-figures
python3 apps/house_scale/check_capture.py --assets "$ASSETS" --out /tmp/house-rehearsal
```

The measure command generates each target independently, runs both samplers in clean processes with one BLAS/OMP thread, seals all eight outputs and their times, then launches the eight truth audits. Seeds and tie breaking are deterministic; wall time, binary builds and the resulting timestamped seal depend on the host. For a single target, invoke `solve.py --assets … --input … --out … --method footprint --nodes 30000 --seconds 90`. The input directory contains only `board.json`, `empty.png`, `target.png` and `gains.json`.

To verify the published blind files without rerunning inference, unpack [certificates.zip](evidence/certificates.zip) into an empty directory. From there:

```sh
sha256sum -c SHA256SUMS
python3 /path/to/repo/apps/house_scale/seal.py blind blind-seal.json --verify c6ec3c8d839a9fceab465591bf9bc4a1e990aa80b19a68e853f60c1bc00bd3ad
```

`blind/<stage>/<sampler>/result.json` contains the witness, variants, exact counts, product masks, support masks, timings and counters; `trace.json` describes the domain partition. A mask integer uses bit *i* for state *i* in the result's zero-based `ledger`. The 640 × 480 mask is white where scored; the witness hatches excluded centers. The 256 × 256 owner image covers the board's working rectangle, with background/unsupported encoded as 0 and cell *i* as *i*+1. `audited/` contains separate certificates and coordinate-by-coordinate state tables; `fixtures/` keeps truth outside each blind input. The archive also includes the test report and the synthetic rehearsal of the future capture procedure.
