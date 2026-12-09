# Switches her face to one of her 32 faces (or "rest"), in any session with the built model: every key is zeroed,
# the recipe's upper and mouth halves are set on her face and on what carries its keys, her sculpted mouth shows
# with its painted lip line, and only the face's own symbols show.
#     import face_expr2; face_expr2.use("smirk")
import bpy

import face_parts
import face_recipes
import skin_paint

NAMES = list(face_recipes.RECIPES)
MOUTH = "N00_000_00_FaceMouth_00_FACE"
FOLLOWERS = ("face_outline", "accent_tattoo")  # meshes that carry her face's keys
IRIS_SLOT = 1
RETIRED = ("accent_face_mouth", "mouth_outline", "accent_water", "accent_water_back")  # drawn mouth, lip shell, water source


def set_iris(value):
    nodes = bpy.data.objects["Face"].data.materials[IRIS_SLOT].node_tree.nodes
    colour = next(s for s in nodes["iris_dim"].inputs if s.identifier == "B_Color")
    colour.default_value = (value, value, value, 1)


def set_keys(ob, want):
    for k in ob.data.shape_keys.key_blocks[1:]:
        k.value = want.get(k.name, 0) / 100


def use(name):
    r = face_recipes.recipe(name)
    want = {**r["upper"], **r["mouth"]}
    face = bpy.data.objects["Face"]
    set_keys(face, want)
    for follower in FOLLOWERS + tuple(face_parts.SYMBOLS):
        ob = bpy.data.objects.get(follower)
        if ob is not None and ob.data.shape_keys:
            set_keys(ob, want)
    face.material_slots[0].material = bpy.data.materials[MOUTH]
    skin_paint.show_lip(True)
    nodes = bpy.data.materials["face_skin"].node_tree.nodes
    if "overlay_k" in nodes:
        nodes["overlay_k"].inputs[1].default_value = 0.0
    for retired in RETIRED:
        if retired in bpy.data.objects:
            bpy.data.objects[retired].hide_render = True
    for symbol in face_parts.SYMBOLS:
        ob = bpy.data.objects.get(symbol)  # missing only while the build has not made them yet
        if ob is not None:
            ob.hide_render = symbol not in r.get("symbols", [])
    set_iris(r.get("iris", 1.0))
