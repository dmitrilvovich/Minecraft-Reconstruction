"""Post-seal truth audit and nearest/footprint comparison. No gain or sampler is fitted here."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

from experiment import BOARDS, ISOLATED, METHODS, ROOT, W, four, read, verify, write
from oracle import Painter, ref
sys.path.insert(0, str(ROOT))
from apps.four_cell.audit import verify as verify_board_proof

ISOLATED_TRUTH = {"near": "spruce_planks", "depth9": "spruce_planks", "far_bricks": "stone_bricks"}
TRUTH = {"layered": (6, 11, 1, 4), "hidden": (4, 11, 1, 4)}
EXPECTED = {"layered": ([6], [10, 11], [1, 2], [4, 5]), "hidden": ([4], range(13), range(13), range(13))}


def insist(ok, message):
    if not ok:
        raise ValueError(message)


def measure(pic, obs, mask):
    delta = obs[mask].astype(int) - pic[mask].astype(int)
    if not delta.size:
        return dict(pixels=0, mae=None)
    return dict(pixels=len(delta), exact=int(np.all(delta == 0, 1).sum()), mae=float(np.abs(delta).mean()),
                observed_minus_prediction_mean=delta.mean(0).tolist(),
                signed_min=delta.min(0).tolist(), signed_max=delta.max(0).tolist(),
                strictly_brighter_all_channels=int((delta > 0).all(1).sum()))


def region(pic, obs, mask):
    r = measure(pic, obs, mask)
    interior = np.asarray(Image.fromarray(mask).convert("L").filter(ImageFilter.MinFilter(3))) != 0
    r.update(outline=measure(pic, obs, mask & ~interior), interior=measure(pic, obs, interior))
    return r


def verdict(truth_optimal, set_ok, regions, oak):
    accurate = oak <= 1 and all(r["pixels"] == 0 or r["mae"] <= 1 for r in regions.values())
    return "FAIL" if not truth_optimal else "PASS" if set_ok and accurate else "PARTIAL"


def isolated(oracle, cell, truth, bg, obs, folder, oak):
    r = read(folder/"ranking.json")
    native = {row["state"]: row for row in r["rows"]}
    costs, pictures = {}, {}
    for i, state in enumerate(ref.NAMES):
        mask, pics = oracle.isolated(cell, i, bg)
        values = [int(ref.pixel_loss(p, obs, W).sum()) for p in pics]
        expected_variants = values*2 if state == "stone" else values
        insist(native[state] == dict(state=state, cost2=min(values), variants_cost2=expected_variants),
               "isolated variant/ranking disagreement")
        costs[state] = min(values)
        pictures[state] = mask, pics[values.index(min(values))]
    order = sorted(costs, key=costs.get)
    winners = [s for s in order if costs[s] == costs[order[0]]]
    insist([row["state"] for row in r["rows"]] == order and winners == r["optimal_states"], "isolated optimum set")
    best_mask, best_pic = pictures[winners[0]]
    for name, buf in (("observed", obs), ("prediction", best_pic), ("owner", best_mask.astype(np.uint8)*255),
                      ("residual-x6", np.minimum(255, 6*np.abs(obs.astype(int)-best_pic)).astype(np.uint8))):
        np.testing.assert_array_equal(np.array(Image.open(folder/(name+".png"))), buf)
    mask, pic = pictures[truth]
    regions = {"face": region(pic, obs, mask), "background": region(pic, obs, ~mask)}
    return dict(assessment=verdict(truth in winners, winners == [truth], regions, oak), optimal=winners,
                truth=truth, truth_cost2=costs[truth], best_cost2=costs[winners[0]],
                truth_optimal=truth in winners, regions=regions,
                gap_to_wrong_state_cost2=min(c for s, c in costs.items() if s != truth)-costs[truth])


def board(oracle, name, bg, obs, folder, oak):
    table = ref.exhaustive(oracle, bg, obs, W)
    np.testing.assert_array_equal(np.load(folder/"complete-scores.npy", allow_pickle=False), table)
    proof = verify_board_proof(folder, table, oracle, bg, obs, W)
    r = read(folder/"result.json")
    insist(r["domain_masks"] == [8191]*4 and r["scored_pixels"] == W.size and
           r["weights_sum"] == W.size and r["epsilon_cost2"] == 0, "incorrect validation scope")
    truth, alternatives = TRUTH[name], EXPECTED[name]
    expected = np.zeros(table.shape, bool)
    expected[np.ix_(*alternatives)] = True
    wins = r["optimal_scene_ids"]
    ok = np.array_equal(wins, np.flatnonzero(expected))
    pic, own = oracle.draw(bg, truth)
    expected_counts = [5240,3200,578,99,99] if name == "layered" else [2816,6400,0,0,0]
    insist(np.bincount(own.ravel(), minlength=5).tolist() == expected_counts, "unexpected truth geometry")
    regions = {label: region(pic, obs, own == i) for i, label in enumerate(("background", *"ABCD"))}
    truth_ok = int(table[truth]) == r["best_cost2"]
    gaps = {}
    for i, states in enumerate(alternatives):
        outside = [s for s in range(13) if s not in states]
        gaps["ABCD"[i]] = int(np.take(table, outside, axis=i).min())-r["best_cost2"] if outside else None
    return dict(assessment=verdict(truth_ok, ok, regions, oak), truth_optimal=truth_ok,
                exact_expected_set=bool(ok), optimal=wins, regions=regions, truth_cost2=int(table[truth]),
                best_cost2=r["best_cost2"], gap_to_state_outside_expected_cost2=gaps, proof=proof)


def evaluate(assets, sealed, seal, out):
    verify(sealed, seal)  # both methods and BOTH boards must already be on disk under the original seal
    if out.resolve().is_relative_to(sealed.resolve()) or out.exists():
        raise ValueError("choose a new output outside sealed predictions")
    src = sealed/"originals"
    bg, cal = [ref.read_crop(src/(key+".png")) for key in ("empty", "oak")]
    four.FACE.Assets(assets)  # recheck all locked input files; no inference or projection
    atlas = ref.Atlas(assets)
    gain = np.array(read(sealed/"fit.json")["gain"])
    # Check the fit independently; both scorers use the one sealed set of gains.
    np.testing.assert_array_equal(gain, ref.estimate_gain(atlas, cal))
    methods = {}
    for m in METHODS:
        oracle = Painter(atlas, gain, m)
        calmask, pics = oracle.isolated(0, 1, bg)
        inner = np.zeros((96, 96), bool); inner[10:86, 10:86] = True
        oak = measure(pics[0], cal, inner)
        results = dict(oak_interior=oak, oak_face=region(pics[0], cal, calmask),
                       oak_background=region(pics[0], cal, ~calmask))
        for name, cell in ISOLATED.items():
            results[name] = isolated(oracle, cell, ISOLATED_TRUTH[name], bg, ref.read_crop(src/(name+".png")),
                                     sealed/m/name, oak["mae"])
        for name in BOARDS:
            results[name] = board(oracle, name, bg, ref.read_crop(src/(name+".png")), sealed/m/name, oak["mae"])
        methods[m] = results
    comparisons = {}
    for n in (*ISOLATED, *BOARDS):
        a, b = (methods[m][n] for m in METHODS)
        comparisons[n] = dict(same_optimal_set=a["optimal"] == b["optimal"],
                              nearest_assessment=a["assessment"], footprint_assessment=b["assessment"],
                              footprint_minus_nearest_mae={
                                  k: b["regions"][k]["mae"]-v["mae"] if v["pixels"] else None
                                  for k,v in a["regions"].items()})
    no_regression = comparisons["near"]["footprint_minus_nearest_mae"]["face"] <= 0
    result = dict(prediction_seal_sha256=seal, raw_sign="observed minus predicted RGB8",
                  methods=methods, comparisons=comparisons, no_near_face_regression=no_regression,
                  far_signed_bias_rgb={m:{f"{name}/{k}":methods[m][name]["regions"][k]["observed_minus_prediction_mean"]
                                for name,k in (("far_bricks","face"),("layered","C"),("layered","D"))} for m in METHODS},
                  footprint_meets_fresh_criteria=no_regression and all(
                      methods["footprint"][n]["assessment"] == "PASS" for n in (*ISOLATED, *BOARDS)))
    verify(sealed, seal)
    out.mkdir(parents=True)
    write(out/"comparison.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("assets", "sealed", "out"):
        p.add_argument("--"+key, type=Path, required=True)
    p.add_argument("--seal", required=True, help="SHA-256 saved BEFORE either truth audit")
    a = p.parse_args()
    r = evaluate(a.assets, a.sealed, a.seal, a.out)
    for n, row in r["comparisons"].items():
        print(n, row["nearest_assessment"], row["footprint_assessment"], "same optimal set:", row["same_optimal_set"])
    print("Far signed RGB bias (observed minus predicted):", r["far_signed_bias_rgb"])
