"""Synthetic evidence only: independent raster, mask arithmetic and planted color mechanisms."""
import argparse
from fractions import Fraction as F
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from PIL import Image

from explain import TOL, common_target, cross_tone, explain, groups
from probe import EXPOSURES, baseline, masks, read, write
from textures import LOCK, tiles
from oracle import face, ref


def check_masks(hit, tex, depth):
    # Forward-map each texel box into screen coordinates independently. A primary
    # pixel's closed interval must fit within a single box in each axis; endpoint
    # equality is allowed, but the strict control forbids it.
    points = [48+F(15*k-120, depth) for k in range(17)]
    info = {}
    for i in range(96):
        center = next((j for j in range(16) if points[j] <= i+F(1, 2) < points[j+1]), None)
        if center is None:
            continue
        l, h = points[center:center+2]
        widen = F(1, 2*depth)
        spread = [j for j in range(16) if points[j] < i+1+widen and points[j+1] > i-widen]
        info[i] = (center, l <= i and i+1 <= h, l < i and i+1 < h, spread)
    ids, regions = masks(depth, hit, tex)
    expected = {k: np.zeros_like(hit) for k in ("primary", "strict", "plateau")}
    for y, (row, py, sy, ry) in info.items():
        for x, (col, px, sx, rx) in info.items():
            assert hit[y, x] and ids[y, x] == row*16+col
            if min(x, y) == min(info) or max(x, y) == max(info):
                continue
            expected["primary"][y, x] = px and py
            expected["strict"][y, x] = sx and sy
            expected["plateau"][y, x] = (tex[np.ix_(ry, rx)] == tex[row, col]).all()
    assert hit.sum() == len(info)**2
    for name, arr in expected.items():
        np.testing.assert_array_equal(arr, regions[name])
    return {k: int(regions[k].sum()) for k in ("full", *expected)}


def mechanisms():
    x = np.array([[[48., 50., 54.]]*2, [[171., 174., 176.]]*2])
    sky = np.array([160., 190., 225.])
    w = np.array([.10, .23])[:, None]
    additive = x + np.array([[5, -7, 4], [11, -15, 10]])
    gain = x*np.array([[1.07, .94, 1.11], [1.15, .89, 1.20]])
    blend = x+w*(sky-x)
    free = x+w*(np.array([99., 75., 62.])-x)
    cases = {"null": (x, {"unchanged", "additive", "multiplicative", "plate_blend"}),
             "offset": (additive, {"additive"}), "gain": (gain, {"multiplicative"}),
             "plate_blend": (blend, {"plate_blend"}), "other_color": (free, set())}
    got = {}
    for k, (y, want) in cases.items():
        vals = cross_tone(x, y, sky)
        got[k] = sorted(m for m, v in vals.items() if v["compatible"])
        assert set(got[k]) == want, (k, got[k])
    for y in (x, blend, free, np.stack((x[:, 0], free[:, 1]), axis=1)):
        witness = common_target(x, y)
        assert witness["feasible"]
        if witness["color"] is not None:
            a = np.array(witness["alpha"])[:, None]
            assert 0 <= a[0, 0] <= a[1, 0] <= 1+1e-9
            assert np.max(abs(y-(x+a*(np.array(witness["color"])-x)))) <= TOL+1e-8
    assert not common_target(x, x*1.18)["feasible"]  # positive blend cannot expand contrast
    decreasing = x+w[::-1]*(sky-x)
    assert not common_target(x, decreasing)["feasible"]
    assert not cross_tone(x, decreasing, sky)["plate_blend"]["compatible"]
    return got


def check(assets, tmp):
    alltex = tiles(assets, inventory=True)
    manifest = read(LOCK)
    for name, t in alltex.items():
        colors, counts = np.unique(t.reshape(-1, 3), return_counts=True, axis=0)
        assert manifest["inventory"][name]["histogram"] == [
            dict(rgb=c.tolist(), texels=int(n)) for c, n in zip(colors, counts)]
    # Same verifier must work with a release archive and reject a changed face asset.
    jar = tmp/"only-neutral-fixture.jar"
    with zipfile.ZipFile(jar, "w") as out:
        archive = None if assets.is_dir() else zipfile.ZipFile(assets)
        try:
            for key in ("version.json", *manifest["files"]):
                out.writestr(key, (assets/key).read_bytes() if not archive else archive.read(key))
        finally:
            if archive:
                archive.close()
    np.testing.assert_array_equal(tiles(jar)["gray_concrete"], alltex["gray_concrete"])
    with zipfile.ZipFile(jar, "a") as out:
        out.writestr("assets/minecraft/textures/block/gray_concrete.png.mcmeta", "{}")
    try:
        tiles(jar)
    except ValueError:
        pass
    else:
        raise AssertionError("accepted undeclared texture metadata")

    src = tmp/"frames"
    src.mkdir()
    yy, xx = np.indices((480, 640))
    sky = np.stack((152+xx%4, 179+yy%3, 213+xx%2), axis=-1).astype("uint8")
    def shot(name, mask=None, rgb=None):
        pic = sky.copy()
        if mask is not None:
            pic[192:288, 272:368][mask] = rgb[mask]
        Image.fromarray(pic).save(src/(name+".png"), compress_level=1)

    shot("empty")
    shot("empty_end")
    atlas = ref.Atlas(assets)
    hit, oak = face(atlas.texture["oak_planks"], (0, 16), (0, 0), [.81, .76, .84], "nearest")
    shot("oak", hit, oak)
    gain = ref.estimate_gain(atlas, oak)  # independent implementation; oak only
    offset = {3: [0, 0, 0], 9: [5, -4, 3], 13: [11, -10, 7]}
    coverage = {}
    for name, (tone, d) in EXPOSURES.items():
        tex = alltex[tone+"_concrete"]
        hit, pred = face(tex, (0, 16), (0, 3-d), gain, "footprint")
        coverage[tone+str(d)] = check_masks(hit, tex, d)
        shot(name, hit, (pred.astype(int)+offset[d]).clip(0, 255).astype("uint8"))
    out = tmp/"baseline"
    seal = baseline(assets, src, out)
    raw = read(out/"baseline.json")
    np.testing.assert_allclose(read(out/"fit.json")["gain"], gain, rtol=0, atol=1e-12)
    assert raw["flags"] == [] and raw["controls"]["empty_drift"]["full"]["changed_pixels"] == 0
    for name, (tone, d) in EXPOSURES.items():
        with np.load(out/name/"samples.npz") as s:
            assert s["primary"].sum() == {3: 6084, 9: 196, 13: 16}[d]
            hit, pred = face(alltex[tone+"_concrete"], (0,16), (0, 3-d), gain, "footprint")
            np.testing.assert_array_equal(s["full"], hit)
            np.testing.assert_array_equal(s["predicted"][hit], pred[hit])
        assert raw["exposures"][name]["regions"]["full"]["signed_rgb"] == offset[d]
    res = explain(out, seal, tmp/"explanation")
    assert res["mask_agreement"] and res["regions"]["primary"]["compatible"] == ["additive"]
    # Strong artificial texel-to-texel variation, identical at every depth. A
    # pooled near mean would invent a distance bias; matched texels must not.
    alt = tmp/"coordinate-only"
    high = np.zeros(256)
    with np.load(out/"gray13"/"samples.npz") as s:
        high[s["texel"][s["primary"]]] = 80
    for tone in ("gray", "white"):
        for d in (3, 9, 13):
            name = tone+str(d)
            (alt/name).mkdir(parents=True)
            with np.load(out/name/"samples.npz") as s:
                arr = {k: s[k] for k in ("texel", "primary", "predicted")}
            g = high[arr["texel"]]+(40 if tone == "gray" else 120)
            np.savez(alt/name/"samples.npz", **arr, observed=np.repeat(g[..., None], 3, 2))
    x, y, _ = groups(alt, "primary")
    assert np.max(abs(x-y)) == 0 and y[0, 1, 0] == 120
    assert read(out/"fit.json")["fit_pixels"] == 5776
    assert not (out/"explanation.json").exists()
    changed = out/"gray13"/"signed-residual.png"
    old = changed.read_bytes()
    changed.write_bytes(old+b"!")
    try:
        explain(out, seal, tmp/"changed")
    except ValueError:
        pass
    else:
        raise AssertionError("accepted altered diagnostic evidence")
    changed.write_bytes(old)
    # Two different failed controls: repeat drifts inside a face, final sky changes
    # away from the cube but inside the crop. Preserve a sealed, inconclusive run.
    for name, index in (("gray3_repeat", (220, 318)), ("empty_end", (193, 273))):
        path = src/(name+".png")
        with Image.open(path) as im:
            arr = np.array(im)
        arr[index][0] += 2
        Image.fromarray(arr).save(path, compress_level=1)
    bad = tmp/"unstable"
    s2 = baseline(assets, src, bad)
    rejected = explain(bad, s2, tmp/"rejected")
    assert len(rejected["flags"]) == 2 and not rejected["regions"]
    return dict(synthetic_only=True, selected_texture_masks=coverage, planted_cross_tone=mechanisms(),
                known_offset_recovered_at_both_depths=True, independent_forward_painter_faces=6,
                matched_texel_composition_control=True,
                oak_fit_pixels=5776, baseline_tampering_rejected=True, failed_controls=rejected["flags"],
                free_color_checked=["zero", "plate", "other target", "zero at 9", "expansion", "decreasing"],
                new_genuine_neutral_captures_evaluated=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    parser.add_argument("--report", type=Path, help="write a new synthetic evidence file")
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("report already exists")
    with tempfile.TemporaryDirectory() as folder:
        result = check(args.assets, Path(folder))
    if args.report:
        write(args.report, result)
    import json
    print(json.dumps(result, indent=2))
