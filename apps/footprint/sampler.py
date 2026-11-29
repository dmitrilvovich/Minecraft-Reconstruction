"""Optional one-screen-pixel filter. Geometry, calibration and the solver remain unchanged."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "four_cell"))
import four

CAMERA = four.HERE / "capture.json"
# The native board stays exactly as declared. The two extra *isolated*, centered
# poses are for validation; neither is placed in the four-cell scene.
CELLS = tuple(map(tuple, four.CELLS)) + ((0, 81, -6), (0, 81, -10))
METHODS = ("nearest", "footprint")
VERSION = "south-owner-pixel-footprint-v1"
FOCAL, CENTER, WIDTH = 240, 48, 96  # fixed by the validated camera profile
SHAPES = ((0, 16), (0, 8), (8, 16))


def axis_weights(edges, start, end, uv0, uv1):
    """Unnormalized exact texel lengths for the part of each interval on this face.

    edges are pixel corners on the face plane in 1/240 block units. Map both
    clipped corners through the asset's UV rectangle (which may run backwards).
    The image of a screen square is a rectangle for these fronto-parallel faces.
    """
    if end <= start or uv0 == uv1 or min(uv0, uv1) < 0 or max(uv0, uv1) > 16:
        raise ValueError("unsupported face or UV range")
    den = end - start
    pos = np.clip(edges, start, end) - start
    tex = uv0 * den + pos * (uv1 - uv0)
    lo = np.minimum(tex[:-1], tex[1:])[:, None]
    hi = np.maximum(tex[:-1], tex[1:])[:, None]
    bins = np.arange(17, dtype=np.int64) * den
    return np.maximum(0, np.minimum(hi, bins[1:]) - np.maximum(lo, bins[:-1]))


def stencil(cell, shape, uv):
    x, _, z = CELLS[cell]
    lo, hi = shape
    u0, v0, u1, v1 = uv
    # fx=fy=240. A south plane at Z=z+1 is d=4-(z+1) along the view axis.
    # Its screen pixel [i,i+1] spans d ticks; descending rows go down the face.
    edges = (np.arange(WIDTH + 1, dtype=np.int64) - CENTER) * (3 - z)
    wx = axis_weights(FOCAL//2 - FOCAL*x + edges, 0, FOCAL, u0, u1)
    wy = axis_weights(FOCAL//2 + edges, 15*(16-hi), 15*(16-lo), v0, v1)
    return wx, wy, wy.sum(1)[:, None] * wx.sum(1)[None, :]


class Projector(four.Projector):
    def __init__(self, assets, camera=CAMERA, method="nearest"):
        super().__init__(assets, camera)
        if method not in METHODS:
            raise ValueError("unknown texture sampler")
        self.method = method
        self.stencils = {}

    def geometry(self, cell, shape):
        if cell in range(4):
            return super().geometry(cell, shape)  # native visibility; never computed from filter coverage
        if cell not in (4, 5) or shape not in SHAPES:
            raise ValueError("unknown isolated pose or geometry")
        key = cell, shape
        if key not in self.cache:
            # Centered eye is horizontally inside the cube, at the exact slab division.
            # A first hit is on its south plane or the ray misses. Rational center tests.
            lo, hi = shape
            d = 3 - CELLS[cell][2]
            j, i = np.indices((WIDTH, WIDTH))
            x = 240 + (2*i - 95)*d
            y = 240 + (2*j - 95)*d
            top, bottom = 30*(16-hi), 30*(16-lo)
            mask = (x >= 0) & (x < 480) & (y >= top) & (y < bottom)
            st = np.stack((x/480, (y-top)/(bottom-top)), axis=-1)
            st[~mask] = 0
            self.cache[key] = mask.astype(np.uint8)*d, st
        return self.cache[key]

    def layers(self, cell, state, gain):
        if self.method == "nearest" or not self.recipes[state]:
            yield from super().layers(cell, state, gain)
            return
        for shape, bounds, tex in self.recipes[state]:
            depth, _ = self.geometry(cell, shape)
            uv = tuple(bounds)
            if shape not in SHAPES or any(not isinstance(k, (int, np.integer)) for k in uv):
                raise ValueError("unsupported face or non-integer UV bounds")
            key = cell, shape, uv
            if key not in self.stencils:
                self.stencils[key] = stencil(cell, shape, uv)
            wx, wy, area = self.stencils[key]
            hit = depth != 0
            if np.any(area[hit] == 0) or np.any(depth[hit] != 3-CELLS[cell][2]):
                raise ValueError("footprint and native face geometry disagree")
            # Integer overlaps and sums. Normalize over this face only, then apply
            # the same frozen RGB gain and round once. Other faces/sky are never read.
            sums = np.einsum("yj,jic,xi->yxc", wy, tex.astype(np.int64), wx, optimize=True)
            rgb = np.zeros((WIDTH, WIDTH, 3), np.uint8)
            rgb[hit] = np.rint((sums[hit] / area[hit, None])*gain).clip(0, 255)
            yield depth, rgb
