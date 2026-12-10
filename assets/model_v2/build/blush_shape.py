# Where her blush sits and how it fades, shared by her base blush (skin_paint.py, painted on her skin) and the stronger
# blush the blushing faces show on top (symbol_draw.py), so the two always match. Pure numpy: runs in and out of Blender.
#     import blush_shape; a = blush_shape.alpha(1024, blush_shape.CHEEKS)   # rows run up the UV (v), as Blender stores pixels
import numpy as np

# Rin-like (Ethan, 2026-12-10): high under her lower lashes, centred toward the side of her face, fading out at the inner
# corner of each eye (measured on a flat render, within 2 px).
CHEEKS = [(0.217, 0.405, 0.201, 0.053), (0.783, 0.405, 0.201, 0.053)]  # centre u, v, radius u, v (UV units)
NOSE = (0.5, 0.350, 0.020, 0.011)
# The share of the radius the patch fades over; 0 is a flat patch with a clean edge. Over 1 the fade never reaches full
# strength, so the pink thins out gently from the middle (its peak is the smoothstep at 1 / SOFT).
SOFT = 1.6
EDGE = 1.2  # anti-aliasing of a flat patch's edge, in texture pixels


def alpha(size, patches, soft=None):
    """Coverage 0-1 of the given patches on a size x size picture of her face's UVs, row 0 at v = 0."""
    soft = SOFT if soft is None else soft
    ys, xs = np.mgrid[0:size, 0:size]
    u, v = (xs + 0.5) / size, (ys + 0.5) / size
    out = np.zeros((size, size))
    for cx, cy, rx, ry in patches:
        r = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
        if soft > 0:
            t = np.clip((1 - r) / soft, 0, 1)
            a = t * t * (3 - 2 * t)
        else:
            a = np.clip((1 - r) * min(rx, ry) * size / EDGE + 0.5, 0, 1)
        out = np.maximum(out, a)
    return out
