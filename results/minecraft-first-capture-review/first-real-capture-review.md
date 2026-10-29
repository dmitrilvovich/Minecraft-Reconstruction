# First actual Minecraft capture: mixed-material review

The unchanged screenshot does **not** yet satisfy the reconstruction interface.
The committed diagnostic reports `REQUIRES_INTERPRETATION`: none of the 4,096
crop pixels equals an accepted observation color. Reconstruction was not invoked;
there is no SAT/UNSAT result, recovered witness or supported-state projection.
This is an input-encoding failure, not an UNSAT finding.

The analysis also identifies a concrete camera-coordinate bug in the published
capture kit. Its integer teleport coordinates are centered by Minecraft. That
explains almost all of the visible geometric discrepancy without fitting a camera.

## Provenance and capture validation

- Source: user-provided, original F2 PNG `2026-10-28_21.26.42.png`.
- User reports `/function mcr:setup_mixed`; the analysis uses **split_material**
  (air, oak bottom slab, stone top slab), never the same-material configuration.
- Reference checkpoint: `0098f672b4796066420c1ad638354f5783bfa941`.
- Local source tree matches that published tree exactly:
  `8b26a999a36b29d58359d8867ae897b208a511db`.
- Original SHA-256:
  `56289b633a833f4bd47c7d53621d3d20d0c29e370d7792c31dcaa310187a4b13`.
- PNG: 26,755 bytes; **640×480, RGBA8, fully opaque, noninterlaced**. The committed
  decoder verified chunk CRCs, decompression, filters and alpha.
- Only IHDR, IDAT and IEND chunks are present. No embedded FOV, camera position,
  Minecraft version, pack identity, gamma or ICC profile establishes those settings.
  Game provenance/settings beyond measurable dimensions rely on the user's account.
- Crop is exactly `[288,208,64,64]`, with columns/rows starting at zero. No resize,
  recentering, recoloring or image repair was performed. All non-sky-colored pixels
  in the full screenshot are inside this crop; the structure is not cut off.

The exact committed invocation, exit status and source hashes are in
`execution.json`. It used the committed `capture.json`, `camera.json`, and
`truth.json`. The original diagnostic outputs are preserved unchanged under
`diagnostic/` and have their own hash manifest.

## Original diagnostic results

| Measurement | Result |
| --- | ---: |
| Crop pixels | 4,096 |
| Stable exact matches | 0 |
| Boundary exact matches | 0 |
| Unexpected colors | 4,096 (100%) |
| Distinct unexpected RGB triplets | 60 |
| Known-observation candidates | 0 |
| Recognized foreground/background disagreements | 0, unevaluable |
| Recognized oak/stone disagreements | 0, unevaluable |
| Declared-camera boundary warnings | 770 |
| Unknown-color pixels in that warning band | 770 |
| Unknown-color pixels outside the band | 3,326 |

The zero disagreement counters are **not evidence of correct alignment**: every
pixel is unknown, so the exact-label comparison has nothing to compare. The
all-blue overlay means unknown appearance everywhere, not successful geometry.
The expected image and boundary mask use the original, incorrectly declared camera.

![Actual crop, declared prediction, unknown overlay and edge mask](minecraft-first-capture-review.png)

The figure is magnified for viewing only. The diagnostic `raw-crop.png` retains
the original 64×64 sample values. The expected image is a truth-based diagnostic
reference and was never submitted to reconstruction.

## Appearance: measured colors

| Visible group | Observed RGB | Pixels | Expected exact RGB |
| --- | --- | ---: | --- |
| Gray / stone-like | (126,126,126) | 543 | (128,128,128) |
| Gray / stone-like | (125,125,125) | 35 | (128,128,128) |
| Brown / oak-like | (156,109,62) | 341 | (160,112,64) |
| Brown / oak-like | (158,110,63) | 171 | (160,112,64) |
| Dominant sky-like color | (185,211,255) | 2,052 | (135,206,235) |
| Other sky-like colors | 55 additional triplets | 954 | (135,206,235) |

Total: 578 gray pixels, 512 brown pixels and 3,006 sky-like pixels. All 56 sky-like
triplets have blue=255. The full 60-color histogram is in `color-frequencies.csv`.
These descriptions group the actual histogram for analysis only; they are not
new solver observations or a reusable color-classification implementation.

**Directly measured:** foreground samples are close to, but different from, pack
colors; the background is a gradient rather than the model's constant background.
Foreground uses only four RGB triplets here. There is no evidence in this crop of
a large set of blended foreground/sky edge colors.

**Supported explanation:** the pack's flat textures and disabled AO/face shading
do not remove the vanilla lightmap/color modulation. The official solid shader
inspection preserved in the repository confirms those operations. They are a
plausible source of the small material intensity changes. The screenshot alone
does not isolate lightmap, brightness/gamma settings, fog or other renderer stages;
we should not claim a particular universal brightness correction from this sample.

## Geometry: a bug in the capture kit

The published `camera_on.mcfunction` and `tick.mcfunction` both contain:

```
teleport @s 1 79.38 14 180 0
```

Inspection of the official Java 1.21.1 command parser confirms that absolute
integer X/Z tokens in this command are centered by adding 0.5. Y does not receive
that centering. Consequently, the command requests nominal feet
**(1.5,79.38,14.5)**, giving nominal eye **(1.5,81,14.5)**, whereas the committed
metadata assumes eye **(1,81,14)**. The tiny floating eye-height residual is a
separate issue.

With the documented world-to-model reflection, the command-derived model eye is
**(1/2,1,29/2)**. This value comes from command semantics, not image fitting.
The inspected methods, client hash and class hashes are in
`teleport-source-review.json`; the official artifact is identified by
SHA-1 `30c73b1c5da787909b2f73340419fdf13b9def88`.

For supplementary geometry analysis only, the screenshot was grouped into its
actual two gray triplets, two brown triplets, and blue=255 sky-like triplets. Those
groups were compared to the existing rational renderer's predictions. The original
image, metadata files and diagnostic result were not changed, and no grouped image
was generated for the solver.

| Analysis-only spatial comparison | Committed camera | Command-derived camera |
| --- | ---: | ---: |
| Foreground/background group disagreements | 734 | 1 |
| Oak-like/stone-like group disagreements | 19 | 0 |
| Total group disagreements | 753 | 1 |
| Disagreements outside that camera's edge band | 468 | 0 |
| Predicted foreground bounds, crop coordinates | (12,12)–(51,51) | (3,13)–(41,50) |
| Observed foreground bounds | (3,13)–(41,50) | (3,13)–(41,50) |

The command-derived comparison agrees at **4,095/4,096 pixels** in these broad
appearance groups. This is strong evidence that the kit's command/metadata mismatch
explains the offset and scale discrepancy. It does not mean 4,095 pixels satisfy
the exact RGB interface; that count remains zero. There is no reason from this
capture to introduce an unknown-camera search or change FOV/handedness conventions.

## The one remaining boundary pixel

After accounting analytically for command centering, the only group discrepancy
is crop pixel **(23,23)**, full-image pixel **(311,231)**. Minecraft supplies gray
`(125,125,125)`; the ideal rational model predicts background.

For the nominal command-derived eye, this ray touches the stone slab in model
cell 2 at `(1,3/2,13/34)`, with entry and exit parameter `240/17`. It has zero
positive-length intersection under the accepted model. GPU edge coverage and tiny
floating camera/projection differences can change that pixel. In particular,
using the documented float eye-height constant in a one-ray sensitivity calculation
moves the ray into the slab; this demonstrates sensitivity, not a measurement of
the actual GPU camera or a justification for fitting it.

**Evidence:** one residual pixel, on an exact grazing boundary; no residual
interior group mismatches. **Unresolved:** which floating/rasterization operation
caused that pixel. This does not justify changing accepted solver boundary semantics.

## Reconstruction status

The original crop was not submitted to `mcr_reconstruct`, because the existing
exact-color admission rule fails for every pixel. No color map, masked image,
truth-derived constraints or altered camera was supplied to the solver. Therefore:

- SAT/UNSAT: **not evaluated**.
- Simultaneous witness: **not produced**.
- Unique/ambiguous supported states: **not computed for this real capture**.
- Witness reproduction of original observations: **not applicable**.
- Solver calls in this review: **zero**.

The known test-scene truth and the earlier synthetic reconstruction results are
not a substitute for a reconstruction of this screenshot.

## Smallest next development milestone

A bounded **command-consistent capture plus flat-pack observation adapter** is
justified; a broad computer-vision system is not needed to address these findings.

1. Repair the kit generator and both camera-lock functions to use explicit decimal
   X/Z tokens (`1.0`, `14.0`) for future captures, and test command coordinate
   semantics against metadata. Preserve this screenshot and its original metadata
   as evidence; an explicit separate record can describe its command-derived eye.
   A one-off teleport would be insufficient while the current tick function is active.
2. Add an explicit, conservative appearance adapter for this version/pack/palette,
   calibrated independently of the reconstruction scene's truth. Keep source RGB,
   classification/calibration provenance and an unknown state. Handle sky separately;
   validate it on an independent capture or reference patches rather than assuming
   any blue pixel in an arbitrary image means background.
3. Treat uncertain edge pixels as unknown/unused observations in the application
   layer, or design a controlled capture away from exact tangencies. Do not force
   background or stone using truth and do not change the exact solver's semantics.
   If partial observations are admitted, disclose their coverage and make exactness
   claims only about those accepted constraints.

Validate that small bridge with a held-out controlled real capture and independent
witness reprojection, retaining ambiguity. No implementation, repository change or
GitHub publication was performed in this review. Larger-volume scaling, accepted
solver code and frozen reference/scientific evidence remain untouched.
