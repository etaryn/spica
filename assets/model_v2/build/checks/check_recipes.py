# The 32 faces as recipes: names match the backend's seam, every key exists and sits in its half, closed mouths close,
# and each face shows only its own symbols.
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import face_expr2
import face_parts as fp
import face_recipes as fr

seam = json.loads((HERE.parent / "clips.json").read_text())["faces"]
assert list(fr.RECIPES) == seam, "the 32 names must match clips.json exactly"
assert face_expr2.NAMES == seam
keys = {k.name for k in bpy.data.objects["Face"].data.shape_keys.key_blocks}
for name, r in {**fr.RECIPES, **fr.PRESETS, "rest": fr.REST}.items():
    assert set(r) <= {"upper", "mouth", "symbols", "iris"}, name
    for k in r["upper"]:
        assert k in keys and fp.region(k) in ("eyes", "brows", "cheeks"), (name, k)
    for k in r["mouth"]:
        assert k in keys and fp.region(k) == "mouth", (name, k)
    assert set(r.get("symbols", [])) <= fp.SYMBOLS, name
    opens = any(k in fp.OPENS and w > 0 for k, w in r["mouth"].items())
    assert opens or r["mouth"].get("Fcl_MTH_Close", 0) >= 100, (name, "a closed mouth needs Fcl_MTH_Close")
for name in fr.RECIPES:
    assert 0 <= fr.closure(name) <= 1, name
assert fr.closure("fond") == 0.9 and fr.closure("observing") == 0.2
for symbol in fp.SYMBOLS:
    assert bpy.data.objects.get(symbol) is not None, "no symbol object " + symbol
face = bpy.data.objects["Face"].data
for name in ("rest",) + tuple(fr.RECIPES):
    face_expr2.use(name)
    shown = {s for s in fp.SYMBOLS if not bpy.data.objects[s].hide_render}
    assert shown == set(fr.recipe(name).get("symbols", [])), (name, shown)
    assert face.materials[0].name == face_expr2.MOUTH, name
    want = {**fr.recipe(name)["upper"], **fr.recipe(name)["mouth"]}
    for k in face.shape_keys.key_blocks[1:]:
        assert abs(k.value - want.get(k.name, 0) / 100) < 1e-6, (name, k.name)
assert not {"accent_face_mouth", "mouth_outline"} & set(bpy.data.objects.keys()), "the drawn mouth and the lip shell are gone"
print("RECIPES passed", len(fr.RECIPES), "faces,", len(fr.PRESETS), "presets")
