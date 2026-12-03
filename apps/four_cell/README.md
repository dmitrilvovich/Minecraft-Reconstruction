# Four-cell first-hit model and oracle

The [original capture protocol](CAPTURE.md), frozen model, native source and independent oracle remain here. The footprint and doorway experiments import these modules in place. This is a scientific verification dependency, not the production entry point.

To build the checker and regenerate its synthetic proof records, use a fresh output directory and the pinned Java 26.3 assets:

```sh
sh apps/four_cell/build.sh
python3 apps/four_cell/check.py "$ASSETS" --evidence "$NEW_EVIDENCE"
```

The [original report, example boards, full score tensors, timings and benchmark driver](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/apps/four_cell) remain at their published paths in the archive. Use that checkout to replay the timing study. [Current reconstruction engine](../../docs/architecture.md).
