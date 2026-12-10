# Her faces as recipes: the nine emotions and the sixteen named faces, every key on her face and in its half, closed
# mouths closed (also when an emotion is mixed with neutral at any intensity), and each face shows only its symbols.
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import face_expr2
import face_parts as fp
import face_recipes as fr

EMOTIONS = ["neutral", "happy", "sad", "angry", "relaxed", "surprised", "excited", "concerned", "flustered"]
NAMED = ["smile_1", "zito_joy", "kirakira", "surprised_1", "kyoton", "cheeks", "shy_3", "nagomi_1", "nagomi_2", "boo",
         "hau_joy", "hau_sad", "doya_1", "guruguru", "wink_2", "smile_3"]
assert list(fr.EMOTIONS) == EMOTIONS and list(fr.NAMED) == NAMED
assert face_expr2.NAMES == EMOTIONS + NAMED
assert not hasattr(fr, "RECIPES") and not hasattr(fr, "REST") and not hasattr(fr, "EYE_SYMBOLS"), "the 32 are gone"
keys = {k.name for k in bpy.data.objects["Face"].data.shape_keys.key_blocks}


def closed(mouth):
    return not any(k in fp.OPENS and w > 0 for k, w in mouth.items())


for name, r in {**fr.EMOTIONS, **fr.NAMED, **fr.PRESETS}.items():
    assert set(r) <= {"upper", "mouth", "symbols", "iris", "blink"}, name
    for k in r["upper"]:
        assert k in keys and fp.region(k) in ("eyes", "brows", "cheeks"), (name, k)
    for k in r["mouth"]:
        assert k in keys and fp.region(k) == "mouth", (name, k)
    assert set(r.get("symbols", [])) <= fp.SYMBOLS, name
    assert not closed(r["mouth"]) or r["mouth"].get("Fcl_MTH_Close", 0) >= 100, (name, "a closed mouth needs Fcl_MTH_Close")
    assert 0 <= fr.closure(name) <= 1, name
assert fr.closure("smile_1") == 0.9 and fr.closure("neutral") == 0.2
for name in ("hau_joy", "hau_sad", "kirakira", "guruguru", "wink_2"):
    assert fr.is_symbol_face(name), name + " must not blink"
assert not any(fr.is_symbol_face(n) for n in EMOTIONS)
face = bpy.data.objects["Face"].data
block = face.shape_keys.key_blocks
for name in face_expr2.NAMES:
    face_expr2.use(name)
    shown = {s for s in fp.SYMBOLS if not bpy.data.objects[s].hide_render}
    assert shown == set(fr.recipe(name).get("symbols", [])), (name, shown)
    assert face.materials[0].name == face_expr2.MOUTH, name
    want = {**fr.recipe(name)["upper"], **fr.recipe(name)["mouth"]}
    for k in block[1:]:
        assert abs(k.value - want.get(k.name, 0) / 100) < 1e-6, (name, k.name)
for name in EMOTIONS[1:]:  # half an emotion is half it and half neutral: a closed mouth stays closed
    face_expr2.use(name, 0.5)
    if closed(fr.EMOTIONS[name]["mouth"]):
        assert abs(block["Fcl_MTH_Close"].value - 1.0) < 1e-6, (name, block["Fcl_MTH_Close"].value)
    up = fr.EMOTIONS[name]["upper"]
    k = next(iter(up))
    assert abs(block[k].value - (0.5 * up[k] + 0.5 * fr.EMOTIONS["neutral"]["upper"].get(k, 0)) / 100) < 1e-6, (name, k)
face_expr2.use("neutral")
assert not {"accent_face_mouth", "mouth_outline"} & set(bpy.data.objects.keys()), "the drawn mouth and the lip shell are gone"
print("RECIPES passed", len(fr.EMOTIONS), "emotions,", len(fr.NAMED), "named,", len(fr.PRESETS), "presets")
