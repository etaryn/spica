# Draws the pictures her face symbols are made from (face_symbols.py): colour on her skin (blush, flush, the frightened
# shadow, crying streams) and the water in her eyes, fitted to her lids. The blushes are her base blush's own soft patches
# (blush_shape.py), only stronger, so a blushing face deepens the pink where it already is. Run expr2_lids.py in Blender first.
# Run outside Blender: python -I assets/model_v2/build/symbol_draw.py   -> assets/model/tex/face/set2/
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "model" / "build"))
sys.path.append(str(HERE))  # after v1's folder: v1's expr_draw needs v1's palette.py
import expr_draw as d  # noqa: E402
import blush_shape  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

OUT = HERE.parent.parent / "model" / "tex" / "face" / "set2"
_spec = importlib.util.spec_from_file_location("palette_v2", HERE / "palette.py")  # her own colours, beside v1's palette
pal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pal)
# How much each blushing symbol covers her skin where its fade would peak, laid over her base blush (0.54 of the same).
BLUSHES = {"s2_blush_light": 0.55, "s2_flush": 0.75, "s2_blush": 0.95}
UV_SIZE = 1024  # her face skin's texture size
WATER = "#9CE6FF"  # every tear is this one flat, solid colour
TEARS_START = 1.4615  # inside the opening of her eye, below her upper lid, so no tear on her skin has a visible top
WEEP_X, WEEP_TOP, WEEP_END, WEEP_RADIUS, WEEP_STRIP = 0.0535, 1.445, 1.3975, 0.0092, 0.0053  # the long tear in her own measurements: near the outer corner of her eye (0.066), starting inside the opening, ending over part of her star


def blush_uv(strength):
    """Her cheeks' soft patches on her face's UVs, in her blush colour, as a picture (top row at v = 1)."""
    a = np.flipud(blush_shape.alpha(UV_SIZE, blush_shape.CHEEKS)) * strength
    out = np.zeros((UV_SIZE, UV_SIZE, 4), np.uint8)
    out[..., :3] = [int(pal.BLUSH[k:k + 2], 16) for k in (0, 2, 4)]
    out[..., 3] = (a * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def fright_uv():
    """The shadow over her upper face when she is frightened: flat navy down to an uneven edge under her eyes. Worked out on the skin itself, so it reaches her hairline."""
    m = np.load(d.UVMAP)
    x, z = m[..., 0], m[..., 1]
    edge = 1.4375 + 0.0028 * np.sin(x * 190) + 0.0014 * np.sin(x * 470 + 1)
    on = (np.isfinite(x) & np.isfinite(z) & (np.nan_to_num(z) > np.nan_to_num(edge))).astype(np.float32)
    n = on.shape[0] // 2
    alpha = on.reshape(n, 2, n, 2).mean(axis=(1, 3))
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = (52, 62, 196)
    out[..., 3] = (alpha * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(np.flipud(out), "RGBA")


def streams(p):
    """Crying: two flowing ribbons of water, flat and solid, starting inside the opening of her eye so her lashes cover where they begin, and running to her jaw."""
    n = 60
    for s in (-1, 1):
        left, right = [], []
        for i in range(n + 1):
            t = i / n
            z = TEARS_START + (d.Z0 - TEARS_START) * t
            sway = 0.0016 * math.sin(t * 7.5 + s) + 0.0007 * math.sin(t * 19 + 2 * s)
            w = 0.0190 + (0.0120 - 0.0190) * t + 0.0009 * math.sin(t * 13 + s)
            x = s * d.TEAR_X + sway
            left.append((x - w / 2, z))
            right.append((x + w / 2, z))
        p.poly(left + right[::-1], WATER)


def droopy(p):
    """Between teary and crying: one long tear on the side of her star, from inside her eye to a round end that partly covers the star."""
    p.stroke([(WEEP_X, WEEP_TOP), (WEEP_X, WEEP_END)], WEEP_STRIP, WATER)
    p.ell(WEEP_X, WEEP_END, WEEP_RADIUS, WEEP_RADIUS, WATER)


class WaterPic(d.Pic):
    """A picture of the water patch over her eyes, in her own measured coordinates."""

    def __init__(self, rect):
        self.rect = rect
        self.w, self.h = round((rect[1] - rect[0]) / d.PX), round((rect[3] - rect[2]) / d.PX)
        self.im = Image.new("RGBA", (self.w * d.SS, self.h * d.SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def px(self, x, z):
        return ((x - self.rect[0]) / d.PX * d.SS, (self.rect[3] - z) / d.PX * d.SS)

    def group(self, fn, alpha):
        top = WaterPic(self.rect)
        fn(top)
        top.im.putalpha(top.im.getchannel("A").point(lambda v: v * alpha // 255))
        self.im = Image.alpha_composite(self.im, top.im)
        self.d = ImageDraw.Draw(self.im)

    def final(self):
        return self.im.convert("RGBa").resize((self.w, self.h), Image.BOX).convert("RGBA")


def along(chain, n=60):
    """The lid line, evenly spaced from the corner by her nose (0) to the outer corner (1)."""
    a = np.array(chain, float)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
    t = np.linspace(0, lengths[-1], n + 1)
    return np.c_[np.interp(t, lengths, a[:, 0]), np.interp(t, lengths, a[:, 1])]


def droplet_on_lid(p, chain, half_width, half_height, drop, out):
    """One flat solid droplet at the outer corner of a lower lid."""
    line = along(chain)
    x, z = line[-1]
    p.ell(float(x) + (1 if line[-1, 0] > line[0, 0] else -1) * out, float(z) - drop, half_width, half_height, WATER)


# half width, half height, how far below the corner, how far outward
DROPLETS = {"teary": (0.0110, 0.0080, 0.0030, 0.0025)}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, strength in BLUSHES.items():
        blush_uv(strength).save(OUT / (name + "_uv.png"))
    pic = d.Pic()
    streams(pic)  # crying: the flush with the streams over it
    Image.alpha_composite(blush_uv(BLUSHES["s2_flush"]), d.to_uv(pic.final()).convert("RGBA")).save(OUT / "s2_cry_uv.png")
    fright_uv().save(OUT / "s2_fright_uv.png")
    measured = json.loads((OUT / "lids.json").read_text())
    for name, size in DROPLETS.items():
        pic = WaterPic(measured["rect"])
        for letter in "LR":
            droplet_on_lid(pic, measured["lids"][name][letter], *size)
        pic.final().save(OUT / (name + "_water.png"))
    pic = WaterPic(measured["rect"])
    droopy(pic)
    pic.final().save(OUT / "weeping_water.png")
    print("DREW", len(BLUSHES) + 2, "skin pictures,", len(DROPLETS) + 1, "water pictures")
