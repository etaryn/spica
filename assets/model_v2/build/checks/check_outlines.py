# Her outlines: each piece's line at its width, each surface with a line of its own colour (drawn from its shadow tone,
# or its own line colour), and none down her neck.
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_outlines.py
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import base_mesh as bm
import hair
import head
import materials as mt
from palette import linear

WIDTH = {"Body": mt.LINE_SKIN, "face_outline": mt.LINE_CLOTH, "hair_bob": hair.HULL, "hair_ponytail": hair.HULL}
COLOUR_SLACK = 1e-4  # linear colour, against the line worked out again here
NECK_SLACK = 0.002  # later stages settle her neck points up to 1 mm from where head.py weighed them (all under her collar)

outlined = [ob for ob in bpy.data.objects if ob.type == "MESH" and "outline" in ob.modifiers]
assert outlined, "no piece has an outline"
for ob in outlined:
    mod = ob.modifiers["outline"]
    want = WIDTH.get(ob.name, mt.LINE_CLOTH)
    assert abs(mod.thickness - want) < 1e-9, f"{ob.name}'s line is {mod.thickness * 1000:.2f} mm, not {want * 1000:.2f}"
    mats = ob.data.materials
    surfaces = mats[: mod.material_offset]
    lines = mats[mod.material_offset :]
    assert len(lines) == len(surfaces), f"{ob.name}: {len(surfaces)} surfaces but {len(lines)} lines"
    for surface, line in zip(surfaces, lines):
        assert line.name.startswith("outline_"), f"{ob.name}: {line.name} is not a line"
        if ob.name == "face_outline":
            continue  # the face's twin is hidden; its line is her skin's, checked on Body
        hexes = surface.get("line") or mt.line_colour(surface["shade"])
        got = np.array([n for n in line.node_tree.nodes if n.type == "EMISSION"][0].inputs[0].default_value[:3])
        assert np.abs(got - np.array(linear(hexes)[:3])).max() < COLOUR_SLACK, f"{ob.name}: {line.name} is not {hexes}"
assert "outline_cloth" not in bpy.data.materials, "the one shared cloth line is gone"
body_line = bpy.data.objects["Body"].data.materials[bpy.data.objects["Body"].modifiers["outline"].material_offset]
face_line = bpy.data.objects["face_outline"].data.materials[bpy.data.objects["face_outline"].modifiers["outline"].material_offset]
assert body_line == face_line, "her face's line is her skin's"

body = bpy.data.objects["Body"]
assert body.modifiers["outline"].vertex_group == "outline_w", "her body's line has no width group"
z = bm.get_co(body)[:, 2]
group = body.vertex_groups["outline_w"].index
weight = np.array([next((g.weight for g in v.groups if g.group == group), 0.0) for v in body.data.vertices])
assert weight[z >= head.NECK_LINE_TO + NECK_SLACK].max() == 0, "a line runs down her neck"
assert weight[z <= head.NECK_LINE_FROM].min() == 1, "her body's line is thinned below her neck"
print("OUTLINES passed", len(outlined), "pieces,", len({m.name for ob in outlined for m in ob.data.materials if m.name.startswith("outline_")}), "lines")
