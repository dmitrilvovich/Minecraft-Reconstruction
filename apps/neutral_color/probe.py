"""Two fixed Java 26.3 test faces. Seal the measurements before running explain.py."""
import argparse
from pathlib import Path
import platform
import shutil
import sys

import numpy as np
from PIL import Image, ImageFilter, __version__ as pillow_version

from textures import HERE, LOCK, tiles
sys.path.insert(0, str(HERE.parent / "footprint"))
import experiment
from sampler import CAMERA, Projector, VERSION, four

CELL = {3: 0, 9: 4, 13: 5}
EXPOSURES = {"gray3": ("gray", 3), "white3": ("white", 3), "white13": ("white", 13),
             "gray9": ("gray", 9), "gray13": ("gray", 13), "white9": ("white", 9),
             "white3_repeat": ("white", 3), "gray3_repeat": ("gray", 3)}
FRAMES = ("empty", "oak", *EXPOSURES, "empty_end")
REGIONS = ("full", "outline", "primary", "strict", "plateau", "background")
sha, write, read = four.sha, four.write, four.read


def code_id():
    old = experiment.check_code()
    if old != "e64bbf8c4517861a83f6474c28d562cbaa1074ab5242e0d01b1ce93575bc1046":
        raise ValueError("requires the original 26.3 footprint freeze")
    lock = HERE / "freeze.json"
    if any(sha(HERE / name) != digest for name, digest in read(lock).items()):
        raise ValueError("neutral diagnostic code/protocol differs from freeze")
    return dict(neutral=sha(lock), footprint=old)


def masks(depth, hit, tex):
    # Numerators in 1/30 texel. Pixel edges are center +/- d; no float boundary test.
    y, x = np.indices(hit.shape)
    u, v = 240 + (2*x - 95)*depth, 240 + (2*y - 95)*depth
    on = (u >= 0) & (v >= 0) & (u < 480) & (v < 480)
    if not np.array_equal(on, hit):
        raise ValueError("center ownership disagrees with the frozen projector")
    inner = np.asarray(Image.fromarray(hit.astype("uint8")).filter(ImageFilter.MinFilter(3))) != 0
    margin = np.minimum.reduce((u % 30, 30 - u % 30, v % 30, 30 - v % 30))
    col, row = np.clip(u//30, 0, 15), np.clip(v//30, 0, 15)
    texel = np.where(hit, 16*row + col, -1).astype(np.int16)
    center = tex[row, col]
    flat = inner.copy()
    # Expand by 1/30 texel on each side. At these depths each axis touches
    # at most two texels. An upper edge with zero overlap does not count.
    for a in ((u-depth-1)//30, (u+depth)//30):
        for b in ((v-depth-1)//30, (v+depth)//30):
            flat &= (a >= 0) & (a < 16) & (b >= 0) & (b < 16)
            flat &= (tex[b.clip(0, 15), a.clip(0, 15)] == center).all(axis=2)
    return texel, dict(full=hit, outline=hit & ~inner, primary=inner & (margin >= depth),
                       strict=inner & (margin > depth), plateau=flat, background=~hit)


def stats(obs, pred, mask):
    o, p = obs[mask].astype(int), pred[mask].astype(int)
    if len(o) == 0:
        return {"pixels": 0}
    dif = o-p
    return dict(pixels=len(o), observed=o.mean(0).tolist(), predicted=p.mean(0).tolist(),
                signed_rgb=dif.mean(0).tolist(), mae_rgb=np.abs(dif).mean(0).tolist(),
                min_signed=dif.min(0).tolist(), max_signed=dif.max(0).tolist(),
                exact_pixels=int((dif == 0).all(1).sum()))


def original(path):
    w, h, data = four.FACE.png_read(path)
    if (w, h) != (640, 480):
        raise ValueError("expected original 640x480 PNG: " + path.name)
    return np.array(data, dtype=np.uint8).reshape(h, w, 3)


def crop(pic):
    return pic[192:288, 272:368].copy()


def difference(a, b):
    d = a.astype(np.int16)-b
    return dict(changed_pixels=int((d != 0).any(2).sum()), signed_rgb=d.mean((0, 1)).tolist(),
                max_abs_rgb=np.abs(d).max((0, 1)).tolist())


def freeze(run, out):
    write(out/"baseline.json", run)
    write(out/"seal.json", experiment.inventory(out))
    return sha(out/"seal.json")


def check_seal(out, expected):
    if sha(out/"seal.json") != expected or read(out/"seal.json") != experiment.inventory(out):
        raise ValueError("baseline seal or files changed")
    run = read(out/"baseline.json")
    if run["code"] != code_id():
        raise ValueError("baseline used a different protocol freeze")
    return run


def baseline(assets, captures, out, deviation=None):
    code = code_id()
    if out.resolve().is_relative_to(captures.resolve()):
        raise ValueError("keep output outside the capture directory")
    tex = tiles(assets)
    p = Projector(assets, CAMERA, "footprint")
    # Private, known-face recipes for this instrument only. Never call scene search.
    p.recipes = {name: [((0, 16), (0, 0, 16, 16), texture)] for name, texture in tex.items()}
    out.mkdir(parents=True, exist_ok=False)
    src = out/"originals"
    src.mkdir()
    for name in FRAMES:
        shutil.copyfile(captures/(name+".png"), src/(name+".png"))
    if (captures/"settings.txt").is_file():
        shutil.copyfile(captures/"settings.txt", src/"settings.txt")
    pics = {n: original(src/(n+".png")) for n in FRAMES}
    plate = crop(pics["empty"])
    drift = dict(full=difference(pics["empty_end"], pics["empty"]),
                 crop=difference(crop(pics["empty_end"]), plate))
    flags = []
    if deviation:
        flags.append("declared setup deviation: " + deviation)
    if drift["crop"]["changed_pixels"]:
        flags.append("opening/closing background differs inside the scored crop")
    run = dict(schema="neutral-distance-v1", units="encoded RGB8; residual = observed - predicted",
               code=code, sampler=VERSION, camera_sha256=sha(CAMERA), asset_manifest_sha256=sha(LOCK),
               native_sha256=sha(four.HERE/"libfour.so"), python=platform.python_version(),
               numpy=np.__version__, pillow=pillow_version, input_order=FRAMES,
               input_sha256={n: sha(src/(n+".png")) for n in FRAMES}, controls={"empty_drift": drift},
               sky_proxy_rgb=plate[44:52, 44:52].mean((0, 1)).tolist(), flags=flags, exposures={})
    oak_p = four.Projector(assets, CAMERA)
    try:
        fit = four.calibrate(oak_p, src/"empty.png", src/"oak.png", None)
    except ValueError as exc:
        flags.append("original oak calibration rejected: " + str(exc))
        return freeze(run, out)
    write(out/"fit.json", fit)
    gain = np.array(fit["gain"])
    dz, oak_rgb = next(oak_p.layers(0, "oak_planks", gain))
    inner = np.asarray(Image.fromarray((dz != 0).astype("uint8")).filter(ImageFilter.MinFilter(5))) != 0
    oak = crop(pics["oak"])
    oak_stats = stats(oak, oak_rgb, inner)
    run["controls"]["oak"] = oak_stats
    if max(oak_stats["mae_rgb"]) > 1:
        flags.append("oak interior MAE exceeds 1 RGB8 in a channel")
    for tone in ("gray", "white"):
        repeat = difference(crop(pics[tone+"3_repeat"]), crop(pics[tone+"3"]))
        run["controls"][tone+"_near_repeat"] = repeat
        if repeat["changed_pixels"]:
            flags.append(tone + " near control changed in the crop")
    run["controls"]["oak_silhouette_disagreement"] = int(((oak != plate).any(2) != (dz != 0)).sum())
    if run["controls"]["oak_silhouette_disagreement"]:
        flags.append("unexpected oak silhouette/background")
    for name, (tone, d) in EXPOSURES.items():
        mat = tone + "_concrete"
        z, rgb = next(p.layers(CELL[d], mat, gain))
        texel, regions = masks(d, z != 0, tex[mat])
        pred, obs = np.where(z[..., None] != 0, rgb, plate), crop(pics[name])
        missing = int((regions["full"] & (obs == plate).all(2)).sum())
        extra = int((~regions["full"] & (obs != plate).any(2)).sum())
        m = regions["primary"]
        clipped = int(np.count_nonzero(((obs[m] == 0) | (obs[m] == 255) |
                                         (pred[m] == 0) | (pred[m] == 255)).any(1)))
        if missing or extra or clipped:
            flags.append(f"{name}: missing={missing}, outside={extra}, primary at RGB endpoint={clipped}")
        result = {k: stats(obs, pred, regions[k]) for k in REGIONS}
        run["exposures"][name] = dict(material=mat, depth=d, xyz=[0, 81, 3-d],
                                      missing=missing, extra=extra, primary_at_endpoint=clipped, regions=result)
        dest = out/name
        dest.mkdir()
        np.savez_compressed(dest/"samples.npz", observed=obs, predicted=pred, texel=texel, **regions)
        overlay = obs.copy()
        overlay[m] = (0, 225, 190)
        delta = obs.astype(np.int16)-pred
        for key, pic in (("observed", obs), ("predicted", pred), ("primary-mask", overlay),
                         ("signed-residual", (128+12*delta).clip(0, 255).astype("uint8"))):
            Image.fromarray(pic).save(dest/(key+".png"))
    return freeze(run, out)


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    for key in ("assets", "captures", "out"):
        cmd.add_argument("--"+key, type=Path, required=True)
    cmd.add_argument("--setup-deviation", help="record any known departure; disables attribution")
    args = cmd.parse_args()
    print(baseline(args.assets, args.captures, args.out, args.setup_deviation))


if __name__ == "__main__":
    main()
