# Her new outfit (option 1): implementation plan

> **Status 2026-12-07:** Tasks 1-6 are built and the code has moved on from the snippets below (skirt settling, edge bands, outline widths, pleat colours: see `outfit.py`, `rig_poses.py` and `DECISIONS.md`). Read the code, not these snippets. Task 7 onward is on hold while paid outfits are researched (`o2-outfit.md`).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace her cream hoodie and denim shorts with the night-sky casual outfit:
- a sleeveless navy high-neck top with a gold zip;
- a wide dark belt with a gold buckle and a hanging strap with a star charm;
- a pale pleated skirt;
- navy briefs under it.

Nothing clips when she moves.

**Architecture:**
- A new build stage, `assets/model_v2/build/outfit.py`, runs on her rigged T-pose (`spica-v2-tpose.blend`)
  and saves `spica-v2-outfit.blend`, which `drape.py` reads next.
- **Top, belt and briefs** are shells cut from her skin along smooth placement fields, carrying the skin's
  bone weights and `arms_down` shape.
- **The skirt** is modelled (rows of points round her, real knife pleats) and hangs on 12 chains of 3 new
  bones from her hips.
- `rig_poses.apply` pushes those chains off her thighs in every pose, so Blender stills and checks see her
  correctly. The player's springs come in stage 1.
- `LOWER = "skirt"` removes her shorts in this stage; `"shorts"` keeps them as the fallback.

**Tech Stack:**
- Blender 5.2 Python (bpy, bmesh, numpy, mathutils);
- the v2 build modules (`base_mesh`, `clothes`, `rig`, `rig_poses`, `palette`);
- the O2 exporter and three.js player.

**Spec:** `docs/orbit/o2-outfit.md`

## Global Constraints

- Colours (new palette entries):
  - top `#232C6E` / shadow `#161D4F`;
  - edging `#8E9BE0` / `#7280C8`;
  - belt `#20243F` / `#14172B`;
  - skirt `#E4E8F5` / `#C3CBE3`;
  - pleat lines `#232C6E`;
  - briefs `#232C6E` / `#161D4F`;
  - zip, buckle and charm `ZIP` / `ZIP_DARK`.
- Cyan stays off the outfit.
- Defaults to judge on the prototype:
  - neck band 3.5 cm, zip 10 cm, belt 4 cm;
  - skirt from about 1.00 m to 0.75 m, hem 1.5 times her hip width;
  - 24 pleats;
  - strap end 10 cm.
- Shorts are never worn with the skirt. Their code stays in `clothes.py`; `LOWER = "shorts"` in `outfit.py`
  restores them and skips the skirt and briefs.
- Every piece except the skirt is tight. Detail is drawn in the toon material (`clothes.cloth_material`),
  never built in as folds. The pleats are the skirt's real shape.
- Every file starts with a short plain-English header.
- `.blend`, `.vrm`, textures and renders stay git-ignored.
- Commit only when Ethan asks. Work on `main` (one repo since 2026-12-07).
- Placement is measured (probe step), not eyeballed. Ethan judges by renders.

## Review Focus

1. **Her hands and the hem.** With her arms down, her hands hang at |x| ≈ 0.22 m, about where a 1.5× hem
   reaches. Checked in Task 6's `arms_down` renders. If they cross, lower `FLARE` (constant only).
2. **The skirt in `sit`.** Her thighs swing up 90° into the skirt. The chain settle must lift the front
   chains clear. Pinned in Task 2: the skirt's sink count in `sit`.
3. **The skirt's waist under the belt in `twist` and `lean`.** The waist row takes her skin's weights;
   lower rows take chains parented to her hips, so a spine twist can open a gap under the belt. Pinned in
   Task 2: the belt-over-skirt layer test in those poses.
4. **The strap end over the skirt in `stride`.** The strap rides on the skirt's weights, so it moves with
   the skirt and stays outside it. Pinned in Task 2: the strap-over-skirt layer test.
5. **The arms-down shape on every shell.** Pinned in Task 2: each piece must carry an `arms_down` key, and
   `arms_down` is in the pose list.

---

### Task 1: Measure her body and add the colours

**Files:**
- Create (scratch): `<scratchpad>/outfit/probe_outfit.py`
- Modify: `assets/model_v2/build/palette.py` (after `ZIP_DARK`)

**Interfaces:**
- Produces: `pal.TOP`, `TOP_SHADE`, `EDGE`, `EDGE_SHADE`, `BELT`, `BELT_SHADE`, `SKIRT`, `SKIRT_SHADE`,
  `PLEAT`, `BRIEFS`, `BRIEFS_SHADE`; the measured numbers Task 3's constants take.

- [ ] **Step 1: Write the probe**

```python
# Scratch: prints the landmarks the outfit is placed by, on her rigged T-pose body.
# blender -b assets/model_v2/spica-v2-tpose.blend -P probe_outfit.py
import bpy
import numpy as np

body, arm = bpy.data.objects["Body"], bpy.data.objects["Armature"]
p = np.array([v.co[:] for v in body.data.vertices])
names = {g.index: g.name for g in body.vertex_groups}
part = {k: np.zeros(len(p)) for k in ("arm", "leg")}
for v in body.data.vertices:
    for g in v.groups:
        n = names[g.group]
        if any(k in n for k in ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")):
            part["arm"][v.index] += g.weight
        if any(k in n for k in ("UpperLeg", "LowerLeg", "Foot", "Toe")):
            part["leg"][v.index] += g.weight
for z in np.arange(1.30, 1.405, 0.01):
    ring = p[(np.abs(p[:, 2] - z) < 0.004) & (np.abs(p[:, 0]) < 0.07) & (np.abs(p[:, 1]) < 0.09)]
    if len(ring):
        print("NECK z %.2f centre_y %.4f half_width %.4f" % (z, (ring[:, 1].min() + ring[:, 1].max()) / 2, np.abs(ring[:, 0]).max()))
under = p[(part["arm"] > 0.5) & (np.abs(p[:, 0]) < 0.25)]
print("ARMPIT lowest arm point z %.4f" % under[:, 2].min())
for z in np.arange(0.80, 1.10, 0.02):
    ring = p[(np.abs(p[:, 2] - z) < 0.004) & (part["arm"] < 0.2)]
    print("TRUNK z %.2f half_width %.4f half_depth %.4f centre_y %.4f" % (z, np.abs(ring[:, 0]).max(), np.ptp(ring[:, 1]) / 2, (ring[:, 1].min() + ring[:, 1].max()) / 2))
crotch = p[(part["leg"] > 0.5) & (np.abs(p[:, 0]) < 0.02)]
print("CROTCH z %.4f" % crotch[:, 2].max())
for side in "LR":
    b = arm.data.bones["J_Bip_%s_UpperLeg" % side]
    print("UPPERLEG", side, np.round(arm.matrix_world @ b.head_local, 4), np.round(arm.matrix_world @ b.tail_local, 4))
s = np.array([v.co[:] for v in bpy.data.objects["stocking"].data.vertices])
print("STOCKING top z %.4f" % s[:, 2].max())
```

- [ ] **Step 2: Run it and write the numbers down**

Run: `"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b assets/model_v2/spica-v2-tpose.blend -P <scratchpad>/outfit/probe_outfit.py 2>&1 | grep -E "NECK|ARMPIT|TRUNK|CROTCH|UPPERLEG|STOCKING"`

Expected: one line per landmark. Read off:

| Constant | How to read it |
|---|---|
| `NECK_Y` | the neck's `centre_y` |
| `NECK_Z` | the lowest neck height before `half_width` grows fast into the shoulders |
| `NECK_REACH` | that `half_width` + 0.012 |
| `ARMHOLE` | centre x = `NECK_REACH` - 0.012 + 0.12, half-width 0.12, centre z `NECK_Z`, half-height `NECK_Z` - (`ARMPIT` + 0.01) |
| `WAIST_Z` | the `TRUNK` height with the smallest `half_width` |
| `BELT_BOTTOM`, `BELT_TOP` | `WAIST_Z` - 0.035 and `WAIST_Z` + 0.005 |
| `HIP_Z` | the widest `TRUNK` height below the waist |
| `SKIRT_HEM` | about 0.045 above `STOCKING` top |

- [ ] **Step 3: Add the colours to `palette.py`** (after `ZIP_DARK`)

```python
TOP = "232C6E"  # O2 outfit (docs/orbit/o2-outfit.md): the sleeveless top
TOP_SHADE = "161D4F"
EDGE = "8E9BE0"  # the top's edging, the briefs' waistband
EDGE_SHADE = "7280C8"
BELT = "20243F"
BELT_SHADE = "14172B"
SKIRT = "E4E8F5"
SKIRT_SHADE = "C3CBE3"
PLEAT = "232C6E"  # the line along each pleat's fold
BRIEFS = "232C6E"
BRIEFS_SHADE = "161D4F"
```

- [ ] **Step 4: Check the palette imports**

Run: `cd assets/model_v2/build && python -I -c "import palette as p; print(p.TOP, p.SKIRT, p.BELT, p.BRIEFS)"`

Expected: `232C6E E4E8F5 20243F 232C6E`

---

### Task 2: The outfit check (written first, fails)

**Files:**
- Create: `assets/model_v2/build/checks/check_outfit.py`

**Interfaces:**
- Consumes: objects `top`, `belt`, `skirt`, `briefs`, `buckle`, `strap`, `zip_pull` (Tasks 3–5); `rig_poses.apply` / `reset`.
- Produces: `OUTFIT <pose> ...` lines and `OUTFIT passed`; raises on any problem.

- [ ] **Step 1: Write the check**

```python
# Measures her O2 outfit and raises if a rule fails: every piece is there and the hoodie and shorts are gone, weights
# are clean, every piece carries her arms-down shape, and each layer stays outside what is under it, at rest and in
# every stress pose: the top and briefs off her skin, the belt over the top and the skirt's waist, the skirt off her
# legs, the strap on the skirt.
# Run: blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_outfit.py
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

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
problems = []


def bad(message):
    problems.append(message)
    print("PROBLEM", message)


def evaluated(ob):
    """Posed points and faces, without the outline hull."""
    hull = [m for m in ob.modifiers if m.type == "SOLIDIFY"]
    for m in hull:
        m.show_viewport = False
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    points = np.array([(ob.matrix_world @ v.co)[:] for v in me.vertices])
    faces = [list(f.vertices) for f in me.polygons]
    e.to_mesh_clear()
    for m in hull:
        m.show_viewport = True
    return points, faces


def sunk(top, unders, near):
    """How many of top's points lie inside the surfaces of the layers under it."""
    p, _ = evaluated(bpy.data.objects[top])
    pts, polys = [], []
    for name in unders:
        q, f = evaluated(bpy.data.objects[name])
        base = len(pts)
        pts.extend(q.tolist())
        polys.extend([[base + i for i in face] for face in f])
    tree = BVHTree.FromPolygons(pts, polys, all_triangles=False)
    count = 0
    for c in p:
        loc, normal, _, _ = tree.find_nearest(Vector(c), near)
        if loc is not None and (Vector(c) - loc).dot(normal) < -SINK_MOST:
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
        if n:
            bad("%s: %d %s points sink under the layer below" % (pose, n, top))
rp.reset(arm)
assert not problems, problems
print("OUTFIT passed")
```

- [ ] **Step 2: Run it on today's model to see it fail**

Run: `"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P assets/model_v2/build/checks/check_outfit.py 2>&1 | grep -E "PROBLEM|OUTFIT|AssertionError"`

Expected: FAIL, with `PROBLEM missing top` … `PROBLEM still there: hoodie` … `still there: shorts`.

---

### Task 3: The outfit stage: top, belt, briefs, the shorts switch

**Files:**
- Create: `assets/model_v2/build/outfit.py`
- Modify: `assets/model_v2/build/run.sh`:
  - stages `"accents tpose" "tpose drape"` become `"accents tpose" "tpose outfit" "outfit drape"`;
  - `WANT` gains `OUTFIT`.
- Modify: `assets/model_v2/build/drape.py`:
  - `main()` with no hoodie only removes covered skin;
  - the header names `spica-v2-outfit.blend`.

**Interfaces:**
- Consumes:
  - `cl.skin_piece(body, keep, cuts) -> (points, faces)`;
  - `cl.refined(points, faces, cuts) -> (points, normals, faces)`;
  - `cl.cloth_material(name, base, shade, lining, lining_shade, cut=1.10, soft=0.03, crease=None, metal=None, ends=None)`;
  - `cl.garment(name, verts, faces, solid, arm, material, line, levels=1, second=None, slots=None)`;
  - `cl.smooth_steps(x, a, b)`, `cl.CLOTH_SOFT`;
  - `rig.finish(W)`, `rig.write_group(ob, W, bones)`, `rig.attach(ob, arm)`;
  - `bm.get_co`, `bm.edges_of`, `bm.grow`, `bm.ROOT`.
- Produces:
  - objects `top`, `belt`, `briefs` (with weights, an `arms_down` key, and `fade_t`/zip attributes);
  - `body["hidden_faces"]`;
  - `class Skin` with `.co`, `.W`, `.bones`, `.down`, `.arm`, `.cols(words)`, `.piece(field, ease)`,
    `.dress(name, on_skin, shell, faces, material, line)`;
  - `carried(points, source, values, k=4)`;
  - `edge_mask(faces, n)`;
  - `band_near(points, mask, width)`;
  - constant `LOWER`.

- [ ] **Step 1: Write `outfit.py`** (constants from Task 1; the numbers below are the mockup's starting values)

```python
# Dresses her in the O2 outfit (docs/orbit/o2-outfit.md): a sleeveless high-neck top with a gold zip, a wide belt with a
# buckle and a hanging strap, a pleated skirt on its own bones, and briefs under it, in place of the hoodie and shorts.
# Runs on spica-v2-tpose.blend and saves spica-v2-outfit.blend. The top, belt and briefs are shells of her own skin
# carrying that skin's weights and arms-down shape, so they bend as she does; the skirt hangs from her hips.
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import base_mesh as bm
import clothes as cl
import palette as pal
import rig

LOWER = "skirt"  # "shorts" keeps her old denim shorts (built by clothes.py) instead of the skirt and briefs

# Placement on her T-pose body, in metres (x her left, y back, z up), measured with the outfit probe.
NECK_Y, NECK_Z, NECK_REACH, NECK_BAND = -0.03, 1.33, 0.055, 0.035  # her neck's middle front to back, its base, the reach of the neck cuts, the band up her neck
ARMHOLE = (0.163, 1.33, 0.12, 0.11)  # middle x, middle z, half-width, half-height of each armhole
TOP_HEM = 1.0  # the top ends under the belt
BELT_BOTTOM, BELT_TOP = 0.995, 1.035
BRIEFS_TOP = 0.95
ZIP_BOTTOM = NECK_Z + NECK_BAND - 0.10
TOP_EASE, BELT_EASE, BRIEFS_EASE = 0.002, 0.005, 0.0015  # each off her skin
EDGE_W = 0.005  # the edging round the armholes
ZIP_W = 0.02  # the zip's teeth are the middle 30% of this
HIDE_RINGS = 2  # rings of skin kept under each edge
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


def briefs_field(p, leg_w):
    """Above 0 over her hips, below the waistband, up to where her legs' bones take over (the crease of each leg)."""
    return np.minimum(BRIEFS_TOP - p[:, 2], 0.5 - leg_w)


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


def normals_of(points, faces):
    me = bpy.data.meshes.new("outfit_temp")
    me.from_pydata(points.tolist(), [], faces)
    me.update()
    n = np.empty(len(points) * 3, np.float32)
    me.vertex_normals.foreach_get("vector", n)
    bpy.data.meshes.remove(me)
    return n.reshape(-1, 3).astype(float)


def edge_mask(faces, n):
    """Which points lie on the sheet's open edge."""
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


def band_near(points, mask, width):
    """1 within width of the masked points, fading to 0 over 0.8 mm."""
    tree = KDTree(int(mask.sum()))
    for i, c in enumerate(points[mask].tolist()):
        tree.insert(c, i)
    tree.balance()
    d = np.array([tree.find(c)[2] for c in points.tolist()])
    return np.clip((width - d) / 0.0008, 0, 1)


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
        p, _, faces = cl.refined(p, faces, 1)
        p, faces = clip(p, faces, field(p))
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


def main():
    body, arm = bpy.data.objects["Body"], bpy.data.objects["Armature"]
    gone = ["hoodie", "zip_strip", "zip_slider"] + (["shorts", "shorts_cuff_L", "shorts_cuff_R"] if LOWER == "skirt" else [])
    for name in gone:
        bpy.data.objects.remove(bpy.data.objects[name])
    skin = Skin(body, arm)
    line = bpy.data.materials["outline_cloth"]
    on_top = lambda p: top_field(p, skin.share(p, ARM_BONES))  # noqa: E731

    top_cloth = cl.cloth_material("top", pal.TOP, pal.TOP_SHADE, pal.TOP_SHADE, pal.TOP_SHADE, soft=cl.CLOTH_SOFT, metal=(pal.ZIP, pal.ZIP_DARK), ends=(pal.EDGE, pal.EDGE_SHADE))
    rest, shell, faces = skin.piece(on_top, lambda p: np.full(len(p), TOP_EASE))
    top = skin.dress("top", rest, shell, faces, top_cloth, line)
    rim = edge_mask(faces, len(rest)) & (rest[:, 2] < NECK_Z + NECK_BAND - 0.003) & (rest[:, 2] > TOP_HEM + 0.003)
    set_attr(top, "fade_t", band_near(rest, rim, EDGE_W))
    front = rest[:, 1] < NECK_Y
    set_attr(top, "zip_across", np.where(front & (rest[:, 2] > ZIP_BOTTOM), np.clip(rest[:, 0] / ZIP_W + 0.5, 0, 1), 0.0))
    set_attr(top, "zip_along", rest[:, 2])

    belt_cloth = cl.cloth_material("belt", pal.BELT, pal.BELT_SHADE, pal.BELT_SHADE, pal.BELT_SHADE, soft=cl.CLOTH_SOFT)
    rest, shell, faces = skin.piece(belt_field, lambda p: np.full(len(p), BELT_EASE))
    skin.dress("belt", rest, shell, faces, belt_cloth, line)

    covered = (top_field(skin.co, skin.W[:, skin.cols(ARM_BONES)].sum(1)) > 0) | (belt_field(skin.co) > 0)
    if LOWER == "skirt":
        briefs_cloth = cl.cloth_material("briefs", pal.BRIEFS, pal.BRIEFS_SHADE, pal.BRIEFS_SHADE, pal.BRIEFS_SHADE, soft=cl.CLOTH_SOFT, ends=(pal.EDGE, pal.EDGE_SHADE))
        on_briefs = lambda p: briefs_field(p, skin.share(p, LEG_BONES))  # noqa: E731
        rest, shell, faces = skin.piece(on_briefs, lambda p: np.full(len(p), BRIEFS_EASE))
        briefs = skin.dress("briefs", rest, shell, faces, briefs_cloth, line)
        set_attr(briefs, "fade_t", band_near(rest, edge_mask(faces, len(rest)) & (rest[:, 2] > BRIEFS_TOP - 0.003), 0.003))
        covered |= briefs_field(skin.co, skin.W[:, skin.cols(LEG_BONES)].sum(1)) > 0
    seen = bm.grow(~covered, bm.edges_of(body), HIDE_RINGS)
    body["hidden_faces"] = [f.index for f in body.data.polygons if not any(seen[v] for v in f.vertices)]
    print("OUTFIT", LOWER, "outfit made; skin to remove under it:", len(body["hidden_faces"]), "faces")
    bpy.ops.wm.save_as_mainfile(filepath=str(bm.ROOT / "spica-v2-outfit.blend"))


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: `drape.py` without a hoodie.** At the top of `main()`:

```python
    body = bpy.data.objects["Body"]
    if "hoodie" not in bpy.data.objects:  # the O2 outfit has nothing to simulate: only the skin it covers goes
        rig.delete_faces(body, list(body["hidden_faces"]))
        del body["hidden_faces"]
        bpy.ops.wm.save_as_mainfile(filepath=str(bm.ROOT / "spica-v2-drape.blend"))
        return
```

Header's first line: `# Makes her hoodie respond to her arms, or with the O2 outfit only removes the skin it covers. Runs on spica-v2-outfit.blend and saves spica-v2-drape.blend.`

- [ ] **Step 3: `run.sh`**

```sh
WANT="HEIGHT|HEAD|RIG|DRAPE|EXPR|LIDS|DREW|TBODY|TPOSE|FIT|OUTFIT|zip |hair_ponytail tip|Error|Traceback|  File"
...
for stage in "head shoulders" "shoulders clothes" "clothes hair" "hair accents" "accents tpose" "tpose outfit" "outfit drape" "drape expressions"; do
```

- [ ] **Step 4: Run from the T-pose on** (this sequence is used again below as "the tail build")

```sh
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; M=assets/model_v2
"$B" -b $M/spica-v2-tpose.blend --python-exit-code 1 -P $M/build/outfit.py 2>&1 | grep -E "OUTFIT|Error|Traceback"
"$B" -b $M/spica-v2-outfit.blend --python-exit-code 1 -P $M/build/drape.py 2>&1 | grep -E "RIG|Error|Traceback"
"$B" -b $M/spica-v2-drape.blend --python-exit-code 1 -P $M/build/expressions.py 2>&1 | grep -E "EXPR|Error|Traceback"
"$B" -b $M/spica-v2.blend --python-exit-code 1 -P $M/build/expr2_lids.py 2>&1 | grep -E "LIDS|Error|Traceback"
python -I $M/build/expr2_draw.py
```

Expected: `OUTFIT skirt outfit made; skin to remove under it: N faces`, `RIG hidden skin removed: N faces`, no tracebacks.

- [ ] **Step 5: Look.**

```sh
"$B" -b $M/spica-v2.blend --python-exit-code 1 -P o2/export/blender_still.py -- full <scratchpad>/outfit/t3_full.png
```

Read the image. Tune constants only (re-run Step 4) until:
- the neck band is 3.5 cm up her neck;
- the armholes are cut in toward the neck as in `o2/renders/outfit_skirts_mockup.png` option 1;
- the zip is 10 cm;
- the belt sits at her waist.

The check still fails on `missing skirt`.

---

### Task 4: The skirt on its own bones, settled per pose

**Files:**
- Modify: `assets/model_v2/build/outfit.py` (constants, `profile`, `skirt_points`, `add_bone`, `build_skirt`; the call in `main()`)
- Modify: `assets/model_v2/build/rig_poses.py`:
  - `point`, `settle_skirt`, `SKIRT_CLEAR`;
  - `apply` calls `settle_skirt` last in both branches.

**Interfaces:**
- Consumes: `Skin`, `carried`, `set_attr` (Task 3).
- Produces:
  - object `skirt` (attribute `fade_t` = pleat lines);
  - bones `J_Sec_Skirt{c:02d}_{k}` (c 0–11, k 0–2);
  - `arm["skirt_chains"] = 12`;
  - `arm["skirt_legs"]` = JSON `[[bone, radius], ...]`;
  - `rig_poses.settle_skirt(arm)`;
  - `build_skirt(skin, line) -> (ob, rest_points, W, down)`, used by Task 5.

- [ ] **Step 1: Add to `outfit.py`**

```python
SKIRT_TOP, SKIRT_HEM, HIP_Z = 1.0, 0.75, 0.85  # the skirt's waist (under the belt), its hem, the widest part of her hips
FLARE = 1.5  # the hem's distance from her middle, as a share of her hips'
SKIRT_EASE, HIP_CLEAR = 0.0035, 0.01  # the waist off her skin; how far the skirt stays off her hips on the way down
PLEATS, PLEAT_DEPTH, ROWS = 24, 0.008, 12
PHASES = (0.0, 0.33, 0.66, 0.93, 0.999)  # columns across one knife pleat; the last two make the narrow line along its fold
CHAINS = 12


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
        return profile(np.arctan2(d[:, 1], d[:, 0]), np.hypot(d[:, 0], d[:, 1]))

    waist, hips = outline(SKIRT_TOP), outline(HIP_Z)
    above_crotch = [z for z in np.linspace(SKIRT_TOP, SKIRT_HEM, ROWS + 1) if z > HIP_Z - 0.03]
    body_at = {round(z, 5): outline(z) for z in above_crotch}

    def radius(t, a):
        z = SKIRT_TOP + (SKIRT_HEM - SKIRT_TOP) * t
        r = waist(a) + SKIRT_EASE + (hips(a) * FLARE - waist(a) - SKIRT_EASE) * t**0.8
        inside = body_at.get(round(z, 5))
        return np.maximum(r, inside(a) + HIP_CLEAR) if inside is not None and t > 0 else r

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
    import json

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
    s = cl.smooth_steps(t, 0.0, 0.2)[:, None]
    W = rig.finish((1 - s) * skinW + s * chainW)
    down = carried(waist_row, skin.co, skin.down)[column]
    cloth = cl.cloth_material("skirt", pal.SKIRT, pal.SKIRT_SHADE, pal.SKIRT_SHADE, pal.SKIRT_SHADE, soft=cl.CLOTH_SOFT, ends=(pal.PLEAT, pal.PLEAT))
    ob = skin.dress("skirt", pts, pts, faces, cloth, line, W=W, down=down)
    set_attr(ob, "fade_t", (ph > 0.95).astype(float))
    legs = []
    for side in "LR":
        bone = skin.arm.data.bones["J_Bip_%s_UpperLeg" % side]
        head, tail = np.array(bone.head_local), np.array(bone.tail_local)
        on = skin.co[skin.W[:, skin.cols(("%s_UpperLeg" % side,))].sum(1) > 0.5]
        d = tail - head
        s_ = np.clip((on - head) @ d / (d @ d), 0, 1)
        dist = np.linalg.norm(on - (head + s_[:, None] * d), axis=1)
        legs.append(["J_Bip_%s_UpperLeg" % side, float(np.percentile(dist, 95))])
    skin.arm["skirt_chains"] = CHAINS
    skin.arm["skirt_legs"] = json.dumps(legs)
    return ob, pts, W, down
```

In `main()`, inside `if LOWER == "skirt":` before the briefs:

```python
        skirt, skirt_rest, skirt_W, skirt_down = build_skirt(skin, line)
```

The skirt goes before the briefs. `Skin.dress` writes weights for `skin.bones`, which `build_skirt` extends, so later pieces get the longer table.

- [ ] **Step 2: Add to `rig_poses.py`**

```python
SKIRT_CLEAR = 0.012  # how far the skirt's chains stay off the surface of her thighs


def point(arm, pb, direction):
    """Turns a bone about its head so it points this way (armature space)."""
    head = pb.head.copy()
    turn = (pb.tail - pb.head).normalized().rotation_difference(Vector(direction).normalized())
    pb.matrix = Matrix.Translation(head) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def settle_skirt(arm):
    """Pushes each skirt chain off her thighs in the pose she is in, bone by bone from her waist down."""
    if "skirt_legs" not in arm:
        return
    bpy.context.view_layer.update()
    caps = [(arm.pose.bones[n].head.copy(), arm.pose.bones[n].tail.copy(), r + SKIRT_CLEAR) for n, r in json.loads(arm["skirt_legs"])]
    for c in range(int(arm["skirt_chains"])):
        for k in range(3):
            pb = arm.pose.bones["J_Sec_Skirt%02d_%d" % (c, k)]
            for _ in range(6):
                tail = pb.tail.copy()
                push = Vector((0, 0, 0))
                for a, b, r in caps:
                    ab = b - a
                    q = a + ab * max(0.0, min(1.0, (tail - a).dot(ab) / ab.dot(ab)))
                    d = tail - q
                    if 1e-6 < d.length < r:
                        push += d.normalized() * (r - d.length)
                if push.length < 1e-4:
                    break
                point(arm, pb, tail + push - pb.head)
```

`apply` ends with `settle_skirt(arm)` in both branches. Make the `LOWERED` branch call `lower_arms(...)`, then `settle_skirt(arm)`, then `return`, and add `settle_skirt(arm)` after the `POSES` loop.

`rig_poses.py` already imports `json`, `Matrix`, `Quaternion` and `math`; add `Vector` to its mathutils import if it's missing.

- [ ] **Step 3: Tail build (Task 3 Step 4), then the check**

Run: `"$B" -b $M/spica-v2.blend --python-exit-code 1 -P $M/build/checks/check_outfit.py 2>&1 | grep -E "PROBLEM|OUTFIT"`

Expected: it gets past `missing skirt`. It still fails on `buckle`, `strap`, `zip_pull`, and prints no sink lines yet. Comment out those three names in `PIECES` for one run to see the layer counts. Then:
- `skirt 0` should hold in every pose. If not, read where (print the sunk points' z and angle) and fix the cause:
  - in `stride`/`sit`: `SKIRT_CLEAR`, `FLARE`, or the settle's push;
  - in `twist`: the waist blend range in `build_skirt` (`smooth_steps(t, 0, 0.2)`).
- Never loosen the check.
- Restore `PIECES`.

- [ ] **Step 4: Look.** Render full-body stills at rest and in `stride` and `sit`:

```sh
for pose in arms_down stride sit; do "$B" -b $M/spica-v2.blend --python-exit-code 1 -P o2/export/blender_still.py -- full <scratchpad>/outfit/t4_$pose.png $pose; done
```

Read them:
- the pleats;
- the pleat lines;
- the flare against the mockup;
- her hands against the hem (Review Focus 1).

---

### Task 5: Buckle, strap end with star charm, zip pull

**Files:**
- Modify: `assets/model_v2/build/outfit.py` (constants, `box`, `star`, `strip`, `small_piece`; calls in `main()`)

**Interfaces:**
- Consumes:
  - `Skin`, `carried`, `set_attr`;
  - the `belt` and `top` objects' rest shells (keep `belt_rest, belt_shell, belt_faces` and `top_rest, top_shell, top_faces` from Task 3 under those names);
  - `skirt_rest, skirt_W, skirt_down` from Task 4.
- Produces: objects `buckle`, `strap`, `zip_pull`, each weighted and with an `arms_down` key.

- [ ] **Step 1: Add to `outfit.py`**

```python
BUCKLE_X, BUCKLE = 0.039, (0.030, 0.032, 0.003)  # across from her middle (her left), width, height, thickness
STRAP_W, STRAP_LEN, STRAP_T, STRAP_OFF = 0.016, 0.10, 0.003, 0.004  # the hanging strap end, and how far it lies off the skirt
CHARM_R, CHARM_T = 0.007, 0.002
PULL = (0.005, 0.0015, 0.012)
LINE_THIN = 0.0006  # the outline on the small pieces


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
    return np.array(pts), faces


def front_of(points, faces, x, z, lift):
    """The point on a shell's front at (x, z), lifted off it toward the camera."""
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=False)
    hit = tree.ray_cast((x, -0.5, z), (0, 1, 0))[0]
    return np.array([x, hit.y - lift, z])


def small_piece(skin, name, parts, rest, W, down, line):
    """A small piece from (points, faces, slot) parts (slot 0 its own cloth, 1 gold), weighted and shaped like the
    nearest points of the shell under it."""
    pts = np.concatenate([p for p, _, _ in parts])
    faces, slots, base = [], [], 0
    for p, f, slot in parts:
        faces += [[base + i for i in face] for face in f]
        slots += [slot] * len(f)
        base += len(p)
    metal = bpy.data.materials.get("outfit_metal") or cl.cloth_material("outfit_metal", pal.ZIP, pal.ZIP_DARK, pal.ZIP, pal.ZIP_DARK, cut=0.9, soft=cl.CLOTH_SOFT)
    own = bpy.data.materials["belt"]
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
```

- [ ] **Step 2: Build them in `main()`.**
  - Keep the shells under names: `top_rest, top_shell, top_faces` and `belt_rest, belt_shell, belt_faces` at
    their `skin.piece` calls, and use those names in their `dress` and attribute lines.
  - Compute each shell's weights once and pass them to `dress`:
    `top_W = rig.finish(carried(top_rest, skin.co, skin.W))` and `top_down = carried(top_rest, skin.co, skin.down)`.
  - Same for the belt (`belt_W`, `belt_down`).
  - Then, before the hidden-skin lines:

```python
    pull_at = front_of(top_shell, top_faces, 0.0, ZIP_BOTTOM, PULL[1] / 2 + 0.0005) - [0, 0, PULL[2] / 2]
    small_piece(skin, "zip_pull", [(*box(pull_at, PULL), 1)], top_rest, top_W, top_down, line)
    mid_z = (BELT_TOP + BELT_BOTTOM) / 2
    at = front_of(belt_shell, belt_faces, BUCKLE_X, mid_z, BUCKLE[2] / 2 + 0.0005)
    plate, plate_f = box(at, BUCKLE)
    inner, inner_f = box(at - [0, BUCKLE[2] / 2 + 0.0004, 0], (BUCKLE[0] * 0.55, 0.0008, BUCKLE[1] * 0.6))
    small_piece(skin, "buckle", [(plate, plate_f, 1), (inner, inner_f, 0)], belt_rest, belt_W, belt_down, line)
    if LOWER == "skirt":
        tree = BVHTree.FromPolygons(skirt_rest.tolist(), [list(f.vertices) for f in skirt.data.polygons], all_triangles=False)
        path = []
        for z in np.linspace(BELT_BOTTOM - 0.002, BELT_BOTTOM - 0.002 - STRAP_LEN, 10):
            hit = tree.ray_cast((BUCKLE_X + 0.012, -0.5, z), (0, 1, 0))[0]
            path.append(np.array([BUCKLE_X + 0.012, hit.y - STRAP_OFF, z]))
        s_pts, s_faces = strip(np.array(path), STRAP_W, STRAP_T)
        c_pts, c_faces = star(path[-1] - [0, STRAP_T, CHARM_R + 0.003], CHARM_R, CHARM_T)
        small_piece(skin, "strap", [(s_pts, s_faces, 0), (c_pts, c_faces, 1)], skirt_rest, skirt_W, skirt_down, line)
```

With `LOWER = "shorts"` the strap hangs over the shorts instead: build its path the same way against the shorts'
shell (`bm.get_co(bpy.data.objects["shorts"])` and its faces) with the shorts' weights (`bone_weights(shorts, skin.bones)`).

- [ ] **Step 3: Tail build, then the check**

Run: `"$B" -b $M/spica-v2.blend --python-exit-code 1 -P $M/build/checks/check_outfit.py 2>&1 | grep -E "PROBLEM|OUTFIT"`

Expected: twelve `OUTFIT <pose> top 0 briefs 0 belt 0 skirt 0 strap 0` lines, then `OUTFIT passed`. Fix causes,
never the check.

---

### Task 6: Prototype renders for Ethan (gate)

**Files:**
- Modify: `o2/export/check_vrm.py:30`: `("Body", "hoodie", "zip_strip")` → `("Body", "top", "belt")`
- Modify: `o2/export/export_vrm.py:25`: `BIG` gains `"top": 2048, "skirt": 2048`
- Modify: `o2/views.json`: add `fullq` (as `full` with `"az": 25`) and `reelfull` (as `full` with `"fov": 24, "look": "reel"`). One line each, the file's style, Prettier-clean.

**Interfaces:**
- Consumes: `spica-v2.blend` from Task 5.
- Produces: `o2/renders/outfit_proto.png` for Ethan.

- [ ] **Step 1: Full rebuild from nothing.** Expected:
  - no `STOPPED`;
  - the `OUTFIT` and `RIG hidden skin removed` lines appear;
  - `renders/current/full.png` is written.

Run: `sh assets/model_v2/build/run.sh`

- [ ] **Step 2: Outfit check.** Expected: `OUTFIT passed`.

Run: `"$B" -b $M/spica-v2.blend --python-exit-code 1 -P $M/build/checks/check_outfit.py 2>&1 | grep -E "PROBLEM|OUTFIT"`

- [ ] **Step 3: Stress poses, full body**

```sh
for pose in arms_down arms_up arms_overhead twist stride sit; do
  "$B" -b $M/spica-v2.blend --python-exit-code 1 -P o2/export/blender_still.py -- full <scratchpad>/outfit/poses/$pose.png $pose 2>&1 | grep -E "Error|Traceback"
done
python -I $M/build/sheet.py <scratchpad>/outfit/poses.png 2400 6 <scratchpad>/outfit/poses/*.png
```

- [ ] **Step 4: O2 export and player views**

Run: `sh o2/export/run.sh reel reelq full fullq reelfull`

Expected:
- `check_vrm` prints `ok: ...`;
- the `<view>_vs.png` files show the player matching Blender;
- the skirt hangs at its rest shape in the player (springs come in stage 1).

- [ ] **Step 5: One sheet for Ethan.**
  - Row 1: `reelfull.png`, `full_blender.png`, `fullq_blender.png`, `reel.png`.
  - Row 2: `poses.png`.
  - Save as `o2/renders/outfit_proto.png`, open it, and tell Ethan what he's looking at:
    - what's static (the skirt and strap are set per pose, not swinging yet);
    - the defaults he can change.

**STOP: Ethan's changes come here.** Apply them as constant changes in `outfit.py` or `palette.py`, then repeat Steps 1–5.

---

### Task 7: Finish (after Ethan approves the prototype)

**Files:**
- `outfit.py`:
  - belt stitching: a `fade_t` band 2 mm in from both belt edges, `ends` in `BELT_SHADE`;
  - drop the hoodie removal, and the shorts removal when `clothes.py` stops building them for the skirt.
- `clothes.py`:
  - stop building the hoodie and its zip: remove the block in `main()` from `p = load_reference()` through
    `zipper.build(...)`, and the functions only it uses;
  - keep `cloth_material`, `garment`, `skin_piece`, `refined`, `smooth_steps`, the socks and sneakers, and the
    shorts code;
  - the shorts need `fitted`/`sheet_faces` from `offset_shell(*shorts_shell(body))`.
- `tpose.py`:
  - `CARRIED` without `hoodie`, `zip_strip`, `zip_slider`;
  - remove `hoodie_shift_for`, `settle_pouch` and the hoodie branch;
  - remove the `covered_faces` call and `body["hidden_faces"]`.
- `drape.py`: only the no-hoodie branch. Header: `# Removes the skin her outfit covers. Runs on spica-v2-outfit.blend and saves spica-v2-drape.blend.`
- `rig.py`:
  - remove the hoodie weighting (its `skin_cloth` call, the `ARMPIT_*` spread, the zip entries in the carried
    list);
  - remove `covered_faces` and its `HIDE_*` constants.
- Checks (`check_rig`, `check_drape`, `check_spring` and `run_rig_check.sh` moved off the hoodie 2026-12-09, for
  either outfit: see `DECISIONS.md`; `check_fit`, `check_tee` and `check_clips` are still the hoodie's):
  - `check_rig.py`: `GARMENTS` takes `top`, `belt`, `skirt`, `briefs` in place of `hoodie`/`shorts*`; its
    joint and skin-showing tests use the outfit's covered region; remove the hoodie's open-V exception.
  - Delete `check_fit.py` (hoodie only; `check_outfit.py` covers its rules). `check_drape.py` stays, moved to the outfit.
  - `run_rig_check.sh`: run `check_outfit` in their place.
  - `check_clips.py` seat test: `hoodie` → `skirt` (the skirt's points inside her shorts' place → inside her body).
- `render.py:83`: drop `SPICA_HOODIE`/`SPICA_LINING`/`SPICA_SHORTS`; add `SPICA_TOP`, `SPICA_SKIRT`.
- `o2/export/export_vrm.py`:
  - `BIG` drops `hoodie`;
  - remove `FOLD_SMOOTH`/`smooth_fold` if `grep -n '"fold"' assets/model_v2/build/*.py` finds nothing writing
    it.
- `o2/player/look.js:24`: `smooth: {}` and its comment.

- [ ] **Step 1:** Apply the list above.
- [ ] **Step 2:** Check for leftovers:

  `grep -n -i "hoodie\|zip_strip\|zip_slider" assets/model_v2/build/*.py assets/model_v2/build/checks/*.py o2/export/*.py o2/player/*.js`

  Expected: only paused O1 files (`clips.py`, reel files) and comments.
- [ ] **Step 3:** Fallback check:
  - set `LOWER = "shorts"`, run the tail build and render `full`;
  - expected: the shorts back, no skirt or briefs, the strap over the shorts;
  - set it back to `"skirt"`.

---

### Task 8: Rebuild, every check, export, docs

- [ ] **Step 1:** `sh assets/model_v2/build/run.sh`. Expected: no `STOPPED`.
- [ ] **Step 2:** `sh assets/model_v2/build/run_rig_check.sh`.
  - Expected: `OUTFIT passed`, `CHECK passed`, `SPRING passed`, `EXPRESSIONS passed`.
  - `compare_rest` fails, because the outfit changed. Show Ethan `renders/rig/after/*.png`; on his yes, copy
    `after` to `before` and re-run `compare_rest.py`. Expected: `SAME`.
- [ ] **Step 3:** `sh o2/export/run.sh`.
  - Expected: `check_vrm` prints `ok`.
  - Then the 64 px silhouette check per the v2 spec.
- [ ] **Step 4: Docs.**
  - `DECISIONS.md` rows, dated:
    - the outfit replaces the hoodie and shorts;
    - shells of her skin with her weights and `arms_down` shape;
    - the outfit stage after the T-pose;
    - the skirt's chains and the per-pose settle;
    - the shorts kept as `LOWER = "shorts"`;
    - the briefs;
    - each default Ethan kept or changed.
  - `docs/orbit/o1-v2-spec.md` clothes paragraph: the hoodie's CC-BY credit is no longer needed; the
    sneakers' still is.
  - `docs/orbit/o1-character-brief.md`: the Outerwear, Inner layer and Legs rows, and the hoodie-pocket
    pose note.
  - `docs/orbit/o2-outfit.md` status.
  - `docs/orbit/o2-polish.md` item 5.
  - CLAUDE.md: the stage list and `LOWER`.
- [ ] **Step 5:** Memory: update `orbit-o2-rigging.md`. Commit only if Ethan asks.
