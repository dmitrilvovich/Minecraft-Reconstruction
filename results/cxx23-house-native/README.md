# Stage 4: original F2 ZIP to Minecraft Java 26.3

This is a retrospective migration replay of **house-opening Attempt 02**, not a fresh blind Minecraft experiment. The production run started with the corrected ZIP, declared card/board and 32 pinned asset files, with no Python interpreter or historical solution available. All **eight objectives were byte-identical**, all **80 searches** returned the same ordered traces, joint optima, witnesses, coherent variants and integer results, and the unchanged external checker verified **8,180 nodes**. All **eight overall verdicts remain PARTIAL**. The extra evidence distinguishes the entrances; it does not make the old appearance failures disappear.

[Native build and commands](../../docs/cxx23-migration.md#native-screenshot-to-minecraft) · [Download the four-template data pack](exports/mcr-house-reconstruction-26.3.zip) · [Machine-readable acceptance](acceptance.json) · [Java decoding and reprojection](java.json) · [Sealed predictions, objectives, proofs and scientific audit](sealed-evidence.tar.xz)

| Profile and sampler | Target | Optimum | Fixed / partly constrained / free | Margin over best wrong entrance |
|---|---|---:|---:|---:|
| Three, footprint | Open and filled (each) | 23,250 | 41 / 14 / 95 | 0 |
| Three, nearest | Open and filled (each) | 153,323 | 35 / 20 / 95 | 0 |
| Four, footprint | Open | 211,345 | 80 / 8 / 62 | 67,502 |
| Four, footprint | Filled | 205,119 | 74 / 3 / 73 | 89,951 |
| Four, nearest | Open | 1,096,746 | 76 / 12 / 62 | 53,505 |
| Four, nearest | Filled | 1,062,147 | 70 / 7 / 73 | 84,544 |

The generating house belongs to each certified optimal set; it was unavailable during reconstruction and export. Every objective used all 13 states at all 150 cells before conditional partitioning. The historical grading program independently rechecked all boxes, counts, counterfactuals, prunes, rasters and transfer-control observations after the new prediction seal. Its entire scientific report matches the old report except the seal identity and audit clock. Across the eight results, the only comparison exclusions were four measured timing fields. All 46 decoded mask/prediction/owner/face/residual rasters matched, including the optional transfer predictions. The as-received ZIP was [rejected](invalid-as-received.json) for `b_png.png`, unchanged. All 15 original PNGs and all four isolated-oak fits matched the corrected intake, byte for byte for the PNGs.

| Java-decoded template | Positions | Nonair | Explicit air | Omitted |
|---|---:|---:|---:|---:|
| [Open, supported](exports/open/open_supported.nbt) | 80 | 52 | 28 | 70 |
| [Open, witness](exports/open/open_witness.nbt) | 150 | 57 | 93 | 0 |
| [Filled, supported](exports/filled/filled_supported.nbt) | 74 | 53 | 21 | 76 |
| [Filled, witness](exports/filled/filled_witness.nbt) | 150 | 54 | 96 | 0 |

Both witness templates reproject to the original four-direction footprint costs and exactly the original per-cell variants, RGB, owners and normals. The independent Java reader checked the local coordinates, block properties, palette and the effect of applying supported-only placements to a sentinel-filled volume. The [open](exports/open/open.json) and [filled](exports/filled/filled.json) sidecars bind the live result to its exact sealed result, trace, original target, board, ledger and factors and list all remaining alternatives. They deliberately say `independently_verified: false` at export time. The later [external report](acceptance.json) binds its independent checks to these newly sealed bytes. No arbitrary result file or verification flag is accepted by the native exporter.

## Cost of the complete run

One Linux x86-64 release run, GCC 14.2.0 / CMake 4.1.3. The native process measured **14.969 s** from starting setup through verifying the export inventory. These are elapsed observations, not a benchmark distribution. [Receipt and counters](receipt.json):

| Phase | Seconds |
|---|---:|
| ZIP integrity, PNG decoding, SHA and repeats | 0.462 |
| Config/assets and four-direction calibration | 0.025 |
| Geometry (once); appearances (four times) | 0.005; 1.684 |
| Eight factor builds and immutable problems | 0.149 |
| 80 searches including live witness checks | 11.531 |
| Witness and transfer diagnostics | 0.550 |
| Prediction seal and verification; export and its seal | 0.142; 0.016 |

Other elapsed time includes original-byte copies, objective/result serialization and file I/O. Stage 3 measured **43.693 s** in total for 80 separate single-search command invocations: 24.559 s appearance, 7.014 s calibration and 8.855 s problem/search/write. Stage 4 amortizes preparation and also performs ZIP validation, diagnostics, sealing and export, which that earlier figure excluded. Search timings have different boundaries and vary with host load; the mathematical work did not get a new heuristic. Independent proof replay and Java decoding are external to both production timings.

## Reproduce

Build the native CLI as in the [guide](../../docs/cxx23-migration.md#native-screenshot-to-minecraft). The acceptance build disabled `BUILD_TESTING`, `MCR_BUILD_RECONSTRUCT` and Python3 discovery. It ran CMake/Ninja and GCC in a mount namespace with only the C++ build tools on PATH and no Python executable. The production execution was a separate namespace with just the binary, its native libraries, the capture inputs and a new output directory; no shell, source checkout, Python libraries, historical gains/solutions or verifier was mounted there. The 15 original private PNGs and the raw game assets are not redistributed.

```sh
CLI=build/native/mcr_house_native
CARD=apps/house_opening/protocol.json
"$CLI" campaign "$CORRECTED_ZIP" "$ASSETS" "$CARD" native-batch
# The original is a negative control: exits 1 and records only INVALID SETUP.
"$CLI" campaign "$AS_RECEIVED_ZIP" "$ASSETS" "$CARD" rejected-original
# External verification only. FROZEN is 62fa0fd with its original checker built;
# HISTORICAL contains the restored Attempt 02 blind/, blind-seal.json and audit/.
python tests/house_native/accept.py --run native-batch --historical "$HISTORICAL" \
  --frozen "$FROZEN" --assets "$ASSETS" --out new-independent-audit
python tests/house_native/setup_controls.py --cli "$CLI" --archive "$CORRECTED_ZIP" \
  --assets "$ASSETS" --protocol "$CARD" --batch native-batch --out new-controls
```

For the filesystem-isolation check, [isolate.sh](../../tests/house_native/isolate.sh) takes CLI, input directory (capture ZIP, `assets/`, and only the declared card/freeze/board/lock in their `apps/` layout), empty writable output parent, and then `campaign ZIP_BASENAME NEW_RUN`. It uses Linux bubblewrap only for the demonstration; normal production and memory clients do not need it. [Setup controls](controls.json) include rejection of declared departure, duplicate role, unsafe path, wrong format, changed repeat/background, failed silhouette and failed calibration. Changing the other target/repeat, removing the optional roof observation and adding a note left the single-search target’s objective, trace, witness diagnostics and templates identical. Native core and host tests also cover malformed CRCs, deflate tails, sizes/format, corrupted seals, unresolved and conditional results, invalid export modes and mismatching sealed/live results. Linux release regressions passed (25/25) and both new core/host tests passed ASan/UBSan (leak detection off). Windows and no-filesystem Node/WASM smoke jobs exercise the same memory implementation; neither is a replay of the private campaign.

To inspect the **published run**, extract [sealed-evidence.tar.xz](sealed-evidence.tar.xz) into a new directory. It includes all prediction files except private `prediction/originals/`, plus the external audit and proofs. Reinsert the originals **only** from the ZIP with SHA-256 `23e3a9ca403ba04b36161811e721c0b7439f9f2b9773efa29ff1d66151f0a38c`. Copy the two sibling seal JSON files and `exports/` from this directory and run:

```sh
"$CLI" verify restored-run \
  06deef1b3093c004db373e96ab7f75f04f0038f6a0e2dc711b005301cf4a52c3 \
  c7d7dadd231c86146ba9fe211756b8ca1219094dc23334e75c3bbf55c61c8b39
```

Fresh reruns produce fresh external seals because timings are deliberately recorded. The NBT/data pack contents are deterministic for the same selected optimum. Place the data pack in a Java 26.3 world's `datapacks/`, load it, and use e.g. `/place template mcr:open_supported ~ ~ ~` or `/place template mcr:filled_witness ~ ~ ~`. The placement origin is the minimum corner of the exported 5×6×5 structure. Use supported-only to leave unobserved positions in an existing build untouched.
