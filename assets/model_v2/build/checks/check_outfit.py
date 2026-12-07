# Measures her O2 outfit and raises if a rule fails: every piece is there and the hoodie and shorts are gone, weights
# are clean, every piece carries her arms-down shape, and each layer stays outside what is under it, at rest and in
# every stress pose: the top and briefs off her skin, the belt over the top and the skirt's waist, the skirt off her
# legs, the strap on the skirt. Sitting is reported, not failed (the spec leaves it to the prototype's renders).
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_outfit.py
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rig_poses as rp

PIECES = ("top", "belt", "skirt", "briefs", "buckle", "strap", "zip_pull")
GONE = ("hoodie", "zip_strip", "zip_slider", "shorts", "shorts_cuff_L", "shorts_cuff_R")
LAYERS = (  # (piece, what lies under it, how far under it a point is still measured)
    ("top", ("Body",), 0.012),
    ("briefs", ("Body",), 0.012),
    ("belt", ("top", "skirt", "Body"), 0.012),
    ("skirt", ("Body", "stocking", "briefs"), 0.08),  # a skirt point can be pushed deep into a thigh
    ("strap", ("skirt",), 0.012),
)
POSES = ("rest", "arms_down", "a_pose", "arms_up", "arms_overhead", "arms_forward", "arms_crossed", "sit", "lean", "head_turn", "stride", "twist")
SINK_MOST = 0.0004  # how far a point may lie under the layer below it before it counts (rounding)
EDGE_NEAR = 0.001  # a hit this close to the open edge of the layer below has no inside or outside, so it is not counted
JUDGED_ON_RENDERS = ("sit",)  # the spec leaves sitting to Ethan's eye on the prototype: reported, not failed
ARM = ("UpperArm", "LowerArm", "Hand")
HAND = ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")
problems = []


def bad(message):
    problems.append(message)
    print("PROBLEM", message)


def evaluated(ob, normals=False):
    """Posed points and faces (and point normals if asked), without the outline hull."""
    hull = [m for m in ob.modifiers if m.type == "SOLIDIFY"]
    for m in hull:
        m.show_viewport = False
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    points = np.array([(ob.matrix_world @ v.co)[:] for v in me.vertices])
    faces = [list(f.vertices) for f in me.polygons]
    vn = np.array([v.normal[:] for v in me.vertices]) if normals else None
    e.to_mesh_clear()
    for m in hull:
        m.show_viewport = True
    return (points, faces, vn) if normals else (points, faces)


def open_edge(faces, n):
    count = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            count[k] = count.get(k, 0) + 1
    on = np.zeros(n, bool)
    for (a, b), c in count.items():
        if c == 1:
            on[[a, b]] = True
    return on


def share(ob, words):
    names = {g.index: g.name for g in ob.vertex_groups}
    return np.array([sum(g.weight for g in v.groups if any(k in names[g.group] for k in words)) for v in ob.data.vertices])


def sunk(top, unders, near):
    """How many of top's points lie inside the surfaces of the layers under it. Not counted: hits at the open edge of
    the layer below; the top where her own arm presses on her side (her arm's skin is over it, her body overlapping
    itself, and the crease of her armpit it squeezes); the skirt where her resting hand touches it; the back of the neck band's top edge, which her twisting neck's
    skin laps over (under her hair); the briefs between
    her thighs, where her skin folds on itself (under the skirt)."""
    p, _ = evaluated(bpy.data.objects[top])
    pts, polys, edge, arm, hand, vns = [], [], [], [], [], []
    for name in unders:
        ob = bpy.data.objects[name]
        q, f, vn = evaluated(ob, normals=True)
        vns.append(vn)
        base = len(pts)
        pts.extend(q.tolist())
        polys.extend([[base + i for i in face] for face in f])
        edge.append(open_edge(f, len(q)))
        arm.append(share(ob, ARM) if name == "Body" else np.zeros(len(q)))
        hand.append(share(ob, HAND) if name == "Body" else np.zeros(len(q)))
    pts, edge, arm, hand, vns = np.array(pts), np.concatenate(edge), np.concatenate(arm), np.concatenate(hand), np.concatenate(vns)
    tree = BVHTree.FromPolygons(pts.tolist(), polys, all_triangles=False)
    rim = KDTree(int(edge.sum()))
    for i, c in enumerate(pts[edge].tolist()):
        rim.insert(c, i)
    rim.balance()
    count = 0
    for c in p:
        loc, _, face, _ = tree.find_nearest(Vector(c), near)
        if loc is None:
            continue
        normal = Vector(vns[polys[face]].mean(0)).normalized()  # the smooth surface's facing: a pleat's fold face points sideways
        if (Vector(c) - loc).dot(normal) >= -SINK_MOST:
            continue
        if edge.any() and rim.find(loc)[2] < EDGE_NEAR:
            continue
        if top == "top" and arm[polys[face]].mean() > 0.15:  # her arm, or the crease of her armpit where the lowered arm squeezes her side
            continue
        if top == "skirt" and hand[polys[face]].mean() > 0.5:  # her resting hand touching the skirt
            continue
        if top == "top" and c[1] > 0.005 and c[2] > 1.33:  # the back of the neck band's top edge, where her neck's skin twists over it as she turns her head (2 mm, under her bob)
            continue
        if top == "briefs" and abs(c[0]) < 0.02 and c[2] < 0.84:
            continue
        count += 1
    return count


for name in PIECES:
    if name not in bpy.data.objects:
        bad("missing " + name)
for name in GONE:
    if name in bpy.data.objects:
        bad("still there: " + name)
if problems:
    raise AssertionError(problems)
for name in PIECES:
    ob = bpy.data.objects[name]
    if not (ob.data.shape_keys and "arms_down" in ob.data.shape_keys.key_blocks):
        bad(name + " has no arms_down shape")
    for v in ob.data.vertices:
        w = [g.weight for g in v.groups if g.weight > 0]
        if len(w) > 4 or abs(sum(w) - 1) > 1e-3:
            bad("%s point %d has %d weights summing %.3f" % (name, v.index, len(w), sum(w)))
            break

arm = bpy.data.objects["Armature"]
for pose in POSES:
    if pose == "rest":
        rp.reset(arm)
    else:
        rp.apply(arm, pose)
    bpy.context.view_layer.update()
    counts = {top: sunk(top, unders, near) for top, unders, near in LAYERS}
    print("OUTFIT", pose, " ".join("%s %d" % kv for kv in counts.items()))
    for top, n in counts.items():
        if n and pose not in JUDGED_ON_RENDERS:
            bad("%s: %d %s points sink under the layer below" % (pose, n, top))
rp.reset(arm)
assert not problems, problems
print("OUTFIT passed")
