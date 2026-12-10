# Her symbols: the blushes on her skin and the eye symbols on copies of the eye patch, which is rigid to her head, so
# the eyes drawn on it stay on her eyes. Tears and paleness are gone.
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_symbols.py
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import face_parts as fp

HEAD = "J_Bip_C_Head"


def rig(ob):
    """What moves it: its armature modifiers' targets and its vertex groups."""
    return sorted(m.object.name for m in ob.modifiers if m.type == "ARMATURE"), sorted(g.name for g in ob.vertex_groups)


objects = bpy.data.objects
assert fp.SYMBOLS == {"blush", "blush_light", "flush", "hau", "kirakira", "guruguru"}, fp.SYMBOLS
assert fp.EYE_SYMBOLS == {"hau", "kirakira", "guruguru"}
for gone in ("accent_water", "accent_water_back", "tears_cry", "tears_teary", "tears_weeping", "pale"):
    assert objects.get(gone) is None, "still built: " + gone
patch = objects["eye_patch"]
assert patch.hide_render, "the eye patch only lends its shape"
assert rig(patch) == (["Armature"], [HEAD]), rig(patch)
for name in fp.SYMBOLS:
    assert objects[name].hide_render, name + " shows at rest"
for name in fp.EYE_SYMBOLS:
    ob = objects[name]
    assert len(ob.data.polygons) == len(patch.data.polygons), name + " is not a copy of the eye patch"
    assert rig(ob) == rig(patch), name + " does not follow her head"
    images = [n.image for n in ob.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"]
    assert images and images[0] is not None, name + " has no picture"
print("SYMBOLS passed", len(fp.SYMBOLS))
