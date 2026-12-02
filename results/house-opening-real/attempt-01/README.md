# Genuine house entrance trial — attempt 01, as received

**INVALID SETUP: the required filled-house repeat role was missing.** The [frozen capture card](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/62fa0fdcafa9a6fafcc2dada16527ff1b193e2db/apps/house_opening/CAPTURE.md) requires `b_repeat.png` at the ZIP root. The supplied `mcr-house.zip` instead contained an unassigned member named `b_png.png`. The name mismatch is distinct from a camera, appearance, optimizer or file-format failure.

The original ZIP is 3,580,763 bytes, SHA-256 `4354eb994df54074f53ff7842b6b82d1168c042d9a504f11ee5f73251826b858`. The unchanged evaluator at `62fa0fdcafa9a6fafcc2dada16527ff1b193e2db` (source freeze `fb5d7d4823fadd3ca165307222a66fcc0c9f35e2a7069678c72a0c8a4fb2f288`) returned exit 1 in **0.41 s**, with the [official setup status](evidence/setup.json) and [traceback](evidence/predict.stderr). It rejected the member list before staging any PNG for inference. No PNG was renamed or substituted in this attempt. The build succeeded in 12.31 s. The timing tool was Bash's POSIX `time -p`; this host does not have the standalone GNU timer.

## What could be checked independently of the filename

Separate read-only [input diagnostics](evidence/inputs.json) passed every one of the 15 as-named PNGs through the frozen strict reader and a second decoder. All are 640 × 480 noninterlaced RGBA8, wholly opaque, with correct signatures, IHDR, ZIP/PNG CRCs and full payloads. All files were read under their submitted names and checked byte for byte. No settings file was provided. The operator supplied the F2 provenance; signatures and hashes verify format and identity, not a frame's exposure history.

All four isolated fresh oak pairs changed **exactly 6,400** pixels in x=280…359, y=200…279, and zero elsewhere. On each 76 × 76 interior (5,776 pixels), the original fitting checks passed and independent screen-space calibration reproduced the gains. RGB8 means below are per channel. These are *separate control measurements*, not evidence that the rejected archive passed setup.

| Oak face | Fitted gains (R, G, B) | Interior MAE (R, G, B) |
|---|---|---|
| South | 0.799609, 0.803444, 0.809714 | 0.100935, 0.000000, 0.000000 |
| East | 0.602374, 0.603071, 0.609637 | 0.000000, 0.000000, 0.141967 |
| Down | 0.500125, 0.501407, 0.505307 | 0.195637, 0.000000, 0.242902 |
| Up | 1.000000, 1.000000, 1.004383 | 0.000000, 0.000000, 0.453947 |

| Check | Result |
|---|---|
| `empty_house.png` / `empty_end.png` | Byte-identical; zero changed RGB pixels. |
| `a.png` / `a_repeat.png` | Byte-identical; zero changed RGB pixels. |
| `b.png` / required `b_repeat.png` | Cannot run as specified: named repeat absent. |
| `b.png` / unassigned `b_png.png` | Same 267,631 bytes and RGB; both SHA-256 `62ba075e672c07837cbed7ffe7b79e7a570129be80b1a38cf4a6aa11badceaeb`. Matching bytes do not establish a separate F2 exposure. |
| `roof_control.png` | Present and encoding verified. No appearance scoring. |

## Scientific disposition

For **both masks, both samplers and both targets**, the intake disposition is INVALID SETUP. **0 of 80** searches ran. There is no witness, prediction seal, trace, frontier, optimal set, counterfactual margin, true-scene membership decision, unique/partial/unrestricted count, roof/window/entrance determination, target appearance score or proof. Neither PASS/PARTIAL/FAIL nor UNRESOLVED applies. The [previous genuine house](../../house-real/attempt-02/), [genuine gate](../../up-opening-real/attempt-01/) and [prospective synthetic rehearsal](../../../apps/house_opening/) are unchanged. No held-out frame was used to tune anything.

A filename-only retry is possible **if the operator identifies the existing member as the independent F2 repeat of the unchanged filled house**. Document that separately, retain the submitted ZIP and its hash, verify the PNG payload hashes across any role correction, and run the unchanged evaluator on a new output tree. If it was a copy or cannot be identified, the independent repeat is still missing. This receipt never becomes valid retroactively.

**Export decision for this attempt:** no certified scene exists to export. For a future certified run, an evidence-only exporter could place singleton block states, record proven air, and leave all other cells as unknown in a separate mask. To show a complete *possible* world, use a single feasible certified witness and label its ambiguous choices; combining arbitrary per-cell options can violate joint constraints. Do not consult generating placements or replace unknowns with air and call them recovered.

## Reproduce the retained evidence

The [intake receipt](intake-receipt.json) binds the exact archive identity, submitted-role diagnostics, original error and timings. SHA-256: `1f2cec230bbea8e8105b7909cb5d9fbb8eef90cf66fb657bd07df4f8867a6b02`. This is a **failure receipt**, not a seal of predictions. As in prior real trials, the original PNG bytes are supplied via the operator's ZIP; individual payload hashes and unpacked RGB hashes are in the inventory. In a clean checkout of the frozen commit, build with `sh apps/house_opening/build.sh` and run the capture card's original command on that exact ZIP: it must exit 1. To reproduce the additional controls using the diagnostic script in this result:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 "$RESULT/check_inputs.py" --source "$FROZEN_CHECKOUT" --assets "$ASSETS" \
  --archive "$ORIGINAL_ZIP" --out "$NEW_DIAGNOSTIC_JSON"
cmp "$NEW_DIAGNOSTIC_JSON" "$RESULT/evidence/inputs.json"
```

Neither command invokes the generating-house audit.
