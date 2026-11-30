# Small house: synthetic scaling preflight

A complete 5 × 5 Minecraft house makes the current search limits measurable. It has a stone-brick floor, oak walls, spruce corner posts, a 1 × 2 open entrance, three window openings and a stepped spruce roof above a 3 × 3 × 3 interior. The independent forward painter produces the images; this probe does not read real screenshots or use any measured RGB gains. The camera, legal states and intended world are in the script. Only the generator and post-solve verifier see the state labels.

![Generated house at its native 640 by 480 resolution](house-synthetic.png)

**What was reconstructed.** An isolated 5 × 3 front wall, with no rest of the house present, was solved from one independent footprint image. All 15 cells had all 13 legal states available; the solver had no doorway template. The score was zero; the unique optimal scene included both air cells and the stone-brick lintel. The independent audit replayed every one of 196 bounds and 168 strict prunes, scored all 13 terminal assignments and certified the partition of 51,185,893,014,090,757 possible assignments. This is an exact optimum-set certificate, not a full exhaustive ranking. Only south/east/down were eligible in reconstruction; generator-only lighting for the top and other faces was not supplied to the solver.

**What was only rendered.** The full 5 × 5 × 6 volume has 150 candidate cells and 98 occupied cells in the generator. Real-condition face eligibility, using the three direction names but synthetic gain values, leaves 297,884 of 307,200 centers eligible. Of the 3,039 eligible centers intersecting a candidate, 389 cross more than four possible cell owners; one ray may have nine. The current native solver has a 16-cell limit, a four-owner limit and a 64-bit domain-volume counter. No full-house optimizer run or uniqueness claim is made. The illustration uses synthetic lighting for all normals, including the roof; it is not real-Minecraft top-face validation.

Even if every face were measurable, one image cannot reveal every block. Replacing the rear floor cell at (−2,80,−2) from stone bricks with air leaves all 307,200 synthetic pixels unchanged. In the displayed generator state, 42 of its 98 occupied cells have no first-hit pixel. This count does not imply that all combinations of changes to these cells leave the image unchanged.

**Next step.** Scale this exact board in stages: front wall, corner, shallow shell, then full volume. Remove the four-owner and 16-cell representation limits, and represent large scene counts and hidden alternatives without expanding them. Preserve the first-hit semantics, admissible bounds, exact ties on smaller overlap cases and the distinction between a certificate and an unresolved search. Do not use the known house shape to restrict candidate domains.

Reproduce from the repository root with Python, NumPy/SciPy, Pillow, C++20 and the pinned 26.3 game assets:

```sh
sh apps/faces/build.sh
python3 experiments/small_house_preflight/preflight.py --repo . --assets /path/to/26.3.jar --out /tmp/house-preflight-new
```

The output directory must be new. Artifacts include the full finite layout, two synthetic scene images, three-direction coverage overlay, full native wall search trace and independent certificate. [Geometry counts](house-geometry.json) · [15-cell stage](wall-stage.json) · [Wall certificate](wall-certificate.json). Timings are observations on one host.
