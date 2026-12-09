# Paints on her face skin what VRoid's face texture carries there, in her own flat colours:
# - Her closed-mouth line, along the seam where her lips meet, so every mouth shape bends it and an open mouth splits
#   it onto both lips (AvatarSample_D's Face_00_SKIN: an orange-brown stroke across the lip seam, about 105 px wide and
#   9-10 px thick on its 1024 texture, thicker and darker at the corners, a pale highlight below on the lower lip).
#   Her face has VRoid's UV layout, so the stroke is traced along her own seam in that space.
# - Her blush: where AvatarSample_D's cheeks are pink (a soft patch under each eye, wider than tall), at the strength
#   of Kyndred's Rin, whose cheeks and nose are clearly pink. VRoid's own blush is about as faint as hers was.
#     import skin_paint; skin_paint.paint(bpy.data.objects["Face"])
import bpy
import numpy as np

import palette as pal

SIZE = 2048  # texture pixels; twice the skin's, so the stroke's edge stays clean in a face close-up
THICK = 0.0080  # the stroke at its middle, in UV units: 1.7 times VRoid's 9.5 px of 1024, which read faint on her (Ethan)
CORNER_THICK = 0.0105  # the stroke at its corners (1.7 times VRoid's 12.5 px)
CORNER = 0.12  # how much of each end, as a share of the half width, takes the corner colour
HIGHLIGHT = (0.009, 0.0026, 0.0085)  # the lower-lip highlight: half width, half height, drop below the seam (UV units)
EDGE = 1.2  # anti-aliasing, in texture pixels: her colours are flat, only the edge blends
CHEEKS = [(0.332, 0.355, 0.070, 0.045), (0.668, 0.355, 0.070, 0.045)]  # centre u, v, radius u, v (UV units)
NOSE = (0.5, 0.350, 0.020, 0.011)
BLUSH_ALPHA = 0.35  # how much of the blush colour covers her skin
BLUSH_SOFT = 0  # the share of the radius the patch fades over; 0 is a flat patch with a clean edge, her art's rule


def hex_rgb(h):
    """sRGB hex to linear floats, as Blender stores pixels."""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def seam_segments(face):
    """The skin's open edges inside the box of her mouth (the lips' inner rim), as UV segments. The inside of the
    mouth is a separate piece (slot 0), as in VRoid, so the rim is where the skin itself ends."""
    me = face.data
    mats = [m.name if m else "" for m in me.materials]
    skin = mats.index("face_skin")
    uv = me.uv_layers["UVMap"].data
    co = np.array([v.co for v in me.vertices])
    inside = {v for p in me.polygons if p.material_index == 0 for v in p.vertices}
    box = co[list(inside)]
    lo, hi = box.min(0), box.max(0)
    edge_faces = {}
    for p in me.polygons:
        for k in p.edge_keys:
            edge_faces.setdefault(k, []).append(p)
    segs = []
    for k, ps in edge_faces.items():
        if len(ps) != 1 or ps[0].material_index != skin:
            continue
        mid = (co[k[0]] + co[k[1]]) / 2
        if not ((mid[0] > lo[0]) & (mid[0] < hi[0]) & (mid[2] > lo[2]) & (mid[2] < hi[2])):
            continue
        at = {me.loops[li].vertex_index: uv[li].uv for li in ps[0].loop_indices}
        segs.append((tuple(at[k[0]]), tuple(at[k[1]])))
    assert segs, "no open skin edge inside the box of her mouth"
    return np.array(segs)


def distance(px, segs):
    """Each pixel's distance to the nearest segment."""
    a, b = segs[:, 0], segs[:, 1]
    ab = b - a
    t = ((px[:, None, :] - a[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None]
    t = np.clip(t, 0, 1)
    near = a[None] + t[..., None] * ab[None]
    return np.sqrt(((px[:, None, :] - near) ** 2).sum(-1)).min(1)


def paint_lip(face, highlight=True):
    segs = seam_segments(face)
    lo, hi = segs.reshape(-1, 2).min(0), segs.reshape(-1, 2).max(0)
    cx, cy, half = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (hi[0] - lo[0]) / 2
    print("LIP seam", len(segs), "edges, uv x", lo[0].round(4), hi[0].round(4), "y", lo[1].round(4), hi[1].round(4))
    pad = CORNER_THICK + HIGHLIGHT[2] + HIGHLIGHT[1]
    x0, x1 = int((lo[0] - pad) * SIZE), int((hi[0] + pad) * SIZE) + 1
    y0, y1 = int((lo[1] - pad) * SIZE), int((hi[1] + pad) * SIZE) + 1
    ys, xs = np.mgrid[y0:y1, x0:x1]
    px = np.stack([(xs.ravel() + 0.5) / SIZE, (ys.ravel() + 0.5) / SIZE], 1)
    s = np.clip(np.abs(px[:, 0] - cx) / half, 0, 1)  # 0 at the middle, 1 at a corner
    corner = s > 1 - CORNER
    width = np.where(corner, CORNER_THICK, THICK) / 2
    d = distance(px, segs)
    a_line = np.clip((width - d) * SIZE / EDGE + 0.5, 0, 1)
    colour = np.where(corner[:, None], hex_rgb(pal.LIP_CORNER), hex_rgb(pal.LIP_LINE))
    rgba = np.zeros((len(px), 4))
    if highlight:
        hx, hy, drop = HIGHLIGHT
        e = np.sqrt(((px[:, 0] - cx) / hx) ** 2 + ((px[:, 1] - (cy - drop)) / hy) ** 2)
        a_hl = np.clip((1 - e) * hy * SIZE / EDGE + 0.5, 0, 1)
        rgba[:, :3] = hex_rgb(pal.LIP_HIGHLIGHT)
        rgba[:, 3] = a_hl
    rgba[:, :3] = rgba[:, :3] * (1 - a_line[:, None]) + colour * a_line[:, None]
    rgba[:, 3] = np.maximum(rgba[:, 3], a_line)

    full = np.zeros((SIZE, SIZE, 4), np.float32)
    full[y0:y1, x0:x1] = rgba.reshape(y1 - y0, x1 - x0, 4)
    return layer(save("lip_line", full), "lip")


def paint_blush():
    size = SIZE // 2  # a soft patch needs no more
    ys, xs = np.mgrid[0:size, 0:size]
    u, v = (xs + 0.5) / size, (ys + 0.5) / size
    alpha = np.zeros((size, size))
    for cx, cy, rx, ry in CHEEKS + [NOSE]:
        r = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
        if BLUSH_SOFT > 0:
            t = np.clip((1 - r) / BLUSH_SOFT, 0, 1)
            a = t * t * (3 - 2 * t)
        else:
            a = np.clip((1 - r) * min(rx, ry) * size / EDGE + 0.5, 0, 1)
        alpha = np.maximum(alpha, a)
    rgba = np.zeros((size, size, 4), np.float32)
    rgba[..., :3] = hex_rgb(pal.BLUSH)
    rgba[..., 3] = alpha * BLUSH_ALPHA
    return layer(save("blush_paint", rgba), "blush")


def paint(face):
    paint_blush()  # under the line
    return paint_lip(face)


def save(name, rgba):
    h, w = rgba.shape[:2]
    image = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    image.colorspace_settings.name = "Non-Color"  # the pixels are already linear
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def show_lip(on):
    """Shows or hides the painted line, in a session with the built model."""
    nodes = bpy.data.materials["face_skin"].node_tree.nodes
    if "lip_k" in nodes:
        nodes["lip_k"].inputs[1].default_value = 1.0 if on else 0.0


def layer(image, name):
    """Lays a painting over her skin colour, above the paintings before it and under the expression overlay."""
    t = bpy.data.materials["face_skin"].node_tree
    if name + "_tex" in t.nodes:
        t.nodes[name + "_tex"].image = image
        return image
    emit = next(n for n in t.nodes if n.type == "EMISSION")
    link = next(l for l in t.links if l.to_node == emit and l.to_socket.name == "Color")
    if "overlay_k" in t.nodes:  # go under the overlay: into its mix's skin input
        over = next(l.to_node for l in t.links if l.from_node.name == "overlay_k")
        link = next(l for l in t.links if l.to_node == over and l.to_socket.name == "A")
    before, target = link.from_socket, link.to_socket
    t.links.remove(link)
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.name, tex.image, tex.extension, tex.interpolation = name + "_tex", image, "CLIP", "Linear"
    k = t.nodes.new("ShaderNodeMath")  # 1 shows it, 0 hides it (the lip line, on a face that still draws its mouth)
    k.name, k.operation = name + "_k", "MULTIPLY"
    k.inputs[1].default_value = 1.0
    mix = t.nodes.new("ShaderNodeMix")
    mix.name, mix.data_type = name + "_mix", "RGBA"
    t.links.new(tex.outputs["Alpha"], k.inputs[0])
    t.links.new(k.outputs["Value"], mix.inputs["Factor"])
    t.links.new(before, mix.inputs["A"])
    t.links.new(tex.outputs["Color"], mix.inputs["B"])
    t.links.new(mix.outputs["Result"], target)
    return image
