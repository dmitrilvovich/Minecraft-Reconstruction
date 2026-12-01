# Genuine small house, attempt 01: original PNGs unavailable

**INVALID SETUP.** All ten delivered files are 640 × 480 WebP images with lossy VP8 payloads. The [frozen protocol at `3f0ed41`](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/3f0ed41f67658eb048592fc11780bdf581316881/apps/house_scale/capture/CAPTURE.md) requires the original F2 PNG bytes. Its preparation command stopped before calibration. This is a finding about the files received for this attempt; it does not establish a problem with the capture in Minecraft.

| Evidence | Observation |
|---|---|
| Protocol identity | Commit `3f0ed41f67658eb048592fc11780bdf581316881`; all files checked by the frozen house and face manifests passed. House manifest SHA-256: `e30dd81fccc5ad7736984fa43066f7815013b00b54ff766d91041ebe9258e3ed`. |
| Input identity | All ten expected roles accounted for. For each attachment, a RIFF header and `WEBP` form identifier, a valid `VP8X` canvas and a lossy `VP8 ` image chunk were found. No PNG signature or lossless `VP8L` payload. The canvas dimensions and encoded frame dimensions both match 640 × 480. [Byte counts, SHA-256 hashes and each frozen-reader rejection](evidence/inputs.json). |
| Frozen preparation | To test the contents rather than only the filename suffix, byte-identical copies of the ten attachments were staged in an empty directory under the ten protocol basenames. No decoding, re-encoding or pixel substitution was used to stage them. After building the pinned code, `capture.py prepare` exited **1** on `empty_south.png` in **0.541 s**: `ValueError: invalid PNG or file exceeds 16 MiB`. The largest attachment was 26,970 bytes. The failed condition was the PNG signature. [Traceback](evidence/prepare.stderr.txt) (workspace prefix removed). |
| Controls | The submitted `house` and `house_repeat` files are byte-identical, as are `empty_house` and `empty_end`. This is a comparison of the **delivered WebP bytes**. Drift in the original F2 frames, the oak silhouettes, and the directional calibration fits were not measured. |

The exception occurred in the initial read loop, before the executable creates `setup.json` or a solver input directory. **INVALID SETUP** is the attempt's intake classification, not a grade emitted by the solver. The received files were not converted to PNG or combined with controls from any earlier experiment. Re-encoding lossy pixels as PNG would not recover or verify the original RGB values against the frozen per-channel calibration tolerance.

| Requested result | Footprint | Nearest control |
|---|---|---|
| Inference and scoring verdict | Not run; INVALID SETUP | Not run; INVALID SETUP |
| Is the generator in the certified set? | Undetermined | Undetermined |
| Optimal count or unresolved frontier | Neither produced | Neither produced |
| Unique, partially constrained and unrestricted cells | Not measured | Not measured |
| Visible floor, walls, posts, roof, entrance and windows | Identifiability not evaluated | Identifiability not evaluated |
| Per-cell and per-face RGB errors, silhouettes and scored mask outputs | Not measured | Not measured |
| Independent optimality proof and search timings | No search or proof | No search or proof |

Neither sampler used any of its search budget; `UNRESOLVED` would mean a search exhausted its budget. PASS, PARTIAL and FAIL require a valid, certified reconstruction. There were no predictions, witnesses, traces, symbolic sets or solver timings to seal, and no generating-scene audit was invoked. South/east/down gains were not fitted. North/west/up remain unsupported. The earlier [synthetic house results](../../../apps/house_scale/RESULTS.md) are unchanged and are not reported as real-image measurements.

**Intake evidence.** The [receipt](receipt.json) seals the three evidence files, including the [machine-readable status](evidence/status.json). Its SHA-256 is `55148127bd48d4298de256f510c294481b89bb83805914f0e020527b42339a56`. It is an intake receipt, not a prediction seal. Verify it from the repository root:

```sh
python3 apps/house_scale/seal.py results/house-real/attempt-01/evidence \
  results/house-real/attempt-01/receipt.json \
  --verify 55148127bd48d4298de256f510c294481b89bb83805914f0e020527b42339a56
```

**Retry without recapturing.** Put the ten existing original PNGs from the game's `screenshots` folder into a single ZIP and send the ZIP as a file. The stems are `empty_south`, `oak_south`, `empty_east`, `oak_east`, `empty_down`, `oak_down`, `empty_house`, `house`, `house_repeat` and `empty_end`. Renaming an original for its role is fine; do not save or convert the image in an editor. Use a new attempt directory, keep this receipt, run unchanged preparation and both samplers, seal, then audit.

**Smallest follow-up for coverage.** First complete the unchanged three-direction trial on those PNGs. This invalid intake supplies no new evidence about roof shading or the entrance. The synthetic geometry gives a specific reason to test **up** next: filling the two entrance cells changed 490 rendered pixels and zero pixels in the old mask. A focused prospective test would use a fresh empty/oak top-face calibration pair, then a held-out oblique overhang with a spruce slab roof and an entrance captured open and filled. Keep south/east/down fixed and north/west excluded. Compare the old and proposed masks on the same images; separately check RGB error on newly admitted top-face pixels and whether the two entrance assignments become distinguishable. Adopt the up face only if its appearance transfers and the extra pixels provide the claimed evidence.
