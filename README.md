# Minecraft Reconstruction (mcr)

Minecraft Reconstruction is a personal project I'm working on to reconstruct Minecraft structures from one or more 2D images and eventually export the result as an actual Minecraft build/schematic.

I originally thought the problem would mostly be about figuring out where blocks are in 3D, but it gets complicated pretty quickly once you have occlusion, partial blocks like slabs and stairs, ambiguous camera angles, hidden geometry, and multiple block states that can explain the same pixels.

Because Minecraft already lives on a discrete grid with a finite set of legal block states, I'm trying to take advantage of that directly instead of first reconstructing a generic mesh or point cloud and converting it back into blocks afterward. The project is mainly a mix of computer vision, inverse graphics, computational geometry, and constraint solving.

The main implementation is in C++20.

## Where the project is at

This is still early-stage work, so it is not an end-to-end screenshot-to-schematic tool yet.

The [complete **synthetic** small-house reconstruction](apps/house_scale/RESULTS.md) now searches a 5 × 5 × 6 volume from a single known view, with all 13 Java 26.3 states legal at every cell. A separate checker certified the footprint optimum: it contains the generating house, uniquely fixes 41 of 150 cell states and retains the hidden alternatives. The [per-cell map](apps/house_scale/evidence/cell-support.png), [reproduction commands](apps/house_scale/) and [frozen genuine capture proposal](apps/house_scale/capture/CAPTURE.md) distinguish scored surfaces from untested or invisible ones.

The [first genuine house submission](results/house-real/attempt-01/) stopped at input validation: all ten delivered files were lossy WebPs. The report preserves their hashes and the frozen PNG reader's rejection. Neither sampler ran.

The [original-PNG retry of the genuine house](results/house-real/attempt-02/) passed its controls. Both samplers certified that the generating house was optimal; footprint uniquely identified 41 of 150 cells and nearest identified 35. Both earned **PARTIAL** because regional color errors exceeded the frozen limit. The entrance and windows remained indistinguishable from filled openings.

A [synthetic entrance experiment](apps/up_opening/) tests what an independently calibrated top face can add. In the [genuine 19-cell gate trial](results/up-opening-real/attempt-01/) under the [frozen protocol](apps/up_opening/CAPTURE.md), adding up distinguished both entrances while preserving all 13 states of the hidden rear block. The baseline tied every entrance class. Both samplers remained **PARTIAL** because the new color predictions missed the regional tolerance, including on the spruce roof.

A [new prospective full-house entrance experiment](apps/house_opening/) applies the same four-direction comparison to all 150 house cells. The [capture card](apps/house_opening/CAPTURE.md) freezes both house configurations, all 80 searches, separate structural and regional appearance outcomes, and an optional one-frame spruce eave control. The [genuine house evaluation](results/house-opening-real/attempt-02/) certified all 80 searches; four directions identify both entrances, while all eight overall grades remain PARTIAL on appearance. The [native Minecraft export](apps/house_export/) includes separate templates for uniquely identified cells and complete optimal witnesses.

A **working PNG-to-scene demonstration** is now available: an exact-color PNG plus known camera/grid metadata produces a legal A2 scene witness and exact supported block states. The [demo guide](docs/png-reconstruction-demo.md) includes a one-command invocation, committed examples and end-to-end validation. It distinguishes uniquely recovered cells from hidden or ambiguous states.

The first genuine **Minecraft Java 1.21.1 screenshot** now has an [exploratory partial-observation reconstruction](docs/minecraft-capture-interpretation.md). A narrow flat-pack appearance adapter admits conservative interior rays; the unchanged exact solver returns a witness and exact supports, independently checked over all 6,561 worlds. The 2,798 admitted pixels leave 36 feasible scenes, including the generating truth; every cell remains ambiguous. Calibration used this same image, so a second independent real capture is still needed before claiming reliable compatibility. The [capture kit](docs/minecraft-capture-compatibility.md) now fixes integer teleport centering; the historical image retains its own correct camera.

Right now I'm building the reconstruction side under known cameras first. The idea is to get the geometry, visibility, ambiguity handling, and solver behavior right in small controlled cases before adding camera recovery and real Minecraft screenshots on top.

The first C++ milestone is complete. It uses a tiny 2 x 2 x 2 world where each cell can be air, a stone cube, or an oak cube. The point of the milestone was to build a reconstruction core that I can actually check exhaustively rather than immediately scaling up something I don't fully trust.

For that milestone, every one of the 6,561 possible worlds is tested against an independent Python reference implementation. The C++ renderer, ray traversal, constraint propagation, feasible-world decisions, and supported block states all have to agree with the reference.

The detailed acceptance record is in [docs/milestone-1.md](docs/milestone-1.md), and the higher-level C++ design notes are in [docs/design.md](docs/design.md).

The [second C++ milestone is complete](docs/milestone-2.md). It adds oak bottom slabs and exact A1 feasibility, simultaneous witnesses, requested state support and whole-scene supported domains, with zero combinatorial search. Both independent C++ rendering paths agree with frozen Python on all 65,536 four-state worlds.

The implementation progressed through [geometry](docs/milestone-2a.md), [single-ray constraints](docs/milestone-2b-rays.md), [shared propagation](docs/milestone-2b-propagation.md), [complete feasibility](docs/milestone-2b-feasibility.md), [requested support](docs/milestone-2b-support-query.md), and [exact projection](docs/milestone-2b-projection.md). The [2C correctness gate](docs/milestone-2c-correctness.md) checks all 195,620 observation families across eight camera/view suites. The [2D1 benchmarks](docs/milestone-2d1-benchmarks.md) record runtime, work, memory and ambiguity.

With six axis views at 8 x 8 pixels, 87.06% of cells are identifiable when averaging over all A1 truth worlds. The earlier 91.04% figure averages over cube-only truth worlds while still allowing slabs during inference. [The final record](docs/milestone-2.md#reconciliation-9104-versus-8706) reconciles these populations and explains the limits of the tiny experiment.

The [A2 development foundation](docs/a2-foundation.md) adds incomparable bottom/top slab geometry, both the original oak/stone palette and a same-material oak control, and exact branch-and-propagate inference. The solver now separates independent residual components and checks actual ray hit patterns before using a fixed-hit shortcut. Physical path and triangle fixtures retain the gap between local consistency and global feasibility in both palettes. The [A2 correctness gate](docs/a2-correctness.md) is complete for both palettes: every tiny-world camera family, all four optimization configurations, exact supports and witnesses, and Release/ASan/UBSan coverage.

The **fixed eight-cell A2 scaling experiment is complete**, with a [final report](docs/a2-scaling-8cell.md) synthesizing the preserved [scientific review](docs/a2-scaling-review.md) and [review evidence](results/a2-scaling-review/README.md). The [adoption record](docs/a2-scaling-adoption.md) establishes the canonical **491,199-case reconstructed exploratory 8-cell A2 scaling dataset**. It is not the recovered original 410,953-case run, is not proven equivalent, and is not a verified correction or superset. Its protocol was explicitly reconstructed after the original artifacts were lost; its exact protocol and provenance are preserved in the [artifact index](results/a2-scaling-8cell/README.md). No scientific claim depends on reproducing the historical count. Search in this tiny corpus depends on arrangement, visibility and material information as well as incomparable-cell count; the report separates occupancy sensitivity and branch reductions from causal or general runtime claims. **Larger-volume scaling is suspended indefinitely; collection has not started.**

The Python code under [reference/](reference/) is intentionally kept around as a frozen research/reference implementation. New solver work is happening in C++.

## What I'm exploring

The reconstruction is being treated as a discrete inverse-rendering problem: the unknown object is the actual Minecraft scene itself, not an intermediate mesh.

A screenshot gives evidence about which block states could be present along each camera ray. Foreground blocks can hide deeper blocks, so the constraints are coupled through visibility rather than being independent per voxel. When the images don't determine something, I'd rather keep that part of the reconstruction ambiguous than make up a block just to force a single answer.

The exact core now supports incomparable slab geometry. The current priority is connecting images to that core through a usable reconstruction pipeline, starting with synthetic first-hit colors and known cameras. Controlled real Minecraft captures are the next practical step; automatic camera/lattice recovery remains future work.

## Try the PNG demo

```sh
cmake --preset png-demo
cmake --build --preset png-demo --parallel 2
ctest --preset png-demo --parallel 2
./build/png-demo/mcr_reconstruct --image examples/a2-png/visible-mixed/image.png \
  --camera examples/a2-png/visible-mixed/camera.json --output reconstruction.json
```

This preset uses vendored PNG/JSON code and Python's standard library for tests. It runs the focused regressions and PNG end-to-end tests without historical acceptance-corpus generation or benchmarks. The [two examples](examples/a2-png/README.md) demonstrate complete recovery and genuine occlusion ambiguity; [validation evidence](results/png-reconstruction-demo/README.md) was produced in the development environment.

## Build and test

Requirements for the C++ project are a C++20 compiler, CMake 3.20+, and Ninja.

```sh
cmake --preset release
cmake --build --preset release --parallel 2
ctest --preset release --parallel 2
```

The full A0, A1 and A2 correctness validation also uses Python 3.10+ and NumPy because it compares the C++ implementation against the frozen Python oracle.

For address/undefined-behavior sanitizer checks with GCC or Clang:

```sh
cmake --preset a2-sanitize
cmake --build --preset a2-sanitize --parallel 2
ctest --preset a2-sanitize --parallel 2
```

## Repository layout

- `include/mcr/` and `src/` — C++ geometry, cameras, grid traversal, rendering, and inference
- `apps/reconstruct/` — PNG/camera adapter and `mcr_reconstruct` executable
- `examples/a2-png/` — real PNG inputs, known scenes/cameras and reconstruction results
- `third_party/` — pinned, licensed PNG and JSON dependencies
- `tests/` — unit, adversarial, and cross-language correctness tests
- `experiments/` and `src/experiments/` — experiment and benchmark code
- `reference/python/` — frozen Python research implementation
- `docs/` — design notes and milestone acceptance records
- `results/` — recorded experiment/benchmark evidence

The suspended larger-volume study retains its [preregistered protocol](docs/a2-scaling-larger-protocol.md), [machine-readable specification](experiments/protocols/a2-scaling-larger-v1.json), [collector/reference preflight](docs/a2-scaling-larger-preflight.md), [72,148 frozen input slots](results/a2-scaling-larger-v1/inputs/input-manifest.json) and [deployment evidence](docs/a2-scaling-larger-deployment-amendment-2.md). These artifacts are preserved for provenance. No further benchmark infrastructure work or collection is planned; larger-volume performance remains unestablished.

The [Java 26.3 vanilla face diagnostic](apps/vanilla_face/README.md) ranked spruce top slab first on a genuine held-out F2 capture. After calibration on a separate oak cube it matched all 3,200 face pixels exactly. Its downloadable example is synthetic.

The [two-cell reconstruction](apps/two_cell/README.md) ranks all 169 front/rear state pairs. Two genuine Java 26.3 F2 captures passed its prespecified audit: the partially visible rear block had two indistinguishable shapes, and behind a full cube all 13 rear states tied.

The [four-cell optimizer](apps/four_cell/README.md) now certifies the best image fit and every tied scene with structured branch-and-bound. Synthetic checks compare against all 28,561 assignments and audit every prune. The search reduces complete-scene evaluations; a consistent whole-command speedup was not established. On the genuine four-cell captures the correct optimal sets were preserved; the layered board was PARTIAL on rear-face appearance and the hidden board passed. The [isolated-block distance experiment](apps/distance_probe/README.md) investigates this with the original renderer. [Eight-frame Minecraft capture card](apps/distance_probe/CAPTURE.md).

The [experimental pixel-footprint sampler](apps/footprint/README.md) averages the texture covered by one screen pixel on its owning face. Nearest remains the default. The candidate and [seven-frame validation protocol](apps/footprint/CAPTURE.md) are frozen for a fresh Java 26.3 comparison; synthetic results are recorded separately from real-image acceptance.

The [neutral-color distance diagnostic](apps/neutral_color/README.md) measures signed RGB errors on gray and white concrete at 3, 9 and 13 blocks. Its [eleven-frame capture card](apps/neutral_color/CAPTURE.md) and analysis rules are frozen before the new real capture; the comparison does not change reconstruction.

The [ten-cell doorway demonstration](apps/doorway/README.md) reconstructs an oak-and-stone-brick frame from a synthetic image, infers air in the opening, and preserves all hidden alternatives. Its [independent verification and timings](apps/doorway/RESULTS.md) cover the full 13-state domain at every cell. Part 1 is synthetic only; the [future Minecraft capture protocol](apps/doorway/CAPTURE.md) is frozen.

The [experimental additional-face renderer](apps/faces/README.md) extends that fixed south-face control to separately calibrated cube and slab faces. [Independent synthetic results](apps/faces/RESULTS.md) separate mask coverage from pixel accuracy and search time. The [oblique Minecraft protocol](apps/faces/CAPTURE.md) is frozen for a later real-image validation.
