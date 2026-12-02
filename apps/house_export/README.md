# Export a certified reconstruction into Minecraft Java 26.3

[Download the data pack](house-opening-02/mcr-house-reconstruction-26.3.zip) · [Independent round-trip checks](house-opening-02/verification.json) · [Source experiment](../../results/house-opening-real/attempt-02/).

This is a separate export of the **four-direction footprint, unrestricted** predictions from the genuine house opening trial. Both photographs have a certified optimum. Each one supports two useful Minecraft-native templates: one that writes only uniquely determined cells and one that places a whole scene that actually attained the optimum. The exporter never reads the generating house, placement commands, truth audit, paired photograph or entrance-class conditional scores to choose a block. No material is invented to finish the back or the interior.

| Minecraft template | Included non-air | Explicit air | Omitted (left alone) | Meaning |
|---|---:|---:|---:|---|
| `mcr:open_supported` | 52 | 28 | 70 | Only the 80 singleton states in the open optimal set. |
| `mcr:filled_supported` | 53 | 21 | 76 | Only the 74 singleton states in the filled optimal set. |
| `mcr:open_witness` | 57 | 93 | 0 | One complete optimal open reconstruction, including choices at 70 ambiguous cells. |
| `mcr:filled_witness` | 54 | 96 | 0 | One complete optimal filled reconstruction, including choices at 76 ambiguous cells. |

Partial templates may not themselves be optimal when superimposed on arbitrary terrain: they are statements about individual fixed cells. Full templates are complete **joint witnesses**, not assemblies of independently plausible state choices. A certified witness can look unfinished from another viewpoint. Hidden placements are alternatives; the evidence does not recover the original hidden house. The [open](house-opening-02/open/open.json) and [filled](house-opening-02/filled/filled.json) sidecars give a world and local coordinate, every allowable state, and the blind witness choice for every cell, plus the complete joint optimum boxes. Coordinates increase in Minecraft X/Y/Z order, with template size **5 × 6 × 5**; local (0,0,0) was (−2,80,−2) in the experiment. No rotation, mirror or translation was used to infer a state.

## Try it in a separate world

1. Create a disposable **Java Edition 26.3** Creative world with commands enabled. Copy the unopened ZIP to that world's `datapacks/` folder. Run `/reload` and check `/datapack list enabled`. The pack contains only four structure templates and metadata; it does not place anything automatically.
2. Stand near two unused, loaded plots. These commands place one reconstructed house at each anchor, with no rotation or mirroring. Each full witness replaces all 150 cells in its volume, including explicit air.

   ```mcfunction
   /place template mcr:open_witness 0 80 0
   /place template mcr:filled_witness 10 80 0
   ```

3. To see only what the photograph established, use `mcr:open_supported` or `mcr:filled_supported` at a different plot. Unlisted cells are left as they were; **proven air is a placed state** and clears the destination. Start with empty plots if you want the two views to be visually comparable. The pack contains no world, seeds, lighting, texture variations or camera; moving or rotating a template can change its in-game appearance.

The next in-game acceptance check is deliberately small. Both commands below should report the indicated entrance after the two full placements:

```mcfunction
/execute if block 2 81 4 minecraft:air if block 2 82 4 minecraft:air run say Open entrance verified
/execute if block 12 81 4 minecraft:stone_bricks if block 12 82 4 minecraft:stone_bricks run say Filled entrance verified
```

To check both behaviors of the partial template at a third empty plot, seed one unknown cell and one known air cell, then place the template:

```mcfunction
/setblock 20 80 0 minecraft:gold_block
/setblock 22 81 4 minecraft:gold_block
/place template mcr:open_supported 20 80 0
/execute if block 20 80 0 minecraft:gold_block if block 22 81 4 minecraft:air run say Unknown preserved and proven air written
```

These in-game actions are proposed acceptance checks, not recorded live placements. The file-format check and independent image/score round trip below were actually executed. Canonical format references: [Java 26.3, data pack 121.0](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-3), [metadata version fields](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-9), [structure NBT layout and placement command](https://minecraft.wiki/w/Structure_file).

## Provenance and reproduction

The exporter checks the published [blind manifest](../../results/house-opening-real/attempt-02/blind-seal.json), [independent proof](../../results/house-opening-real/attempt-02/proofs.json) and prospective candidate board by SHA-256. For each invocation, the only files it needs are the board, proof summary, manifest, sealed palette ledger and **that target's** sealed results. It selects only the unconditional result, checks 13¹⁵⁰ starting worlds, exact proof coverage, no unresolved frontier, disjoint optimal boxes, exact scene count, marginal supports and membership of the entire witness in a single joint box. The two published exports were created in separate input directories containing only those five files. The proof contains counts and bounds, not generating placements. Scoring-only texture variants have no Minecraft block-state property and are not serialized.

The verification program decodes the four compressed NBT files extracted from the finished ZIP using a separate Java reader, checks native dimensions, palette/namespace, dry slab properties, coordinate order, exact air and omitted cells. Both full witnesses were independently rendered from their **decoded** states with the original gains and mask. All **307,200** RGB, owner and face pixels and the coherent variant vectors matched their sealed predictions. Scores were **211,345 open** and **205,119 filled**. It also checked every partial template cell against the exact marginal set and applied it to a sentinel-filled board to verify that all ambiguities remained untouched. This is an offline serialization and projection test, not a claim that Minecraft's own renderer matches those predictions; the real appearance grade remains PARTIAL.

The ZIP SHA-256 is `027db5d546bdff67c39cb478191f9e745aed0aaee1321bf3a42194beb2f26c42`. The files are standard gzip NBT (`DataVersion=5023`) under `data/mcr/structure/`, with an empty entities list. To reproduce on the tested Linux Python 3.12 runtime, first restore the real evidence using the [report instructions](../../results/house-opening-real/attempt-02/). From the repository root:

```sh
EXP=apps/house_export
EVID=results/house-opening-real/attempt-02
BOARD=apps/house_scale/capture/board.json
BLIND=/tmp/house-02-restored/blind
OUT=/tmp/mcr-export-02
mkdir "$OUT"
python3 "$EXP/export.py" --board "$BOARD" --manifest "$EVID/blind-seal.json" --proofs "$EVID/proofs.json" --blind "$BLIND" --target a --out "$OUT/open"
python3 "$EXP/export.py" --board "$BOARD" --manifest "$EVID/blind-seal.json" --proofs "$EVID/proofs.json" --blind "$BLIND" --target b --out "$OUT/filled"
python3 "$EXP/pack.py" --open "$OUT/open" --filled "$OUT/filled" --out "$OUT/mcr-house-reconstruction-26.3.zip"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 "$EXP/verify.py" --pack "$OUT/mcr-house-reconstruction-26.3.zip" --board "$BOARD" --manifest "$EVID/blind-seal.json" --proofs "$EVID/proofs.json" --blind "$BLIND" --assets "$ASSETS" --out "$OUT/verification.json"
```

The exporter and packer use the Python standard library. The independent check additionally uses the locked 26.3 assets, the original oracle's Python dependencies and Java 21 with the compiler module. No new inference, calibration, thresholds, data collection or search budget is involved.
