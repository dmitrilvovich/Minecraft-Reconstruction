"""Independent screen-space raster oracle; does not import the sampler or native code."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "four_cell"))
import reference4 as ref

# Explicit independent validation geometry in Minecraft x,z; every d is odd.
POSITIONS = ((0, 0), (0, -4), (-1, -10), (1, -10), (0, -6), (0, -10))


def face(texture, rows, pose, gain, method):
    """Paint texels FORWARD as 15x15 tiles on an exact 1/d screen-pixel grid.

    fx=240 and the face is 16 texels across. At depth d a texel covers
    15/d pixels. On this fixed grid a unit subpixel is 1/d, so all texel,
    face and screen-pixel edges are integer coordinates. No approximate supersampling.
    """
    x, z = pose
    d = 3-z
    top, bottom = rows
    # First subpixel of the projected face/UV band in the central crop.
    x0, y0 = 48*d + 240*x - 120, 48*d - 120 + 15*top
    x1, y1 = x0 + 240, y0 + 15*(bottom-top)
    ix, iy = x0//d, y0//d
    width, height = (x1+d-1)//d-ix, (y1+d-1)//d-iy
    if not (d % 2 and 0 <= ix <= ix+width <= 96 and 0 <= iy <= iy+height <= 96):
        raise ValueError("outside declared oracle profile")
    canvas = np.zeros((height*d, width*d, 3), np.uint8)
    alpha = np.zeros(canvas.shape[:2], np.uint8)
    window = np.s_[y0-iy*d:y1-iy*d, x0-ix*d:x1-ix*d]
    canvas[window] = texture[top:bottom].repeat(15, 0).repeat(15, 1)
    alpha[window] = 1
    middle = np.s_[d//2::d, d//2::d]
    owns = alpha[middle] != 0
    if method == "nearest":
        raw = canvas[middle][owns]
    elif method == "footprint":
        total = canvas.reshape(height, d, width, d, 3).sum((1, 3), dtype=np.int64)
        count = alpha.reshape(height, d, width, d).sum((1, 3))
        raw = total[owns] / count[owns, None]
    else:
        raise ValueError("unsupported method")
    mask = np.zeros((96, 96), bool)
    pic = np.zeros((96, 96, 3), np.uint8)
    rect = np.s_[iy:iy+height, ix:ix+width]
    mask[rect] = owns
    pic[mask] = np.rint(raw*gain).clip(0, 255)
    return mask, pic


class Painter(ref.Painter):
    """Reuse only the audited rear-to-front compositor and exhaustive evaluator."""
    def __init__(self, atlas, gain, method):
        self.hit, self.pic = {}, {}
        for c, pos in enumerate(POSITIONS):
            self.hit[c, 0] = np.zeros((96, 96), bool)
            for state, name in enumerate(ref.NAMES[1:], 1):
                material, top, bottom = ref.CATALOG[name]
                tex = atlas.texture[material]
                variants = []
                for img in ([tex, tex[:, ::-1]] if name == "stone" else [tex]):
                    mask, rgb = face(img, (top, bottom), pos, gain, method)
                    self.hit[c, ref.KINDS[state]] = mask
                    variants.append(rgb)
                self.pic[c, state] = variants

    def isolated(self, cell, state, bg):
        mask = self.hit[cell, ref.KINDS[state]]
        variants = self.pic[cell, state] if state else [bg]
        return mask, [np.where(mask[..., None], image, bg) for image in variants]
