"""Focused synthetic sampler and paired F2-file rehearsal; never reads historical target images."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from evaluate import evaluate, TRUTH
from experiment import ISOLATED, METHODS, predict, verify
from sampler import CAMERA, CELLS, Projector, four
from oracle import Painter, ref


def check_layers(assets):
    gain = np.array([.811, .78, .85])
    legacy = four.Projector(assets, CAMERA)
    atlas = ref.Atlas(assets)
    count = {}
    for mode in METHODS:
        p = Projector(assets, CAMERA, mode)
        oracle = Painter(atlas, gain, mode)
        n = 0
        for c in range(len(CELLS)):
            for s, name in enumerate(p.names):
                layers = list(p.layers(c, name, gain))
                for j, (z, pic) in enumerate(layers):
                    np.testing.assert_array_equal(z != 0, oracle.hit[c, ref.KINDS[s]])
                    want = oracle.pic[c, s] if s else [pic*0]
                    np.testing.assert_array_equal(pic, want[j % len(want)])
                    if c < 4 and mode == "nearest":
                        old = list(legacy.layers(c, name, gain))[j]
                        np.testing.assert_array_equal(z, old[0])
                        np.testing.assert_array_equal(pic, old[1])
                    n += 1
        count[mode] = n
    return count


def hand_checks(assets):
    p = Projector(assets, CAMERA, "footprint")
    tex = np.zeros((16, 16, 3), np.uint8)
    tex[4,4] = [49,0,0]; tex[4,5] = tex[5,4] = [0,49,0]; tex[5,5] = [0,0,49]
    p.recipes["four tiles"] = [((0,16), (0,0,16,16), tex)]
    _, rgb = next(p.layers(1, "four tiles", np.ones(3)))
    # At (41,41) both axes cover 4/7 of texel 4 and 3/7 of texel 5.
    assert rgb[41,41].tolist() == [16,24,9]
    _, rgb = next(p.layers(1, "four tiles", np.full(3,.5)))
    assert rgb[41,41].tolist() == [8,12,4]  # normalize, calibrate once, round-to-even
    tex[:] = [255,0,255]; tex[:8] = [0,150,50]
    p.recipes["half"] = [((8,16), (0,0,16,8), tex)]
    z, rgb = next(p.layers(2, "half", np.ones(3)))
    # Both end pixels only partially cover the flank face. No sky, black or
    # magenta (texture rows belonging to the other half) may enter the result.
    assert z[47,[20,38]].tolist() == [13,13] and not z[48,20] and not z[47,19]
    assert np.all(rgb[z!=0] == [0,150,50]) and not rgb[z==0].any()
    ds, colors, offset = p.atlas(np.ones(3))
    yy, xx = np.indices((96,96))
    bg = np.stack((xx, yy, yy*0+197), -1).astype(np.uint8)
    w = np.ones((96,96), np.uint8)
    def draw(scene):
        return four.render(scene, ds, colors, offset, bg, bg, w)[:3]
    # Adjacent center rays land on C and B. A subpixel piece of B inside the
    # former pixel does not change C's ownership or blend B's material into it.
    a, own, _ = draw((6,11,1,4)); b, own2, _ = draw((6,2,1,4))
    assert own[52,30:32].tolist() == [3,2] and np.array_equal(own, own2)
    assert np.array_equal(a[own==3], b[own==3]) and np.any(a[own==2]!=b[own==2])
    h, owner, dist = draw((4,11,1,4))
    other, own2, dist2 = draw((4,0,9,12))
    assert set(np.unique(owner)) == {0,1} and np.array_equal(h, other)
    assert np.array_equal(owner, own2) and np.array_equal(dist, dist2) and np.array_equal(h[owner==0], bg[owner==0])


def fixtures(assets, frames):
    frames.mkdir()
    yy, xx = np.indices((480,640))
    frame = np.stack((142+xx//40, 173+yy//32, 213+(xx+yy)//64), axis=-1).astype(np.uint8)
    Image.fromarray(frame).save(frames/"empty.png")
    bg = frame[192:288,272:368]
    atlas = ref.Atlas(assets)
    def save(name, pic):
        data=frame.copy(); data[192:288,272:368]=pic
        Image.fromarray(data).save(frames/(name+".png"))
    calibration = Painter(atlas, ref.GAIN, "nearest")
    oak = calibration.isolated(0, 1, bg)[1][0]
    save("oak", oak)
    # Use the fitted simulated gain, so the fixture has a known exact answer.
    oracle = Painter(atlas, ref.estimate_gain(atlas, oak), "footprint")
    for name, sid in (("near",4), ("depth9",4), ("far_bricks",10)):
        mask, (pic,) = oracle.isolated(ISOLATED[name], sid, bg)
        if name == "far_bricks":
            # Known negative control: unexplained color must be reported, never absorbed.
            pic[mask] += np.array([1,2,3],np.uint8)
        save(name, pic)
    for name, truth in TRUTH.items():
        save(name, oracle.draw(bg, truth)[0])


def main(assets, folder):
    layers = check_layers(assets)
    hand_checks(assets)
    frames = folder/"synthetic"; fixtures(assets, frames)
    sealed = folder/"predictions"
    seal = predict(assets, frames, sealed)
    res = evaluate(assets, sealed, seal, folder/"audit")
    modes = res["methods"]
    assert res["no_near_face_regression"] and not res["footprint_meets_fresh_criteria"]
    assert all(row["same_optimal_set"] for row in res["comparisons"].values())
    assert modes["nearest"]["near"]["assessment"] == modes["footprint"]["near"]["assessment"] == "PASS"
    assert modes["footprint"]["depth9"]["regions"]["face"]["mae"] == 0 < modes["nearest"]["depth9"]["regions"]["face"]["mae"]
    far = modes["footprint"]["far_bricks"]
    assert far["assessment"] == "PARTIAL" and far["truth_optimal"]
    assert far["regions"]["face"]["signed_min"] == far["regions"]["face"]["signed_max"] == [1,2,3]
    assert far["regions"]["background"]["mae"] == 0
    for b, n in (("layered",8), ("hidden",2197)):
        assert modes["footprint"][b]["assessment"] == "PASS" and modes["footprint"][b]["best_cost2"] == 0
        for mode in METHODS:
            assert modes[mode][b]["proof"]["worlds_covered"] == 28561
            assert len(modes[mode][b]["optimal"]) == n
    stamp = sealed/"fit.json"
    original = stamp.read_bytes()
    stamp.write_bytes(original+b" ")
    try:
        verify(sealed, seal)
    except ValueError:
        pass
    else:
        raise AssertionError("changed frozen fit accepted")
    finally:
        stamp.write_bytes(original)
    verify(sealed, seal)
    print(json.dumps(dict(synthetic_only=True, compared_pose_state_variant_layers=layers,
          hand_integral_rgb=[16,24,9], full_native_scores_matched=4*28561,
          sealed_stage_tampering_rejected=True, assessments={
              m:{n:r["assessment"] for n,r in modes[m].items() if "assessment" in r} for m in METHODS},
          decisions={n:{m:len(modes[m][n]["optimal"]) for m in METHODS} for n in (*ISOLATED,"layered","hidden")},
          full_region_mae={m:{n:{k:v["mae"] for k,v in modes[m][n]["regions"].items()}
                              for n in res["comparisons"]} for m in METHODS},
          bounds_checked={m:{n:modes[m][n]["proof"]["bounds_checked"] for n in ("layered","hidden")}
                          for m in METHODS},
          injected_far_signed_rgb=far["regions"]["face"]["signed_min"]),indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("assets", type=Path)
    p.add_argument("--keep", type=Path, help="new directory for synthetic originals, sealed rankings and audits")
    a = p.parse_args()
    if a.keep:
        a.keep.mkdir(parents=True, exist_ok=False)
        main(a.assets, a.keep)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(a.assets, Path(tmp))
