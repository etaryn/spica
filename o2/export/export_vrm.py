# Turns her Blender model into a VRM 1.0 for the O2 player, with her look baked into textures and her resting pose written beside it.
# blender -b assets/model_v2/spica-v2.blend -P o2/export/export_vrm.py -- <out dir>
# Writes <out>/spica.vrm, <out>/tex/*.png (lit, shadow and lining colours of each procedural material), <out>/look.json (how the player
# shades each material) and <out>/pose.json (her arms-down pose and resting shape keys). Nothing is saved back into the .blend.
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
(OUT / "tex").mkdir(parents=True, exist_ok=True)
BUILD = Path(bpy.data.filepath).parent / "build"
sys.path.insert(0, str(BUILD))
import clips  # noqa: E402
import face_parts  # noqa: E402
import face_recipes  # noqa: E402
import rig_poses  # noqa: E402

ARM = bpy.data.objects["Armature"]
SYMBOLS = sorted(face_parts.SYMBOLS)  # blush and the symbols over her eyes: meshes the player shows per face (face.json)
# Meshes that carry her face's keys (face_expr2.FOLLOWERS and the skin symbols, which are copies of her face).
FACE_MESHES = ("Face", "face_outline", "accent_tattoo") + tuple(s for s in SYMBOLS if bpy.data.objects[s].data.shape_keys)
DROP = ("eye_patch",)  # the patch the eye symbols are copied from
MOUTH = "N00_000_00_FaceMouth_00_FACE"  # the inside of her sculpted mouth (teeth, tongue): every face uses it
BIG = {"hoodie": 2048, "top": 2048, "skirt": 2048, "parka": 2048, "denim": 2048, "hair_bob": 4096, "hair_ponytail": 2048, "Face": 2048}  # the bob at 4096: its strand detail was judged and approved at this size (2048 is about 0.6 mm a pixel there)
SIZE = 1024
# The hoodie's crease shading reads a per-point "fold" depth that is speckled point to point (blotches, not folds): averaged
# with its neighbours this many times before baking, the valleys stay and the speckle goes.
FOLD_SMOOTH = 40

# The VRM presets as key -> percent: blinks from her VRoid face keys, vowels and the five emotions from her recipes.
# look_* turn her eyes through her own Gaze keys (20 degrees at 100): her eye bones sit on the iris, so a bone turn
# would barely move it.
GAZE_DEGREES = 20
PRESETS = {
    "lookLeft": {"Gaze_L": 100}, "lookRight": {"Gaze_R": 100}, "lookUp": {"Gaze_Up": 100}, "lookDown": {"Gaze_Down": 100},
    **face_recipes.VISEMES,
    "blink": {"Fcl_EYE_Close": 100}, "blink_left": {"Fcl_EYE_Close_L": 100}, "blink_right": {"Fcl_EYE_Close_R": 100},
    **{name: {**r["upper"], **r["mouth"]} for name, r in face_recipes.PRESETS.items()},
}
VOWELS = ["aa", "ih", "ou", "ee", "oh"]


def scaled_key(key, percent):
    """A VRM bind weighs a key 0-1, so a key a face uses beyond that is baked at its strength: basis + (key - basis) x percent."""
    name = f"{key}@{percent}"
    for mesh in FACE_MESHES:
        blocks = bpy.data.objects[mesh].data.shape_keys.key_blocks
        if key not in blocks or name in blocks:
            continue
        n = len(blocks[0].data) * 3
        basis, shape = np.empty(n, np.float32), np.empty(n, np.float32)
        blocks[0].data.foreach_get("co", basis)
        blocks[key].data.foreach_get("co", shape)
        new = bpy.data.objects[mesh].shape_key_add(name=name, from_mix=False)
        new.data.foreach_set("co", basis + (shape - basis) * percent / 100)
    return name


def binds(keys):
    """(key, weight) pairs for a face's keys, every weight within 0-1."""
    out = []
    for key, percent in keys.items():
        if percent:
            out.append((key, percent / 100) if 0 < percent <= 100 else (scaled_key(key, percent), 1.0))
    return out


def bind(expr, keys):
    expr.morph_target_binds.clear()
    for key, weight in keys:
        for mesh in FACE_MESHES:
            if key in bpy.data.objects[mesh].data.shape_keys.key_blocks:
                b = expr.morph_target_binds.add()
                b.node.mesh_object_name = mesh
                b.index = key
                b.weight = weight
    expr.is_binary = False


def nodes_of(mat, kind):
    return [n for n in mat.node_tree.nodes if n.type == kind]


def threshold(mat):
    """Where her light is cut into lit and shadow: the step fed by the lighting, as Blender measures light."""
    for n in mat.node_tree.nodes:
        if n.type == "VALTORGB":
            e = n.color_ramp.elements
            return (e[0].position + e[-1].position) / 2, (e[-1].position - e[0].position) / 2
        lights = n.type == "MAP_RANGE" and n.inputs["Value"].links and n.inputs["Value"].links[0].from_node.type == "RGBTOBW"
        if lights and n.clamp:  # other steps (hair's under-layer and ring) read attributes, not the light
            lo, hi = n.inputs["From Min"].default_value, n.inputs["From Max"].default_value
            return (lo + hi) / 2, (hi - lo) / 2
    return None


def emission_colour(mat):
    e = nodes_of(mat, "EMISSION")
    return list(e[0].inputs[0].default_value[:3]) if e else [1, 1, 1]


def classify(mat):
    kinds = {n.type for n in mat.node_tree.nodes}
    if "SHADERTORGB" in kinds:
        return "toon"
    if "TEX_IMAGE" in kinds:
        return "texture"
    return "flat"


def bake_uvs(ob):
    """Meshes with no image texture on their own UVs get a fresh UV layout to bake into (Body's VRoid UVs are mostly
    unused). UV layers a material reads by name (her hair's "sample", for its strand detail) stay for the bake."""
    named = {n.uv_map for m in ob.data.materials if m for n in m.node_tree.nodes if n.type == "UVMAP" and n.uv_map}

    def on_own_uvs(m):
        images = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
        return any(not (n.inputs["Vector"].is_linked and n.inputs["Vector"].links[0].from_node.type == "UVMAP") for n in images)

    if any(m and on_own_uvs(m) for m in ob.data.materials):
        return
    for layer in [layer for layer in ob.data.uv_layers if layer.name not in named]:
        ob.data.uv_layers.remove(layer)
    fresh = ob.data.uv_layers.new(name="UVMap")
    ob.data.uv_layers.active = fresh
    fresh.active_render = True
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")


def smooth_fold(ob, passes=FOLD_SMOOTH):
    a = ob.data.attributes.get("fold")
    if not a or a.domain != "POINT":
        return
    v = np.empty(len(a.data), np.float32)
    a.data.foreach_get("value", v)
    e = np.empty(len(ob.data.edges) * 2, np.int32)
    ob.data.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    deg = np.maximum(np.bincount(e.ravel(), minlength=len(v)), 1).astype(np.float32)
    for _ in range(passes):
        total = np.zeros_like(v)
        np.add.at(total, e[:, 0], v[e[:, 1]])
        np.add.at(total, e[:, 1], v[e[:, 0]])
        v = 0.5 * v + 0.5 * total / deg
    a.data.foreach_set("value", v)


def four_weights(ob, rounds=2):
    """glTF keeps 4 bone influences a vertex. Subdivision blends neighbours to 5-7 on the hoodie, and cutting the extras
    unevenly zigzags her sleeves where they meet her sides: smooth over edges, keep the top 4, renormalise."""
    bones = {b.name for b in ARM.data.bones}
    groups = [g for g in ob.vertex_groups if g.name in bones]
    if not groups or not any(m.type == "ARMATURE" for m in ob.modifiers):
        return
    col = {g.index: i for i, g in enumerate(groups)}
    me = ob.data
    w = np.zeros((len(me.vertices), len(groups)), np.float32)
    for v in me.vertices:
        for g in v.groups:
            if g.group in col:
                w[v.index, col[g.group]] = g.weight
    if (w > 1e-4).sum(axis=1).max() <= 4:
        return
    edges = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", edges)
    a, b = edges[0::2], edges[1::2]
    count = np.bincount(np.concatenate([a, b]), minlength=len(w)).astype(np.float32)[:, None]
    for _ in range(rounds):
        total = np.zeros_like(w)
        np.add.at(total, a, w[b])
        np.add.at(total, b, w[a])
        w = 0.5 * w + 0.5 * np.where(count > 0, total / np.maximum(count, 1), w)
    cut = np.argsort(w, axis=1)[:, :-4]  # all but the 4 strongest
    np.put_along_axis(w, cut, 0.0, axis=1)
    w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-8)
    every = list(range(len(w)))
    for g, i in ((g, col[g.index]) for g in groups):
        g.remove(every)
        for v in np.nonzero(w[:, i] > 1e-4)[0]:
            g.add([int(v)], float(w[v, i]), "REPLACE")
    print("weights capped at 4", ob.name)


def apply_with_keys(ob):
    """Applies subdivision and outline modifiers with every shape key carried through them (the exporter moves the base cage's
    deltas onto the subdivided mesh, which zigzags her arms-down sleeves), then caps the bone weights at 4."""
    mods = [m for m in ob.modifiers if m.type != "ARMATURE"]
    if not mods:
        four_weights(ob)
        return
    if not ob.data.shape_keys:
        arm_mods = [m for m in ob.modifiers if m.type == "ARMATURE"]
        for m in arm_mods:
            m.show_viewport = False
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        base = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        for m in mods:
            ob.modifiers.remove(m)
        old = ob.data
        ob.data = base
        bpy.data.meshes.remove(old)
        for m in arm_mods:
            m.show_viewport = True
        four_weights(ob)
        print("applied", ob.name, len(base.vertices), "verts")
        return
    arm_mods = [m for m in ob.modifiers if m.type == "ARMATURE"]
    for m in arm_mods:
        m.show_viewport = False
    keys = ob.data.shape_keys.key_blocks
    saved = {k.name: k.value for k in keys}
    for k in keys[1:]:
        k.value = 0.0

    def evaluated():
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        return co

    dg = bpy.context.evaluated_depsgraph_get()
    base = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    shapes = {}
    for k in keys[1:]:
        k.value = 1.0
        shapes[k.name] = evaluated()
        k.value = 0.0
    ob.shape_key_clear()
    for m in mods:
        ob.modifiers.remove(m)
    old = ob.data
    ob.data = base
    bpy.data.meshes.remove(old)
    ob.shape_key_add(name="Basis")
    for name, co in shapes.items():
        assert len(co) == len(base.vertices) * 3, (ob.name, name)
        ob.shape_key_add(name=name).data.foreach_set("co", co)
    for name, value in saved.items():
        if name in ob.data.shape_keys.key_blocks:
            ob.data.shape_keys.key_blocks[name].value = value
    for m in arm_mods:
        m.show_viewport = True
    four_weights(ob)
    print("applied with keys", ob.name, len(base.vertices), "verts", len(shapes), "keys")


def correct_arms_down(ob):
    """Rewrites the arms_down key so plain skinning of the exported mesh lands every vertex where Blender draws it.
    Blender bends the cage, then subdivides (smoothing the crumple under her arms); an engine bends the subdivided mesh."""
    me = ob.data
    target = POSED[ob.name]
    assert len(target) == len(me.vertices), (ob.name, len(target), len(me.vertices))
    names = {g.index: g.name for g in ob.vertex_groups if g.name in SKIN}
    m = np.zeros((len(me.vertices), 4, 4))
    total = np.zeros(len(me.vertices))
    for v in me.vertices:
        for g in v.groups:
            if g.group in names and g.weight > 0:
                m[v.index] += g.weight * SKIN[names[g.group]]
                total[v.index] += g.weight
    bare = total == 0
    m[bare] = np.eye(4)
    total[bare] = 1
    m /= total[:, None, None]  # Blender and glTF both normalise the weights
    homog = np.concatenate([target, np.ones((len(target), 1))], axis=1)
    rest = np.einsum("nij,nj->ni", np.linalg.inv(m), homog)[:, :3]
    key = me.shape_keys.key_blocks["arms_down"]
    before = np.empty(len(me.vertices) * 3, np.float32)
    key.data.foreach_get("co", before)
    key.data.foreach_set("co", rest.astype(np.float32).ravel())
    print("arms_down corrected", ob.name, "largest change %.4f m" % np.abs(rest - before.reshape(-1, 3)).max())


def own_materials(ob):
    """Each mesh gets its own copy of a shared toon material, since each bakes into its own UV layout."""
    for slot in ob.material_slots:
        m = slot.material
        if m and classify(m) == "toon" and m.users > 1:
            slot.material = m.copy()
            slot.material.name = f"{ob.name}__{m.name}"


def force(mat, light, back):
    """Replaces the lighting with a constant (lit or shadow) and the back-face test with one side, for baking."""
    t = mat.node_tree
    for n in list(t.nodes):
        if n.get("o2_force"):
            t.nodes.remove(n)
    for src_type, socket, value in (("SHADERTORGB", "Color", light), ("NEW_GEOMETRY", "Backfacing", back)):
        for n in nodes_of(mat, src_type):
            out = n.outputs[socket]
            targets = [l.to_socket for l in out.links]
            if not targets:
                continue
            v = t.nodes.new("ShaderNodeValue")
            v["o2_force"] = True
            v.outputs[0].default_value = value
            for s in targets:
                t.links.new(v.outputs[0], s)


def bake(ob, mat, pass_name, size, data=False):
    w, h = size if isinstance(size, tuple) else (size, size)
    img = bpy.data.images.new(f"{mat.name}_{pass_name}", w, h, alpha=True)
    if data:
        img.colorspace_settings.name = "Non-Color"
    t = mat.node_tree
    node = t.nodes.new("ShaderNodeTexImage")
    node["o2_force"] = True
    node.image = img
    t.nodes.active = node
    # Other materials on the mesh bake into a scrap image, so only this material lands in img.
    for slot in ob.material_slots:
        other = slot.material
        if other and other != mat:
            n = other.node_tree.nodes.new("ShaderNodeTexImage")
            n["o2_scrap"] = True
            n.image = SCRAP
            other.node_tree.nodes.active = n
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="EMIT", margin=4, use_clear=True)
    for slot in ob.material_slots:
        other = slot.material
        if other and other != mat:
            for n in [n for n in other.node_tree.nodes if n.get("o2_scrap")]:
                other.node_tree.nodes.remove(n)
    for n in [n for n in t.nodes if n.get("o2_force") and n.type == "TEX_IMAGE"]:
        t.nodes.remove(n)
    path = OUT / "tex" / f"{img.name}.png"
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    return img, path.name


def bake_alpha(ob, mat, size):
    """Bakes the material's opacity (its transparent mix factor) as a grey picture."""
    t = mat.node_tree
    out = nodes_of(mat, "OUTPUT_MATERIAL")[0]
    surf = out.inputs[0].links[0].from_node
    e = t.nodes.new("ShaderNodeEmission")
    e["o2_force"] = True
    if surf.type == "MIX_SHADER":
        fac = surf.inputs[0]
        clear_first = surf.inputs[1].is_linked and surf.inputs[1].links[0].from_node.type == "BSDF_TRANSPARENT"
        src = fac.links[0].from_socket if fac.is_linked else None
        if src is not None and clear_first:
            t.links.new(src, e.inputs[0])
        else:
            inv = t.nodes.new("ShaderNodeMath")
            inv["o2_force"] = True
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            if src is not None:
                t.links.new(src, inv.inputs[1])
            else:
                inv.inputs[1].default_value = fac.default_value
            if clear_first:
                e.inputs[0].default_value = (fac.default_value,) * 3 + (1,)
            else:
                t.links.new(inv.outputs[0], e.inputs[0])
    else:
        e.inputs[0].default_value = (1, 1, 1, 1)
    t.links.new(e.outputs[0], out.inputs[0])
    result = bake(ob, mat, "alpha", size, data=True)
    t.links.new(surf.outputs[0], out.inputs[0])
    for n in [n for n in t.nodes if n.get("o2_force")]:
        t.nodes.remove(n)
    return result


def with_alpha(img, alpha):
    """Writes a baked opacity picture into img's alpha channel and saves it. The emission bake of a see-through
    material comes out premultiplied (its colour times its opacity), which darkens every soft edge once the player
    blends it again, so the colour is divided back out, in linear light."""
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    a = np.empty(len(alpha.pixels), np.float32)
    alpha.pixels.foreach_get(a)
    op = a[0::4]
    rgb = px.reshape(-1, 4)[:, :3]
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    lin = np.where(op[:, None] > 1 / 255, np.clip(lin / np.maximum(op[:, None], 1e-6), 0, 1), lin)
    px.reshape(-1, 4)[:, :3] = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    px[3::4] = op
    img.pixels.foreach_set(px)
    img.save()


def glow(mat):
    """See-through flat light: its opacity, and whether it fades toward the edge of a sphere (|N.V| squared)."""
    t = mat.node_tree
    if not nodes_of(mat, "BSDF_TRANSPARENT") or not nodes_of(mat, "EMISSION"):
        return {}
    if nodes_of(mat, "LAYER_WEIGHT"):
        times = [n for n in nodes_of(mat, "MATH") if n.operation == "MULTIPLY"]
        return {"alpha": times[0].inputs[1].default_value, "halo": True}
    mix = nodes_of(mat, "MIX_SHADER")[0]
    return {"alpha": 0.0 if mix.inputs[0].is_linked else mix.inputs[0].default_value}


def plain(mat, image=None, colour=(1, 1, 1), blend=False):
    """What the exporter sees: a Principled material with the lit texture, so the file opens sensibly anywhere."""
    t = mat.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    p = t.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*colour, 1)
    if image is not None:
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image = image
        t.links.new(tex.outputs["Color"], p.inputs["Base Color"])
        if blend:
            t.links.new(tex.outputs["Alpha"], p.inputs["Alpha"])
    t.links.new(p.outputs[0], out.inputs[0])


# 0. Her bob's swing bones, made and weighted as her clips get them, so the player can swing them live (o2/player/springs.js).
clips.add_bob_bones(ARM)
# Her parka's seat shape, made in her seated pose as her sit clip makes it; the player drives it by how far she sits.
_down, _standing = clips.stance(ARM)
clips.pose_frame(ARM, *clips.sit_edge(ARM, 1), _down, _standing)
bpy.context.view_layer.update()
clips.add_seat_shapes(ARM)
for ob in bpy.data.objects:
    if ob.type == "MESH" and ob.data.shape_keys and "sit_seat" in ob.data.shape_keys.key_blocks:
        ob.data.shape_keys.key_blocks["sit_seat"].value = 0.0  # off at rest: she stands
rig_poses.reset(ARM)
bpy.context.view_layer.update()


# 1. Her resting pose, read before anything changes: arm turns in the player's normalised bone space, and every shape key that is on.
def world_rot(pb, posed):
    m = ARM.matrix_world @ (pb.matrix if posed else pb.bone.matrix_local)
    return m.to_quaternion()


def to_gltf(q):
    return [q.x, q.z, -q.y, q.w]  # Blender (x, y, z) is glTF (x, z, -y); three.js quaternions are x, y, z, w


rig_poses.apply(ARM, "arms_down")
bpy.context.view_layer.update()
# Where Blender puts every vertex in this pose (keys, then bones on the low-poly cage, then subdivision and outline), and each
# bone's skinning matrix, for the arms-down corrective below.
_dg = bpy.context.evaluated_depsgraph_get()
POSED = {}
for ob in bpy.data.objects:
    if ob.type == "MESH" and ob.data.shape_keys and "arms_down" in ob.data.shape_keys.key_blocks:
        assert ob.matrix_world == Matrix.Identity(4) and ARM.matrix_world == Matrix.Identity(4), "corrective assumes identity transforms"
        me = ob.evaluated_get(_dg).data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        POSED[ob.name] = co.reshape(-1, 3)
SKIN = {pb.name: np.array(pb.matrix @ pb.bone.matrix_local.inverted()) for pb in ARM.pose.bones}
delta = {pb.name: world_rot(pb, True) @ world_rot(pb, False).inverted() for pb in ARM.pose.bones}
bones = {}
for pb in ARM.pose.bones:
    local = (delta[pb.parent.name].inverted() @ delta[pb.name]) if pb.parent else delta[pb.name]
    if abs(local.angle) > 1e-4:
        bones[pb.name] = to_gltf(local)
# Bones the pose also moves (her shoulders slide 1.6 cm outward): world-space head offset beyond what their parent's turn explains.
moves = {}
for pb in ARM.pose.bones:
    if pb.parent is None:
        continue
    expected = ARM.matrix_world @ pb.parent.matrix @ pb.parent.bone.matrix_local.inverted() @ pb.bone.head_local
    d = ARM.matrix_world @ pb.head - expected
    if d.length > 1e-5:
        moves[pb.name] = [d.x, d.z, -d.y]
morphs = {}
for ob in bpy.data.objects:
    if ob.type == "MESH" and ob.data.shape_keys and ob.name not in FACE_MESHES:  # her face rests through face_neutral
        on = {k.name: round(k.value, 4) for k in ob.data.shape_keys.key_blocks[1:] if abs(k.value) > 1e-4}
        if on:
            morphs[ob.name] = on
rig_poses.reset(ARM)
bpy.context.view_layer.update()

# Her faces' keys beyond 0-1 are baked now, before the modifiers are applied, so they go through with the rest.
FACES = {n: face_recipes.recipe(n) for n in [*face_recipes.EMOTIONS, *face_recipes.NAMED] if face_recipes.playable(n)}  # a named face still empty is left out
FACE_BINDS = {name: (binds(r["upper"]), binds(r["mouth"])) for name, r in FACES.items()}
PRESET_BINDS = {name: binds(keys) for name, keys in PRESETS.items()}

# 2. Her look: bake every procedural toon material into lit, shadow and (where it has one) lining colours.
for name in DROP:
    bpy.data.objects.remove(bpy.data.objects[name])
bpy.data.objects["Face"].material_slots[0].material = bpy.data.materials[MOUTH]
for name in SYMBOLS:  # hidden in Blender between faces; the player hides them at rest
    ob = bpy.data.objects[name]
    ob.hide_render = ob.hide_viewport = False
    ob.hide_set(False)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 1
scene.render.bake.use_selected_to_active = False
SCRAP = bpy.data.images.new("o2_scrap", 8, 8)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
look = {}
for ob in meshes:
    apply_with_keys(ob)
for ob in meshes:
    if ob.name in POSED:
        correct_arms_down(ob)
for ob in meshes:
    smooth_fold(ob)
    if "fold" in ob.data.attributes:
        print("smoothed fold on", ob.name)
for ob in meshes:
    if any(m and classify(m) == "toon" for m in ob.data.materials):
        bake_uvs(ob)
        own_materials(ob)
for ob in meshes:
    size = BIG.get(ob.name, SIZE)
    for mat in {s.material for s in ob.material_slots if s.material}:
        if mat.name in look:
            continue
        kind = classify(mat)
        blend = mat.surface_render_method == "BLENDED"
        entry = {"kind": kind, "blend": blend, "double_sided": not mat.use_backface_culling}
        if kind == "toon":
            cut = threshold(mat)
            entry["cut"], entry["soft"] = cut if cut else (0.5, 0.03)
            lined = bool(nodes_of(mat, "NEW_GEOMETRY"))
            force(mat, 100.0, 0.0)
            lit, entry["lit"] = bake(ob, mat, "lit", size)
            force(mat, 0.0, 0.0)
            _, entry["shade"] = bake(ob, mat, "shade", size)
            if lined:
                force(mat, 100.0, 1.0)
                _, entry["lining_lit"] = bake(ob, mat, "lining_lit", size)
                force(mat, 0.0, 1.0)
                _, entry["lining_shade"] = bake(ob, mat, "lining_shade", size)
                entry["double_sided"] = True
            plain(mat, lit)
        elif kind == "texture":
            source = next(n.image for n in nodes_of(mat, "TEX_IMAGE") if n.image)
            img, entry["lit"] = bake(ob, mat, "lit", tuple(source.size))
            if blend or mat.surface_render_method == "DITHERED":
                alpha, _ = bake_alpha(ob, mat, tuple(source.size))
                with_alpha(img, alpha)
                (OUT / "tex" / f"{alpha.name}.png").unlink()
                entry["blend"] = True
            plain(mat, img, blend=entry["blend"])
        else:
            entry["colour"] = emission_colour(mat)
            entry.update(glow(mat))
            plain(mat, colour=entry["colour"])
        look[mat.name] = entry
        print("look", ob.name, mat.name, kind)

# The bake is done: UV layers kept only for it (hair's "sample") would otherwise go into the VRM ahead of the baked UVs.
for ob in meshes:
    for layer in [layer for layer in ob.data.uv_layers if layer.name == "sample"]:
        ob.data.uv_layers.remove(layer)

# 3. The VRM itself: humanoid bones, presets from her face keys, a private licence.
ext = ARM.data.vrm_addon_extension
ext.spec_version = "1.0"
bpy.context.view_layer.objects.active = ARM
bpy.ops.vrm.assign_vrm1_humanoid_human_bones_automatically(armature_object_name=ARM.name)
ext.vrm1.humanoid.pose = "restPositionPose"  # her rest is already the T-pose; the default re-poses her and shifts every arm turn in pose.json
preset = ext.vrm1.expressions.preset
for name, keys in PRESET_BINDS.items():
    bind(getattr(preset, {"lookLeft": "look_left", "lookRight": "look_right", "lookUp": "look_up", "lookDown": "look_down"}.get(name, name)), keys)
look_at = ext.vrm1.look_at
look_at.type = "expression"
for side in ("range_map_horizontal_inner", "range_map_horizontal_outer", "range_map_vertical_down", "range_map_vertical_up"):
    getattr(look_at, side).input_max_value, getattr(look_at, side).output_scale = GAZE_DEGREES, 1.0
# Each face as two custom expressions, as Kyndred registers them (kyn_<e>, kyn_<e>_m): face_<name> (upper half) and
# face_<name>_m (mouth), so a talking face can duck its mouth alone; the prefix keeps "angry" off the preset of that name. Symbols and iris brightness ride in face.json: the player swaps every material; a named face's symbols ride there as an emotion's do, since a VRM expression can't show a mesh.
custom = ext.vrm1.expressions.custom
custom.clear()
face_json = {}
for name, (upper, mouth) in FACE_BINDS.items():
    for half, keys in (("face_" + name, upper), ("face_" + name + "_m", mouth)):
        expr = custom.add()
        expr.custom_name = half
        bind(expr, keys)
    r = FACES[name]
    face_json[name] = {"kind": "emotion" if name in face_recipes.EMOTIONS else "named", "upper": "face_" + name, "mouth": "face_" + name + "_m", "closure": face_recipes.closure(name),
                       "symbol": face_recipes.is_symbol_face(name), "symbols": r.get("symbols", []), "iris": r.get("iris", 1.0)}
meta = ext.vrm1.meta
meta.vrm_name = "Spica"
meta.version = "o2-stage0"
if not meta.authors:
    meta.authors.add()
meta.authors[0].value = "Spica project"
meta.avatar_permission = "onlyAuthor"
meta.commercial_usage = "personalNonProfit"
meta.modification = "prohibited"
meta.allow_redistribution = False

for o in bpy.context.view_layer.objects:
    o.select_set(o == ARM or o.parent == ARM)
result = bpy.ops.export_scene.vrm(filepath=str(OUT / "spica.vrm"))
print("export", result)

(OUT / "face.json").write_text(json.dumps({"faces": face_json, "emotions": list(face_recipes.EMOTIONS), "named": list(face_recipes.NAMED), "empty": [n for n in face_recipes.NAMED if not face_recipes.playable(n)], "symbols": SYMBOLS, "blink": "blink", "vowels": VOWELS}, indent=1), newline="\n")
(OUT / "look.json").write_text(json.dumps(look, indent=1), newline="\n")
(OUT / "pose.json").write_text(json.dumps({"arms_down": {"bones": bones, "moves": moves, "morphs": morphs}}, indent=1), newline="\n")
print("wrote", OUT)
