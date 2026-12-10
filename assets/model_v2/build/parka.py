# Dresses her in the bought Simple Parka Set (ボブキャット工房, docs/orbit/o2-parka.md): its oversized parka and its
# denim cut to shorts, refitted from the Michella version to her body. Called by outfit.py when OUTFIT is "parka".
# The fit is bone matching, the way an outfit is moved onto an avatar it was not made for: each of the outfit's body
# parts is carried from its bone onto hers, then pushed just off her skin, and its weights are renamed to her bones.
# Its licence forbids distributing the modified model: the files are read from the git-ignored references folder and
# what is made from them lives only in the git-ignored blends, the local VRM and renders.
import json
import re
import tarfile
import zipfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import base_mesh as bm
import clothes as cl
import materials as mt
import palette as pal
import drape
import rig
import rig_poses as rp
from outfit import add_bone, bone_weights, carried, measure_legs, normals_of

SET = bm.ROOT.parent / "references" / "outfits" / "simple_parka_set"  # the zips as bought
UNPACKED = SET / "unpacked"
PACKS = ("Simple_Parka_Set_Michella_Ver1.00", "Simple_Parka_Set_Material_Ver1.01")
ASSETS = "Assets/Bobcat_Shops/Simple_Parka/"
PARKA_FBX = ASSETS + "Michella/Model/Simple Parka_Michella.fbx"
DENIM_FBX = ASSETS + "Michella/Model/Simple Denim_Michella.fbx"
PARKA_MAP = ASSETS + "_Texture/Parka/SimpleParka_WH.png"  # the white parka, tinted by the palette
PAINTED_FOLDS = 0.6  # how far the parka map's painted fold shading is lifted to white: at full strength, on a pale
# cloth it doubles the modelled folds and their toon shadow, and the parka reads over-folded
DENIM_MAP = ASSETS + "_Texture/Denim/Simple_Denim_Black.png"  # and the black denim
DENIM_MASK = ASSETS + "_Texture/Mask/SimpleDenim_Alpha_Mask.png"  # white where the denim shows, black where it is cut away (its frayed threads)
DENIM_SHAPES = {"Hot Pants": 1.0}  # the denim cut to shorts; the parka keeps its own shape

SIZE = 0.9  # the parka and shorts a size down on her, as the cut is loose for her slim waist and arms: scales them across, and their length past her joints, as grading a size does
SLEEVE = 0.85  # her sleeves' girth against the rest of the parka's size: her arms are slimmer than the avatars it was cut for (1.7x her upper arm, 2.4x her forearm)
EASE = 0.003  # how far each layer stays off the one under it
LIFT_ROUNDS, PUSH_BLUR = 6, 4  # lifts off the layer under, each faded out over this many rings of its neighbours
BLUR_RATE = 0.5  # how far each blur round moves a point's lift toward its neighbours' average
OVER = 0.02  # points over places on her skin this close are over the same place (wider than the shorts' biggest faces)
ROUNDING = 1e-4  # metres a lift may miss by
COVER_REACH = {"denim": 0.025, "parka": 0.08}  # skin this close under a layer, looking straight out from her, is covered by it: the shorts sit tight (any further, and the inside of one thigh would be covered by the shorts on the other), the parka hangs loose
SHOWS_FROM = 0.3  # skin this much on those bones shows
RAY_START = 0.0005  # the cover test looks out from just above her skin, so it doesn't hit the skin it starts on
IN_FRONT = (0.0, -1.0, 1.1)  # a point a metre in front of her chest, to tell which way her skin's faces turn
SKIN_SHOWS = ("Neck", "Head", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")  # never removed: the collar and cuffs move off them
DOWN_ROUNDS = 4  # rounds of lifting her sleeves off her sides with her arms down
TIGHT_FADE = 0.02  # cloth this far further off her than EASE has fully its own weights, not her skin's
CHAIN_SHARE = 0.5  # a point weighted at least this much to the parka's hem chains swings free, so covers nothing
SEE_THROUGH = 0.5  # a face whose mask averages below this is mostly cut away; her toon look has no cut-outs, so it goes
LEGWEAR = "stocking"  # her own legwear under the parka's hem: the parka rests EASE over it as over the shorts
SLEEVE_SMOOTH = 4  # rounds of smoothing over her sleeves' modelled folds, so they read under her hard toon shading
TAUBIN = (0.5, -0.53)  # each round smooths by the first, then pushes back out by the second, so the sleeve keeps its girth (Taubin 1995)
ARM_SEGMENTS = ("UpperArm", "LowerArm", "Hand")
COLLAPSED = 0.5  # a face a shape key shrinks below this share of its area is gone in that shape (the shorts' cut-off legs; their faces shrink below 30%, the shorts' own keep 90-110%)


def unpack():
    """The two packs this needs, out of the bought zips and their Unity packages (a tar of <guid>/pathname and
    <guid>/asset pairs), into the ignored unpacked folder. Done once; paths that would leave the folder are refused."""
    for pack in PACKS:
        done = UNPACKED / (pack + ".done")
        if done.exists():
            continue
        with zipfile.ZipFile(SET / (pack + ".zip")) as z:
            inner = next(n for n in z.namelist() if n.endswith(".unitypackage"))
            target = UNPACKED / "zip" / inner.replace("\\", "/").split("/")[-1]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(inner))
        with tarfile.open(target, "r:gz") as tf:
            members = {m.name.lstrip("./"): m for m in tf.getmembers()}
            for name, m in members.items():
                if not name.endswith("/pathname"):
                    continue
                path = tf.extractfile(m).read().decode("utf-8").splitlines()[0].strip()
                asset = members.get(name[: -len("pathname")] + "asset")
                out = (UNPACKED / path).resolve()
                if asset is None or UNPACKED.resolve() not in out.parents:
                    continue
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(tf.extractfile(asset).read())
        done.write_text("ok")


def load(path):
    """An outfit fbx as (armature, mesh). Blender's importer rejects in-between shapes, which this set uses only for
    its roll-up animation, so those shape channels are left out."""
    from io_scene_fbx import import_fbx

    original = import_fbx.blen_read_shapes

    def simple_only(fbx_tmpl, fbx_data, objects, me, scene):
        return original(fbx_tmpl, [d for d in fbx_data if len(d[3]) <= 1] if fbx_data else fbx_data, objects, me, scene)

    import_fbx.blen_read_shapes = simple_only
    try:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(UNPACKED / path))
    finally:
        import_fbx.blen_read_shapes = original
    new = [o for o in bpy.data.objects if o not in before]
    return next(o for o in new if o.type == "ARMATURE"), next(o for o in new if o.type == "MESH"), new


def shaped_points(ob, values):
    """The mesh's points in world space with these shape keys mixed in."""
    p = bm.get_co(ob)
    keys = ob.data.shape_keys
    if keys:
        basis = p.copy()
        for name, v in values.items():
            k = np.empty(len(p) * 3, np.float32)
            keys.key_blocks[name].data.foreach_get("co", k)
            p += v * (k.reshape(-1, 3) - basis)
    m = np.array(ob.matrix_world)
    return p @ m[:3, :3].T + m[:3, 3]


def side_and_base(name):
    """("L" | "R" | "", the name without its side or numbering): "Upper_arm.L" -> ("L", "Upper_arm")."""
    found = re.search(r"[._](L|R)(?=$|[._])", name)
    side = found.group(1) if found else ""
    base = (name[: found.start()] + name[found.end():]) if found else name
    return side, re.sub(r"[._]?\d+$", "", base).rstrip("._")


# Where each of the outfit's parts sits: a segment from one joint to the next, on its skeleton and on hers.
# (her head joint, her tail joint, its head joint, its tail joint, across, matched): across names the scale of her size
# to its, measured below; matched segments are stretched to her length, the rest keep that scale along them too.
SEGMENTS = {
    "Hips": ("C_Hips", "C_Spine", "Hips", "Spine", "hips", True),
    "Spine": ("C_Spine", "C_Chest", "Spine", "Chest", "torso", True),
    "Chest": ("C_Chest", "C_Neck", "Chest", "Neck", "torso", True),
    "Neck": ("C_Neck", "C_Head", "Neck", "Head", "height", True),
    "Shoulder": ("Shoulder", "UpperArm", "Shoulder", "Upper_arm", "torso", True),
    "UpperArm": ("UpperArm", "LowerArm", "Upper_arm", "Lower_arm", "arms", True),
    "LowerArm": ("LowerArm", "Hand", "Lower_arm", "Hand", "arms", True),
    "Hand": ("Hand", "Hand", "Hand", "Hand", "arms", False),
    "UpperLeg": ("UpperLeg", "LowerLeg", "Upper_leg", "Lower_leg", "hips", True),
    "LowerLeg": ("LowerLeg", "Foot", "Lower_leg", "Foot", "hips", True),
    "Foot": ("Foot", "ToeBase", "Foot", "Toe", "hips", True),
}
# Each of the outfit's weight groups: (the segment it moves with, her bone it becomes). "Chest" is shared between her
# Chest and UpperChest as her skin shares them; the hem chains become her own bones (hem_bone).
GROUPS = {
    "Hips_Parka": ("Hips", "J_Bip_C_Hips"), "Hips": ("Hips", "J_Bip_C_Hips"), "But": ("Hips", "J_Bip_C_Hips"),
    "Spine_Parka": ("Spine", "J_Bip_C_Spine"), "Spine": ("Spine", "J_Bip_C_Spine"),
    "Chest": ("Chest", "CHEST"), "Food": ("Chest", "J_Bip_C_UpperChest"), "Pstring": ("Chest", "J_Bip_C_UpperChest"),
    "Breast_Parka": ("Chest", "J_Sec_%s_Bust1"),
    "Shoulder": ("Shoulder", "J_Bip_%s_Shoulder"),
    "Upper_arm": ("UpperArm", "J_Bip_%s_UpperArm"), "Upper_Twist": ("UpperArm", "J_Bip_%s_UpperArm"),
    "Lower_arm": ("LowerArm", "J_Bip_%s_LowerArm"), "Lower_Twist": ("LowerArm", "J_Bip_%s_LowerArm"),
    "Hand": ("Hand", "J_Bip_%s_Hand"),
    "Upper_leg": ("UpperLeg", "J_Bip_%s_UpperLeg"), "Lower_leg": ("LowerLeg", "J_Bip_%s_LowerLeg"),
    "Foot": ("Foot", "J_Bip_%s_Foot"), "Toe": ("Foot", "J_Bip_%s_ToeBase"),
}
HEM = re.compile(r"^Parka_([FB][A-F])_([LR])\.00([1-3])$")  # the parka's hem: 22 chains of 3 bones round her
# The chains in order round her: front middle out to her left side, back from her left side to the middle and on round.
ROUND = [("F" + c, "L") for c in "ABCDE"] + [("B" + c, "L") for c in "FEDCBA"] + [("B" + c, "R") for c in "ABCDEF"] + [("F" + c, "R") for c in "EDCBA"]


def hem_bone(name):
    m = HEM.match(name)
    return m and "J_Sec_Parka_%s_%s_%s" % (m.group(1), m.group(2), m.group(3))


class Fit:
    """Carries points from the outfit's skeleton onto hers, one segment at a time: head onto head, turned to point the
    same way, stretched along to her length (where matched) and scaled across by how much bigger she is there."""

    def __init__(self, arm, theirs):
        mine = lambda n: np.array(arm.matrix_world @ arm.data.bones["J_Bip_" + n].head_local)  # noqa: E731
        tail = lambda n: np.array(arm.matrix_world @ arm.data.bones["J_Bip_" + n].tail_local)  # noqa: E731
        heads = {side_and_base(b.name): np.array(theirs.matrix_world @ b.head_local) for b in theirs.data.bones}
        tails = {side_and_base(b.name): np.array(theirs.matrix_world @ b.tail_local) for b in theirs.data.bones}
        their = lambda s, n: heads[(s, n)]  # noqa: E731
        # Her size against the outfit's: across her shoulders (her chest and arms' girth), across her hips, and her height to the neck.
        self.across = {
            "torso": mine("L_UpperArm")[0] / their("L", "Upper_arm")[0],
            "hips": mine("L_UpperLeg")[0] / their("L", "Upper_leg")[0],
            "height": mine("C_Neck")[2] / their("", "Neck")[2],
        }
        self.across = {k: v * SIZE for k, v in self.across.items()}
        self.across["arms"] = self.across["height"] * SLEEVE
        self.segments = {}
        for seg, (h, t, th, tt, across, matched) in SEGMENTS.items():
            for side in ("L", "R") if seg not in ("Hips", "Spine", "Chest", "Neck") else ("",):
                at = (lambda n: "%s_%s" % (side, n)) if side else (lambda n: n)
                her_h, their_h = mine(at(h)), their(side, th)
                if h == t:  # the hand: from its head toward its own tail
                    her_t, their_t = tail(at(h)), tails[(side, th)]
                else:
                    her_t, their_t = mine(at(t)), their(side, tt)
                self.segments[(side, seg)] = self.carry(her_h, her_t, their_h, their_t, self.across[across], matched)

    @staticmethod
    def carry(her_h, her_t, their_h, their_t, k, matched):
        d, e = their_t - their_h, her_t - her_h
        length, d, e = np.linalg.norm(d), d / np.linalg.norm(d), e / np.linalg.norm(e)
        turn = np.array(Vector(d).rotation_difference(Vector(e)).to_matrix())
        s = np.linalg.norm(her_t - her_h) / length if matched else k

        def move(p):
            q = p - their_h
            a = q @ d
            inside = np.clip(a, 0, length)
            along = s * inside + k * (a - inside)  # beyond the segment's ends it keeps her size, not its stretch
            return her_h + (k * (q - a[:, None] * d) + along[:, None] * d) @ turn.T

        return move

    def __call__(self, points, shares):
        """shares: {(side, segment): weight per point}; the points' carried places, blended by those weights."""
        out = np.zeros_like(points)
        total = np.zeros(len(points))
        for key, w in shares.items():
            if w.any():
                out += w[:, None] * self.segments[key](points)
                total += w
        lone = total < 1e-6  # unweighted points go with her hips
        out[lone] = self.segments[("", "Hips")](points[lone])
        total[lone] = 1
        return out / total[:, None]


def groups_of(ob):
    """{group name: weight per point}."""
    names = [g.name for g in ob.vertex_groups]
    W = bone_weights(ob, names)
    return {n: W[:, j] for j, n in enumerate(names) if W[:, j].any()}


def face_areas(points, faces):
    out = np.zeros(len(faces))
    for i, f in enumerate(faces):
        c = points[f]
        out[i] = 0.5 * sum(np.linalg.norm(np.cross(c[j] - c[0], c[j + 1] - c[0])) for j in range(1, len(f) - 1))
    return out


def drop_collapsed(ob, values):
    """Deletes the faces a shape key shrinks to slivers: they hide inside her in the shape the outfit was made for,
    but pushed off her skin they would show."""
    faces = faces_of(ob)
    gone = face_areas(shaped_points(ob, values), faces) < COLLAPSED * face_areas(shaped_points(ob, {}), faces)
    delete_faces(ob, np.where(gone)[0].tolist())
    print("PARKA", ob.name, "faces gone in its shape:", int(gone.sum()), "of", len(faces))


def drop_see_through(ob, mask):
    """Deletes the faces its cut-out mask mostly hides (the frayed threads along the shorts' edges)."""
    w, h = mask.size
    px = np.empty(w * h * 4, np.float32)
    mask.pixels.foreach_get(px)
    red = px.reshape(h, w, 4)[:, :, 0]
    uv = np.empty(len(ob.data.loops) * 2, np.float32)
    ob.data.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    at = lambda c: red[np.clip((c[:, 1] % 1) * h, 0, h - 1).astype(int), np.clip((c[:, 0] % 1) * w, 0, w - 1).astype(int)]  # noqa: E731
    gone = []
    for f in ob.data.polygons:
        corners = uv[f.loop_start : f.loop_start + f.loop_total]
        samples = np.vstack([corners, corners.mean(0, keepdims=True), (corners + corners.mean(0)) / 2])
        if at(samples).mean() < SEE_THROUGH:
            gone.append(f.index)
    delete_faces(ob, gone)
    print("PARKA", ob.name, "faces its mask cuts away:", len(gone))


def delete_faces(ob, indices):
    b = bmesh.new()
    try:
        b.from_mesh(ob.data)
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[b.faces[i] for i in indices], context="FACES")
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
        b.to_mesh(ob.data)
    finally:
        b.free()


def regroup(groups, before, after):
    """Weights for points a shape key has moved: each takes the weights of the unmoved cloth where it now lies (the
    shorts' cut-off legs, folded up to her thigh, would otherwise still follow her shins)."""
    names = list(groups)
    W = carried(after, before, np.stack([groups[n] for n in names], 1))
    return {n: W[:, j] for j, n in enumerate(names)}


def shares_of(groups):
    out = {}
    for name, w in groups.items():
        side, base = side_and_base(name)
        seg = "Hips" if HEM.match(name) else GROUPS[base][0]
        key = ("", seg) if seg in ("Hips", "Spine", "Chest", "Neck") else (side, seg)
        out[key] = out.get(key, 0) + w
    return out


class Skin_heights:
    """Heights over her skin: for each point, the place on her skin under it, which way is straight out there, and how
    far out it is (negative inside her). Her skin's faces all turn the same way, so out is out everywhere, as a
    garment's own faces (a parka with a pocket sewn over it) are not."""

    def __init__(self, points, faces):
        self.tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=False)
        loc, n, _, _ = self.tree.find_nearest(IN_FRONT)
        self.sign = 1.0 if (Vector(IN_FRONT) - loc).dot(n) > 0 else -1.0  # her skin's faces turn inward
        self.faces = faces

    def __call__(self, points):
        foot, out, height = np.zeros_like(points), np.zeros_like(points), np.zeros(len(points))
        for i, p in enumerate(points.tolist()):
            loc, n, _, _ = self.tree.find_nearest(p)
            n = Vector(n) * self.sign
            foot[i], out[i], height[i] = loc, n, (Vector(p) - loc).dot(n)
        return foot, out, height


def near_table(feet, radius):
    tree = KDTree(len(feet))
    for i, c in enumerate(feet.tolist()):
        tree.insert(c, i)
    tree.balance()
    return lambda c: [j for _, j, _ in tree.find_range(c, radius)]


def lift(points, edges, heights, under=None, hung=None):
    """Lifts a garment to EASE over her skin and, where it covers the layer under (its points), to EASE over that. Its
    own layers keep their order as layered cloth does: a point rises at least as far as any point under it, less the room
    between them past EASE, so an outer layer comes to rest on the one under it (a hood tucked under the parka's
    shoulders doesn't lift the shoulders with it). Cloth hanging from the hem chains (hung: its points) hangs as one
    piece, so it also rises as far as the cloth beside it over the same place has to. A point is under another when it
    is no further across her skin than it is lower. The lift fades out over its neighbours."""
    for _ in range(LIFT_ROUNDS):
        foot, out, height = heights(points)
        floor = np.full(len(points), EASE)
        if under is not None:
            u_foot, _, u_height = heights(under)
            near = near_table(u_foot, OVER)
            for i, f in enumerate(foot.tolist()):
                found = near(f)
                if found:
                    floor[i] = max(floor[i], u_height[found].max() + EASE)
        short = np.clip(floor - height, 0, None)
        if short.max() < ROUNDING:
            break
        near = near_table(foot, OVER)
        rise = short.copy()
        for i in np.argsort(height):
            found = np.array(near(foot[i].tolist()))
            gap = height[i] - height[found]
            under_it = np.abs(gap) >= np.linalg.norm(foot[found] - foot[i], axis=1)
            beside = found[~under_it]
            below = found[under_it & (gap > 0)]
            if hung is not None and hung[i]:
                rise[i] = max(rise[i], short[beside].max(initial=0.0))
            if len(below):
                rise[i] = max(rise[i], (rise[below] - np.clip(gap[under_it & (gap > 0)] - EASE, 0, None)).max())
        rise = bm.smooth_field(rise, edges, rise < ROUNDING, PUSH_BLUR, rate=BLUR_RATE)
        points = points + rise[:, None] * out
    return points, float(short.max())


def smooth_sleeves(points, edges, shares):
    """Smooths the sleeves' folds, each point by how much its arm carries it, so the smoothing fades out at her shoulder.
    Taubin's two steps a round: smoothing alone would shrink the sleeve round her arm."""
    arm = sum((w for (_, seg), w in shares.items() if seg in ARM_SEGMENTS), np.zeros(len(points)))[:, None]
    count = np.maximum(np.bincount(edges.ravel(), minlength=len(points)), 1)[:, None]
    for _ in range(SLEEVE_SMOOTH):
        for rate in TAUBIN:
            total = np.zeros_like(points)
            np.add.at(total, edges[:, 0], points[edges[:, 1]])
            np.add.at(total, edges[:, 1], points[edges[:, 0]])
            points = points + rate * arm * (total / count - points)
    return points


def her_weights(groups, skin, points, heights):
    """Her bones' weights for the outfit's points (a points x her-bones table): where the cloth lies on her, her own
    skin's weights under it, so it bends exactly as she does; where it hangs loose, the outfit's own weights renamed to
    her bones, as its maker shaped them; between, a blend. The hem chains keep their share."""
    index = {b: j for j, b in enumerate(skin.bones)}
    W = np.zeros((len(points), len(skin.bones)))
    chest, upper = index["J_Bip_C_Chest"], index["J_Bip_C_UpperChest"]
    pair = carried(points, skin.co, skin.W[:, [chest, upper]])
    upper_share = np.where(pair.sum(1) > 1e-6, pair[:, 1] / np.maximum(pair.sum(1), 1e-6), 1.0)  # off her torso: her UpperChest
    for name, w in groups.items():
        side, base = side_and_base(name)
        bone = hem_bone(name) or GROUPS[base][1]
        if bone == "CHEST":
            W[:, chest] += w * (1 - upper_share)
            W[:, upper] += w * upper_share
        else:
            W[:, index[bone % side if "%s" in bone else bone]] += w
    chains = np.array([b.startswith("J_Sec_Parka") for b in skin.bones])
    on_chains = W[:, chains].sum(1)
    own = W * ~chains
    own = own / np.maximum(own.sum(1, keepdims=True), 1e-9)
    tight = np.clip(1 - (heights(points)[2] - EASE) / TIGHT_FADE, 0, 1)[:, None]
    body = tight * carried(points, skin.co, skin.W) + (1 - tight) * own
    return rig.finish(W * chains + (1 - on_chains)[:, None] * body)


def add_hem_bones(skin, theirs, fit):
    """The parka's hem chains as her bones, carried onto her with her hips."""
    move = fit.segments[("", "Hips")]
    for b in sorted(theirs.data.bones, key=lambda b: b.name):
        name = hem_bone(b.name)
        if not name:
            continue
        ends = move(np.array([theirs.matrix_world @ b.head_local, theirs.matrix_world @ b.tail_local]))
        k = int(name[-1])
        add_bone(skin.arm, name, ends[0], ends[1], "J_Bip_C_Hips" if k == 1 else name[:-1] + str(k - 1))
    skin.bones = [b.name for b in skin.arm.data.bones]
    skin.W = np.pad(skin.W, ((0, 0), (0, len(skin.bones) - skin.W.shape[1])))
    skin.arm["skirt_bones"] = json.dumps([["J_Sec_Parka_%s_%s_%d" % (c, side, k) for k in (1, 2, 3)] for c, side in ROUND])
    skin.arm["skirt_legs"] = measure_legs(skin)
    skin.arm["skirt_on_hips"] = True  # the hem is sewn into the parka's body over her hips, not a skirt hanging from her waist


def dress_piece(name, ob, points, W, skin, material):
    """The imported mesh as her garment: its UVs kept, its points placed, on her rig with her arms-down shape."""
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.shape_key_clear()
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    ob.vertex_groups.clear()
    ob.name = ob.data.name = name
    bm.set_co(ob, points)
    ob.data.materials.clear()
    ob.data.materials.append(material)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.attributes.new("solid", "FLOAT", "POINT")  # all zero: thin cloth, lined inside
    mt.add_outline(ob, cl.OUTLINE_WIDTH)
    # The line thins as the cloth sinks into a fold, to nothing at the bottom of one, as toon outlines are painted per
    # point: the hull would otherwise poke through the folds' far side as dark crumples.
    group = ob.vertex_groups.new(name="outline_w")
    for i, w in enumerate((1 - cl.fold_depth(points, faces_of(ob), skin.body)).tolist()):
        group.add([i], w, "REPLACE")
    ob.modifiers["outline"].vertex_group = "outline_w"
    ob.modifiers["outline"].thickness_vertex_group = 0.0
    rig.write_group(ob, W, skin.bones)
    rig.attach(ob, skin.arm)
    ob.shape_key_add(name="Basis", from_mix=False)
    down = carried(points, skin.co, skin.down)
    ob.shape_key_add(name="arms_down", from_mix=False).data.foreach_set("co", (points + down).ravel())
    return ob


def posed_points(ob):
    """Its points where the armature and its shapes put them, without the outline hull."""
    hull = [m for m in ob.modifiers if m.type == "SOLIDIFY"]
    for m in hull:
        m.show_viewport = False
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    ev.to_mesh_clear()
    for m in hull:
        m.show_viewport = True
    m = np.array(ob.matrix_world)
    return a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def settle_arms_down(skin, parka, under):
    """Her resting pose: with her arms down, the parka's puffy sleeves would press into her sides. Lifts the posed
    parka off her posed skin and the shorts, and keeps the change in its arms-down shape (before the armature, so the
    armature carries it back to where it was lifted to)."""
    arm = skin.arm
    rp.lower_arms(arm, 1.0)
    body = posed_points(skin.body)
    assert len(body) == len(skin.co), "her skin's points changed under the armature"
    heights = Skin_heights(body, faces_of(skin.body))
    deform = {b.name: np.array(b.matrix @ b.bone.matrix_local.inverted()) for b in arm.pose.bones}
    blend = drape.blended_bones(parka, deform)
    key = parka.data.shape_keys.key_blocks["arms_down"]
    shape = np.empty(len(parka.data.vertices) * 3, np.float32)
    key.data.foreach_get("co", shape)
    shape = shape.reshape(-1, 3).astype(float)
    start = shape.copy()
    floor = posed_points(under)
    for _ in range(DOWN_ROUNDS):  # each round from where the last left it: the inverse of the blended bones is only near exact
        target, short = lift(posed_points(parka), bm.edges_of(parka), heights, under=floor)
        if short < ROUNDING:
            break
        shape += drape.rest_change(blend, shape, target)
        key.data.foreach_set("co", shape.astype(np.float32).ravel())
    rp.reset(arm)
    print("PARKA arms-down shape: sleeves lifted off her sides by up to %.1f mm, %.1f mm short at the last round" % (np.linalg.norm(shape - start, axis=1).max() * 1000, short * 1000))


def faces_of(ob):
    return [list(f.vertices) for f in ob.data.polygons]


def dress(skin):
    """Puts the parka and shorts on her; marks the skin they cover for removal (body["hidden_faces"])."""
    unpack()
    p_arm, parka, p_new = load(PARKA_FBX)
    d_arm, denim, d_new = load(DENIM_FBX)
    fit = Fit(skin.arm, p_arm)
    print("PARKA her size against the outfit's:", {k: round(v, 3) for k, v in fit.across.items()})
    heights = Skin_heights(skin.co, faces_of(skin.body))
    drop_see_through(denim, bpy.data.images.load(str(UNPACKED / DENIM_MASK)))
    drop_collapsed(denim, DENIM_SHAPES)
    d_shaped = shaped_points(denim, DENIM_SHAPES)
    d_groups = regroup(groups_of(denim), shaped_points(denim, {}), d_shaped)
    d_points, d_short = lift(fit(d_shaped, shares_of(d_groups)), bm.edges_of(denim), heights)
    p_groups = groups_of(parka)
    p_shares = shares_of(p_groups)
    p_fitted = smooth_sleeves(fit(shaped_points(parka, {}), p_shares), bm.edges_of(parka), p_shares)
    legwear = bpy.data.objects[LEGWEAR]
    l_points = np.array([(legwear.matrix_world @ v.co)[:] for v in legwear.data.vertices])
    l_points = l_points[l_points[:, 2] > p_fitted[:, 2].min() - OVER]  # only what the hem reaches
    chain = sum((w for n, w in p_groups.items() if HEM.match(n)), np.zeros(len(p_fitted)))
    p_points, p_short = lift(p_fitted, bm.edges_of(parka), heights, under=np.vstack([d_points, l_points]), hung=chain >= CHAIN_SHARE)
    print("PARKA still short of its ease (mm): shorts %.1f, parka %.1f" % (d_short * 1000, p_short * 1000))

    add_hem_bones(skin, p_arm, fit)
    parka_map = bpy.data.images.load(str(UNPACKED / PARKA_MAP))
    denim_map = bpy.data.images.load(str(UNPACKED / DENIM_MAP))
    tones = (pal.PAINTED_LIT, pal.PAINTED_SHADE, pal.PAINTED_LINING, pal.PAINTED_LINING_SHADE)
    p_tones = (pal.PARKA, pal.PARKA_SHADE, pal.PAINTED_LINING, pal.PAINTED_LINING_SHADE)
    p_mat = cl.cloth_material("parka", *p_tones, soft=cl.CLOTH_SOFT, image=parka_map, soften=PAINTED_FOLDS, dark=pal.PARKA_CORD)
    d_mat = cl.cloth_material("denim", *tones, soft=cl.CLOTH_SOFT, image=denim_map)
    d_mat["shade"] = pal.DENIM_SHADE  # the map is black denim: its line follows the cloth as painted, not the grey tint
    p_W, d_W = her_weights(p_groups, skin, p_points, heights), her_weights(d_groups, skin, d_points, heights)
    dress_piece("denim", denim, d_points, d_W, skin, d_mat)
    dress_piece("parka", parka, p_points, p_W, skin, p_mat)
    settle_arms_down(skin, parka, denim)
    for ob in p_new + d_new:
        if ob.name not in ("parka", "denim") and ob.name in bpy.data.objects:
            bpy.data.objects.remove(ob)

    # The skin under them: looking straight out from each point of her skin, a layer within reach covers it; the
    # parka's swinging hem covers nothing, nor does anything cover her neck, head or hands.
    out = normals_of(skin.co, heights.faces) * heights.sign
    body_of_parka = [f for f in faces_of(parka) if chain[f].mean() < CHAIN_SHARE]
    trees = [(BVHTree.FromPolygons(d_points.tolist(), faces_of(denim), all_triangles=False), COVER_REACH["denim"]),
             (BVHTree.FromPolygons(p_points.tolist(), body_of_parka, all_triangles=False), COVER_REACH["parka"])]
    shows = skin.share(skin.co, SKIN_SHOWS) > SHOWS_FROM
    covered = np.array([not shows[i] and any(t.ray_cast(Vector(p) + Vector(n) * RAY_START, Vector(n), r)[0] is not None for t, r in trees) for i, (p, n) in enumerate(zip(skin.co.tolist(), out.tolist()))])
    return covered
