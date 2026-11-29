"""Paired, prospectively frozen texture-sampler comparison. predict never reads board truth."""
import argparse
import platform
from pathlib import Path
import shutil
import tempfile

import numpy as np
from PIL import Image, __version__ as pillow_version

from sampler import CAMERA, HERE, METHODS, VERSION, Projector, four

ROOT = HERE.parents[1]
LOCK = HERE / "freeze.json"
# Only locations, never target states, enter isolated ranking.
ISOLATED = {"near": 0, "depth9": 4, "far_bricks": 5}
BOARDS = ("layered", "hidden")
FRAMES = ("empty", "oak", *ISOLATED, *BOARDS)
W = np.ones((96, 96), np.uint8)
read, write, sha = four.read, four.write, four.sha


def check_code():
    lock = read(LOCK)
    if lock["version"] != VERSION or any(sha(ROOT/p) != h for p, h in lock["sha256"].items()):
        raise ValueError("sampler, protocol or dependency differs from the published freeze")
    return sha(LOCK)


def inventory(root):
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*"))
            if p.is_file() and p != root/"seal.json"}


def verify(root, expected):
    if sha(root/"seal.json") != expected or read(root/"seal.json") != inventory(root):
        raise ValueError("sealed prediction hash or contents changed")
    run = read(root/"run.json")
    if run["code_freeze_sha256"] != check_code():
        raise ValueError("published freeze differs from the one used for prediction")


def rank(p, cell, gain, bg, obs, out):
    out.mkdir()
    rows, best = [], None
    for state in p.names:
        variants = []
        for depth, rgb in p.layers(cell, state, gain):
            mask = depth != 0
            pic = np.where(mask[..., None], rgb, bg)
            cost = four.raw_loss(pic, obs, W)
            variants.append(cost)
            if best is None or cost < best[0]:
                best = cost, pic, mask
        rows.append(dict(state=state, cost2=min(variants), variants_cost2=variants))
    rows.sort(key=lambda row: row["cost2"])  # stable palette order for exact ties
    write(out/"ranking.json", dict(sampler=p.method, version=VERSION, rows=rows,
          optimal_states=[r["state"] for r in rows if r["cost2"] == best[0]]))
    _, pic, mask = best
    for name, array in (("observed", obs), ("prediction", pic), ("owner", mask.astype(np.uint8)*255),
                        ("residual-x6", (6*np.abs(obs.astype(int)-pic)).clip(0,255).astype(np.uint8))):
        Image.fromarray(array).save(out/(name+".png"))


def solve(p, empty, image, fit, out, all_scores=False):
    r = four.solve(p, empty, image, fit, None, None, out, False, True)
    r.update(sampler=p.method, sampler_version=VERSION)
    write(out/"result.json", r)
    if all_scores:
        # Preserve the complete score ordering BEFORE either method's truth audit.
        # The unmodified exhaustive solver emits IDs in the published ledger order.
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            ex = four.solve(p, empty, image, fit, None, None, tmp, True, False, True)
            if (r["best_cost2"], r["optimal_scene_ids"]) != (ex["best_cost2"], ex["optimal_scene_ids"]):
                raise ValueError("native search/exhaustive disagreement; stop")
            shutil.copyfile(tmp/"complete-scores.npy", out/"complete-scores.npy")
    return r


def predict(assets, captures, out):
    code = check_code()
    if out.resolve().is_relative_to(captures.resolve()):
        raise ValueError("use an output directory outside the capture directory")
    out.mkdir(parents=True, exist_ok=False)
    src = out/"originals"
    src.mkdir()
    for name in FRAMES:
        file = name+".png"
        shutil.copyfile(captures/file, src/file)
        four.FACE.crop(src/file)  # strict original PNG decoder and dimensions
    if (captures/"settings.txt").is_file():
        shutil.copyfile(captures/"settings.txt", src/"settings.txt")
    empty, oak, fit = src/"empty.png", src/"oak.png", out/"fit.json"
    baseline = four.Projector(assets, CAMERA)
    write(fit, four.calibrate(baseline, empty, oak, None))  # original near oak fit ONCE
    gain, bg = np.array(read(fit)["gain"]), four.FACE.crop(empty)
    write(out/"run.json", dict(version=VERSION, code_freeze_sha256=code, methods=METHODS,
          camera_sha256=sha(CAMERA), asset_lock_sha256=sha(four.two.LOCK), binary_sha256=sha(four.HERE/"libfour.so"),
          python=platform.python_version(), numpy=np.__version__, pillow=pillow_version, fit_sha256=sha(fit),
          score_order="sort by (integer cost2, complete ledger ID); exact ties", unit_weight_pixels=W.size))
    for method in METHODS:
        p = Projector(assets, CAMERA, method)
        dest = out/method
        dest.mkdir()
        for name, cell in ISOLATED.items():
            rank(p, cell, gain, bg, four.FACE.crop(src/(name+".png")), dest/name)
        for name in BOARDS:
            solve(p, empty, src/(name+".png"), fit, dest/name, all_scores=True)
    write(out/"seal.json", inventory(out))
    return sha(out/"seal.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    predict_cmd = sub.add_parser("predict", help="calibrate once; score both frozen methods and print seal SHA-256")
    for key in ("assets", "captures", "out"):
        predict_cmd.add_argument("--"+key, type=Path, required=True)
    board = sub.add_parser("board", help="single four-cell inference with an existing nearest/oak fit")
    board.add_argument("--sampler", choices=METHODS, default="nearest")
    for key in ("assets", "empty", "fit", "image", "out"):
        board.add_argument("--"+key, type=Path, required=True)
    a = parser.parse_args()
    if a.action == "predict":
        print(predict(a.assets, a.captures, a.out))
    else:
        check_code()
        a.out.mkdir(parents=True, exist_ok=False)
        r = solve(Projector(a.assets, CAMERA, a.sampler), a.empty, a.image, a.fit, a.out)
        print(r["sampler"], "cost2", r["best_cost2"], "optima", r["optimum_count"])


if __name__ == "__main__":
    main()
