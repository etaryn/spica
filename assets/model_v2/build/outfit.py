# Dresses her in the O2 outfit (docs/orbit/o2-outfit.md): a sleeveless high-neck top with a gold zip, a wide belt with a
# buckle and a hanging strap, a pleated skirt on its own bones, and briefs under it, in place of the hoodie and shorts.
# Runs on spica-v2-tpose.blend and saves spica-v2-outfit.blend. The top, belt and briefs are shells of her own skin
# carrying that skin's weights and arms-down shape, so they bend as she does; the skirt hangs from her hips.
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import base_mesh as bm
import clothes as cl
import palette as pal
import rig

OUTFIT = "parka"  # the bought Simple Parka Set refitted to her (parka.py); "o2" is the outfit built here, kept as the fallback
LOWER = "skirt"  # with "o2": "shorts" keeps her old denim shorts (built by clothes.py) instead of the skirt and briefs

# Placement on her T-pose body, in metres (x her left, y back, z up), measured with the outfit probe.
NECK_Y, NECK_Z, NECK_REACH, NECK_BAND = -0.015, 1.33, 0.047, 0.02  # her neck's middle front to back, its base, the reach of the neck cuts, the band up her neck
ARMHOLE = (0.155, 1.33, 0.12, 0.084)  # middle x, middle z, half-width, half-height of each armhole
TOP_HEM = 1.01  # the top ends under the belt
BELT_BOTTOM, BELT_TOP = 1.005, 1.045  # 4 cm round her waist (narrowest at 1.04)
BRIEFS_TOP = 0.95
LEG_LINE = (0.787, 0.88, 0.14, 0.03)  # the briefs' leg openings: height at her crotch, height at her hip's side, her hip's half-width, how much lower the line runs at the back
ZIP_BOTTOM = NECK_Z + NECK_BAND - 0.10
TOP_EASE, BELT_EASE, BRIEFS_EASE = 0.003, 0.011, 0.002  # each off her skin
EDGE_W = 0.005  # the edging round the armholes
WAISTBAND_W = 0.003  # the briefs' waistband line
BAND_RAMP = 0.02  # how far from an edge its distance is kept, for drawing bands along it
EDGE_STEP = 0.0005  # how finely an edge is sampled for that distance: well under a band's width
ZIP_TAPE = 0.008  # the zip's tape; its teeth are the middle 30%
SCRAP_MOST = 500  # faces in a patch of skin left between the removed parts, too small to be her neck, hands or legs: a scrap the cover test missed in a crease (her armpit, her waist), shut inside the parka
HIDE_RINGS = 1  # rings of skin kept under each edge: two let neck skin under the band fold through it as her head turns
ARM_BONES = ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")
LEG_BONES = ("UpperLeg", "LowerLeg", "Foot", "Toe")


def bone_weights(ob, bones):
    """Her weights as a points x bones table."""
    index = {b: j for j, b in enumerate(bones)}
    names = {g.index: g.name for g in ob.vertex_groups}
    W = np.zeros((len(ob.data.vertices), len(bones)))
    for v in ob.data.vertices:
        for g in v.groups:
            if names[g.group] in index:
                W[v.index, index[names[g.group]]] = g.weight
    return W


def carried(points, source, values, k=4):
    """Each point takes the blend of the values at its nearest source points."""
    tree = KDTree(len(source))
    for i, c in enumerate(source.tolist()):
        tree.insert(c, i)
    tree.balance()
    out = np.zeros((len(points),) + values.shape[1:])
    for i, c in enumerate(points.tolist()):
        found = tree.find_n(c, k)
        w = np.array([1 / (d + 1e-4) for _, _, d in found])
        out[i] = (values[[j for _, j, _ in found]] * w.reshape((-1,) + (1,) * (values.ndim - 1))).sum(0) / w.sum()
    return out


def neck_r(p):
    return np.hypot(p[:, 0], p[:, 1] - NECK_Y)


def top_field(p, arm_w):
    """Above 0 where the top is: up her neck to the band's top, outside the armholes and her arms, above its hem."""
    r = neck_r(p)
    neck = np.maximum(NECK_Z + NECK_BAND - p[:, 2], r - NECK_REACH)
    cx, cz, rx, rz = ARMHOLE
    hole = (np.hypot((np.abs(p[:, 0]) - cx) / rx, (p[:, 2] - cz) / rz) - 1) * min(rx, rz)
    hole = np.maximum(hole, NECK_REACH - r)  # the band round her neck stays whole
    return np.minimum.reduce([neck, hole, 0.5 - arm_w, p[:, 2] - TOP_HEM])


def belt_field(p):
    return np.minimum(BELT_TOP - p[:, 2], p[:, 2] - BELT_BOTTOM)


def briefs_field(p):
    """Above 0 over her hips, below the waistband and above a smooth line from her crotch up to each hip's side."""
    crotch, side, half, back = LEG_LINE
    line = crotch + (side - crotch) * np.clip(np.abs(p[:, 0]) / half, 0, 1) - back * np.clip((p[:, 1] - NECK_Y) / 0.08, 0, 1)
    return np.minimum(BRIEFS_TOP - p[:, 2], p[:, 2] - line)


def clip(points, faces, f):
    """The part of a sheet where f >= 0, cut exactly along f = 0."""
    pts, cut, out = list(points), {}, []

    def crossing(a, b):
        key = (min(a, b), max(a, b))
        if key not in cut:
            t = f[a] / (f[a] - f[b])
            cut[key] = len(pts)
            pts.append(points[a] + t * (points[b] - points[a]))
        return cut[key]

    for face in faces:
        for tri in ([face[0], face[i], face[i + 1]] for i in range(1, len(face) - 1)):
            keep = [f[v] >= 0 for v in tri]
            if all(keep):
                out.append(tri)
            elif any(keep):
                poly = []
                for k in range(3):
                    a, b = tri[k], tri[(k + 1) % 3]
                    if keep[k]:
                        poly.append(a)
                    if keep[k] != keep[(k + 1) % 3]:
                        poly.append(crossing(a, b))
                out.append(poly)
    pts = np.array(pts)
    used = sorted({v for p in out for v in p})
    remap = {v: i for i, v in enumerate(used)}
    return pts[used], [[remap[v] for v in p] for p in out]


def welded(points, faces, dist=0.0002):
    """Merges points closer than dist and drops the sliver faces that leaves (where a cut passed almost through a point)."""
    b = bmesh.new()
    try:
        added = [b.verts.new(tuple(c)) for c in points.tolist()]
        for f in faces:
            if len(set(f)) >= 3:
                try:
                    b.faces.new([added[i] for i in f])
                except ValueError:  # the same face twice
                    pass
        bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=dist)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges[:], dist=dist)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
        b.verts.index_update()
        return np.array([v.co[:] for v in b.verts]), [[v.index for v in f.verts] for f in b.faces]
    finally:
        b.free()


def normals_of(points, faces):
    me = bpy.data.meshes.new("outfit_temp")
    me.from_pydata(points.tolist(), [], faces)
    me.update()
    n = np.empty(len(points) * 3, np.float32)
    me.vertex_normals.foreach_get("vector", n)
    bpy.data.meshes.remove(me)
    return n.reshape(-1, 3).astype(float)


def edge_field(points, faces, mask):
    """Each point's distance to the sheet's open edge where both ends of an edge are masked, as 1 at the edge falling
    to 0 at BAND_RAMP. The material switches colour where it crosses band_cut(width): a distance blends evenly across
    a triangle, so the band's edge stays clean on a coarse mesh."""
    count = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            count[k] = count.get(k, 0) + 1
    samples = []
    for (a, b), c in count.items():
        if c == 1 and mask[a] and mask[b]:
            steps = max(2, int(np.ceil(np.linalg.norm(points[b] - points[a]) / EDGE_STEP)) + 1)
            samples += [points[a] + (points[b] - points[a]) * s for s in np.linspace(0, 1, steps)]
    if not samples:
        raise ValueError("edge_field: no open edge left by the mask; check the placement heights")
    tree = KDTree(len(samples))
    for i, c in enumerate(samples):
        tree.insert(c.tolist(), i)
    tree.balance()
    d = np.array([tree.find(c)[2] for c in points.tolist()])
    return np.clip(1 - d / BAND_RAMP, 0, 1)


def band_cut(width):
    return 1 - width / BAND_RAMP


def set_attr(ob, name, values):
    a = ob.data.attributes.get(name) or ob.data.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(values, np.float32))


class Skin:
    """Her skin at rest: points, weights, arms-down shift; cuts shells from it and dresses them."""

    def __init__(self, body, arm):
        self.body, self.arm = body, arm
        self.co = bm.get_co(body)
        self.bones = [b.name for b in arm.data.bones]
        self.W = bone_weights(body, self.bones)
        down = np.empty(len(self.co) * 3)
        body.data.shape_keys.key_blocks["arms_down"].data.foreach_get("co", down)
        self.down = down.reshape(-1, 3) - self.co

    def cols(self, words):
        return [j for j, b in enumerate(self.bones) if any(k in b for k in words)]

    def share(self, p, words):
        """How much of each point's weight belongs to the bones named by words."""
        return carried(p, self.co, self.W[:, self.cols(words)].sum(1))

    def piece(self, field, ease):
        """A shell of her skin where field > 0, cut cleanly along its edge and pushed off her by ease (metres per
        point). Returns the rest points on her skin, the shell's points and its faces."""
        p, faces = cl.skin_piece(self.body, field(self.co) > -0.03, ())
        p, faces = welded(*clip(p, faces, field(p)))  # no smoothing: each point stays on her skin, so it bends exactly as her skin does
        return p, p + normals_of(p, faces) * ease(p)[:, None], faces

    def dress(self, name, on_skin, shell, faces, material, line, W=None, down=None):
        """The piece as an object on her rig, with her skin's weights and arms-down shape unless given."""
        ob = cl.garment(name, shell, faces, np.zeros(len(shell)), np.zeros(len(shell)), material, line, levels=0)
        W = rig.finish(carried(on_skin, self.co, self.W)) if W is None else W
        rig.write_group(ob, W, self.bones)
        rig.attach(ob, self.arm)
        down = carried(on_skin, self.co, self.down) if down is None else down
        ob.shape_key_add(name="Basis", from_mix=False)
        ob.shape_key_add(name="arms_down", from_mix=False).data.foreach_set("co", (shell + down).ravel())
        return ob


SKIRT_TOP, SKIRT_HEM, HIP_Z = 1.025, 0.75, 0.86  # the skirt's waist (inside the belt), its hem, the widest part of her hips
FLARE = 1.10  # the hem's distance from her middle, as a share of her hips'
SKIRT_EASE, HIP_CLEAR, UNDER_BELT = 0.003, 0.01, 0.006  # the waist off her skin; how far the skirt stays off her hips on the way down
PLEATS, PLEAT_DEPTH, ROWS = 24, 0.008, 24  # rows fine enough that her light crosses each pleat smoothly, not in triangles
PHASES = (0.0, 0.33, 0.66, 0.93, 0.999)  # columns across one knife pleat; the last two make the narrow band along its fold, where it turns under
CHAINS = 12
LEG_STEPS = 6  # how many places along her thigh its size is measured, for keeping the skirt off it


def profile(angles, values, bins=48):
    """Her outline round a centre: the largest value per angle bin, closed and smoothed."""
    index = ((angles + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    found = np.array([values[index == b].max() if (index == b).any() else np.nan for b in range(bins)])
    centres = (np.arange(bins) + 0.5) / bins * 2 * np.pi - np.pi
    known = ~np.isnan(found)
    filled = np.interp(centres, centres[known], found[known], period=2 * np.pi)
    smooth = np.convolve(np.r_[filled[-2:], filled, filled[:2]], np.ones(5) / 5, mode="valid")
    return lambda a: np.interp(a, centres, smooth, period=2 * np.pi)


def skirt_points(skin):
    """The skirt's points (rows x columns), each point's (t down the skirt, angle, pleat phase), the middle it flares
    from, and the radius function without pleats."""
    co = skin.co[skin.W[:, skin.cols(ARM_BONES)].sum(1) < 0.2]
    centre = co[np.abs(co[:, 2] - SKIRT_TOP) < 0.006, :2].mean(0)

    def outline(z):
        ring = co[np.abs(co[:, 2] - z) < 0.006]
        d = ring[:, :2] - centre
        return profile(np.arctan2(d[:, 1], d[:, 0]), np.hypot(d[:, 0], d[:, 1]), bins=96)  # fine bins: a coarse bin's largest radius stands proud of her sides

    waist, hips = outline(SKIRT_TOP), outline(HIP_Z)
    body_at = {round(z, 5): outline(z) for z in np.linspace(SKIRT_TOP, SKIRT_HEM, ROWS + 1)}  # her waist under the belt, her hips, then her thighs

    def radius(t, a):
        z = SKIRT_TOP + (SKIRT_HEM - SKIRT_TOP) * t
        out = np.clip((BELT_BOTTOM - z) / (BELT_BOTTOM - SKIRT_HEM), 0, 1)  # it flares only below the belt
        r = waist(a) + SKIRT_EASE + (hips(a) * FLARE - waist(a) - SKIRT_EASE) * out**0.8
        inside = body_at.get(round(z, 5))
        if inside is None:
            return r
        clear = UNDER_BELT + (HIP_CLEAR - UNDER_BELT) * np.clip((BELT_BOTTOM - z) / 0.03, 0, 1)  # tucked under the belt's edge, then 1 cm off her
        return np.maximum(r, inside(a) + clear)

    rows = []
    for t in np.linspace(0, 1, ROWS + 1):
        for k in range(PLEATS):
            for ph in PHASES:
                a = -np.pi + (k + ph) * 2 * np.pi / PLEATS
                r = radius(t, a) + PLEAT_DEPTH * t**0.7 * ph
                rows.append((centre[0] + r * np.cos(a), centre[1] + r * np.sin(a), SKIRT_TOP + (SKIRT_HEM - SKIRT_TOP) * t, t, a, ph))
    rows = np.array(rows)
    return rows[:, :3], rows[:, 3], rows[:, 4], rows[:, 5], centre, radius


def add_bone(arm, name, head, tail, parent):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        b = arm.data.edit_bones.new(name)
        b.head, b.tail, b.use_connect = tuple(head), tuple(tail), False
        b.parent = arm.data.edit_bones[parent]
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")


def build_skirt(skin, line):
    """The pleated skirt, its 12 chains of bones, its weights (her skin's at the waist, the chains' below) and the
    thigh colliders rig_poses.settle_skirt pushes it off."""

    pts, t, ang, ph, centre, radius = skirt_points(skin)
    cols = PLEATS * len(PHASES)
    faces = [[j * cols + i, (j + 1) * cols + i, (j + 1) * cols + (i + 1) % cols, j * cols + (i + 1) % cols] for j in range(ROWS) for i in range(cols)]
    names = []
    for c in range(CHAINS):
        a = -np.pi + 2 * np.pi * (c + 0.5) / CHAINS
        joints = [np.array([centre[0] + radius(s, a) * np.cos(a), centre[1] + radius(s, a) * np.sin(a), SKIRT_TOP + (SKIRT_HEM - SKIRT_TOP) * s]) for s in (0, 1 / 3, 2 / 3, 1)]
        for k in range(3):
            name = "J_Sec_Skirt%02d_%d" % (c, k)
            add_bone(skin.arm, name, joints[k], joints[k + 1], "J_Bip_C_Hips" if k == 0 else "J_Sec_Skirt%02d_%d" % (c, k - 1))
            names.append(name)
    skin.bones = [b.name for b in skin.arm.data.bones]
    skin.W = np.hstack([skin.W, np.zeros((len(skin.W), len(names)))])  # her skin has no weight on the new bones
    index = {b: j for j, b in enumerate(skin.bones)}
    chainW = np.zeros((len(pts), len(skin.bones)))
    u = ((ang + np.pi) / (2 * np.pi) * CHAINS - 0.5) % CHAINS
    c0, f = np.floor(u).astype(int), u - np.floor(u)
    along = np.stack([np.clip(1 - np.abs(t - (k + 0.5) / 3) * 3, 0, 1) for k in range(3)], 1)
    along[t < 1 / 6, 0] = 1
    along[t > 5 / 6, 2] = 1
    along /= along.sum(1, keepdims=True)
    for k in range(3):
        for chain, share in ((c0, 1 - f), ((c0 + 1) % CHAINS, f)):
            cols_k = [index["J_Sec_Skirt%02d_%d" % (c, k)] for c in chain]
            chainW[np.arange(len(pts)), cols_k] += share * along[:, k]
    waist_row = pts[: cols]
    column = np.arange(len(pts)) % cols
    skinW = carried(waist_row, skin.co, skin.W)[column]
    s = cl.smooth_steps(-pts[:, 2], -BELT_BOTTOM, -(BELT_BOTTOM - 0.05))[:, None]  # her skin's weights under the belt, the chains' from 5 cm below it
    W = rig.finish((1 - s) * skinW + s * chainW)
    down = carried(waist_row, skin.co, skin.down)[column]
    cloth = cl.cloth_material("skirt", pal.SKIRT, pal.SKIRT_SHADE, pal.SKIRT_SHADE, pal.SKIRT_SHADE, soft=cl.CLOTH_SOFT, ends=(pal.PLEAT, pal.PLEAT_SHADE))
    ob = skin.dress("skirt", pts, pts, faces, cloth, line, W=W, down=down)
    set_attr(ob, "fade_t", (ph > 0.95).astype(float))
    # Each pleat's fold is a crease, so her light changes there as on real pressed cloth, rather than smearing round it.
    e = np.empty(len(ob.data.edges) * 2, np.int64)
    ob.data.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    fold = (ph[e[:, 0]] > 0.99) | (ph[e[:, 0]] < 0.01)
    sharp = ob.data.attributes.get("sharp_edge") or ob.data.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    sharp.data.foreach_set("value", fold & (e[:, 0] % cols == e[:, 1] % cols))  # the upright edges along each fold
    skin.arm["skirt_bones"] = json.dumps([["J_Sec_Skirt%02d_%d" % (c, k) for k in range(3)] for c in range(CHAINS)])
    skin.arm["skirt_legs"] = measure_legs(skin)
    return ob, pts, W, down


def measure_legs(skin):
    """Her thighs' size, for keeping a hem off them (rig_poses.settle_skirt): [bone, [radius at even steps from hip to
    knee]] for each leg, as JSON."""
    legs = []
    for side in "LR":
        bone = skin.arm.data.bones["J_Bip_%s_UpperLeg" % side]
        head, tail = np.array(bone.head_local), np.array(bone.tail_local)
        on = skin.co[skin.W[:, skin.cols(("%s_UpperLeg" % side,))].sum(1) > 0.5]
        d = tail - head
        s_ = np.clip((on - head) @ d / (d @ d), 0, 1)
        dist = np.linalg.norm(on - (head + s_[:, None] * d), axis=1)
        steps = np.linspace(0, 1, LEG_STEPS)
        radii = [float(np.percentile(dist[np.abs(s_ - x) < 0.6 / (LEG_STEPS - 1)], 95)) for x in steps]  # her thigh, tapering to the knee
        legs.append(["J_Bip_%s_UpperLeg" % side, radii])
    return json.dumps(legs)


BUCKLE_X, BUCKLE = 0.039, (0.030, 0.032, 0.003)  # across from her middle (her left), width, height, thickness
STRAP_W, STRAP_LEN, STRAP_T, STRAP_OFF = 0.016, 0.10, 0.003, 0.011  # the hanging strap end, and how far it lies off the skirt
CHARM_R, CHARM_T = 0.011, 0.0025
PULL = (0.005, 0.0015, 0.012)
LINE_THIN = 0.00045  # the outline on the small pieces


def box(centre, size):
    """An axis-aligned box: its points and faces."""
    c = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * np.array(size) / 2 + centre
    return c, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def star(centre, radius, thick):
    """A five-pointed star facing forward (-y), thick front to back."""
    a = np.pi / 2 + np.arange(10) * np.pi / 5
    r = np.where(np.arange(10) % 2 == 0, radius, radius * 0.45)
    ring = np.stack([r * np.cos(a), np.zeros(10), r * np.sin(a)], 1) + centre
    pts = np.vstack([ring - [0, thick / 2, 0], ring + [0, thick / 2, 0], [centre - [0, thick / 2, 0], centre + [0, thick / 2, 0]]])
    faces = [[i, (i + 1) % 10, 20] for i in range(10)] + [[10 + (i + 1) % 10, 10 + i, 21] for i in range(10)] + [[i, 10 + i, 10 + (i + 1) % 10, (i + 1) % 10] for i in range(10)]
    return pts, faces


def strip(path, width, thick):
    """A flat strap along a path of points, its face toward -y."""
    pts = []
    for c in path:
        for dx in (-width / 2, width / 2):
            for dy in (-thick / 2, thick / 2):
                pts.append(c + [dx, dy, 0])
    n = len(path)
    faces = []
    for i in range(n - 1):
        a, b = 4 * i, 4 * (i + 1)
        faces += [[a, a + 2, b + 2, b], [a + 1, b + 1, b + 3, a + 3], [a, b, b + 1, a + 1], [a + 2, a + 3, b + 3, b + 2]]
    faces += [[0, 1, 3, 2], [4 * (n - 1), 4 * (n - 1) + 2, 4 * (n - 1) + 3, 4 * (n - 1) + 1]]
    return np.array(pts), [f[::-1] for f in faces]  # wound so each face points outward


def front_of(points, faces, x, z, lift):
    """The point on a shell's front at (x, z), lifted off it toward the camera."""
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=False)
    hit = tree.ray_cast((x, -0.5, z), (0, 1, 0))[0]
    return np.array([x, hit.y - lift, z])


def small_piece(skin, name, parts, rest, W, down, line, own=None):
    """A small piece from (points, faces, slot) parts (slot 0 its own cloth, 1 gold), weighted and shaped like the
    nearest points of the shell under it."""
    pts = np.concatenate([p for p, _, _ in parts])
    faces, slots, base = [], [], 0
    for p, f, slot in parts:
        faces += [[base + i for i in face] for face in f]
        slots += [slot] * len(f)
        base += len(p)
    metal = bpy.data.materials.get("outfit_metal") or cl.cloth_material("outfit_metal", pal.ZIP, pal.ZIP_DARK, pal.ZIP, pal.ZIP_DARK, cut=0.9, soft=cl.CLOTH_SOFT)
    own = own or bpy.data.materials["belt"]
    if set(slots) == {1}:
        ob = cl.garment(name, pts, faces, np.zeros(len(pts)), np.zeros(len(pts)), metal, line, levels=0)
    else:
        ob = cl.garment(name, pts, faces, np.zeros(len(pts)), np.zeros(len(pts)), own, line, levels=0, second=metal, slots=slots)
    ob.modifiers["outline"].thickness = LINE_THIN
    rig.write_group(ob, rig.finish(carried(pts, rest, W)), skin.bones)
    rig.attach(ob, skin.arm)
    ob.shape_key_add(name="Basis", from_mix=False)
    ob.shape_key_add(name="arms_down", from_mix=False).data.foreach_set("co", (pts + carried(pts, rest, down)).ravel())
    return ob


def scraps(body, hidden):
    """The faces of each patch of skin left between the hidden faces that is smaller than SCRAP_MOST."""
    b = bmesh.new()
    try:
        b.from_mesh(body.data)
        b.faces.ensure_lookup_table()
        seen, out = set(hidden), []
        for f0 in b.faces:
            if f0.index in seen:
                continue
            patch, stack = [], [f0]
            seen.add(f0.index)
            while stack:
                f = stack.pop()
                patch.append(f.index)
                for g in (g for e in f.edges for g in e.link_faces):
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
            if len(patch) < SCRAP_MOST:
                out += patch
        return out
    finally:
        b.free()


def hide_covered(body, covered, outfit):
    """Marks the skin under the clothes for removal (drape.py removes it), keeping a ring of it under each edge. Under
    the parka, small scraps of skin left between the removed parts go too."""
    seen = bm.grow(~covered, bm.edges_of(body), HIDE_RINGS)
    body["hidden_faces"] = [f.index for f in body.data.polygons if not any(seen[v] for v in f.vertices)]
    if outfit == "parka":
        left = scraps(body, body["hidden_faces"])
        print("OUTFIT scraps of skin shut inside it:", len(left), "faces")
        body["hidden_faces"] = sorted(list(body["hidden_faces"]) + left)
    print("OUTFIT", outfit, "outfit made; skin to remove under it:", len(body["hidden_faces"]), "faces")
    bpy.ops.wm.save_as_mainfile(filepath=str(bm.ROOT / "spica-v2-outfit.blend"))


def main():
    body, arm = bpy.data.objects["Body"], bpy.data.objects["Armature"]
    shorts = ["shorts", "shorts_cuff_L", "shorts_cuff_R"]
    gone = ["hoodie", "zip_strip", "zip_slider"] + (shorts if OUTFIT == "parka" or LOWER == "skirt" else [])
    for name in gone:
        bpy.data.objects.remove(bpy.data.objects[name])
    skin = Skin(body, arm)
    line = bpy.data.materials["outline_cloth"]
    if OUTFIT == "parka":
        import parka

        hide_covered(body, parka.dress(skin, line), "parka")
        return
    on_top = lambda p: top_field(p, skin.share(p, ARM_BONES))  # noqa: E731

    top_cloth = cl.cloth_material("top", pal.TOP, pal.TOP_SHADE, pal.TOP_SHADE, pal.TOP_SHADE, soft=cl.CLOTH_SOFT, ends=(pal.EDGE, pal.EDGE_SHADE), ends_cut=band_cut(EDGE_W))
    top_rest, top_shell, top_faces = skin.piece(on_top, lambda p: TOP_EASE + 0.0025 * np.clip((p[:, 2] - NECK_Z) / NECK_BAND, 0, 1))  # the high neck stands a little off her neck toward its top
    top_W, top_down = rig.finish(carried(top_rest, skin.co, skin.W)), carried(top_rest, skin.co, skin.down)
    top = skin.dress("top", top_rest, top_shell, top_faces, top_cloth, line, W=top_W, down=top_down)
    rim = (top_rest[:, 2] < NECK_Z + NECK_BAND - 0.003) & (top_rest[:, 2] > TOP_HEM + 0.003)  # the armholes: not the neck's top or the hem
    set_attr(top, "fade_t", edge_field(top_rest, top_faces, rim))

    belt_cloth = cl.cloth_material("belt", pal.BELT, pal.BELT_SHADE, pal.BELT_SHADE, pal.BELT_SHADE, soft=cl.CLOTH_SOFT)
    belt_rest, belt_shell, belt_faces = skin.piece(belt_field, lambda p: np.full(len(p), BELT_EASE))
    belt_W, belt_down = rig.finish(carried(belt_rest, skin.co, skin.W)), carried(belt_rest, skin.co, skin.down)
    skin.dress("belt", belt_rest, belt_shell, belt_faces, belt_cloth, line, W=belt_W, down=belt_down)

    covered = (top_field(skin.co, skin.W[:, skin.cols(ARM_BONES)].sum(1)) > 0) | (belt_field(skin.co) > 0)
    if LOWER == "skirt":
        skirt, under_rest, under_W, under_down = build_skirt(skin, line)
        under_faces = [list(f.vertices) for f in skirt.data.polygons]
        briefs_cloth = cl.cloth_material("briefs", pal.BRIEFS, pal.BRIEFS_SHADE, pal.BRIEFS_SHADE, pal.BRIEFS_SHADE, soft=cl.CLOTH_SOFT, ends=(pal.EDGE, pal.EDGE_SHADE), ends_cut=band_cut(WAISTBAND_W))
        rest, shell, faces = skin.piece(briefs_field, lambda p: np.full(len(p), BRIEFS_EASE))
        briefs = skin.dress("briefs", rest, shell, faces, briefs_cloth, line)
        set_attr(briefs, "fade_t", edge_field(rest, faces, rest[:, 2] > BRIEFS_TOP - 0.003))
        covered |= briefs_field(skin.co) > 0
    else:  # the fallback: the strap hangs over her shorts and moves with them
        shorts = bpy.data.objects["shorts"]
        under_rest, under_faces = bm.get_co(shorts), [list(f.vertices) for f in shorts.data.polygons]
        under_W, under_down = bone_weights(shorts, skin.bones), np.zeros_like(under_rest)

    tape = np.array([front_of(top_shell, top_faces, 0.0, z, 0.0008) for z in np.linspace(NECK_Z + NECK_BAND - 0.002, ZIP_BOTTOM, 16)])
    z_pts, z_faces = strip(tape, ZIP_TAPE, 0.001)
    zipper_ob = small_piece(skin, "zip", [(z_pts, z_faces, 0)], top_rest, top_W, top_down, line, own=cl.cloth_material("zip_tape", pal.TOP_SHADE, pal.TOP_SHADE, pal.TOP_SHADE, pal.TOP_SHADE, soft=cl.CLOTH_SOFT, metal=(pal.ZIP, pal.ZIP_DARK)))
    set_attr(zipper_ob, "zip_across", (np.arange(len(z_pts)) // 2 % 2).astype(float))  # 0 on one long edge, 1 on the other: the teeth run down the middle
    set_attr(zipper_ob, "zip_along", z_pts[:, 2])
    pull_at = front_of(top_shell, top_faces, 0.0, ZIP_BOTTOM, PULL[1] / 2 + 0.0015) - [0, 0, PULL[2] / 2]
    small_piece(skin, "zip_pull", [(*box(pull_at, PULL), 1)], top_rest, top_W, top_down, line)
    mid_z = (BELT_TOP + BELT_BOTTOM) / 2
    at = front_of(belt_shell, belt_faces, BUCKLE_X, mid_z, BUCKLE[2] / 2 + 0.0005)
    plate, plate_f = box(at, (BUCKLE[0], BUCKLE[2], BUCKLE[1]))  # width, thickness (front to back), height
    inner, inner_f = box(at - [0, BUCKLE[2] / 2 + 0.0004, 0], (BUCKLE[0] * 0.55, 0.0008, BUCKLE[1] * 0.6))
    small_piece(skin, "buckle", [(plate, plate_f, 1), (inner, inner_f, 0)], belt_rest, belt_W, belt_down, line)
    tree = BVHTree.FromPolygons(under_rest.tolist(), under_faces, all_triangles=False)
    path = []
    for z in np.linspace(BELT_BOTTOM - 0.002, BELT_BOTTOM - 0.002 - STRAP_LEN, 24):
        hit = tree.ray_cast((BUCKLE_X + 0.012, -0.5, z), (0, 1, 0))[0]
        path.append(np.array([BUCKLE_X + 0.012, hit.y - STRAP_OFF, z]))
    s_pts, s_faces = strip(np.array(path), STRAP_W, STRAP_T)
    c_pts, c_faces = star(path[-1] - [0, STRAP_T, CHARM_R + 0.003], CHARM_R, CHARM_T)
    small_piece(skin, "strap", [(s_pts, s_faces, 0), (c_pts, c_faces, 1)], under_rest, under_W, under_down, line)

    hide_covered(body, covered, LOWER)

if __name__ == "__main__":
    main()
