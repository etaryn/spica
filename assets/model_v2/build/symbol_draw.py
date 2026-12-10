# Draws the pictures her face symbols are made from (face_symbols.py): the blushes on her skin, and the symbols over
# her eyes (> <, sparkles, swirls) on the eye patch, placed where expressions.py measured her eyes. The blushes are her
# base blush's own soft patches (blush_shape.py), only stronger, so a blushing face deepens the pink where it already is.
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


def blush_uv(strength):
    """Her cheeks' soft patches on her face's UVs, in her blush colour, as a picture (top row at v = 1)."""
    a = np.flipud(blush_shape.alpha(UV_SIZE, blush_shape.CHEEKS)) * strength
    out = np.zeros((UV_SIZE, UV_SIZE, 4), np.uint8)
    out[..., :3] = [int(pal.BLUSH[k:k + 2], 16) for k in (0, 2, 4)]
    out[..., 3] = (a * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


class EyePic(d.Pic):
    """A picture of the eye patch, in her own measured coordinates."""

    def __init__(self, rect):
        self.rect = rect
        self.w, self.h = round((rect[1] - rect[0]) / d.PX), round((rect[3] - rect[2]) / d.PX)
        self.im = Image.new("RGBA", (self.w * d.SS, self.h * d.SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def px(self, x, z):
        return ((x - self.rect[0]) / d.PX * d.SS, (self.rect[3] - z) / d.PX * d.SS)

    def group(self, fn, alpha):
        top = EyePic(self.rect)
        fn(top)
        top.im.putalpha(top.im.getchannel("A").point(lambda v: v * alpha // 255))
        self.im = Image.alpha_composite(self.im, top.im)
        self.d = ImageDraw.Draw(self.im)

    def final(self):
        return self.im.convert("RGBa").resize((self.w, self.h), Image.BOX).convert("RGBA")


HAU = (1.5, 1.0, 0.16)  # > <: width and height across her eye, and the stroke, in iris radii
KIRA = ((-0.25, 0.3, 0.75), (0.35, -0.35, 0.3))  # sparkles: offset across, offset up, size, in iris radii
GURU = (1.1, 3, 0.13)  # swirl: its pale ground's radius, its turns, its stroke, in iris radii


def hau(p, eyes, r, shut):
    """> <: a chevron on each closed lid, centred on her shut lash line, pointing to her nose."""
    w, h, s = (v * r for v in HAU)
    for side, (x, _) in eyes.items():
        z = shut[side]
        point = -1 if side == "L" else 1  # her left eye sits at +x, so its chevron points toward -x, her nose
        tip = (x + point * w / 2, z)
        p.stroke([(x - point * w / 2, z + h / 2), tip, (x - point * w / 2, z - h / 2)], s, "#" + pal.EYE_SYMBOL_LINE)


def star(p, x, z, size):
    k = 0.22 * size  # the waist of a four-point sparkle
    p.poly([(x, z + size), (x + k, z + k), (x + size, z), (x + k, z - k), (x, z - size), (x - k, z - k), (x - size, z), (x - k, z + k)], "#" + pal.EYE_SYMBOL_LIGHT)


def kirakira(p, eyes, r, shut):
    """Sparkle eyes: a large and a small four-point star in each iris."""
    for x, z in eyes.values():
        for dx, dz, size in KIRA:
            star(p, x + dx * r, z + dz * r, size * r)


def guruguru(p, eyes, r, shut):
    """Swirl eyes: a pale ground over each eye with a spiral on it."""
    ground, turns, s = GURU
    for x, z in eyes.values():
        g = ground * r
        p.ell(x, z, g, g, "#" + pal.EYE_SYMBOL_LIGHT)
        end = turns * 2 * math.pi
        p.stroke([(x + 0.9 * g * t / end * math.cos(t), z + 0.9 * g * t / end * math.sin(t)) for t in np.linspace(0, end, 240)], s * r, "#" + pal.EYE_SYMBOL_LINE)


EYE_DRAWINGS = {"hau": hau, "kirakira": kirakira, "guruguru": guruguru}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, strength in BLUSHES.items():
        blush_uv(strength).save(OUT / (name + "_uv.png"))
    measured = json.loads((OUT / "eye_patch.json").read_text())
    for name, draw in EYE_DRAWINGS.items():
        pic = EyePic(measured["rect"])
        draw(pic, measured["eyes"], measured["iris"], measured["shut"])
        pic.final().save(OUT / (name + "_eyes.png"))
    print("DREW", len(BLUSHES), "skin pictures,", len(EYE_DRAWINGS), "eye pictures")
