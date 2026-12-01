# One-image reconstruction of the complete synthetic house

**The unrestricted 150-cell footprint search is certified.** The generating house belongs to the global optimum set, the minimum score is zero, and every optimum gives the same first-hit cell and face on every scored pixel. The measurement uniquely identifies **41 states**, narrows **14** to proper subsets and leaves **95** completely unrestricted. It does not uniquely identify the entrance, the windows or the interior. The nearest control also certified its optimum, but the generating house is **32 loss units worse** than that optimum.

[Per-cell footprint results](evidence/house-cells.csv) · [Per-cell nearest results](evidence/nearest-house-cells.csv) · [Full precision stage measurements](evidence/stages.csv) · [Sealed predictions, traces, independent audits and fixtures](evidence/certificates.zip)

## What was put to the solver

The [preflight](../../experiments/small_house_preflight/) defines the target: stone-brick floor and lintel, oak walls, spruce corner posts, a two-block entrance, three window openings and a stepped spruce roof. There are 98 occupied cells in the generating volume. The camera is unchanged: 640 × 480, vertical FOV 90°, eye (8.5, 86.5, 12.5), Java yaw 146°, pitch 15°. The full board is the Cartesian product x,z = −2…2 and y = 80…85. Each of the 150 cells, including every intended opening and the entire interior, starts with the same 13 states.

Four images were generated separately by the independent projected-texel painter. The wall is z=2, y=81…83. The corner adds x=2 at the same heights. The shell includes all six heights in two connected strips two cells deep (x≥1 or z≥1). Only those stages use smaller candidate boards; the house uses the full box. No inferred wall, known occupancy, architectural prior or candidate restriction carries forward. The full target PNG is byte-identical to the version published at the preflight commit. The isolated wall reproduces the historical footprint singleton, score and scored-pixel count.

Both samplers see the same independent footprint-generated target and the same candidate-derived mask. The original footprint and nearest renderers, camera, models, textures, palette and integer score are unchanged. The generator illustrates six normals with synthetic lighting. The inverse gets only the three synthetic exposure values for **south, east and down**; eligibility follows the previously validated direction names. No genuine RGB data was read, and synthetic north/west/up gains never enter inference.

## Reconstruction and alternatives

“Fixed / partial / free” counts one, 2–12, or all 13 supported states in a cell. “Visible match” compares the representative's legal state to truth among occupied generating cells with at least one **scored** first hit; it is not a uniqueness rate. Counts are **block-state worlds**, not variant assignments. All eight global optimal sets were independently certified. Each happens to be one product box on these images, so the factorizations below are exact.

| Stage | Sampler | Optimum / truth score | Truth optimal? | Fixed / partial / free | Exact number of optimal worlds | Visible match |
|---|---|---:|:---:|---:|---|---:|
| Wall · 15 | Footprint | 0 / 0 | Yes | 15 / 0 / 0 | 1 | 13/13 |
| Wall · 15 | Nearest | 143,296 / 143,296 | Yes | 15 / 0 / 0 | 1 | 13/13 |
| Corner · 27 | Footprint | 0 / 0 | Yes | 23 / 2 / 2 | 676 | 23/23 |
| Corner · 27 | Nearest | 172,377 / 172,377 | Yes | 21 / 4 / 2 | 2,704 | 23/23 |
| Shell · 96 | Footprint | 0 / 0 | Yes | 44 / 5 / 47 | 2⁴ × 5 × 13⁴⁷ | 34/34 |
| Shell · 96 | Nearest | 160,169 / 160,201 | No | 38 / 11 / 47 | 2¹⁰ × 5 × 13⁴⁷ | 33/34 |
| House · 150 | Footprint | 0 / 0 | Yes | 41 / 14 / 95 | 2⁴ × 5¹⁰ × 13⁹⁵ | 31/31 |
| House · 150 | Nearest | 149,742 / 149,774 | No | 35 / 20 / 95 | 2¹⁰ × 5¹⁰ × 13⁹⁵ | 30/31 |

The 41 fixed footprint states are **14 air, 9 stone-brick floor blocks, 7 spruce planks (six post blocks and one roof block), 6 bottom spruce roof slabs, and 5 oak wall planks**. They all match the generator. Of the 31 occupied blocks that own scored pixels, 27 have unique states. The other four have identifiable material but could be a full block or a top slab: oak at (2,83,0), spruce at (1,84,−2), (1,84,−1) and (0,84,2). Ten further cells allow air or a bottom slab of any of the four materials. These 14 partial domains and the 95 free ones account for the entire 115-digit optimal count. The CSV lists every allowed state at every coordinate.

![Six layers showing which coordinates have one, two, five or thirteen supported states](evidence/cell-support.png)

All 14 uniquely empty cells lie at y=85. The two entrance cells (0,81,2), (0,82,2), and the three windows (0,82,−2), (−2,82,0) and (2,82,0) each admit **all 13 states**. In the isolated wall the entrance is uniquely air. In the full board, the mask must protect against more potential owners, including up-facing surfaces. The wall result therefore cannot be imposed on the house.

For a concrete counterexample, take the generating house and fill both entrance cells with stone bricks. This changes **490** pixels in the full synthetic rendering and **zero** scored pixels. The solver's representative differs from the generating image at 5,242 unscored pixels and matches its state IDs at 83/150 cells. That latter number is not reconstruction accuracy: many matches in unobserved space are accidental. A prior could pick a nicer-looking completion; the image does not justify giving it a better score. [Full comparison](evidence/house-comparison.png) · [Exact difference counts](evidence/counterexample.json).

## Image evidence and the control

| Stage | Scored / 307,200 | Scored rays intersecting candidates | Actual scored foreground | Max possible owners | Rays with >4 owners | Ordered groups |
|---|---:|---:|---:|---:|---:|---:|
| Wall | 304,409 | 1,955 | 1,869 | 2 | 0 | 54 |
| Corner | 302,892 | 2,079 | 1,993 | 4 | 0 | 78 |
| Shell | 298,473 | 3,550 | 2,185 | 6 | 185 | 121 |
| House | 297,884 | 3,039 | 1,891 | 9 | 389 | 111 |

The overall 96.97% mask coverage includes 294,845 full-house pixels that cannot intersect any candidate. Only 3,039 scored pixels can distinguish one assignment from another. Of these, 1,891 show foreground in the generating house and 1,148 show empty space. Another 9,316 screen centers are excluded. At this elevated camera the preflight's six-normal geometry had no edge exclusions; possible uncalibrated top faces cause the loss. Eligibility cannot depend on whether the **actual** house happens to show a usable face there. [Mask overlaid on the target](evidence/house-score-mask.png).

Footprint has zero scored RGB mismatches at every stage. Every optimum shares foreground/background, first-hit cell and normal on every scored ray, with no discrepancies against truth. Geometry alone also hides blocks: the original six-normal synthetic rendering has 42 of the 98 occupied generating cells with no first-hit sample at all. Supporting more normals would recover some evidence, but would not make a single image determine the interior.

Nearest gives the same unique front wall, but its optimum set is already larger at the corner. In the full house it forces a **bottom stone-brick slab** at (2,80,−1), excluding the true full stone-brick floor block. This is the only cell whose marginal omits the true state. Its representative disagrees with truth on first-hit owner and face at one scored pixel, differs in RGB on 1,738 scored pixels, and has foreground RGB MAE 3.762 (8-bit units). The shell has the same 32-unit truth deficit. These are genuine differences between two score functions on an independent *synthetic footprint* image, not evidence about model accuracy in a new Minecraft capture. No corrections were fitted.

## Search, time and independent checks

The full search starts with **13¹⁵⁰** worlds (168 digits). On the full footprint target the all-air seed costs 10,492,401; the image-only heuristic then reaches the admissible zero lower bound. This alone proves the minimum score, not the set of ties. At the root the proof removes 616 cell/state values using strict bounds. On the remaining product, independent lower and universal upper bounds coincide at zero. The checker accounts for both this box and all rejected worlds. No hidden Cartesian product is expanded.

Times below are a single sequential run in fresh processes, on x86-64 Linux with Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Pillow 13.0.0. Seed, first optimum and certification are cumulative **milliseconds from the start of search**, excluding preparation; command and audit are wall seconds including their separate interpreter startups. “Bounds / exact” includes the heuristic; exact evaluations are complete-scene score calls, not distinct worlds. Peak solver RSS was 64.7–70.4 MiB. Synthetic fixture generation for all stages took 9.526 s.

| Stage | Sampler | Prep (s) | First seed (ms) | First optimum (ms) | Certified (ms) | Bounds / exact | Strict values removed | Command (s) | Audit (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wall | Footprint | 1.176 | 0.053 | 0.157 | 0.259 | 4 / 3 | 180 | 1.350 | 1.065 |
| Wall | Nearest | 1.173 | 0.063 | 0.139 | 0.260 | 4 / 3 | 180 | 1.344 | 0.864 |
| Corner | Footprint | 2.130 | 0.059 | 0.135 | 0.297 | 4 / 3 | 298 | 2.282 | 1.430 |
| Corner | Nearest | 1.946 | 0.061 | 0.139 | 2.818 | 5 / 328 | 296 | 2.104 | 1.314 |
| Shell | Footprint | 7.295 | 0.112 | 0.306 | 0.512 | 4 / 3 | 580 | 7.455 | 3.490 |
| Shell | Nearest | 6.913 | 0.250 | 0.432 | 18.387 | 6 / 1,156 | 574 | 7.113 | 3.450 |
| House | Footprint | 11.856 | 0.171 | 0.352 | 0.666 | 4 / 3 | 616 | 12.024 | 4.814 |
| House | Nearest | 11.381 | 0.173 | 0.419 | 37.700 | 6 / 1,804 | 610 | 11.641 | 4.822 |

Each of these eight searches visited one proof node, made one round of strict value elimination and closed one uniform box. There were **zero branch-node prunes** on the staged runs; the counts above are strict *state-value* eliminations. The main cost was preparing the camera and face samples, not certifying the resulting factors. These timings describe this image, camera, mask and palette. More contradictory observations, weaker bounds, many interacting plausible owners or numerous disconnected optimal boxes can make search and certificate storage expensive. The code preserves a frontier on budget exhaustion; there is no claim of polynomial time, general 150-cell tractability or a ranking of 13¹⁵⁰ worlds.

The independent certificate reprojects the textures and tests actual ordering for each adjacent possible cell and legal shape depth, verifies mask and witness pixels, evaluates each state elimination in a fresh conditioned problem (including every coherent variant), and verifies the complete disjoint partition. It takes 0.105 s for the full footprint **trace replay alone**; rebuilding the independent optics accounts for most of the 4.814 s audit. The blind predictions, traces, masks, owner maps, diagnostics and command timings were sealed before the truth audits; the seal was verified again afterward.

| Independent check | Result |
|---|---|
| Five physical cells on overlapping rays, all 13 states | All **371,293** complete native scores matched an independent first-hit/variant table. Nonzero minimum 266,152; all **4,394** optimal state worlds matched. Also checked 665 conditional bounds, 120 scalar scores and a nonzero constant contribution outside the crop. |
| Eight small six-cell interaction problems | All **5,832** complete scores matched enumeration; 960 conditional bounds, 20 splits and 21 strict branch prunes checked. |
| Correlated hidden choices | All six cell marginals permit both alternatives, but only **63/64** assignments are optimal. The certificate returns six disjoint boxes and excludes the all-air assignment. |
| Coherent variant conflict | Choosing per pixel would yield a false zero. Enforcing a single variant per stone cell gives 100, as required. |
| No evidence / no search budget | All 13¹⁵⁰ worlds fit in one free product; with zero proof budget the solver reports `UNRESOLVED`, never a complete optimum set. |

[Machine-readable test checks](evidence/checks.json) · [Implementation and verification commands](README.md). Blind seal SHA-256: `c6ec3c8d839a9fceab465591bf9bc4a1e990aa80b19a68e853f60c1bc00bd3ad`. Evidence ZIP SHA-256: `6767e02a89523a4a100502fedd0722415cbaf4887cea22b159ddfee1e773dad4`.

## What to test in Minecraft

The solver can now attempt the complete candidate volume as stated. The outstanding empirical question is whether the three measured directions transfer to this more complex real lighting/occlusion geometry and whether the generating state world remains optimal. The [frozen capture plan](capture/CAPTURE.md) fixes the board, ten frames, directional controls, score, budgets, independent audit and verdicts in advance. A [synthetic rehearsal](evidence/capture-rehearsal.json) exercised that path with manufactured frames: footprint PASS, nearest FAIL, one deliberately drifted background INVALID SETUP. **No genuine house evaluation has been run.** Protocol manifest SHA-256: `e30dd81fccc5ad7736984fa43066f7815013b00b54ff766d91041ebe9258e3ed`.

Run the frozen three-direction house trial as written before changing the mask. For a later experiment that must distinguish the visible entrance and roof, prioritize independent genuine **up-face** calibration and transfer validation. North and west also remain unvalidated. A different visible surface and a genuinely occluded interior are different limitations: even an accurate top-face model cannot recover blocks that no scored ray reaches. Retain those alternatives, or collect another independently specified view if interior evidence becomes necessary.
