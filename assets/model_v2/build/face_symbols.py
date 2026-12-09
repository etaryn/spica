# Makes each picture drawn over her face (blush, flush, paleness, tears) its own object, shown or hidden per face.
# Kyndred's player treats these as symbols: MMD-style meshes shown by a face rather than blended in, and VRM 1.0
# carries them as meshes a face makes visible. Skin pictures become a copy of her face's skin under the picture,
# lifted a fraction of a millimetre and carrying her face's keys so it moves with her; the water in her eyes
# becomes a copy of the water patch (accent_water), the shell her tears are already drawn on.
# Run after symbol_draw.py: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/face_symbols.py
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import face_expr2

TEX = Path(__file__).resolve().parent.parent.parent / "model" / "tex" / "face" / "set2"
SKIN_SLOT = 3
LIFT = 0.0002  # metres in front of her skin
REACH = 12  # picture pixels: a skin face is kept if it comes this close to the paint
SKIN = {  # symbol: (picture on her face's UVs, strength)
    "blush": ("s2_blush_uv.png", 1.0),
    "blush_light": ("s2_blush_light_uv.png", 1.0),
    "flush": ("s2_flush_uv.png", 1.0),
    "pale": ("s2_fright_uv.png", 0.5),
    "tears_cry": ("s2_cry_uv.png", 1.0),
}
WATER = {"tears_teary": ("accent_water", "teary_water.png"), "tears_weeping": ("accent_water_back", "weeping_water.png")}


def picture(name):
    image = bpy.data.images.load(str(TEX / name), check_existing=True)
    image.alpha_mode = "STRAIGHT"
    image.pack()
    return image


def material(name, image, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, tex, em, clear, mix, k = (t.nodes.new(n) for n in ("ShaderNodeOutputMaterial", "ShaderNodeTexImage", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath"))
    tex.image, tex.extension = image, "CLIP"
    k.operation, k.inputs[1].default_value = "MULTIPLY", strength
    t.links.new(tex.outputs["Color"], em.inputs["Color"])
    t.links.new(tex.outputs["Alpha"], k.inputs[0])
    t.links.new(k.outputs["Value"], mix.inputs["Fac"])
    t.links.new(clear.outputs["BSDF"], mix.inputs[1])
    t.links.new(em.outputs["Emission"], mix.inputs[2])
    t.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


def painted(image):
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    alpha = a.reshape(h, w, 4)[..., 3] > 0.01
    ys, xs = np.nonzero(alpha)
    grow = np.zeros_like(alpha)
    for dy in range(-REACH, REACH + 1, 3):  # a coarse dilation is enough: it only decides which faces to keep
        for dx in range(-REACH, REACH + 1, 3):
            grow[np.clip(ys + dy, 0, h - 1), np.clip(xs + dx, 0, w - 1)] = True
    return grow


def skin_symbol(name, file, strength):
    face = bpy.data.objects["Face"]
    image = picture(file)
    mask = painted(image)
    h, w = mask.shape
    ob = face.copy()
    ob.data = face.data.copy()
    ob.name = ob.data.name = name
    face.users_collection[0].objects.link(ob)
    b = bmesh.new()
    try:
        b.from_mesh(ob.data)
        uv = b.loops.layers.uv["UVMap"]

        def touches(f):
            pts = [l[uv].uv for l in f.loops] + [sum((l[uv].uv for l in f.loops), f.loops[0][uv].uv * 0) / len(f.loops)]
            return any(mask[min(h - 1, max(0, int(p.y * h))), min(w - 1, max(0, int(p.x * w)))] for p in pts)

        bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index != SKIN_SLOT or not touches(f)], context="FACES")
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
        for f in b.faces:
            f.material_index = 0
        b.to_mesh(ob.data)
    finally:
        b.free()
    me = ob.data
    n = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", n)
    lift = n * LIFT
    for key in me.shape_keys.key_blocks:
        co = np.empty(len(me.vertices) * 3)
        key.data.foreach_get("co", co)
        key.data.foreach_set("co", co + lift)
    me.materials.clear()
    me.materials.append(material(name, image, strength))
    ob.hide_render = True
    print("SYMBOL", name, len(me.polygons), "faces")


def water_symbol(name, source, file):
    src = bpy.data.objects[source]
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = ob.data.name = name
    src.users_collection[0].objects.link(ob)
    ob.data.materials.clear()
    ob.data.materials.append(material(name, picture(file), 1.0))
    ob.hide_render = True
    print("SYMBOL", name, len(ob.data.polygons), "faces")


def main():
    for name in list(SKIN) + list(WATER):
        old = bpy.data.objects.get(name)
        if old is not None:
            bpy.data.meshes.remove(old.data)
    for name, (file, strength) in SKIN.items():
        skin_symbol(name, file, strength)
    for name, (source, file) in WATER.items():
        water_symbol(name, source, file)
    face_expr2.use("rest")
    bpy.ops.wm.save_mainfile()


if __name__ == "__main__":
    main()
