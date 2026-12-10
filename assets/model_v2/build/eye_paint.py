# Redraws her iris, eye highlights and the lash shadow on her eye whites in code, in the same UV places as the
# VRoid textures they replace (her iris keeps its outline and her blue ramp, which reads the drawing's grey value).
# References, measured on VRoid's AvatarSample_D eye textures and Kyndred's Rin:
# - Iris (EyeIris): dark top, a dark pupil through the middle, a bright glow on the bottom third, a dark rim; down the
#   centre its value runs 0.15-0.2 at the top, 0.08 at the pupil, 0.55 in the glow. Hers was VRoid's coloured iris
#   turned grey, whose pink pupil and green glow came out as rings: those rings are what this replaces.
# - Highlights (EyeHighlight): one large sharp shape up and to the same side on both eyes (60x49 px of a 1024x512
#   texture, its centre 0.79 of the iris radius across and 0.22 up), as the light comes from one side; Rin has a
#   second, smaller one low on the other side.
# - Lash shadow (EyeWhite): VRoid's eye white is darker over its top 45%, under the upper lid; hers is too, but most
#   of it sits under her lid, so the band is lowered into view and made one flat colour.
#     import eye_paint; eye_paint.paint()
import bpy
import numpy as np

import palette as pal

IRIS_IMAGE, HIGHLIGHT_IMAGE, WHITE_IMAGE = "_02.001", "_03.001", "_06.001"  # her VRoid eye textures
IRIS_MAT = "N00_000_00_EyeIris_00_EYE.001"
HIGHLIGHT_MAT = "N00_000_00_EyeHighlight_00_EYE.001"
WHITE_MAT = "N00_000_00_EyeWhite_00_EYE.001"
SUPER = 4  # supersampling: flat colours, clean edges

# The iris as grey values her ramp turns blue (0 navy, 0.5 blue, 1 cyan), in units of the iris radius, y down.
IRIS_TOP, IRIS_MID, IRIS_GLOW, IRIS_PUPIL, IRIS_RIM = 0.10, 0.34, 0.80, 0.05, 0.10  # option C, darker (Ethan, 2026-12-10)
TOP_EDGE = -0.30  # where the dark top band ends
GLOW = (0.0, 0.66, 0.80, 0.44)  # centre x, centre y, radius x, radius y
PUPIL = (0.0, 0.02, 0.26, 0.36)
RIM = 0.93  # the rim starts here

# Highlights: (centre x, centre y, radius x, radius y) in iris radii; x is toward the light on both eyes.
HIGHLIGHTS = [(-0.42, -0.20, 0.26, 0.19), (0.36, 0.44, 0.09, 0.07)]
LIGHT_SIDE = -1  # -1: the light is to the left of the texture on both eyes

LASH_DROP = 30  # how far, in texture pixels, the lash shadow's edge comes down from where hers ends now


def pixels(image):
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(h, w, 4)  # row 0 is the bottom


def save(name, rgba, like, colorspace):
    h, w = rgba.shape[:2]
    image = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    image.colorspace_settings.name = colorspace
    image.pixels.foreach_set(rgba.astype(np.float32).ravel())
    image.pack()
    return image


def islands(alpha):
    """The left and right eye islands of a texture, as (cx, cy, rx, ry) in pixels, rows from the bottom."""
    out = []
    h, w = alpha.shape
    for x0, x1 in ((0, w // 2), (w // 2, w)):
        ys, xs = np.where(alpha[:, x0:x1] > 0.5)
        out.append(((xs.min() + xs.max()) / 2 + x0, (ys.min() + ys.max()) / 2, (xs.max() - xs.min()) / 2, (ys.max() - ys.min()) / 2))
    return out


def ellipse(u, v, e):
    cx, cy, rx, ry = e
    return ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2 <= 1


def grid(shape, box, flip_x=False):
    """Supersampled iris-radius coordinates over a box; y down, as the drawing is described."""
    cx, cy, rx, ry = box
    h, w = shape
    ys, xs = np.mgrid[0:h * SUPER, 0:w * SUPER]
    u = ((xs + 0.5) / SUPER - cx) / rx
    v = -(((ys + 0.5) / SUPER) - cy) / ry  # rows count up from the bottom; the drawing's y runs down
    return (-u if flip_x else u), v


def down(a, h, w):
    return a.reshape(h, SUPER, w, SUPER).mean(axis=(1, 3))


def paint_iris():
    src = pixels(bpy.data.images[IRIS_IMAGE])
    h, w = src.shape[:2]
    grey = np.zeros((h, w))
    for box in islands(src[..., 3]):
        u, v = grid((h, w), box)
        g = np.where(v < TOP_EDGE, IRIS_TOP, IRIS_MID)
        g = np.where(ellipse(u, v, GLOW), IRIS_GLOW, g)
        g = np.where(ellipse(u, v, PUPIL), IRIS_PUPIL, g)
        g = np.where(u * u + v * v > RIM * RIM, IRIS_RIM, g)
        inside = down(u * u + v * v <= 1.0, h, w) > 0
        grey = np.where(inside, down(g, h, w), grey)
    rgba = np.dstack([grey, grey, grey, src[..., 3]])
    image = save("iris_paint", rgba, src, "Non-Color")  # the ramp reads the grey value as written
    swap(IRIS_MAT, IRIS_IMAGE, image)
    return image


def paint_highlights():
    src = pixels(bpy.data.images[HIGHLIGHT_IMAGE])
    iris = islands(pixels(bpy.data.images[IRIS_IMAGE])[..., 3])
    h, w = src.shape[:2]
    alpha = np.zeros((h, w))
    for box in iris:
        u, v = grid((h, w), box)
        u = u * -LIGHT_SIDE  # the same side on both eyes
        cover = np.zeros(u.shape, bool)
        for e in HIGHLIGHTS:
            cover |= ellipse(u, v, e)
        alpha = np.maximum(alpha, down(cover, h, w))
    rgba = np.dstack([np.ones((h, w))] * 3 + [alpha])
    image = save("highlight_paint", rgba, src, "sRGB")
    swap(HIGHLIGHT_MAT, HIGHLIGHT_IMAGE, image)
    return image


def paint_lash_shadow():
    src = pixels(bpy.data.images[WHITE_IMAGE])
    lum = src[..., :3] @ np.array([0.2126, 0.7152, 0.0722])
    h, w = lum.shape
    shadow = np.array([int(pal.LASH_SHADOW[i:i + 2], 16) / 255 for i in (0, 2, 4)])  # an 8-bit sRGB texture keeps sRGB values
    mid = (lum.min() + lum.max()) / 2
    out = src.copy()
    rows = np.arange(h)[:, None]
    # Each column's edge: where the dark band that starts at the top ends, smoothed along the eye.
    dark_from_top = (lum < mid)[::-1]
    depth = np.argmax(~dark_from_top, axis=0)  # dark rows counted down from the top
    edge = (h - depth).astype(float)
    k = np.ones(31) / 31
    edge = np.convolve(np.pad(edge, 15, mode="edge"), k, mode="valid") - LASH_DROP
    band = rows >= edge[None, :]  # rows count from the bottom: the band is everything above the edge
    soft = np.clip(rows - edge[None, :] + 0.5, 0, 1)  # one pixel of edge
    for c in range(3):
        out[..., c] = np.where(band, shadow[c] * soft + src[..., c] * (1 - soft), src[..., c])
    image = save("eyewhite_paint", out, src, bpy.data.images[WHITE_IMAGE].colorspace_settings.name)
    swap(WHITE_MAT, WHITE_IMAGE, image)
    return image


def swap(material, old, image):
    bpy.data.images[old].use_fake_user = True  # kept, so the painting can be redone from the original
    for n in bpy.data.materials[material].node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image and n.image.name in (old, image.name):
            n.image = image


def paint():
    paint_iris()
    paint_highlights()
    paint_lash_shadow()
