# Tests her cloth shapes: every piece of her outfit has its arms-down shape, silent at rest and on as her arms come
# down, and the cloth over her armpit takes her raised arms without tearing; hard creases there are reported.
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_drape.py
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import base_mesh as bm
import rig_poses as rp

PARKA = "parka" in bpy.data.objects  # the bought parka (parka.py); otherwise the code-built O2 outfit (outfit.py)
PIECES = ("parka", "denim") if PARKA else ("top", "belt", "skirt", "briefs", "buckle", "strap", "zip_pull")
OVER_ARMPIT = "parka" if PARKA else "top"  # the piece round her armpit
KEYS = ("arms_forward", "arms_up", "arms_overhead")
LIMITS = {"arms_forward": 6.0, "arms_up": 8.0, "arms_overhead": 9.0}  # the most any single cloth edge of 4 mm or more may stretch: a guard against tearing, not a measure of how good it looks
ARMPIT_X, ARMPIT_Z = (0.07, 0.20), (1.04, 1.34)  # round her armpit, in her rest pose
HARD_ANGLE = np.radians(55)  # two neighbouring faces meeting more sharply than this read as a hard edge
HARD_EXTRA = 10  # how many more hard edges than at rest a raised arm may have before it is reported: set on the hoodie's simulated shapes; the outfit moves with her bones only, so its creases are reported, not failed

arm = bpy.data.objects["Armature"]
problems = []
for name in PIECES:
    ob = bpy.data.objects[name]
    assert ob.data.shape_keys and "arms_down" in ob.data.shape_keys.key_blocks, name + " has no arms_down shape"
for pose, wanted in (("rest", 0.0),) + tuple(rp.LOWERED.items()):
    if pose == "rest":
        rp.reset(arm)
    else:
        rp.apply(arm, pose)
    for name in PIECES:
        value = bpy.data.objects[name].data.shape_keys.key_blocks["arms_down"].value
        if abs(value - wanted) > 1e-4:
            problems.append("%s: %s's arms_down shape is at %.3f, not %.3f" % (pose, name, value, wanted))

cloth = bpy.data.objects[OVER_ARMPIT]
for m in cloth.modifiers:
    if m.type in ("SOLIDIFY", "SUBSURF"):
        m.show_viewport = False
base = bm.get_co(cloth)
x_, z_ = np.abs(base[:, 0]), base[:, 2]
in_zone = (x_ > ARMPIT_X[0]) & (x_ < ARMPIT_X[1]) & (z_ > ARMPIT_Z[0]) & (z_ < ARMPIT_Z[1])
faces_of = {}
for f in cloth.data.polygons:
    for key in f.edge_keys:
        faces_of.setdefault(key, []).append(f.index)
neighbours = np.array([fs for key, fs in faces_of.items() if len(fs) == 2 and in_zone[key[0]] and in_zone[key[1]]])
assert len(neighbours), "no cloth of %s round her armpit" % OVER_ARMPIT
edges = bm.edges_of(cloth)
rest_len = np.linalg.norm(base[edges[:, 0]] - base[edges[:, 1]], axis=1)


def now():
    """The cloth's points and face normals with her arm where it is now."""
    ev = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    n = np.empty(len(me.polygons) * 3)
    me.polygon_normals.foreach_get("vector", n)
    ev.to_mesh_clear()
    return a.reshape(-1, 3), n.reshape(-1, 3)


def hard_edges(n):
    """How many edges round her armpit are sharp creases."""
    return int((np.arccos(np.clip((n[neighbours[:, 0]] * n[neighbours[:, 1]]).sum(1), -1, 1)) > HARD_ANGLE).sum())


def stretch(a):
    ok = rest_len > 0.004
    return float((np.linalg.norm(a[edges[:, 0]] - a[edges[:, 1]], axis=1)[ok] / rest_len[ok]).max())


rp.reset(arm)
bpy.context.view_layer.update()
hard_at_rest = hard_edges(now()[1])
for pose in KEYS:
    rp.apply(arm, pose)
    bpy.context.view_layer.update()
    points, normals = now()
    s, hard = stretch(points), hard_edges(normals)
    print("DRAPE", pose, OVER_ARMPIT, "stretch x%.1f" % s, "limit x%.1f" % LIMITS[pose], "hard edges at the armpit %d (at rest %d)" % (hard, hard_at_rest))
    if hard > hard_at_rest + HARD_EXTRA:
        print("REPORTED %s: %s has %d hard edges at the armpit, %d at rest" % (pose, OVER_ARMPIT, hard, hard_at_rest))
    if s > LIMITS[pose]:
        problems.append("%s stretches x%.1f" % (pose, s))
rp.reset(arm)
for p in problems:
    print("PROBLEM", p)
if problems:
    raise RuntimeError("; ".join(problems))
print("DRAPE passed")
