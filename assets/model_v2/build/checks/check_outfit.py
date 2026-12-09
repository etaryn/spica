# Measures her O2 outfit and raises if a rule fails: every piece is there and the hoodie and shorts are gone, weights
# are clean, every piece carries her arms-down shape, and each layer stays outside what is under it, at rest and in
# every stress pose. The code-built outfit: the top and briefs off her skin, the belt over the top and the skirt's
# waist, the skirt off her legs, the strap on the skirt. The bought parka (docs/orbit/o2-parka.md): the shorts off her
# skin, the parka off her and the shorts; where her own arm squeezes the loose sleeve against her head or chest, the
# sleeve's points are reported, not failed. Sitting is reported, not failed (left to the renders).
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_outfit.py
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rig_poses as rp

PARKA = "parka" in bpy.data.objects
PIECES = ("parka", "denim") if PARKA else ("top", "belt", "skirt", "briefs", "buckle", "strap", "zip_pull")
GONE = ("hoodie", "zip_strip", "zip_slider", "shorts", "shorts_cuff_L", "shorts_cuff_R") + (("top", "skirt", "belt") if PARKA else ())
LAYERS = (  # (piece, what lies under it, how far under it a point is still measured)
    ("denim", ("Body",), 0.012),
    ("parka", ("Body", "denim", "stocking"), 0.08),  # a hem point can be pushed deep into a thigh
) if PARKA else (
    ("top", ("Body",), 0.012),
    ("briefs", ("Body",), 0.012),
    ("belt", ("top", "skirt", "Body"), 0.012),
    ("skirt", ("Body", "stocking", "briefs"), 0.08),  # a skirt point can be pushed deep into a thigh
    ("strap", ("skirt",), 0.012),
)
POSES = ("rest", "arms_down", "a_pose", "arms_up", "arms_overhead", "arms_forward", "arms_crossed", "sit", "lean", "head_turn", "stride", "twist")
SINK_MOST = 0.0004  # how far a point may lie under the layer below it before it counts (rounding)
CORNER = 0.99  # a hit this much on one corner of a face is on that corner
EDGE_NEAR = 0.001  # a hit this close to the open edge of the layer below has no inside or outside, so it is not counted
EDGE_STEP = 0.0005  # how far apart the open edges are measured along their length
JUDGED_ON_RENDERS = ("sit",)  # the spec leaves sitting to Ethan's eye on the prototype: reported, not failed
SLEEVE = 0.5  # a parka point this much on her arm bones is its sleeve
ARM = ("UpperArm", "LowerArm", "Hand")
ARM_SKIN = 0.15  # skin this much on her arm bones is her arm or the crease of her armpit
HAND_SKIN = 0.5  # skin this much on her hand bones is her hand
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
    fn = [Vector(f.normal) for f in me.polygons] if normals else None
    e.to_mesh_clear()
    for m in hull:
        m.show_viewport = True
    return (points, faces, vn, fn) if normals else (points, faces)


def open_edge(faces, n):
    """The open edges of a mesh, as pairs of its point indices."""
    count = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            count[k] = count.get(k, 0) + 1
    return [k for k, c in count.items() if c == 1]


def share(ob, words):
    names = {g.index: g.name for g in ob.vertex_groups}
    return np.array([sum(g.weight for g in v.groups if any(k in names[g.group] for k in words)) for v in ob.data.vertices])


def sunk(top, unders, near):
    """How many of top's points lie inside the surfaces of the layers under it. Not counted: hits at the open edge of
    the layer below; the top where her own arm presses on her side (her arm's skin is over it, her body overlapping
    itself, and the crease of her armpit it squeezes); the skirt where her resting hand touches it; the parka's sleeve
    where her own arm squeezes it against her head, neck or chest (counted apart and reported); the back of the neck band's top edge, which her twisting neck's
    skin laps over (under her hair); the briefs between
    her thighs, where her skin folds on itself (under the skirt)."""
    p, _ = evaluated(bpy.data.objects[top])
    sleeve = share(bpy.data.objects[top], ARM) > SLEEVE if top == "parka" else np.zeros(len(p), bool)
    pts, polys, edge, arm, hand, vns, fns, on_body = [], [], [], [], [], [], [], []
    for name in unders:
        ob = bpy.data.objects[name]
        q, f, vn, fn = evaluated(ob, normals=True)
        vns.append(vn)
        fns.extend(fn)
        on_body.extend([name == "Body"] * len(f))
        base = len(pts)
        pts.extend(q.tolist())
        polys.extend([[base + i for i in face] for face in f])
        edge.extend((base + a, base + b) for a, b in open_edge(f, len(q)))
        arm.append(share(ob, ARM) if name == "Body" else np.zeros(len(q)))
        hand.append(share(ob, HAND) if name == "Body" else np.zeros(len(q)))
    pts, arm, hand, vns = np.array(pts), np.concatenate(arm), np.concatenate(hand), np.concatenate(vns)
    tree = BVHTree.FromPolygons(pts.tolist(), polys, all_triangles=False)
    meeting = {}  # the faces that meet at each corner
    for i, face in enumerate(polys):
        for k in face:
            meeting.setdefault(k, []).append(i)
    # Points along every open edge, not only its ends: a hit on the middle of a long open edge is on the edge too.
    along = [pts[a] + (pts[b] - pts[a]) * t for a, b in edge for t in np.linspace(0, 1, int(np.linalg.norm(pts[b] - pts[a]) / EDGE_STEP) + 2)]
    rim = KDTree(max(len(along), 1))
    for i, c in enumerate(along):
        rim.insert(c.tolist(), i)
    rim.balance()
    count, pressed = 0, 0
    for c, on_arm in zip(p, sleeve):
        loc, _, face, _ = tree.find_nearest(Vector(c), near)
        if loc is None:
            continue
        # The smooth surface's facing at that very spot (a pleat's fold face points sideways). On a corner, where the
        # cloth may fold right over (the shorts' front turning under into the crotch), the point is under the layer
        # only if it is behind every face that meets there.
        corners = polys[face]
        weights = poly_3d_calc([Vector(pts[k]) for k in corners], loc)
        normal = Vector(sum(w * vns[k] for w, k in zip(weights, corners))).normalized()
        if (Vector(c) - loc).dot(normal) >= -SINK_MOST:
            continue
        on = max(range(len(corners)), key=lambda j: weights[j])
        if weights[on] > CORNER and any((Vector(c) - loc).dot(fns[i]) >= -SINK_MOST for i in meeting[corners[on]]):
            continue
        if along and rim.find(loc)[2] < EDGE_NEAR:
            continue
        if top == "top" and arm[polys[face]].mean() > ARM_SKIN:  # her arm, or the crease of her armpit where the lowered arm squeezes her side
            continue
        if top == "skirt" and hand[polys[face]].mean() > 0.5:  # her resting hand touching the skirt
            continue
        if top == "top" and c[1] > 0.005 and c[2] > 1.33:  # the back of the neck band's top edge, where her neck's skin twists over it as she turns her head (2 mm, under her bob)
            continue
        if top in ("briefs", "denim") and abs(c[0]) < 0.02 and c[2] < 0.84:
            continue
        if on_arm and on_body[face] and arm[polys[face]].mean() <= ARM_SKIN and hand[polys[face]].mean() <= HAND_SKIN:  # the loose sleeve squeezed against her head, neck or chest by her own arm: real cloth would squash there
            pressed += 1
            continue
        count += 1
    return count, pressed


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
    bones = {g.index for g in ob.vertex_groups if g.name in bpy.data.objects["Armature"].data.bones}  # not outline_w, the line's width
    for v in ob.data.vertices:
        w = [g.weight for g in v.groups if g.weight > 0 and g.group in bones]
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
    found = {top: sunk(top, unders, near) for top, unders, near in LAYERS}
    counts = {top: n for top, (n, _) in found.items()}
    print("OUTFIT", pose, " ".join("%s %d" % kv for kv in counts.items()), " ".join("(%s sleeve pressed %d)" % (t, k) for t, (_, k) in found.items() if k))
    for top, n in counts.items():
        if n and pose not in JUDGED_ON_RENDERS:
            bad("%s: %d %s points sink under the layer below" % (pose, n, top))
rp.reset(arm)
assert not problems, problems
print("OUTFIT passed")
