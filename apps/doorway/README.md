# Ten-cell doorway reconstruction · Java Edition 26.3

**Part 1: synthetic only.** A single target image decides which legal blocks form a recognizable oak-and-stone-brick doorway. A separately measured empty plate and oak frame supply background and calibration. The camera and ten possible grid positions are known; the positions of the posts, lintel, opening and rear block are **not** supplied as state constraints. All ten start independently with all 13 states, without a doorway template, sparsity penalty or material prior.

![Independent synthetic 640×480 doorway](examples/open.png)

On the synthetic open image, both opening cells are identified as air. The oak visible just beneath the middle of the lintel can be a rear full cube or a bottom slab. On the blocked control, all 13 rear states tie. See the [measured results and limits](RESULTS.md), [footprint diagnostics](evidence/open-footprint.png), [nearest control](evidence/open-nearest.png), and [blocked control](evidence/blocked-footprint.png). The [frozen future capture protocol](CAPTURE.md) is prepared but has **not** been run on a real doorway.

## Run from a fresh checkout

Linux, C++20, Python 3.10+, NumPy and Pillow. Supply the vanilla Java 26.3 client JAR or an extracted asset directory with the same [pinned model and texture contents](../vanilla_face/asset-lock.json). Rendered synthetic examples are committed; no game client or raw texture pack is bundled.

```sh
sh apps/doorway/build.sh
python3 apps/doorway/paired.py --assets /path/to/26.3.jar --captures apps/doorway/examples --out /tmp/doorway-pair
```

That one experiment command fits only `empty.png`/`oak.png`, reconstructs `open.png` and `blocked.png` separately with both samplers, saves every result, and prints a pre-audit SHA-256. Run the independent audit only after recording that seal:

```sh
python3 apps/doorway/audit.py --assets /path/to/26.3.jar --sealed /tmp/doorway-pair --seal PRINTED_SHA256 --out /tmp/doorway-audit
```

For one image and an existing oak fit (default sampler is **nearest**, explicitly opt into footprint):

```sh
python3 apps/doorway/doorway.py calibrate --assets /path/to/26.3.jar --empty apps/doorway/examples/empty.png --oak apps/doorway/examples/oak.png --out /tmp/doorway-fit.json
python3 apps/doorway/doorway.py solve --assets /path/to/26.3.jar --empty apps/doorway/examples/empty.png --image apps/doorway/examples/open.png --fit /tmp/doorway-fit.json --sampler footprint --out /tmp/doorway-open
```

Use a new output path each time. `result.json` gives the exact best integer cost, one rescored witness with coherent asset variants, each cell's supported states, and the **complete optimal set** as disjoint boxes. A box is ten bit masks in A…J order. Set bit s enables state s from the included zero-based ledger; choose one enabled state per cell *within the same box*. The union of the boxes, not the product of the marginals, is the answer. An optimum need not match every pixel. `trace.json` records every decision; `timing.json` separates factor preparation, first optimum, certification and application time. The paired run also measures complete subprocess wall time.

Full-resolution observed, predicted, owner, depth, residual and scoring-mask PNGs accompany every solve. Gray stripes denote pixels for which this camera/profile makes no appearance prediction. In `owner-index.png`, 0 is background, 1…10 are A…J, and 255 is omitted. In `depth.png` valid hits are axial depth in blocks (3 or 6); background is 0, omitted is 255. Predictions on valid pixels are unmodified RGB8.

## What the engine does

- **Projection.** The camera is unchanged from the face experiments; square-pixel focal length 240. Translating the locked model's UV rectangle to each cell supplies the existing nearest or one-pixel footprint prediction. Center-ray visibility and material-independent scoring support are fixed before reading the target. Integer slab interval tests consider all possible cube and half-cube geometries. If the ray can hit any non-south surface, or graze a face border, it is omitted for **every** assignment. This permits a wider doorway without inventing a lighting or appearance model for side faces. Adjacent south faces, the measured sky and occlusion boundaries otherwise count normally.
- **Search.** The generalized native engine branches on all ten legal domains together. It directly reuses the frozen four-cell per-ray minimum kernel and integer doubled-Huber loss (δ=8). It groups equal hit/miss patterns, orders possible owners by depth, and allows the plate only when every nearer cell can miss. Per-pixel minima relax the requirement to pick one state/variant for the whole cell: they are lower bounds, not witnesses. A complete legal scene sets the upper bound; a complete evaluation minimizes the summed visible error of **one coherent variant per cell**. Impact affects branch order only. Prune strictly above the incumbent. When no unresolved variable can own a scored ray, close the entire box at one exact cost. A sparse score cache and disjoint boxes replace the old dense world-indexed arrays. This code's limits are 16 variables, 64-bit world counts, 4 potential owners on any *one ray*, and an enclosed 256×256 work rectangle; this board needs ten variables and at most two owners per ray. Outside the rectangle every world predicts the measured plate, and that loss is included.
- **Independent verification.** A separate program projects all eight box corners, builds their convex hulls and paints source texels forward on a rational subpixel grid. It shares the declared camera/palette and actual texture contents, but does not call the production projector, filter or search. On the demonstrator's unscored sides/undersides it draws flat display colors for legibility, not a simulation of new Minecraft shading. The reference builds scored-ray connected components from geometry alone and enumerates all local state tuples, preserving coherent variants. Disjoint components share neither a variable nor any scored pixel: their sum is the exact unrestricted cost, and their optimal tuple products are the exact global optima. The production search does not use this decomposition. Independently minimize every branch box; verify each bound, prune, constant-cost closure, partition, witness and entire winning set. A second, direct all-cell restricted enumeration and a connected five-variable case check the factorization and search independently.

## Reproduce the synthetic acceptance

```sh
python3 apps/doorway/check.py --assets /path/to/26.3.jar --out /tmp/doorway-synthetic --rounds 3
```

Generates a new synthetic background, near oak, open doorway, blocked control and deliberately inconsistent non-doorway image. It seals all timed runs before truth audit, compares independent and production predictions at every supported variant, audits every visited branch, checks a hidden subtree and contradictory per-pixel preferences, and rejects corrupt proof records. The measured commands require no F2 screenshots. The historical renderer, optimizer, benchmarks and image evidence are untouched.
