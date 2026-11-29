"""Post-seal comparisons in encoded RGB8. Nothing here is part of a renderer."""
import argparse
from itertools import combinations
from pathlib import Path

import numpy as np

from probe import check_seal, write

TOL, EPS = 1.0, 1e-8
TONES, DEPTHS = ("gray", "white"), (9, 13)


def groups(root, region):
    # X: the near observation for the SAME material and source texel as each target
    # pixel. The near lookup always uses primary, including for sensitivity masks.
    x, y = np.empty((2, 2, 3)), np.empty((2, 2, 3))
    rows = []
    for i, tone in enumerate(TONES):
        with np.load(root/(tone+"3")/"samples.npz") as n:
            near, ids = n["observed"][n["primary"]], n["texel"][n["primary"]]
        counts = np.bincount(ids, minlength=256)
        if min(counts) == 0:
            raise ValueError("near calibration-independent texel lookup incomplete")
        lookup = np.stack([np.bincount(ids, weights=v, minlength=256)/counts for v in near.T], axis=1)
        for j, d in enumerate(DEPTHS):
            with np.load(root/(tone+str(d))/"samples.npz") as t:
                keep = t[region]
                ix, rgb, pred = t["texel"][keep], t["observed"][keep], t["predicted"][keep]
            if not len(ix):
                raise ValueError("empty prespecified region")
            local = lookup[ix]
            x[i, j], y[i, j] = local.mean(0), rgb.mean(0)
            rows.append(dict(tone=tone, depth=d, pixels=len(ix), source_texels=len(np.unique(ix)),
                             predicted=pred.mean(0).tolist(), observed=y[i, j].tolist(),
                             matched_near=x[i, j].tolist(), increment=(y[i, j]-x[i, j]).tolist(),
                             per_pixel_abs_increment=np.abs(rgb-local).mean(0).tolist()))
    return x, y, rows


def ordered_weights(raw_num, denom):
    if (denom == 0).any():
        raise ValueError("sky proxy has no contrast for the training tone")
    w = raw_num/denom
    if w[0] > w[1]:
        w[:] = raw_num.sum()/denom.sum()
    return w.clip(0, 1)


def cross_tone(x, y, sky):
    result = {}
    for model in ("unchanged", "additive", "multiplicative", "plate_blend"):
        fits, errs = [], []
        for i in range(2):
            base, other = x[i], x[1-i]
            if model == "unchanged":
                p, value = other, {}
            elif model == "additive":
                a = y[i]-base
                p, value = other+a, {"offset_depth_rgb": a.tolist()}
            elif model == "multiplicative":
                g = y[i]/base
                p, value = other*g, {"gain_depth_rgb": g.tolist()}
            else:
                axis = sky-base
                den = (axis*axis).sum(1)
                if np.any(den == 0):
                    fits.append(dict(trained_on=TONES[i], undefined="zero training contrast to plate"))
                    continue
                w = ordered_weights((axis*(y[i]-base)).sum(1), den)
                p, value = other+w[:, None]*(sky-other), {"blend_depth": w.tolist()}
            error = y[1-i]-p
            errs.extend(abs(error).ravel().tolist())
            fits.append(dict(trained_on=TONES[i], tested_on=TONES[1-i], parameters=value,
                             predicted=p.tolist(), observed=y[1-i].tolist(), signed_error=error.tolist()))
        result[model] = dict(transfers=fits, macro_mae=float(np.mean(errs)) if errs else None,
                             max_abs_error=max(errs) if errs else None,
                             compatible=len(errs) == 12 and max(errs) <= TOL+EPS)
    return result


def common_target(x, y):
    """Feasibility only: can one unknown color explain all group means within tolerance?
    With t=1/alpha, each RGB channel gives affine lower/upper bounds on its color.
    Eliminate color by lower <= upper. The remaining 1D/2D half-spaces have a
    vertex if feasible (t >= 1 rules out lines); handle zero alpha separately.
    """
    delta = y-x
    if np.max(abs(delta)) <= TOL+EPS:
        return dict(feasible=True, alpha=[0, 0], color=None, max_abs_error=float(np.max(abs(delta))))
    for active in ((1,), (0, 1)):  # ordered alpha permits zero only at the earlier depth
        if len(active) == 1 and abs(delta[:, 0]).max() > TOL+EPS:
            continue
        n = len(active)
        unit = np.eye(n)
        matrix, rhs = list(-unit), [-1.0]*n
        if n == 2:
            matrix.append(np.array([-1., 1.]))
            rhs.append(0.)
        limits = []
        for ch in range(3):
            lo, hi = [(0., np.zeros(n))], [(255., np.zeros(n))]
            for idx, d in enumerate(active):
                for i in range(2):
                    lo.append((x[i, d, ch], (delta[i, d, ch]-TOL)*unit[idx]))
                    hi.append((x[i, d, ch], (delta[i, d, ch]+TOL)*unit[idx]))
            limits.append((lo, hi))
            for a, v in lo:
                for b, w in hi:
                    matrix.append(v-w)
                    rhs.append(b-a)
        m, r = np.array(matrix), np.array(rhs)
        for inds in combinations(range(len(r)), n):
            ix = list(inds)
            try:
                t = np.linalg.solve(m[ix], r[ix])
            except np.linalg.LinAlgError:
                continue
            if not np.all(np.isfinite(t)) or (m@t > r+EPS).any():
                continue
            color = np.array([(max(a+v@t for a, v in lo)+min(b+w@t for b, w in hi))/2
                              for lo, hi in limits]).clip(0, 255)
            alpha = np.zeros(2)
            alpha[list(active)] = 1/t
            err = float(abs(y-(x+alpha[:, None]*(color-x))).max())
            if err <= TOL+EPS:
                return dict(feasible=True, alpha=alpha.tolist(), color=color.tolist(), max_abs_error=err)
    return dict(feasible=False)


def explain(root, seal, dest):
    run = check_seal(root, seal)
    if dest.resolve().is_relative_to(root.resolve()) or dest.exists():
        raise ValueError("write explanations to a new directory outside the baseline")
    dest.mkdir(parents=True)
    out = dict(schema="neutral-explanations-v1", baseline_seal_sha256=seal, tolerance_rgb8=TOL,
               depth_order=DEPTHS, controls=run["controls"], flags=run["flags"], regions={})
    if run["flags"]:
        out["assessment"] = "INCONCLUSIVE: capture controls failed; no mechanism comparison"
    else:
        for region in ("primary", "strict", "plateau"):
            x, y, means = groups(root, region)
            fits = cross_tone(x, y, np.array(run["sky_proxy_rgb"]))
            out["regions"][region] = dict(groups=means, cross_tone=fits,
                compatible=[m for m, row in fits.items() if row["compatible"]],
                unknown_color_in_sample=common_target(x, y))
        names = out["regions"]["primary"]["compatible"]
        if "unchanged" in names:
            msg = "no resolved increment at the declared tolerance"
        elif len(names) == 1:
            msg = "one tested cross-tone description is consistent: " + names[0]
        elif names:
            msg = "multiple compatible descriptions; mechanism unresolved"
        else:
            msg = "no tested cross-tone description meets tolerance"
        free = out["regions"]["primary"]["unknown_color_in_sample"]["feasible"]
        stable = all(out["regions"][r]["compatible"] == names and
                     out["regions"][r]["unknown_color_in_sample"]["feasible"] == free
                     for r in ("strict", "plateau"))
        out["assessment"] = msg if stable else msg+"; mask-sensitive, attribution inconclusive"
        out["mask_agreement"] = stable
    write(dest/"explanation.json", out)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("baseline", "out"):
        parser.add_argument("--"+key, type=Path, required=True)
    parser.add_argument("--seal", required=True, help="previously recorded baseline seal SHA-256")
    a = parser.parse_args()
    print(explain(a.baseline, a.seal, a.out)["assessment"])
