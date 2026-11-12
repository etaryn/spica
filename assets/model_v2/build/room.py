# Builds her bedroom as the set for room reels and saves spica-room.blend; her own files are not touched.
# Args after --: [still <abs out.png>]. Run in an empty session: blender -b --factory-startup -P room.py -- ...
# Layout, colours and approval: docs/orbit/o1-room-reel-spec.md. Room space: x across, y from the open front (0) to the back wall (DEPTH), z up, floor at GROUND.
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mt
import palette as pal

OUT = Path(__file__).resolve().parent.parent / "spica-room.blend"
GROUND = -0.0316  # her soles (sprites.GROUND): the floor's top
WIDTH, DEPTH, HEIGHT = 3.0, 3.6, 2.6  # metres; narrower than the spec's "about 3.6" because the vertical frame sees little of the side walls
LINE = 0.004  # outline width: hers is 1.8 mm, and the room stands further from the camera
SPOT, YAW = (0.55, 1.3), -135  # where she stands, and her turn from facing the camera: toward the hologram on her left, her left side to the camera
CAMERA = {"at": (0.0, -1.8, 1.25), "pitch": -4.0, "angle": 56.0}  # degrees; angle is the frame's height
HOLOGRAM = {"centre": (-0.45, DEPTH - 0.3, GROUND + 1.48), "size": (1.1, 1.96), "opacity": 0.92, "light": 30.0}
CLEAR = {"spot": (0.1, 0.85, 1.0, 1.75), "lane": (-1.4, 0.9, 1.0, 1.7)}  # floor kept free (x0, y0, x1, y1): where she stands, and room to run
COLOURS = {  # base and shade, sRGB hex; the room's own, as hers are in palette.py. Sage walls: Ethan's pick (Nov 12) over cream, which her cream hoodie sat on
    "wall": ("C9D3B6", "AEB999"), "floor": ("C9A27A", "AE875F"), "wood": ("D8B48A", "C29A6E"), "frame": ("F7F3EA", "DDD6C8"),
    "sheet": ("F4F1EA", "D8D3C8"), "blanket": ("A9B8E6", "8796C8"), "cushion": ("B9A8F0", "9886D6"), "curtain": ("C9D6F0", "A8B8DC"),
    "leaf": ("7FAF7A", "5E8F5A"), "pot": ("D9876A", "B86A50"), "scope": ("E9ECF7", "C9CFE4"), "brass": ("E8B84C", "B88E32"),
    "poster": ("1A2466", "141C52"), "wire": ("4A4A44", "33332E"),
    "book0": ("6C7FD8", "5566B8"), "book1": ("A99CFF", "8C7CE0"), "book2": ("E4E8F5", "BAC4E0"), "book3": ("4A5BB0", "3A4890"), "book4": ("D7A6C9", "B886A9"),
}
GLOW = {"sky": ("D6ECFF", 1.0), "bulb": ("FFE7B0", 1.5), "sticker": ("E8F0B0", 0.5), "edge": ("36DCF6", 2.0)}  # colour, strength: dimmer than her own glows
SUN = {"rotation": (33, 0, 158), "energy": 3.0, "colour": "FFF1DD"}  # from the window, behind and to the right
WORLD = (0.84, 0.80, 0.76)  # warm ambient, as bright as her sprites'


def material(key):
    m = bpy.data.materials.get("room_" + key)
    if m:
        return m
    if key in GLOW:
        colour, strength = GLOW[key]
        m = bpy.data.materials.new("room_" + key)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        e, o = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
        e.inputs["Color"].default_value, e.inputs["Strength"].default_value = pal.linear(colour), strength
        t.links.new(e.outputs[0], o.inputs[0])
        return m
    m = mt.toon("room_" + key, *COLOURS[key])
    return m


def line():
    return bpy.data.materials.get("room_line") or mt.outline_material("room_line", pal.OUTLINE)


def add(name, bm, key, piece, solid=False, outline=True, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections["room"].objects.link(ob)
    ob.parent = bpy.data.objects["room_root"]
    me.materials.append(material(key))
    if bevel:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 2
    if outline and key not in GLOW:
        mt.add_outline(ob, line(), LINE)
    if piece:
        ob["piece"] = piece
    if solid:
        ob["solid"] = True
    return ob


def box(name, size, centre, key, piece, solid=False, outline=True, bevel=0.008, turn=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Diagonal((*size, 1)), verts=bm.verts)
    return add(name, bm, key, piece, solid, outline, bevel if min(size) > 2 * bevel else 0.0)


def rod(name, a, b, radius, key, piece, solid=False, radius2=None):
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=radius, radius2=radius if radius2 is None else radius2, depth=(b - a).length)
    turn = Vector((0, 0, 1)).rotation_difference(b - a).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ turn, verts=bm.verts)
    return add(name, bm, key, piece, solid)


def ball(name, centre, radius, key, piece, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=radius)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    return add(name, bm, key, piece)


def star(name, centre, radius, normal, key, piece):
    """A flat five-pointed star lying on a surface: normal 'z' for the ceiling (facing down), 'y' for the back wall (facing the camera)."""
    bm = bmesh.new()
    pts = [(radius * (1 if k % 2 == 0 else 0.45) * math.sin(math.pi * k / 5), radius * (1 if k % 2 == 0 else 0.45) * math.cos(math.pi * k / 5)) for k in range(10)]
    vs = [bm.verts.new((x, y, 0) if normal == "z" else (x, 0, y)) for x, y in pts]
    bm.faces.new(vs)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre), verts=bm.verts)
    return add(name, bm, key, piece, outline=False)


def curtain(name, x, top, width=0.32, drop=1.35):
    """A hanging curtain: a sheet folded in soft waves."""
    bm = bmesh.new()
    cols, rows = 13, 2
    grid = [[bm.verts.new((x - width / 2 + width * i / (cols - 1), DEPTH - 0.09 + 0.03 * math.sin(math.pi * i / 2), top - drop * j / (rows - 1))) for i in range(cols)] for j in range(rows)]
    for j in range(rows - 1):
        for i in range(cols - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    ob = add(name, bm, "curtain", "curtains")
    mod = ob.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = 0.012
    ob.modifiers.move(len(ob.modifiers) - 1, 0)  # under the outline
    return ob


def plant(name, at, height, piece, pot=0.12):
    x, y, z = at
    rod(name + "_pot", (x, y, z), (x, y, z + pot * 1.6), pot, "pot", piece, solid=z <= GROUND + 0.01, radius2=pot * 1.25)
    for k in range(6):
        a = math.tau * k / 6 + 0.4
        lean = 0.35 * pot * (1 + k % 2)
        ball("%s_leaf%d" % (name, k), (x + lean * math.cos(a), y + lean * math.sin(a), z + pot * 1.6 + height * (0.35 + 0.1 * (k % 3))), height * 0.22, "leaf", piece, scale=(0.7, 0.7, 1.4))


def shell():
    box("floor", (WIDTH, DEPTH, 0.04), (0, DEPTH / 2, GROUND - 0.02), "floor", None, outline=False, bevel=0)
    box("ceiling", (WIDTH, DEPTH, 0.04), (0, DEPTH / 2, GROUND + HEIGHT + 0.02), "wall", None, outline=False, bevel=0)
    box("wall_back", (WIDTH, 0.04, HEIGHT), (0, DEPTH + 0.02, GROUND + HEIGHT / 2), "wall", None, outline=False, bevel=0)
    for side in (-1, 1):
        box("wall_%s" % ("left" if side < 0 else "right"), (0.04, DEPTH, HEIGHT), (side * (WIDTH / 2 + 0.02), DEPTH / 2, GROUND + HEIGHT / 2), "wall", None, outline=False, bevel=0)


def window():
    cx, cz, w, h = 1.0, GROUND + 1.45, 0.66, 1.06
    box("window_sky", (w - 0.04, 0.01, h - 0.04), (cx, DEPTH - 0.006, cz), "sky", "window", outline=False, bevel=0)
    for name, size, at in (("top", (w, 0.05, 0.04), (cx, DEPTH - 0.025, cz + h / 2)), ("bottom", (w, 0.05, 0.04), (cx, DEPTH - 0.025, cz - h / 2)),
                           ("left", (0.04, 0.05, h), (cx - w / 2, DEPTH - 0.025, cz)), ("right", (0.04, 0.05, h), (cx + w / 2, DEPTH - 0.025, cz)),
                           ("cross", (w, 0.03, 0.025), (cx, DEPTH - 0.02, cz)), ("mullion", (0.025, 0.03, h), (cx, DEPTH - 0.02, cz))):
        box("window_" + name, size, at, "frame", "window")
    box("window_sill", (w + 0.14, 0.14, 0.035), (cx, DEPTH - 0.07, cz - h / 2 - 0.02), "frame", "window")
    curtain("curtain_left", cx - w / 2 - 0.1, cz + h / 2 + 0.12)
    curtain("curtain_right", cx + w / 2 + 0.065, cz + h / 2 + 0.12, width=0.18)
    plant("sill_plant", (cx + 0.18, DEPTH - 0.08, cz - h / 2), 0.16, "plants", pot=0.045)


def poster():
    cx, cz = 0.25, GROUND + 1.6
    box("poster", (0.26, 0.01, 0.4), (cx, DEPTH - 0.006, cz), "poster", "poster", bevel=0)
    dots = ((-0.08, 0.13), (-0.02, 0.09), (0.05, 0.12), (0.08, 0.03), (-0.07, -0.02), (0.0, -0.07), (0.07, -0.12), (-0.08, -0.14))
    for k, (dx, dz) in enumerate(dots):
        star("poster_star%d" % k, (cx + dx, DEPTH - 0.012, cz + dz), 0.012 + 0.006 * (k % 2), "y", "brass", "poster")
    for k, (a, b) in enumerate(((0, 1), (1, 2), (2, 3), (4, 5), (5, 6))):
        rod("poster_line%d" % k, (cx + dots[a][0], DEPTH - 0.012, cz + dots[a][1]), (cx + dots[b][0], DEPTH - 0.012, cz + dots[b][1]), 0.0015, "brass", "poster")


def telescope():
    foot, apex = Vector((0.25, 2.65, GROUND)), Vector((0.25, 2.65, GROUND + 0.95))  # in front of the poster, clear of the bed and the hologram
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        rod("scope_leg%d" % k, foot + Vector((0.22 * math.cos(a), 0.22 * math.sin(a), 0.012)), apex,  # lifted by its radius: a slanted rod's end cap dips below its end point
            0.012, "wood", "telescope", solid=True)
    tube = rod("scope_tube", apex + Vector((-0.2, -0.1, -0.08)), apex + Vector((0.25, 0.12, 0.24)), 0.045, "scope", "telescope", radius2=0.055)
    rod("scope_ring", apex + Vector((0.23, 0.11, 0.225)), apex + Vector((0.27, 0.13, 0.255)), 0.058, "brass", "telescope")
    return tube


def bed():
    x0, x1, y0 = 0.5, WIDTH / 2, 1.85
    cx, cy, length = (x0 + x1) / 2, (y0 + DEPTH) / 2, DEPTH - y0
    box("bed_frame", (x1 - x0, length, 0.3), (cx, cy, GROUND + 0.15), "wood", "bed", solid=True)
    box("bed_head", (x1 - x0, 0.05, 0.9), (cx, DEPTH - 0.03, GROUND + 0.45), "wood", "bed", solid=True)
    box("bed_mattress", (x1 - x0 - 0.04, length - 0.08, 0.18), (cx, cy, GROUND + 0.39), "sheet", "bed", solid=True, bevel=0.03)
    box("bed_blanket", (x1 - x0 - 0.01, length * 0.62, 0.06), (cx, y0 + length * 0.31, GROUND + 0.5), "blanket", "bed", bevel=0.025)
    box("bed_pillow", (0.6, 0.32, 0.12), (cx, DEPTH - 0.26, GROUND + 0.54), "sheet", "bed", bevel=0.05)
    box("bed_cushion1", (0.34, 0.12, 0.32), (cx - 0.2, DEPTH - 0.48, GROUND + 0.62), "cushion", "bed", bevel=0.04, turn=10)
    box("bed_cushion2", (0.3, 0.12, 0.28), (cx + 0.2, DEPTH - 0.46, GROUND + 0.6), "blanket", "bed", bevel=0.04, turn=-8)
    plant("bed_plant", (1.22, 1.5, GROUND), 0.55, "plants")


def desk():
    x, y = -1.2, 2.7
    box("desk_top", (0.6, 1.0, 0.04), (x, y, GROUND + 0.74), "wood", "desk", solid=True)
    for dx in (-0.26, 0.26):
        for dy in (-0.46, 0.46):
            rod("desk_leg", (x + dx, y + dy, GROUND), (x + dx, y + dy, GROUND + 0.72), 0.02, "wood", "desk", solid=True)
    cx = -0.72
    box("chair_seat", (0.42, 0.42, 0.04), (cx, y, GROUND + 0.45), "wood", "chair", solid=True)
    box("chair_back", (0.04, 0.42, 0.42), (cx + 0.19, y, GROUND + 0.68), "wood", "chair", solid=True)
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            rod("chair_leg", (cx + dx, y + dy, GROUND), (cx + dx, y + dy, GROUND + 0.43), 0.015, "wood", "chair", solid=True)


def shelves():
    x0, x1, depth, top = -WIDTH / 2, -1.0, 0.3, GROUND + 1.9
    cx, cy = (x0 + x1) / 2, DEPTH - depth / 2
    for side in (x0 + 0.015, x1 - 0.015):
        box("shelf_side", (0.03, depth, 1.9), (side, cy, GROUND + 0.95), "wood", "shelves", solid=True)
    rng = np.random.default_rng(7)
    for k, z in enumerate(np.linspace(GROUND + 0.02, top - 0.02, 5)):
        box("shelf_board", (x1 - x0, depth, 0.025), (cx, cy, z), "wood", "shelves", solid=True)
        if k == 4:
            break
        x = x0 + 0.05
        while x < x1 - 0.12:
            w, h = rng.uniform(0.025, 0.045), rng.uniform(0.18, 0.27)
            box("book", (w, 0.2, h), (x + w / 2, cy, z + 0.0125 + h / 2), "book%d" % rng.integers(5), "shelves", bevel=0.004)
            x += w + 0.004
        if k == 2:
            ball("shelf_globe", (x1 - 0.08, cy, z + 0.07), 0.055, "brass", "shelves")


def lights():
    pts = []
    for k in range(25):
        t = k / 24
        pts.append(Vector((-WIDTH / 2 + 0.05 + (WIDTH - 0.1) * t, DEPTH - 0.04, GROUND + HEIGHT - 0.12 - 0.13 * abs(math.sin(3 * math.pi * t)))))
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        rod("lights_wire%d" % k, a, b, 0.003, "wire", "lights")
    for k, p in enumerate(pts):
        ball("lights_bulb%d" % k, p - Vector((0, 0, 0.02)), 0.017, "bulb", "lights")


def stickers():
    for k, (x, y) in enumerate(((-0.9, 1.2), (-0.4, 2.0), (0.2, 1.5), (0.7, 2.4), (-1.1, 2.9), (1.0, 1.0), (0.0, 3.0), (-0.2, 0.6))):
        star("sticker_ceiling%d" % k, (x, y, GROUND + HEIGHT - 0.002), 0.04 + 0.02 * (k % 3), "z", "sticker", "stickers")
    for k, (x, z) in enumerate(((-1.3, 2.25), (-1.15, 2.1), (-0.95, 2.3))):
        star("sticker_wall%d" % k, (x, DEPTH - 0.003, GROUND + z), 0.035, "y", "sticker", "stickers")


def rounded_mask(w, h, radius, ring=0.0):
    """Alpha of a rounded rectangle, or of a soft glowing ring round one when ring > 0; numpy, top row first."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    qx, qy = np.abs(x - w / 2) - (w / 2 - radius), np.abs(y - h / 2) - (h / 2 - radius)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - radius  # signed distance, negative inside
    if ring:
        return np.clip(1 - np.abs(d) / ring, 0, 1) ** 2
    return np.clip(0.5 - d, 0, 1)


def image(name, alpha, colour):
    h, w = alpha.shape
    px = np.empty((h, w, 4), np.float32)
    px[:, :, :3], px[:, :, 3] = colour, alpha
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.pixels.foreach_set(px[::-1].ravel())
    im.pack()
    return im


def plane(name, size, centre, piece):
    bm = bmesh.new()
    w, h = size
    vs = [bm.verts.new((centre[0] + x * w / 2, centre[1], centre[2] + z * h / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    face = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, co in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = co
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections["room"].objects.link(ob)
    ob.parent = bpy.data.objects["room_root"]
    ob["piece"] = piece
    return ob


def hologram_material(name, picture, mask, opacity, strength):
    """Emission from a picture, cut to a mask's alpha and see-through by opacity."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"  # smooth see-through; the default dithering renders as noise
    t = m.node_tree
    t.nodes.clear()
    feed, cut = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeTexImage")
    feed.name, feed.image, cut.image = "feed", picture, mask
    emit, clear, mix, times, out = (t.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath", "ShaderNodeOutputMaterial"))
    emit.inputs["Strength"].default_value = strength
    times.operation, times.inputs[1].default_value = "MULTIPLY", opacity
    t.links.new(feed.outputs["Color"], emit.inputs["Color"])
    t.links.new(cut.outputs["Alpha"], times.inputs[0])
    t.links.new(times.outputs[0], mix.inputs[0])
    t.links.new(clear.outputs[0], mix.inputs[1])
    t.links.new(emit.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    return m


def hologram():
    """The floating panel: the feed's picture (a still until a reel's panel pass gives it frames), its rounded corners, a cyan glowing edge, and the cyan light it throws."""
    w, h = HOLOGRAM["size"]
    c = Vector(HOLOGRAM["centre"])
    still = image("holo_still", np.ones((128, 72)), (0.05, 0.08, 0.2))
    screen = plane("holo_screen", (w, h), c, "hologram")
    screen.data.materials.append(hologram_material("hologram", still, image("holo_mask", rounded_mask(360, 640, 26), (1, 1, 1)), HOLOGRAM["opacity"], 1.0))
    glow = plane("holo_glow", (w * 1.08, h * 1.045), c + Vector((0, 0.02, 0)), "hologram")
    ring = image("holo_ring", rounded_mask(396, 680, 44, ring=14), pal.linear(GLOW["edge"][0])[:3])
    glow.data.materials.append(hologram_material("holo_edge", ring, ring, 1.0, GLOW["edge"][1]))
    light = bpy.data.objects.new("holo_light", bpy.data.lights.new("holo_light", "AREA"))
    light.data.shape, light.data.size, light.data.size_y = "RECTANGLE", w, h
    light.data.color, light.data.energy = pal.linear(GLOW["edge"][0])[:3], HOLOGRAM["light"]
    light.location, light.rotation_euler = c - Vector((0, 0.05, 0)), (math.radians(-90), 0, 0)  # an area light shines down -Z; this turns it to -Y, toward her and the camera
    bpy.data.collections["room"].objects.link(light)
    light.parent = bpy.data.objects["room_root"]


def camera_and_light():
    cam = bpy.data.objects.new("room_cam", bpy.data.cameras.new("room_cam"))
    cam.data.sensor_fit, cam.data.angle_y, cam.data.clip_end = "VERTICAL", math.radians(CAMERA["angle"]), 30
    cam.location, cam.rotation_euler = CAMERA["at"], (math.radians(90 + CAMERA["pitch"]), 0, 0)  # looks along +Y, tipped down by pitch
    sun = bpy.data.objects.new("room_sun", bpy.data.lights.new("room_sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = SUN["energy"], 0.03, pal.linear(SUN["colour"])[:3]
    sun.rotation_euler = tuple(math.radians(a) for a in SUN["rotation"])
    for ob in (cam, sun):
        bpy.data.collections["room"].objects.link(ob)
        ob.parent = bpy.data.objects["room_root"]
    world = bpy.data.worlds.new("room")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*WORLD, 1)
    world.use_fake_user = True
    return cam, world


def build():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    scene = bpy.context.scene
    coll = bpy.data.collections.new("room")
    scene.collection.children.link(coll)
    root = bpy.data.objects.new("room_root", None)
    coll.objects.link(root)
    shell()
    window()
    poster()
    telescope()
    bed()
    desk()
    shelves()
    lights()
    stickers()
    hologram()
    cam, world = camera_and_light()
    scene.camera, scene.world = cam, world
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    return scene


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    scene = build()
    if args[:1] == ["still"]:
        out = Path(args[1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.unlink(missing_ok=True)
        scene.render.resolution_percentage = 50
        scene.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)
    print("ROOM built", OUT)


if __name__ == "__main__":
    main()
