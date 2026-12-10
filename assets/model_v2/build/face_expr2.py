# Switches her face to one of her emotions (at an intensity, the rest neutral) or named faces, or a blend of them, in
# any session with the built model: every key is set from the recipes' upper and mouth halves, on her face and on what
# carries its keys, her sculpted mouth shows, and only the shown faces' own symbols show.
#     import face_expr2; face_expr2.use("happy", 0.8); face_expr2.mix({"smile_1": 0.6, "neutral": 0.4})
import bpy

import face_parts
import face_recipes

NAMES = [n for n in list(face_recipes.EMOTIONS) + list(face_recipes.NAMED) if face_recipes.playable(n)]  # the faces that show something
MOUTH = "N00_000_00_FaceMouth_00_FACE"
FOLLOWERS = ("face_outline", "accent_tattoo")  # meshes that carry her face's keys
IRIS_SLOT = 1


def set_iris(value):
    nodes = bpy.data.objects["Face"].data.materials[IRIS_SLOT].node_tree.nodes
    colour = next(s for s in nodes["iris_dim"].inputs if s.identifier == "B_Color")
    colour.default_value = (value, value, value, 1)


def set_keys(ob, want):
    for k in ob.data.shape_keys.key_blocks[1:]:
        k.value = want.get(k.name, 0) / 100


def mix(weights):
    """Her face as a weighted sum of faces, as the player blends them: keys add, a face's symbols show while it is over
    half on, and the heaviest face sets her iris."""
    weights = {n: w for n, w in weights.items() if w > 0}
    want = {}
    for name, w in weights.items():
        r = face_recipes.recipe(name)
        for k, v in {**r["upper"], **r["mouth"]}.items():
            want[k] = want.get(k, 0) + w * v
    face = bpy.data.objects["Face"]
    set_keys(face, want)
    for follower in FOLLOWERS + tuple(face_parts.SYMBOLS):
        ob = bpy.data.objects.get(follower)
        if ob is not None and ob.data.shape_keys:
            set_keys(ob, want)
    face.material_slots[0].material = bpy.data.materials[MOUTH]
    shown = {s for n, w in weights.items() if w > 0.5 for s in face_recipes.recipe(n).get("symbols", [])}
    for symbol in face_parts.SYMBOLS:
        ob = bpy.data.objects.get(symbol)  # missing only while the build has not made them yet
        if ob is not None:
            ob.hide_render = symbol not in shown
    set_iris(face_recipes.recipe(max(weights, key=weights.get)).get("iris", 1.0))


def use(name, intensity=1.0):
    """One face; an emotion below full intensity is the rest of the way neutral, as Rin's."""
    mix({name: 1.0} if name == "neutral" else {name: intensity, "neutral": 1.0 - intensity})
