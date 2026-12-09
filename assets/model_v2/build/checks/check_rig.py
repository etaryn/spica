# Measures her rig and raises if any rule fails: bones, weights, nothing moved at rest, the neck join, cloth in stress poses.
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_rig.py
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import base_mesh as bm
import rig_poses as rp
from parka import COVER_REACH, IN_FRONT, RAY_START, SHOWS_FROM, SKIN_SHOWS

PARKA = "parka" in bpy.data.objects  # the bought parka (parka.py); otherwise the code-built O2 outfit (outfit.py)
OVER = ("parka", "denim") if PARKA else ("top", "belt", "briefs")  # the cloth the skin under it was removed for
PIECES = OVER + (() if PARKA else ("skirt",))  # the outfit's own pieces
GARMENTS = PIECES + ("stocking", "ankle_sock", "sneaker_L", "sneaker_R")
NEED = ["Root", "J_Bip_C_Hips", "J_Bip_C_Spine", "J_Bip_C_Chest", "J_Bip_C_UpperChest", "J_Bip_C_Neck", "J_Bip_C_Head", "J_Adj_L_FaceEye", "J_Adj_R_FaceEye", "J_Sec_L_Bust1", "J_Sec_R_Bust2"]
for side in "LR":
    NEED += ["J_Bip_%s_%s" % (side, n) for n in ("Shoulder", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot", "ToeBase")]
    NEED += ["J_Bip_%s_%s%d" % (side, f, i) for f in ("Index", "Middle", "Ring", "Little", "Thumb") for i in (1, 2, 3)]
CROTCH_X, CROTCH_Z = 0.02, 0.84  # the strip between her thighs, as in check_outfit: the cloth there takes her skin's weights and splits with it in a stride, hidden under the hem or skirt; reported, not failed
JUDGED_ON_RENDERS = ("sit",)  # sitting is left to Ethan's eye, as in check_outfit: the outfit's own pieces (PIECES) stretching there are reported, not failed
SKIN_SHOWING_MOST = 20  # rays on a 5 mm grid from four sides: both outfits show at most 7 (the edge of the skin kept under a hem or cuff as she twists)
COVERED_LEAST = 300  # triangles of skin under her cloth at rest: the parka covers 1242, the O2 outfit 577; far fewer means the cover test is looking the wrong way
problems = []


def bad(message):
    problems.append(message)
    print("PROBLEM", message)


arm = bpy.data.objects.get("Armature")
if arm is None:
    raise RuntimeError("PROBLEM no armature")
names = {b.name for b in arm.data.bones}
for n in NEED:
    if n not in names:
        bad("missing bone " + n)
skinned = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
loose = [o.name for o in bpy.data.objects if o.type == "MESH" and o not in skinned and not (o.parent and o.parent.name.startswith("accent_"))]
if loose:
    bad("meshes with no armature: %s" % loose)
print("RIG bones", len(names), "skinned", len(skinned))


def evaluated_points(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    ev.to_mesh_clear()
    return a.reshape(-1, 3)


for o in skinned:
    if [m.type for m in o.modifiers][0] != "ARMATURE":
        bad(o.name + ": armature is not the first modifier")
    for m in o.modifiers:
        if m.type in ("SOLIDIFY", "SUBSURF"):
            m.show_viewport = False
    groups = {g.index: g.name for g in o.vertex_groups}
    none = many = off = 0
    for v in o.data.vertices:
        ws = [g.weight for g in v.groups if groups[g.group] in names and g.weight > 1e-4]
        none += not ws
        many += len(ws) > 4
        off += bool(ws) and abs(sum(ws) - 1) > 0.01
    if none or many or off:
        bad("%s: %d unweighted, %d over four bones, %d not adding to 1" % (o.name, none, many, off))

rp.reset(arm)
bpy.context.view_layer.update()
for o in skinned:
    if not o.data.shape_keys:
        moved = float(np.abs(evaluated_points(o) - bm.get_co(o)).max())
        if moved > 1e-5:
            bad("%s moved %.6f at rest" % (o.name, moved))

body = bpy.data.objects["Body"]
points, polys = [], []
for o in (body,) + tuple(bpy.data.objects[n] for n in OVER):
    polys += [[len(points) + v for v in p.vertices] for p in o.data.polygons]
    points += bm.get_co(o).tolist()
tree = BVHTree.FromPolygons(points, polys, all_triangles=False)  # with the hidden skin gone, a joint is inside her if it is inside her skin or the cloth over it
for b in arm.data.bones:
    if b.name.startswith("J_Bip"):
        head = b.head_local
        if not all(tree.ray_cast(head, w * Vector((0, 1, 0) if "Arm" in b.name else (1, 0, 0)))[0] for w in (1, -1)):  # her arms lie along x, so across them is y
            bad(b.name + ": joint is outside her body")

face = bpy.data.objects["Face"]
face_rest, body_rest = evaluated_points(face), evaluated_points(body)
low = np.where(face_rest[:, 2] < face_rest[:, 2].min() + 0.012)[0]
kd = KDTree(len(body_rest))
for i, c in enumerate(body_rest.tolist()):
    kd.insert(c, i)
kd.balance()
pair = [(int(i), kd.find(face_rest[i].tolist())[1]) for i in low]


def skin_tree():
    points, faces = [], []
    for o in (body, face):
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        me.calc_loop_triangles()
        base = len(points)
        points += [v.co.copy() for v in me.vertices]
        faces += [tuple(base + k for k in t.vertices) for t in me.loop_triangles]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(points, faces)


def triangles(names):
    """The evaluated triangles of these meshes as one list of points and one of corner triples, and where each mesh's
    triangles start."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points, tris, starts = [], [], []
    for n in names:
        ev = bpy.data.objects[n].evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        base = len(points)
        starts.append(len(tris))
        points += [v.co.copy() for v in me.vertices]
        tris += [tuple(base + k for k in t.vertices) for t in me.loop_triangles]
        ev.to_mesh_clear()
    return points, tris, starts


def under_cloth():
    """The skin her outfit covers at rest, by parka.py's cover test: looking straight out from each point of her skin,
    the cloth over her within reach covers it, and nothing covers her neck, head or hands. Unlike the build, the
    parka's hem counts as cover: the grid below looks only above it. A triangle is covered if all
    its corners are. The rest shows on purpose: her neck, her collar's opening, her hands, her armholes."""
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    points = [v.co.copy() for v in me.vertices]
    normals = [v.normal.copy() for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    loc, facing, _, _ = BVHTree.FromPolygons(points, tris).find_nearest(IN_FRONT)
    sign = 1.0 if (Vector(IN_FRONT) - loc).dot(facing) > 0 else -1.0  # her skin's faces turn inward
    groups = {g.index: g.name for g in body.vertex_groups}
    shows = [sum(g.weight for g in v.groups if any(k in groups[g.group] for k in SKIN_SHOWS)) > SHOWS_FROM for v in body.data.vertices]
    cloths = [(BVHTree.FromPolygons(*triangles((name,))[:2]), COVER_REACH.get(name, COVER_REACH["denim"])) for name in OVER]  # the O2 outfit's pieces sit tight, as the shorts do
    under = [not shows[i] and any(c.ray_cast(p + out * sign * RAY_START, out * sign, reach)[0] is not None for c, reach in cloths) for i, (p, out) in enumerate(zip(points, normals))]
    return {i for i, t in enumerate(tris) if all(under[k] for k in t)}


def skin_showing(covered):
    """Looks at her from all four sides on a 5 mm grid and counts the rays whose first hit is skin her cloth covers at rest."""
    points, tris, starts = triangles(("Body",) + GARMENTS)
    scene = BVHTree.FromPolygons(points, tris)
    count = 0
    for z in np.arange(0.99, 1.33, 0.005):
        for across in np.arange(-0.40, 0.4001, 0.005):
            for origin, way in (((across, -1.0, z), (0, 1, 0)), ((across, 1.0, z), (0, -1, 0)), ((-1.0, across, z), (1, 0, 0)), ((1.0, across, z), (-1, 0, 0))):
                hit, _, index, _ = scene.ray_cast(origin, way)
                count += hit is not None and index < starts[1] and index in covered
    return count


def cloth_row(ob, skin):
    p = evaluated_points(ob)
    inside = 0
    for c in p[::3]:
        loc, nrm, _, _ = skin.find_nearest(Vector(c))
        inside += (Vector(c) - loc).dot(nrm) < -0.0005
    e = bm.edges_of(ob)
    return 300.0 * inside / len(p), np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)


rp.reset(arm)
bpy.context.view_layer.update()
covered = under_cloth()
print("RIG skin under her cloth at rest", len(covered), "triangles")
if len(covered) < COVERED_LEAST:
    bad("only %d triangles of skin under her cloth at rest" % len(covered))
rest_len, crotch = {}, {}
for name in GARMENTS:
    co, e = bm.get_co(bpy.data.objects[name]), bm.edges_of(bpy.data.objects[name])
    strip = (np.abs(co[:, 0]) < CROTCH_X) & (co[:, 2] < CROTCH_Z) & (name in ("denim", "briefs"))  # the pieces tight between her thighs
    crotch[name] = strip[e[:, 0]] & strip[e[:, 1]]
for pose in rp.POSES:
    rp.apply(arm, pose)
    bpy.context.view_layer.update()
    f, b_ = evaluated_points(face), evaluated_points(body)
    gap = np.array([np.linalg.norm(f[i] - b_[j]) - np.linalg.norm(face_rest[i] - body_rest[j]) for i, j in pair])
    if np.abs(gap).max() > 0.001:
        bad("%s: neck join moved %.2f mm" % (pose, np.abs(gap).max() * 1000))
    skin = skin_tree()
    row = []
    for name in GARMENTS:
        pct, lengths = cloth_row(bpy.data.objects[name], skin)
        rest_len.setdefault(name, lengths)
        ratio = np.where(rest_len[name] > 0.004, lengths / rest_len[name], 0.0)
        stretch, at_crotch = float(ratio[~crotch[name]].max()), float(ratio[crotch[name]].max(initial=0.0))
        row.append("%s %.1f%%/x%.1f" % (name, pct, stretch))
        most = {"arms_up": 8, "arms_overhead": 9, "arms_down": 9, "a_pose": 9}.get(pose, 6)  # arms straight up is the hardest bend from arms hanging: the spec's named risk
        if at_crotch > most:
            print("REPORTED %s: %s stretches x%.1f between her thighs" % (pose, name, at_crotch))
        if stretch > most and name in PIECES and pose in JUDGED_ON_RENDERS:
            print("REPORTED %s: %s stretches x%.1f" % (pose, name, stretch))
        elif (pct > 10 and name not in OVER) or stretch > most:  # the skin under OVER is partly gone, so check_outfit measures how it lies on her instead
            bad("%s: %s is %.1f%% inside skin, stretched x%.1f" % (pose, name, pct, stretch))
    showing = skin_showing(covered)
    if showing > SKIN_SHOWING_MOST:
        bad("%s: %d rays see skin her cloth should cover" % (pose, showing))
    print("POSE", pose, "skin seen %d" % showing, "neck %.2fmm" % (np.abs(gap).max() * 1000), " ".join(row))
rp.reset(arm)
if problems:
    raise RuntimeError("%d problems" % len(problems))
print("CHECK passed")
