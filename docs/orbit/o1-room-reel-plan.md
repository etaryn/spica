# O1 Room Reel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Her bedroom as a 3D set, a floating hologram playing the feed inside an app panel, and a first 15-second room reel in which she watches, swipes, points, jumps, runs and reacts, rendered as a half-size preview for Ethan and then at full size.

**Architecture:** `room.py` builds the room into `spica-room.blend` from an empty session. `room_scene.py` appends it into her clips file and turns it round her, so her motion code and her world stay as they are: she stands at the origin facing -Y, and the room, its camera and its lights are placed so she is in her spot, turned 135°. A room reel renders in two passes: `reel_review.py -- panel` makes the panel (the feed sliding at each swipe, with the interface) as PNG frames, then `reel.py -- room` renders her in the room with those frames playing on the hologram. `reel_review.py -- room` lays the feed's sound under the room frames as the MP4. `reel_edit.py` gains the room fields, and `checks/check_room.py` and `checks/check_reel.py` gain the room checks. `run_room.sh` runs everything.

**Tech Stack:** Blender 5.2 (EEVEE, Video Sequencer with text and colour strips, image-sequence textures, bundled FFmpeg), Python 3 (`python` for the plain tests), numpy.

**Spec:** `docs/orbit/o1-room-reel-spec.md`. Read it first. Its parent is `docs/orbit/o1-scroll-reel-spec.md`; the feed code (`reel_review.feed_video`, `slide`, `feed_sound`, `check_feed`) is reused unchanged.

## Global Constraints

- Branch `orbit`. Never merge `orbit` into `main`. Commit after each task; do not push (Ethan says when).
- Blender: `/c/Program Files/Blender Foundation/Blender 5.2/blender.exe`, always with `--python-exit-code 1`; paths given to Blender are absolute (`pwd -W`).
- Every file starts with a short plain-English header comment. Write text files with `newline="\n"`.
- Ask Ethan before adding anything to her design or the room beyond what the spec lists. Every room piece is shown to him in a still before it stays.
- 24 fps. Swipe scroll `SWIPE_FRAMES = 8`; swipes at least `SWIPE_GAP = 48` frames apart and from either end.
- Final 1080×1920; preview 540×960. The panel pass is 720×1280 in both.
- She stands bottom right, turned 135° from the camera toward the hologram (centre left), so the camera sees her left side. Her standing height is about half the frame's height.
- Measured, not eyeballed: feet don't slide on the floor, she stays on clear floor, in frame except in `offscreen` windows, and swipes are in step with the feed.
- No ffmpeg on the machine; only Blender's.
- Renders, feed videos and `.blend` files are git-ignored. `room.py`, `reels/<name>/reel.json` and `motion.py` are committed.
- `clips.json` stays the library's manifest for `main`: reel motions never appear in it.
- Never kill Blender by image name; Ethan may have it open. Delete a PNG before writing it (a viewed one can be locked).
- Don't `grep -r` from the repo root.
- The old proofs of concept (`run_reel.sh`, `run_scroll.sh reels/scroll_test`) keep working.
- No downloaded assets in the room: everything is built by script.

## Probes already run (Nov 12, Blender 5.2, scratch only)

- Her axes: she faces -Y (`J_Bip_L_Foot` tail is at y -0.101). Her left is +X (`J_Bip_L_UpperArm` head x 0.111). Her head joint is at z 1.345, the top of her hair at 1.606, and her soles at -0.0316, so she stands about 1.64 m.
- An image texture with `image.source = "SEQUENCE"`, `image_user.frame_start = 1`, `frame_duration = N`, `use_auto_refresh = True` shows frame f after `scene.frame_set(f)` in a still render (red, green, blue read back on frames 1, 2, 3).
- Sequencer text strips (`strips.new_effect(name, "TEXT", channel, frame, length=n)`) have `text`, `font_size`, `location`, `color`, `use_shadow`, `use_box`, `anchor_x`, `wrap_width`, `font`. Colour strips have `transform.origin`, `scale_x` and `offset_x`. `render(animation=True)` with PNG output writes `0001.png...` into `filepath`'s folder.

## Placement math (used in Tasks 3 to 5)

Room space: x across (-WIDTH/2 to WIDTH/2), y from the open front (0) to the back wall (DEPTH), z up, the floor at `GROUND`. Her space is the world. Her placement in room space is `H = Translation((SPOT_x, SPOT_y, 0)) @ RotationZ(YAW)` with `YAW = -135°`: it turns her facing (0, -1) to (-0.707, 0.707), up and left toward the hologram, and her left (+X) to (-0.707, -0.707), toward the camera. The room's root is set to `H.inverted()`. A point `w` of hers is at `H @ w` in room space.

## Review Focus

1. **A feed video with no `name` or `caption`.** Expected: fails before rendering, naming the video (`feed video N: caption ...`). Test: Task 1, Step 1.
2. **Room pieces outside the frame** (the vertical frame sees little of the side walls). Expected: every piece Ethan approved shows at least partly. Test: Task 2, Step 1 (`check_room.py -- room`, the visibility check).
3. **Furniture on the floor she uses.** Expected: her spot and the run lane are clear, and she never stands inside furniture. Tests: Task 2, Step 1 (clear floor) and Task 5, Step 1 (her feet and hips against the footprints).
4. **The room render before the panel exists, or with a stale one.** Expected: `reel.py -- room` fails naming the missing panel frames before rendering any of her. Test: Task 4, Step 1 (`roomfirst`).
5. **A run that leaves the frame without being marked.** Expected: the in-frame check fails naming the frame. Test: Task 5, Step 1 (`room_motion`, using `offscreen`).

---

### Task 1: The room edit list in plain Python

**Files:**
- Modify: `assets/model_v2/build/reel_edit.py` (add `validate_room`, `offscreen`)
- Test: `assets/model_v2/build/checks/test_reel_edit.py` (add `test_room`)

**Interfaces:**
- Consumes: `validate_scroll(edit, faces, root)`, `is_int`.
- Produces: `validate_room(edit, faces, root=ROOT)` raises `ValueError` (feed errors start `feed video N:`); `offscreen(edit, frame) -> bool`.

- [ ] **Step 1: Write the failing test**

Add to `test_reel_edit.py`, and call it from the file's `__main__` block beside `test_scroll()`:

```python
def test_room():
    with tempfile.TemporaryDirectory() as d:
        for k in (1, 2):
            Path(d, "v%d.mp4" % k).write_bytes(b"x")
        good = {"width": 1080, "height": 1920, "frames": 120, "faces": [[1, "observing"]], "swipes": [60], "offscreen": [[70, 80]],
                "feed": [{"file": "v1.mp4", "name": "someone", "caption": "a cat"}, {"file": "v2.mp4", "name": "other", "caption": "birds"}]}
        re_.validate_room(good, ["observing"], d)

        def rejects(change, words):
            edit = copy.deepcopy(good)
            change(edit)
            try:
                re_.validate_room(edit, ["observing"], d)
            except ValueError as e:
                assert str(e).startswith(words), "expected %r, got %r" % (words, str(e))
                return
            raise AssertionError("accepted a bad room edit list: expected " + words)

        rejects(lambda e: e["feed"][1].pop("caption"), "feed video 2: caption")
        rejects(lambda e: e["feed"][0].update(name="  "), "feed video 1: name")
        rejects(lambda e: e.update(offscreen=[[80, 70]]), "offscreen")
        rejects(lambda e: e.update(offscreen=[[100, 130]]), "offscreen")
        rejects(lambda e: e.update(swipes=[10]), "swipes")  # the scroll rules still apply
        assert re_.offscreen(good, 70) and re_.offscreen(good, 80) and not re_.offscreen(good, 81)
        assert not re_.offscreen({"frames": 10}, 5)
    print("ROOM EDIT ok")
```

- [ ] **Step 2: Run it and watch it fail**

Run: `python assets/model_v2/build/checks/test_reel_edit.py`
Expected: FAIL with `AttributeError: module 'reel_edit' has no attribute 'validate_room'`.

- [ ] **Step 3: Implement**

Add to `reel_edit.py` after `validate_scroll`:

```python
def validate_room(edit, faces, root=ROOT):
    """A room reel's edit list: a scroll reel's, with each feed video's name and caption for the panel, and the stretches she may leave the frame."""
    validate_scroll(edit, faces, root)
    for k, video in enumerate(edit["feed"], 1):
        for field in ("name", "caption"):
            if not isinstance(video.get(field), str) or not video[field].strip():
                raise ValueError("feed video %d: %s must be some text, not %r" % (k, field, video.get(field)))
    away = edit.get("offscreen", [])
    ok = isinstance(away, list) and all(isinstance(w, list) and len(w) == 2 and all(is_int(f) for f in w) and 1 <= w[0] <= w[1] <= edit["frames"] for w in away)
    if not ok:
        raise ValueError("offscreen must be [first, last] frame pairs inside the reel's %d frames, not %r" % (edit["frames"], away))


def offscreen(edit, frame):
    """Whether she may be out of the picture at a frame (a run that leaves it on purpose)."""
    return any(a <= frame <= b for a, b in edit.get("offscreen", []))
```

Add `Room reels: docs/orbit/o1-room-reel-spec.md.` to the end of the file's second header line.

- [ ] **Step 4: Run the tests and watch them pass**

Run: `python assets/model_v2/build/checks/test_reel_edit.py`
Expected: every earlier line (`REEL_EDIT ok`...) and `ROOM EDIT ok`.

- [ ] **Step 5: Commit**

```bash
git add assets/model_v2/build/reel_edit.py assets/model_v2/build/checks/test_reel_edit.py
git commit -m "feat(orbit): O1 room reel: the edit list gains feed names, captions and offscreen stretches"
```

---

### Task 2: Her room, and Ethan's still of it empty

**Files:**
- Create: `assets/model_v2/build/room.py`
- Create: `assets/model_v2/build/checks/check_room.py`
- Output (git-ignored): `assets/model_v2/spica-room.blend`, `assets/model_v2/renders/room/empty.png`

**Interfaces:**
- Consumes: `materials.toon(name, base, shade)`, `materials.outline_material(name, colour)`, `materials.add_outline(ob, line, width)`, `palette.linear(hex)`, `palette.OUTLINE`.
- Produces (module constants other tasks read): `room.OUT`, `GROUND`, `WIDTH`, `DEPTH`, `HEIGHT`, `SPOT`, `YAW`, `CAMERA`, `HOLOGRAM`, `CLEAR`. In the blend: collection `room`; empty `room_root` (every room object is its child); camera `room_cam`; world `room`; hologram objects `holo_screen` (material `hologram`, image node named `feed`) and `holo_glow`; light `holo_light`. Furniture standing on the floor has `ob["solid"] = True`; every furnishing has `ob["piece"] = <name>`.

- [ ] **Step 1: Write the failing check**

`checks/check_room.py`:

```python
# Tests her room by measurement: everything inside its walls, her floor clear, every piece at least partly in the picture, the hologram whole in it.
# Args after --: room (run on spica-room.blend) | her (run on spica-v2-clips.blend: her size and place in the room's picture).
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import room

problems = []
EDGE = 0.01  # share of the picture kept clear at each edge
HEIGHT_SHARE = (0.42, 0.58)  # her standing height as a share of the frame's; narrowed to the approved still's value ±0.03 after Task 3


def bad(message):
    problems.append(message)
    print("PROBLEM", message)


def corners(ob):
    return [ob.matrix_world @ Vector(c) for c in ob.bound_box]


def frame_view(p):
    """A point's place in the room camera's picture, 0..1 across and up, at the final 1080x1920."""
    from bpy_extras.object_utils import world_to_camera_view

    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    return world_to_camera_view(scene, bpy.data.objects["room_cam"], p)


def inside(v):
    return EDGE < v.x < 1 - EDGE and EDGE < v.y < 1 - EDGE and v.z > 0


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def footprint(ob):
    cs = corners(ob)
    return (min(c.x for c in cs), min(c.y for c in cs), max(c.x for c in cs), max(c.y for c in cs))


def check_room():
    root = bpy.data.objects["room_root"]
    assert root.matrix_world == Matrix.Identity(4), "check the room as built, with its root at the origin"
    pieces = {}
    for ob in bpy.data.collections["room"].all_objects:
        if "piece" not in ob:
            continue
        pieces.setdefault(ob["piece"], []).append(ob)
        for c in corners(ob):
            if not (-room.WIDTH / 2 - 0.001 <= c.x <= room.WIDTH / 2 + 0.001 and -0.001 <= c.y <= room.DEPTH + 0.001 and room.GROUND - 0.001 <= c.z <= room.GROUND + room.HEIGHT + 0.001):
                bad("%s (%s) reaches outside the room at %s" % (ob.name, ob["piece"], tuple(round(v, 3) for v in c)))
                break
        if ob.get("solid"):
            for zone, rect in room.CLEAR.items():
                if overlaps(footprint(ob), rect):
                    bad("%s (%s) stands on the clear floor (%s)" % (ob.name, ob["piece"], zone))
    for piece, obs in pieces.items():
        if not any(inside(frame_view(c)) for ob in obs for c in corners(ob)):
            bad("the %s is nowhere in the picture" % piece)
    for c in corners(bpy.data.objects["holo_screen"]):
        if not inside(frame_view(c)):
            bad("the hologram is cut by the frame at %s" % tuple(round(v, 3) for v in c))
    if not inside(frame_view(Vector((*room.SPOT, room.GROUND)))):
        bad("her spot is outside the picture")
    print("ROOM checked", len(pieces), "pieces:", ", ".join(sorted(pieces)))


def check_her():
    import room_scene
    import sprites as sp

    scene, arm = bpy.context.scene, bpy.data.objects["Armature"]
    room_scene.bring(scene)
    sp.pose(arm, scene, "stance", 1)
    top = frame_view(arm.matrix_world @ arm.pose.bones["J_Bip_C_Head"].tail + Vector((0, 0, 0.03)))  # the top of her hair is about 3 cm over the head bone's tail
    low = frame_view(Vector((0, 0, room.GROUND)))  # the floor under her: she stands at the origin
    share = top.y - low.y
    if not HEIGHT_SHARE[0] <= share <= HEIGHT_SHARE[1]:
        bad("her standing height is %.3f of the frame's, outside %s" % (share, HEIGHT_SHARE))
    if not (inside(top) and inside(low)):
        bad("she is not wholly in the picture in her spot")
    if top.x < 0.5:
        bad("she stands in the left half of the picture (x %.2f); her spot is bottom right" % top.x)
    print("HER checked: height %.3f of the frame, at x %.2f" % (share, top.x))


mode = sys.argv[sys.argv.index("--") + 1]
{"room": check_room, "her": check_her}[mode]()
if problems:
    raise SystemExit("%d problems" % len(problems))
```

- [ ] **Step 2: Run it and watch it fail**

Run (from the repo root):
```bash
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; M="$(cd assets/model_v2 && pwd -W)"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/checks/check_room.py" -- room
```
Expected: FAIL with `ModuleNotFoundError: No module named 'room'`.

- [ ] **Step 3: Implement `room.py`**

```python
# Builds her bedroom as the set for room reels and saves spica-room.blend; her own files are not touched.
# Args after --: [still <abs out.png>]. Run in an empty session: blender -b --factory-startup -P room.py -- ...
# Layout, colours and approval: docs/orbit/o1-room-reel-spec.md. Room space: x across, y from the open front (0) to the back wall (DEPTH), z up, floor at GROUND.
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mt
import palette as pal

OUT = Path(__file__).resolve().parent.parent / "spica-room.blend"
GROUND = -0.0316  # her soles (sprites.GROUND): the floor's top
WIDTH, DEPTH, HEIGHT = 3.0, 3.6, 2.6  # metres; narrower than the spec's "about 3.6" because the vertical frame sees little of the side walls
LINE = 0.004  # outline width: hers is 1.8 mm, and the room stands further from the camera
SPOT, YAW = (0.55, 1.3), -135  # where she stands, and her turn from facing the camera: toward the hologram on her left, her left side to the camera
CAMERA = {"at": (0.0, -1.8, 1.25), "pitch": -4.0, "angle": 56.0}  # degrees; angle is the frame's height
HOLOGRAM = {"centre": (-0.45, DEPTH - 0.3, GROUND + 1.48), "size": (1.1, 1.96), "opacity": 0.92, "light": 30.0}
CLEAR = {"spot": (0.1, 0.85, 1.0, 1.75), "lane": (-1.4, 0.9, 1.0, 1.7)}  # floor kept free (x0, y0, x1, y1): where she stands, and room to run
COLOURS = {  # base and shade, sRGB hex; the room's own, as hers are in palette.py
    "wall": ("F3E8D6", "D9C9B0"), "floor": ("C9A27A", "AE875F"), "wood": ("D8B48A", "C29A6E"), "frame": ("F7F3EA", "DDD6C8"),
    "sheet": ("F4F1EA", "D8D3C8"), "blanket": ("A9B8E6", "8796C8"), "cushion": ("B9A8F0", "9886D6"), "curtain": ("C9D6F0", "A8B8DC"),
    "leaf": ("7FAF7A", "5E8F5A"), "pot": ("D9876A", "B86A50"), "scope": ("E9ECF7", "C9CFE4"), "brass": ("E8B84C", "B88E32"),
    "poster": ("1A2466", "141C52"), "wire": ("4A4A44", "33332E"),
    "book0": ("6C7FD8", "5566B8"), "book1": ("A99CFF", "8C7CE0"), "book2": ("E4E8F5", "BAC4E0"), "book3": ("4A5BB0", "3A4890"), "book4": ("D7A6C9", "B886A9"),
}
GLOW = {"sky": ("D6ECFF", 1.0), "bulb": ("FFE7B0", 1.5), "sticker": ("E8F0B0", 0.5), "edge": ("36DCF6", 2.0)}  # colour, strength: dimmer than her own glows
SUN = {"rotation": (33, 0, 158), "energy": 3.0, "colour": "FFF1DD"}  # from the window, behind and to the right
WORLD = (0.84, 0.80, 0.76)  # warm ambient, as bright as her sprites'


def material(key):
    m = bpy.data.materials.get("room_" + key)
    if m:
        return m
    if key in GLOW:
        colour, strength = GLOW[key]
        m = bpy.data.materials.new("room_" + key)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        e, o = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
        e.inputs["Color"].default_value, e.inputs["Strength"].default_value = pal.linear(colour), strength
        t.links.new(e.outputs[0], o.inputs[0])
        return m
    m = mt.toon("room_" + key, *COLOURS[key])
    return m


def line():
    return bpy.data.materials.get("room_line") or mt.outline_material("room_line", pal.OUTLINE)


def add(name, bm, key, piece, solid=False, outline=True, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections["room"].objects.link(ob)
    ob.parent = bpy.data.objects["room_root"]
    me.materials.append(material(key))
    if bevel:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 2
    if outline and key not in GLOW:
        mt.add_outline(ob, line(), LINE)
    if piece:
        ob["piece"] = piece
    if solid:
        ob["solid"] = True
    return ob


def box(name, size, centre, key, piece, solid=False, outline=True, bevel=0.008, turn=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Diagonal((*size, 1)), verts=bm.verts)
    return add(name, bm, key, piece, solid, outline, bevel if min(size) > 2 * bevel else 0.0)


def rod(name, a, b, radius, key, piece, solid=False, radius2=None):
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=radius, radius2=radius if radius2 is None else radius2, depth=(b - a).length)
    turn = Vector((0, 0, 1)).rotation_difference(b - a).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ turn, verts=bm.verts)
    return add(name, bm, key, piece, solid)


def ball(name, centre, radius, key, piece, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=radius)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    return add(name, bm, key, piece)


def star(name, centre, radius, normal, key, piece):
    """A flat five-pointed star lying on a surface: normal 'z' for the ceiling (facing down), 'y' for the back wall (facing the camera)."""
    bm = bmesh.new()
    pts = [(radius * (1 if k % 2 == 0 else 0.45) * math.sin(math.pi * k / 5), radius * (1 if k % 2 == 0 else 0.45) * math.cos(math.pi * k / 5)) for k in range(10)]
    vs = [bm.verts.new((x, y, 0) if normal == "z" else (x, 0, y)) for x, y in pts]
    bm.faces.new(vs)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre), verts=bm.verts)
    return add(name, bm, key, piece, outline=False)


def curtain(name, x, top, width=0.32, drop=1.35):
    """A hanging curtain: a sheet folded in soft waves."""
    bm = bmesh.new()
    cols, rows = 13, 2
    grid = [[bm.verts.new((x - width / 2 + width * i / (cols - 1), DEPTH - 0.09 + 0.03 * math.sin(math.pi * i / 2), top - drop * j / (rows - 1))) for i in range(cols)] for j in range(rows)]
    for j in range(rows - 1):
        for i in range(cols - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    ob = add(name, bm, "curtain", "curtains")
    mod = ob.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = 0.012
    ob.modifiers.move(len(ob.modifiers) - 1, 0)  # under the outline
    return ob


def plant(name, at, height, piece, pot=0.12):
    x, y, z = at
    rod(name + "_pot", (x, y, z), (x, y, z + pot * 1.6), pot, "pot", piece, solid=z <= GROUND + 0.01, radius2=pot * 1.25)
    for k in range(6):
        a = math.tau * k / 6 + 0.4
        lean = 0.35 * pot * (1 + k % 2)
        ball("%s_leaf%d" % (name, k), (x + lean * math.cos(a), y + lean * math.sin(a), z + pot * 1.6 + height * (0.35 + 0.1 * (k % 3))), height * 0.22, "leaf", piece, scale=(0.7, 0.7, 1.4))


def shell():
    box("floor", (WIDTH, DEPTH, 0.04), (0, DEPTH / 2, GROUND - 0.02), "floor", None, outline=False, bevel=0)
    box("ceiling", (WIDTH, DEPTH, 0.04), (0, DEPTH / 2, GROUND + HEIGHT + 0.02), "wall", None, outline=False, bevel=0)
    box("wall_back", (WIDTH, 0.04, HEIGHT), (0, DEPTH + 0.02, GROUND + HEIGHT / 2), "wall", None, outline=False, bevel=0)
    for side in (-1, 1):
        box("wall_%s" % ("left" if side < 0 else "right"), (0.04, DEPTH, HEIGHT), (side * (WIDTH / 2 + 0.02), DEPTH / 2, GROUND + HEIGHT / 2), "wall", None, outline=False, bevel=0)


def window():
    cx, cz, w, h = 0.95, GROUND + 1.45, 0.66, 1.06
    box("window_sky", (w - 0.04, 0.01, h - 0.04), (cx, DEPTH - 0.006, cz), "sky", "window", outline=False, bevel=0)
    for name, size, at in (("top", (w, 0.05, 0.04), (cx, DEPTH - 0.025, cz + h / 2)), ("bottom", (w, 0.05, 0.04), (cx, DEPTH - 0.025, cz - h / 2)),
                           ("left", (0.04, 0.05, h), (cx - w / 2, DEPTH - 0.025, cz)), ("right", (0.04, 0.05, h), (cx + w / 2, DEPTH - 0.025, cz)),
                           ("cross", (w, 0.03, 0.025), (cx, DEPTH - 0.02, cz)), ("mullion", (0.025, 0.03, h), (cx, DEPTH - 0.02, cz))):
        box("window_" + name, size, at, "frame", "window")
    box("window_sill", (w + 0.14, 0.14, 0.035), (cx, DEPTH - 0.07, cz - h / 2 - 0.02), "frame", "window")
    curtain("curtain_left", cx - w / 2 - 0.1, cz + h / 2 + 0.12)
    curtain("curtain_right", cx + w / 2 + 0.07, cz + h / 2 + 0.12, width=0.2)
    plant("sill_plant", (cx + 0.18, DEPTH - 0.08, cz - h / 2), 0.16, "plants", pot=0.045)


def poster():
    cx, cz = 0.33, GROUND + 1.6
    box("poster", (0.32, 0.01, 0.45), (cx, DEPTH - 0.006, cz), "poster", "poster", bevel=0)
    dots = ((-0.09, 0.15), (-0.02, 0.1), (0.06, 0.13), (0.1, 0.04), (-0.08, -0.02), (0.0, -0.08), (0.08, -0.14), (-0.1, -0.15))
    for k, (dx, dz) in enumerate(dots):
        star("poster_star%d" % k, (cx + dx, DEPTH - 0.012, cz + dz), 0.012 + 0.006 * (k % 2), "y", "brass", "poster")
    for k, (a, b) in enumerate(((0, 1), (1, 2), (2, 3), (4, 5), (5, 6))):
        rod("poster_line%d" % k, (cx + dots[a][0], DEPTH - 0.012, cz + dots[a][1]), (cx + dots[b][0], DEPTH - 0.012, cz + dots[b][1]), 0.0015, "brass", "poster")


def telescope():
    foot, apex = Vector((0.25, 2.65, GROUND)), Vector((0.25, 2.65, GROUND + 0.95))  # in front of the poster, clear of the bed and the hologram
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        rod("scope_leg%d" % k, foot + Vector((0.22 * math.cos(a), 0.22 * math.sin(a), 0)), apex, 0.012, "wood", "telescope", solid=True)
    tube = rod("scope_tube", apex + Vector((-0.2, -0.1, -0.08)), apex + Vector((0.25, 0.12, 0.24)), 0.045, "scope", "telescope", radius2=0.055)
    rod("scope_ring", apex + Vector((0.23, 0.11, 0.225)), apex + Vector((0.27, 0.13, 0.255)), 0.058, "brass", "telescope")
    return tube


def bed():
    x0, x1, y0 = 0.5, WIDTH / 2, 1.85
    cx, cy, length = (x0 + x1) / 2, (y0 + DEPTH) / 2, DEPTH - y0
    box("bed_frame", (x1 - x0, length, 0.3), (cx, cy, GROUND + 0.15), "wood", "bed", solid=True)
    box("bed_head", (x1 - x0 + 0.04, 0.05, 0.9), (cx, DEPTH - 0.03, GROUND + 0.45), "wood", "bed", solid=True)
    box("bed_mattress", (x1 - x0 - 0.04, length - 0.08, 0.18), (cx, cy, GROUND + 0.39), "sheet", "bed", solid=True, bevel=0.03)
    box("bed_blanket", (x1 - x0 + 0.02, length * 0.62, 0.06), (cx, y0 + length * 0.31, GROUND + 0.5), "blanket", "bed", bevel=0.025)
    box("bed_pillow", (0.6, 0.32, 0.12), (cx, DEPTH - 0.26, GROUND + 0.54), "sheet", "bed", bevel=0.05)
    box("bed_cushion1", (0.34, 0.12, 0.32), (cx - 0.2, DEPTH - 0.48, GROUND + 0.62), "cushion", "bed", bevel=0.04, turn=10)
    box("bed_cushion2", (0.3, 0.12, 0.28), (cx + 0.2, DEPTH - 0.46, GROUND + 0.6), "blanket", "bed", bevel=0.04, turn=-8)
    plant("bed_plant", (1.22, 1.5, GROUND), 0.55, "plants")


def desk():
    x, y = -1.2, 2.7
    box("desk_top", (0.6, 1.0, 0.04), (x, y, GROUND + 0.74), "wood", "desk", solid=True)
    for dx in (-0.26, 0.26):
        for dy in (-0.46, 0.46):
            rod("desk_leg", (x + dx, y + dy, GROUND), (x + dx, y + dy, GROUND + 0.72), 0.02, "wood", "desk", solid=True)
    cx = -0.72
    box("chair_seat", (0.42, 0.42, 0.04), (cx, y, GROUND + 0.45), "wood", "chair", solid=True)
    box("chair_back", (0.04, 0.42, 0.42), (cx + 0.19, y, GROUND + 0.68), "wood", "chair", solid=True)
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            rod("chair_leg", (cx + dx, y + dy, GROUND), (cx + dx, y + dy, GROUND + 0.43), 0.015, "wood", "chair", solid=True)


def shelves():
    x0, x1, depth, top = -WIDTH / 2, -1.0, 0.3, GROUND + 1.9
    cx, cy = (x0 + x1) / 2, DEPTH - depth / 2
    for side in (x0 + 0.015, x1 - 0.015):
        box("shelf_side", (0.03, depth, 1.9), (side, cy, GROUND + 0.95), "wood", "shelves", solid=True)
    rng = np.random.default_rng(7)
    for k, z in enumerate(np.linspace(GROUND + 0.02, top - 0.02, 5)):
        box("shelf_board", (x1 - x0, depth, 0.025), (cx, cy, z), "wood", "shelves", solid=True)
        if k == 4:
            break
        x = x0 + 0.05
        while x < x1 - 0.12:
            w, h = rng.uniform(0.025, 0.045), rng.uniform(0.18, 0.27)
            box("book", (w, 0.2, h), (x + w / 2, cy, z + 0.0125 + h / 2), "book%d" % rng.integers(5), "shelves", bevel=0.004)
            x += w + 0.004
        if k == 2:
            ball("shelf_globe", (x1 - 0.08, cy, z + 0.07), 0.055, "brass", "shelves")


def lights():
    pts = []
    for k in range(25):
        t = k / 24
        pts.append(Vector((-WIDTH / 2 + 0.05 + (WIDTH - 0.1) * t, DEPTH - 0.04, GROUND + HEIGHT - 0.12 - 0.13 * abs(math.sin(3 * math.pi * t)))))
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        rod("lights_wire%d" % k, a, b, 0.003, "wire", "lights")
    for k, p in enumerate(pts):
        ball("lights_bulb%d" % k, p - Vector((0, 0, 0.02)), 0.017, "bulb", "lights")


def stickers():
    for k, (x, y) in enumerate(((-0.9, 1.2), (-0.4, 2.0), (0.2, 1.5), (0.7, 2.4), (-1.1, 2.9), (1.0, 1.0), (0.0, 3.0), (-0.2, 0.6))):
        star("sticker_ceiling%d" % k, (x, y, GROUND + HEIGHT - 0.002), 0.04 + 0.02 * (k % 3), "z", "sticker", "stickers")
    for k, (x, z) in enumerate(((-1.3, 2.25), (-1.15, 2.1), (-0.95, 2.3))):
        star("sticker_wall%d" % k, (x, DEPTH - 0.003, GROUND + z), 0.035, "y", "sticker", "stickers")


def rounded_mask(w, h, radius, ring=0.0):
    """Alpha of a rounded rectangle, or of a soft glowing ring round one when ring > 0; numpy, top row first."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    qx, qy = np.abs(x - w / 2) - (w / 2 - radius), np.abs(y - h / 2) - (h / 2 - radius)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - radius  # signed distance, negative inside
    if ring:
        return np.clip(1 - np.abs(d) / ring, 0, 1) ** 2
    return np.clip(0.5 - d, 0, 1)


def image(name, alpha, colour):
    h, w = alpha.shape
    px = np.empty((h, w, 4), np.float32)
    px[:, :, :3], px[:, :, 3] = colour, alpha
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.pixels.foreach_set(px[::-1].ravel())
    im.pack()
    return im


def plane(name, size, centre, piece):
    bm = bmesh.new()
    w, h = size
    vs = [bm.verts.new((centre[0] + x * w / 2, centre[1], centre[2] + z * h / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    face = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, co in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = co
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections["room"].objects.link(ob)
    ob.parent = bpy.data.objects["room_root"]
    ob["piece"] = piece
    return ob


def hologram_material(name, picture, mask, opacity, strength):
    """Emission from a picture, cut to a mask's alpha and see-through by opacity."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    feed, cut = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeTexImage")
    feed.name, feed.image, cut.image = "feed", picture, mask
    emit, clear, mix, times, out = (t.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath", "ShaderNodeOutputMaterial"))
    emit.inputs["Strength"].default_value = strength
    times.operation, times.inputs[1].default_value = "MULTIPLY", opacity
    t.links.new(feed.outputs["Color"], emit.inputs["Color"])
    t.links.new(cut.outputs["Alpha"], times.inputs[0])
    t.links.new(times.outputs[0], mix.inputs[0])
    t.links.new(clear.outputs[0], mix.inputs[1])
    t.links.new(emit.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    return m


def hologram():
    """The floating panel: the feed's picture (a still until a reel's panel pass gives it frames), its rounded corners, a cyan glowing edge, and the cyan light it throws."""
    w, h = HOLOGRAM["size"]
    c = Vector(HOLOGRAM["centre"])
    still = image("holo_still", np.ones((128, 72)), (0.05, 0.08, 0.2))
    screen = plane("holo_screen", (w, h), c, "hologram")
    screen.data.materials.append(hologram_material("hologram", still, image("holo_mask", rounded_mask(360, 640, 26), (1, 1, 1)), HOLOGRAM["opacity"], 1.0))
    glow = plane("holo_glow", (w * 1.08, h * 1.045), c + Vector((0, 0.02, 0)), "hologram")
    ring = image("holo_ring", rounded_mask(396, 680, 44, ring=14), pal.linear(GLOW["edge"][0])[:3])
    glow.data.materials.append(hologram_material("holo_edge", ring, ring, 1.0, GLOW["edge"][1]))
    light = bpy.data.objects.new("holo_light", bpy.data.lights.new("holo_light", "AREA"))
    light.data.shape, light.data.size, light.data.size_y = "RECTANGLE", w, h
    light.data.color, light.data.energy = pal.linear(GLOW["edge"][0])[:3], HOLOGRAM["light"]
    light.location, light.rotation_euler = c - Vector((0, 0.05, 0)), (math.radians(-90), 0, 0)  # an area light shines down -Z; this turns it to -Y, toward her and the camera
    bpy.data.collections["room"].objects.link(light)
    light.parent = bpy.data.objects["room_root"]


def camera_and_light():
    cam = bpy.data.objects.new("room_cam", bpy.data.cameras.new("room_cam"))
    cam.data.sensor_fit, cam.data.angle_y, cam.data.clip_end = "VERTICAL", math.radians(CAMERA["angle"]), 30
    cam.location, cam.rotation_euler = CAMERA["at"], (math.radians(90 + CAMERA["pitch"]), 0, 0)  # looks along +Y, tipped down by pitch
    sun = bpy.data.objects.new("room_sun", bpy.data.lights.new("room_sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = SUN["energy"], 0.03, pal.linear(SUN["colour"])[:3]
    sun.rotation_euler = tuple(math.radians(a) for a in SUN["rotation"])
    for ob in (cam, sun):
        bpy.data.collections["room"].objects.link(ob)
        ob.parent = bpy.data.objects["room_root"]
    world = bpy.data.worlds.new("room")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*WORLD, 1)
    world.use_fake_user = True
    return cam, world


def build():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    scene = bpy.context.scene
    coll = bpy.data.collections.new("room")
    scene.collection.children.link(coll)
    root = bpy.data.objects.new("room_root", None)
    coll.objects.link(root)
    shell()
    window()
    poster()
    telescope()
    bed()
    desk()
    shelves()
    lights()
    stickers()
    hologram()
    cam, world = camera_and_light()
    scene.camera, scene.world = cam, world
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    return scene


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    scene = build()
    if args[:1] == ["still"]:
        out = Path(args[1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.unlink(missing_ok=True)
        scene.render.resolution_percentage = 50
        scene.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)
    print("ROOM built", OUT)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Build it, run the check, and fix until it passes**

```bash
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/room.py" -- still "$M/renders/room/empty.png" 2>&1 | grep -E "Error|Traceback|ROOM"
"$B" -b "$M/spica-room.blend" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- room 2>&1 | grep -E "Error|Traceback|PROBLEM|ROOM"
```
Expected: `ROOM built ...`, then `ROOM checked 12 pieces: bed, chair, curtains, desk, hologram, lights, plants, poster, shelves, stickers, telescope, window`. A `PROBLEM` means a piece's numbers are wrong. Move the piece (or, if a piece cannot be seen from the camera, move it where it shows) and ledger the change as a ruling. Never loosen the check.

- [ ] **Step 5: Look at the still yourself, then commit and hand it to Ethan**

Read `renders/room/empty.png`. Fix anything plainly broken (a black material, a floating piece) before Ethan sees it.

```bash
git add assets/model_v2/build/room.py assets/model_v2/build/checks/check_room.py
git commit -m "feat(orbit): O1 room reel: her bedroom built by script and measured, still of it empty"
```

Give Ethan the still's path and stop for his review. His notes change `room.py` (constants, pieces, colours). Rebuild, re-run the check, commit, and show him again until he approves. **Approval gate: do not start Task 3 before he approves the empty room.**

---

### Task 3: Her in the room, and Ethan's still of her in her spot

**Files:**
- Create: `assets/model_v2/build/room_scene.py`
- Modify: `assets/model_v2/build/checks/check_room.py` (narrow `HEIGHT_SHARE` after approval)
- Output (git-ignored): `assets/model_v2/renders/room/with_her.png`

**Interfaces:**
- Consumes: Task 2's constants and blend names; `sprites.pose(arm, scene, clip, frame)`, `sprites.set_face(name, facing, clip)`, `brow_over.render(scene)`.
- Produces: `room_scene.placement() -> Matrix` (H); `room_scene.bring(scene) -> camera` (appends the room once, places it, makes it the scene's camera, world and render settings); `room_scene.to_room(p) -> Vector`; `room_scene.show_panel(folder, frames)`.

- [ ] **Step 1: Run the `her` check and watch it fail**

```bash
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- her 2>&1 | grep -E "Error|Traceback|PROBLEM|HER"
```
Expected: FAIL with `ModuleNotFoundError: No module named 'room_scene'`.

- [ ] **Step 2: Implement `room_scene.py`**

```python
# Brings her bedroom into her clips file for a room reel: the room is turned round her so she stands in her spot, and its camera, light and hologram are used.
# She stays at the origin facing -Y, as every clip is written; only the room moves. Args after --: still <abs out.png> [face]. Run on spica-v2-clips.blend; never saves it.
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import room


def placement():
    """Her place in room space: in her spot, turned by YAW (see the plan's placement math)."""
    return Matrix.Translation((*room.SPOT, 0)) @ Matrix.Rotation(math.radians(room.YAW), 4, "Z")


def to_room(p):
    return placement() @ Vector(p)


def bring(scene):
    if "room" not in bpy.data.collections:
        with bpy.data.libraries.load(str(room.OUT), link=False) as (src, dst):
            dst.collections, dst.worlds = ["room"], ["room"]
        scene.collection.children.link(bpy.data.collections["room"])
    for name in ("cam", "sun"):  # sprites.setup's, if it ran
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name])
    bpy.data.objects["room_root"].matrix_world = placement().inverted()
    scene.camera, scene.world = bpy.data.objects["room_cam"], bpy.data.worlds["room"]
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.render.film_transparent = False
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    bpy.context.view_layer.update()
    return scene.camera


def show_panel(folder, frames):
    """The hologram plays the panel pass's frames, frame f on scene frame f."""
    first = Path(folder) / "0001.png"
    picture = bpy.data.images.load(str(first))
    picture.source = "SEQUENCE"
    node = bpy.data.materials["hologram"].node_tree.nodes["feed"]
    node.image = picture
    node.image_user.frame_start, node.image_user.frame_duration, node.image_user.use_auto_refresh = 1, frames, True


def main():
    import brow_over
    import sprites as sp

    args = sys.argv[sys.argv.index("--") + 1:]
    out, face = Path(args[1]), args[2] if len(args) > 2 else "observing"
    scene, arm = bpy.context.scene, bpy.data.objects["Armature"]
    bring(scene)
    sp.pose(arm, scene, "stance", 1)
    sp.set_face(face, "left", "stance")
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    scene.render.filepath = str(out)
    brow_over.render(scene)
    print("STILL", out)


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Run the check and the still**

```bash
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- her 2>&1 | grep -E "Error|Traceback|PROBLEM|HER"
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/room_scene.py" -- still "$M/renders/room/with_her.png" 2>&1 | grep -E "Error|Traceback|STILL"
```
Expected: `HER checked: height 0.4x-0.5x of the frame, at x 0.6x-0.8x`, then `STILL ...`. If her height is out of range, change `CAMERA["angle"]` (smaller makes her bigger) and `CAMERA["at"]` in `room.py`, rebuild the room, re-run `check_room.py -- room` too, and ledger the values.

- [ ] **Step 4: Look at the still, commit, and hand it to Ethan**

Read `with_her.png`: she's bottom right, turned three-quarter back, left side to the camera, with the hologram up and to her left. Check her brows render (the brow pass sees the room too).

```bash
git add assets/model_v2/build/room_scene.py assets/model_v2/build/room.py
git commit -m "feat(orbit): O1 room reel: the room turned round her, still of her in her spot"
```

Give Ethan the still. His notes change `room.py` (`SPOT`, `YAW`, `CAMERA`, `HOLOGRAM`). **Approval gate.** After he approves, set `HEIGHT_SHARE` in `check_room.py` to the approved still's measured height ±0.03, re-run `-- her`, and commit (`fix(orbit): O1 room reel: her size in frame pinned to the approved still`).

---

### Task 4: The two passes: the panel, the room render, and the sound

**Files:**
- Modify: `assets/model_v2/build/reel_review.py` (add `PANEL`, `ui_image`, `feed_strips` (split out of `build_scroll`), `build_panel`, `assemble`, CLI modes `panel` and `room`)
- Modify: `assets/model_v2/build/reel.py` (add `render_room`, CLI mode `room`)
- Modify: `assets/model_v2/build/checks/check_reel.py` (modes `panel`, `roomfirst`)
- Create: `assets/model_v2/reels/room_test/reel.json`, `assets/model_v2/reels/room_test/motion.py`
- Create: `assets/model_v2/build/run_room.sh`

**Interfaces:**
- Consumes: `reel_edit.validate_room`, `feed_spans`, `sound_spans`, `preview`; `reel_review.setup`, `feed_video`, `slide`, `feed_sound`, `check_feed`, `her_strip`, `write_video`; `room_scene.bring`, `show_panel`.
- Produces: `reel_review.build_panel(scene, edit, root=ROOT)` (the panel at `PANEL`, ready to render); `reel_review.render_panel(scene, out_dir)`; `reel_review.assemble(scene, edit, frames_dir, root=ROOT)`; `reel.render_room(folder, out, preview)`, which writes `out/room/NNNN.png` and fails with `ValueError("the panel pass has N frames in ...; the reel needs M")` before rendering when the panel frames are missing or short.

- [ ] **Step 1: Write the failing checks**

Add to `check_reel.py` (and to its header's mode list and `main()`: `panel <abs scratch dir>` in an empty session, `roomfirst <abs scratch dir>` on the clips blend):

```python
def check_panel(scratch):
    """The panel pass by pixel: its size, the feed sliding at a swipe as before, the icons on the right, and a progress bar that grows."""
    import reel_review as rr

    red, blue = (1, 0, 0), (0, 0, 1)
    v1 = test_video(scratch / "red24.mp4", 24, 150, red, red, True)
    v2 = test_video(scratch / "blue24p.mp4", 24, 150, blue, blue, True)
    edit = {"width": 270, "height": 480, "frames": 120, "faces": [[1, "observing"]], "swipes": [60],
            "feed": [{"file": str(v1), "name": "first", "caption": "red"}, {"file": str(v2), "name": "second", "caption": "blue"}]}
    scene = bpy.context.scene
    rr.build_panel(scene, edit, scratch)
    if (scene.render.resolution_x, scene.render.resolution_y) != rr.PANEL:
        bad("the panel is %dx%d, not %dx%d" % (scene.render.resolution_x, scene.render.resolution_y, *rr.PANEL))
    W, H = rr.PANEL
    still = lambda f: read_still(scene, scratch, f)
    a, b = still(30), still(110)
    if a[H // 3, W // 3, 0] < 0.8 or b[H // 3, W // 3, 2] < 0.8:
        bad("the panel does not show the feed (red before the swipe, blue after)")
    heart = a[int(H * 0.55) - 3:int(H * 0.55) + 3, int(W * 0.9) - 3:int(W * 0.9) + 3, :3].mean()
    if heart < 0.85:
        bad("no white icon at the heart's place (mean %.2f)" % heart)
    bar = lambda img: int((img[H - rr.BAR_FROM_BOTTOM, :, :3].mean(axis=1) > 0.9).sum())
    if not bar(still(10)) < bar(still(50)):
        bad("the progress bar does not grow while a video plays (%d then %d pixels)" % (bar(still(10)), bar(still(50))))
    print("PANEL checked")


def check_room_first(scratch):
    """reel.py -- room fails before rendering any of her when the panel pass has not run."""
    import reel

    folder, out = scratch / "room_test", scratch / "out"
    folder.mkdir(parents=True, exist_ok=True)
    tone = test_video(scratch / "tone.mp4", 24, 72, (0, 0, 1), (0, 0, 1), True)
    (folder / "reel.json").write_text(json.dumps({"width": 270, "height": 480, "frames": 2, "faces": [[1, "observing"]], "swipes": [],
                                                   "feed": [{"file": str(tone), "name": "a", "caption": "b"}]}), newline="\n")
    for old in out.glob("room/*.png"):
        old.unlink()
    try:
        reel.render_room(folder, out, False)
        bad("reel.py rendered a room reel with no panel frames")
    except ValueError as e:
        if not str(e).startswith("the panel pass has 0 frames"):
            bad("room first: unclear error %r" % str(e))
    if list(out.glob("room/*.png")):
        bad("reel.py rendered her before finding the panel frames missing")
    print("ROOMFIRST checked")
```

- [ ] **Step 2: Run them and watch them fail**

```bash
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/checks/check_reel.py" -- panel "$M/renders/reels/checks/panel" 2>&1 | grep -E "Error|PROBLEM|checked"
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/checks/check_reel.py" -- roomfirst "$M/renders/reels/checks/roomfirst" 2>&1 | grep -E "Error|PROBLEM|checked"
```
Expected: `AttributeError: module 'reel_review' has no attribute 'build_panel'`, then `AttributeError: module 'reel' has no attribute 'render_room'`.

- [ ] **Step 3: Implement the panel pass in `reel_review.py`**

Split the feed out of `build_scroll` so both builds share it. `build_scroll` keeps its behaviour:

```python
PANEL = (720, 1280)  # the panel pass's size, preview or not: it is a texture in the room
BAR_FROM_BOTTOM = 26  # pixels from the panel's bottom to its progress bar's middle row
UI_CHANNELS = 8  # channels the interface takes above the feed: overlay, then per video name, caption, bar track and bar


def feed_strips(strips, edit, root, W, H):
    """The feed's videos on channels 1..n, each retimed, sliding at the swipes; returns the videos' (path, offset)."""
    swipes = edit["swipes"]
    videos = [(re_.resolve(v["file"], root), v.get("offset", 0)) for v in edit["feed"]]
    for k, ((path, offset), (t0, end)) in enumerate(zip(videos, re_.feed_spans(edit))):
        strip = feed_video(strips, "feed-%d" % (k + 1), path, 1 + k, t0, end, offset, W, H)
        if k > 0:
            slide(strip, swipes[k - 1], H, leaving=False)
        if k < len(swipes):
            slide(strip, swipes[k], H, leaving=True)
    return videos
```

and in `build_scroll` replace the feed loop with `videos = feed_strips(strips, edit, root, W, H)` (keeping `swipes, n = ...` above it for the sound loop).

The interface:

```python
def ui_image(path, W, H):
    """The panel's fixed interface as a transparent PNG: a shade at the bottom for the text, and our own heart, comment and share icons down the right."""
    import numpy as np

    y, x = (np.mgrid[0:H, 0:W] + 0.5) / W  # in widths, top row first
    alpha = np.clip((y * W / H - 0.74) / 0.26, 0, 1) * 0.55  # the shade
    white = np.zeros((H, W), bool)
    r = 0.035
    for k, cy in enumerate((0.55, 0.65, 0.75)):
        u, v = (x - 0.9) / r, (y - cy * H / W) / r
        if k == 0:  # heart: (u² + v² - 1)³ - u² v³ <= 0, upside up
            v = -v * 1.1 + 0.25
            white |= (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0
        elif k == 1:  # speech bubble with a tail
            white |= (u * u + v * v <= 1) | ((v > 0.4) & (v < 1.25) & (u < -0.2) & (u > -0.2 - (1.25 - v) * 0.7))
        else:  # paper plane
            white |= (u > -1) & (u < 1) & (np.abs(v) < (1 - u) * 0.55) & ~((u > -0.6) & (np.abs(v) < 0.08))
    px = np.zeros((H, W, 4), np.float32)
    px[:, :, 3] = alpha
    px[white] = (1, 1, 1, 1)
    image = bpy.data.images.new(path.stem, W, H, alpha=True)
    image.pixels.foreach_set(px[::-1].ravel())
    image.filepath_raw, image.file_format = str(path), "PNG"
    path.unlink(missing_ok=True)
    image.save()
    bpy.data.images.remove(image)


def linear_keys(scene):
    for fc in scene.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        if "scale_x" in fc.data_path:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def build_panel(scene, edit, root=re_.ROOT):
    """The panel pass: the feed at PANEL, sliding at each swipe, with the interface over it. Each video's name, caption and progress show while its sound plays."""
    re_.validate_room(edit, json.loads(MANIFEST.read_text())["faces"], root)
    check_feed(edit, root)
    W, H = PANEL
    strips = setup(scene, W, H)
    videos = feed_strips(strips, edit, root, W, H)
    n, top = len(videos), len(videos) + 1
    ui = Path(bpy.app.tempdir or ".") / "panel_ui.png"
    ui_image(ui, W, H)
    overlay = strips.new_image("ui", str(ui), top, 1, fit_method="ORIGINAL")
    overlay.frame_final_duration, overlay.blend_type = edit["frames"], "ALPHA_OVER"
    for k, (video, (path, offset), (t0, end)) in enumerate(zip(edit["feed"], videos, re_.sound_spans(edit))):
        ch = top + 1 + 4 * k
        for i, (text, size, row) in enumerate(((("@" + video["name"]), 34, 0.115), (video["caption"], 28, 0.075))):
            t = strips.new_effect("text-%d-%d" % (k + 1, i), "TEXT", ch + i, t0, length=end - t0)
            t.text, t.font_size, t.location, t.color, t.use_shadow = text, size, (0.05, row), (1, 1, 1, 1), True
            t.anchor_x, t.wrap_width = "LEFT", 0.75
        track = strips.new_effect("track-%d" % (k + 1), "COLOR", ch + 2, t0, length=end - t0)
        bar = strips.new_effect("bar-%d" % (k + 1), "COLOR", ch + 3, t0, length=end - t0)
        track.color, bar.color = (0.45, 0.45, 0.45), (1, 1, 1)
        length = source_size(path)[3] / source_size(path)[2]  # the video's length in seconds
        for s in (track, bar):
            s.blend_type = "ALPHA_OVER"
            s.transform.origin = (0, 0.5)  # scale from the left edge
            s.transform.scale_y = 4 / H
            s.transform.offset_y = -(H / 2 - BAR_FROM_BOTTOM)
        for f, seconds in ((t0, offset), (end, offset + (end - t0) / FPS)):
            bar.transform.scale_x = min(seconds / length, 1)
            bar.transform.keyframe_insert("scale_x", frame=f)
    linear_keys(scene)
    scene.frame_start, scene.frame_end = 1, edit["frames"]
    return n


def render_panel(scene, out):
    """The panel's frames as PNGs, 0001.png on."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    scene.render.filepath = str(out) + "/"
    with bpy.context.temp_override(scene=scene):
        bpy.ops.render.render(animation=True, scene=scene.name)


def assemble(scene, edit, frames, root=re_.ROOT):
    """The room reel's video: the room frames, with each feed video's sound while it is on screen."""
    W, H = edit["width"], edit["height"]
    strips = setup(scene, W, H)
    her_strip(strips, "room", Path(frames), 1, 1, edit["frames"])
    for k, (video, (t0, heard)) in enumerate(zip(edit["feed"], re_.sound_spans(edit))):
        feed_sound(strips, "sound-%d" % (k + 1), re_.resolve(video["file"], root), 2 + k, t0, heard, video.get("offset", 0))
    scene.frame_start, scene.frame_end = 1, edit["frames"]
```

Add to `main()` before the `else` branch, and to the header's args line (`| panel <abs reel dir> <abs panel dir> | room <abs reel dir> <abs room frames dir> <abs out.mp4> [preview]`):

```python
    elif args[0] == "panel":
        folder, out = Path(args[1]), Path(args[2])
        build_panel(scene, re_.load(folder / "reel.json"))
        render_panel(scene, out)
        print("PANEL", out)
        return
    elif args[0] == "room":
        folder, frames, out = (Path(a) for a in args[1:4])
        edit = re_.load(folder / "reel.json")
        assemble(scene, re_.preview(edit) if args[4:] == ["preview"] else edit, frames)
        write_video(scene, out, audio=True)
```

- [ ] **Step 4: Implement the room render in `reel.py`**

```python
def render_room(folder, out, preview):
    """A room reel's frames: her in her room, the panel pass's frames playing on the hologram. The panel must be rendered first; checked before any frame of her."""
    import reel_review
    import room_scene

    edit = re_.load(folder / "reel.json")
    re_.validate_room(edit, manifest()["faces"])
    reel_review.check_feed(edit)
    panel = out / "panel"
    have = len(list(panel.glob("*.png")))
    if have < edit["frames"]:
        raise ValueError("the panel pass has %d frames in %s; the reel needs %d (run reel_review.py -- panel first)" % (have, panel, edit["frames"]))
    size = re_.preview(edit) if preview else edit
    name, scene, arm = folder.name, bpy.context.scene, bpy.data.objects["Armature"]
    action = bpy.data.actions.get("clip_" + name)
    assert action and action.get("reel"), "clip_%s is missing or not a reel motion; run clips.py -- reel:%s" % (name, name)
    room_scene.bring(scene)
    room_scene.show_panel(panel, edit["frames"])
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = size["width"], size["height"], 100
    folder_out = out / "room"
    folder_out.mkdir(parents=True, exist_ok=True)
    for old in folder_out.glob("*.png"):
        old.unlink()
    began = time.time()
    for f in range(1, edit["frames"] + 1):
        sp.pose(arm, scene, name, f)
        sp.set_face(re_.face_at(edit["faces"], f), "left", name)
        scene.render.filepath = str(folder_out / ("%04d.png" % f))
        brow_over.render(scene)
    print("ROOM %s %d frames, %.2f s per frame" % (name, edit["frames"], (time.time() - began) / edit["frames"]))
```

In `main()`: `if rest[0] == "room": render_room(Path(rest[1]), Path(rest[2]), rest[3:] == ["preview"]); return`. Add `# Room reels: -- room <abs reel dir> <abs out dir> [preview] (docs/orbit/o1-room-reel-spec.md).` to the header.

- [ ] **Step 5: Run the checks and watch them pass**

Same two commands as Step 2. Expected: `PANEL checked`, `ROOMFIRST checked`. Also re-run `-- feed` (the scroll reel's feed check) to confirm the `feed_strips` split changed nothing: `FEED checked`.

- [ ] **Step 6: The test reel and the run script**

`reels/room_test/reel.json` (5 s, one swipe; she stands and watches; the pipeline's smoke test):

```json
{
  "width": 1080,
  "height": 1920,
  "frames": 120,
  "faces": [[1, "observing"], [70, "curious"]],
  "feed": [
    { "file": "assets/model_v2/reel_samples/feed-1.webm", "offset": 3, "name": "Yourusernamewillbepublic2", "caption": "Cat discovers it was being spied on" },
    { "file": "assets/model_v2/reel_samples/feed-2.webm", "offset": 0, "name": "Garimabhandari007", "caption": "Birds chirping in Dehradun" }
  ],
  "swipes": [60]
}
```

`reels/room_test/motion.py`:

```python
# The room pipeline's test reel: she stands in her spot and watches the hologram, breathing and swaying. Nothing else, so the render time measured is the room's.
import clips as c


def motion(arm, frame, edit):
    return c.idle(arm, frame)
```

`build/run_room.sh`:

```sh
#!/bin/sh
# Builds a room reel: checks, her motion, the room, the panel pass, her in the room with the panel on the hologram, the sound, and the result's checks.
# Usage: sh assets/model_v2/build/run_room.sh reels/<name> [preview]. Output: renders/reels/<name>/ (git-ignored): panel/, room/, preview.mp4 or reel.mp4.
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
[ -x "$B" ] || { echo "no Blender at $B"; exit 1; }
M="$(cd "$(dirname "$0")/.." && pwd -W)"  # assets/model_v2
DIR="$M/${1%/}"
NAME="$(basename "$DIR")"
MODE="${2:-}"
case "$MODE" in ""|preview) ;; *) echo "the mode is 'preview' or nothing, not '$MODE'"; exit 1;; esac
F="$M/spica-v2-clips.blend"
OUT="$M/renders/reels/$NAME"
MP4="$OUT/$([ "$MODE" = preview ] && echo preview || echo reel).mp4"
CHECK="$M/build/checks/check_reel.py"
SHOW="Error|Traceback|PROBLEM|checked|passed|ROOM|PANEL|REEL|BUILT|CLIP |ok$"
set -e -o pipefail  # a failing Blender run stops the script even through grep
python "$M/build/checks/test_reel_edit.py"
python -c "import json, sys; sys.path.insert(0, sys.argv[1]); import reel_edit as r; r.validate_room(r.load(sys.argv[2]), json.load(open(sys.argv[3]))['faces']); print('EDIT LIST ok')" "$M/build" "$DIR/reel.json" "$M/clips.json"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/room.py" 2>&1 | grep -E "$SHOW"
"$B" -b "$M/spica-room.blend" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- room 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- her 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/clips.py" -- "reel:$NAME" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/checks/check_clips.py" -- clip "$NAME" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$CHECK" -- room_motion "$DIR" 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$CHECK" -- panel "$OUT/panelcheck" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$CHECK" -- roomfirst "$OUT/roomfirst" 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/reel_review.py" -- panel "$DIR" "$OUT/panel" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/reel.py" -- room "$DIR" "$OUT" $MODE 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/reel_review.py" -- room "$DIR" "$OUT/room" "$MP4" $MODE 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$CHECK" -- scroll_review "$MP4" "$DIR" $MODE 2>&1 | grep -E "$SHOW"
echo "REEL done: $MP4"
```

The `room_motion` mode comes in Task 5. Until then, comment out that one line, and restore it in Task 5, Step 4.

- [ ] **Step 7: Run the test reel's preview and measure**

Run: `sh assets/model_v2/build/run_room.sh reels/room_test preview` (in the background; it may take 15 minutes or more).
Expected: every step's `checked`/`ok`, then `ROOM room_test 120 frames, X s per frame`, `REVIEW checked 120 frames with sound`, `REEL done: .../room_test/preview.mp4`. Read three frames from `renders/reels/room_test/room/` (1, 64, 110) to see the feed on the hologram, the slide halfway at 64, and the interface.

- [ ] **Step 8: Commit and hand it to Ethan**

```bash
git add assets/model_v2/build/reel_review.py assets/model_v2/build/reel.py assets/model_v2/build/checks/check_reel.py assets/model_v2/build/run_room.sh assets/model_v2/reels/room_test
git commit -m "feat(orbit): O1 room reel: the panel pass, the hologram playing it in the room, and the sound"
```

Tell Ethan the time per frame, and that a 15-second reel costs about 360 × that at preview size. Give him `room_test/preview.mp4` to check the hologram, the interface and the sound. **Approval gate.** His notes on the panel go into `reel_review.py` (`ui_image`, text sizes) and `room.py` (`HOLOGRAM`).

---

### Task 5: The first room reel, `scroll_room`

**Files:**
- Modify: `assets/model_v2/build/checks/check_reel.py` (mode `room_motion`)
- Create: `assets/model_v2/reels/scroll_room/reel.json`, `assets/model_v2/reels/scroll_room/motion.py`
- Modify: `assets/model_v2/build/run_room.sh` (restore the `room_motion` line)

**Interfaces:**
- Consumes: `room_scene.bring`, `to_room`; `room.CLEAR`, `WIDTH`, `DEPTH`, `HOLOGRAM`, `GROUND`; `reel_edit.offscreen`, `SWIPE_FRAMES`; `clips.idle`, `leg`, `gait_leg`, `turn`, `B`, `head_of`, `HIPS`, `SPINE`, `CHEST`, `UPPER_CHEST`, `NECK`, `HEAD`, `SOLE_Z`.
- Produces: `check_reel.py -- room_motion <abs reel dir>` printing `ROOM MOTION checked <name> <n> frames`.

- [ ] **Step 1: Write the failing check**

Add to `check_reel.py` (header and `main()` too: `room_motion <abs reel dir>` on the clips blend):

```python
FOOT_SLIDE = 0.01  # metres the ball of a foot may move along the floor while it stays on it (it pivots a little as the heel lifts)
FLOOR_TOUCH = 0.012  # metres above its standing height at which the ball of a foot counts as on the floor
WALL_ROOM = 0.12  # metres her feet and hips keep from the walls
FURNITURE_ROOM = 0.08  # and from furniture
REACH = 0.2  # metres nearer the hologram's centre her swiping hand is than her upper chest at the scroll's end


def check_room_motion(folder):
    """A room reel's motion, measured every frame with the room round her: feet do not slide, she stays on clear floor, in the picture unless marked, each swipe reaching up to the panel with the feed."""
    import room
    import room_scene
    import sprites as sp
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    edit, name = re_.load(folder / "reel.json"), folder.name
    arm, scene = bpy.data.objects["Armature"], bpy.context.scene
    action = bpy.data.actions.get("clip_" + name)
    assert action and action.get("reel"), "clip_%s is missing or not a reel motion; run clips.py -- reel:%s" % (name, name)
    if (action["first"], action["last"]) != (1, edit["frames"]):
        bad("clip_%s runs %d to %d, the reel is %d frames" % (name, action["first"], action["last"], edit["frames"]))
    cam = room_scene.bring(scene)
    scene.render.resolution_x, scene.render.resolution_y = edit["width"], edit["height"]
    solid = [o for o in bpy.data.collections["room"].all_objects if o.get("solid")]
    rects = []
    for o in solid:
        cs = [room_scene.placement() @ (o.matrix_world @ Vector(c)) for c in o.bound_box]  # back into room space
        rects.append((o["piece"], min(c.x for c in cs), min(c.y for c in cs), max(c.x for c in cs), max(c.y for c in cs)))
    panel = Vector(room.HOLOGRAM["centre"])
    at = lambda bone, end="head": arm.matrix_world @ getattr(arm.pose.bones[bone], end)
    balls = ("J_Bip_L_ToeBase", "J_Bip_R_ToeBase")
    stand = None
    stretch = {b: None for b in balls}  # where the ball of each foot was when it last came down
    slid, places, outside, hands = {}, {}, {}, []
    for f in range(1, edit["frames"] + 1):
        sp.pose(arm, scene, name, f)
        now = {b: at(b) for b in balls}
        stand = stand or {b: p.z for b, p in now.items()}
        for b, p in now.items():
            if p.z <= stand[b] + FLOOR_TOUCH:
                stretch[b] = stretch[b] or p.copy()
                d = (p.xy - stretch[b].xy).length
                if d > FOOT_SLIDE and b not in slid:
                    slid[b] = (f, d)
            else:
                stretch[b] = None
        for part, p in (("left foot", now[balls[0]]), ("right foot", now[balls[1]]), ("hips", at("J_Bip_C_Hips"))):
            q = room_scene.to_room(p)
            if not (-room.WIDTH / 2 + WALL_ROOM < q.x < room.WIDTH / 2 - WALL_ROOM and WALL_ROOM < q.y < room.DEPTH - WALL_ROOM):
                places.setdefault(part + " near a wall", f)
            for piece, x0, y0, x1, y1 in rects:
                if x0 - FURNITURE_ROOM < q.x < x1 + FURNITURE_ROOM and y0 - FURNITURE_ROOM < q.y < y1 + FURNITURE_ROOM:
                    places.setdefault("%s in the %s" % (part, piece), f)
        parts = {"head top": at("J_Bip_C_Head", "tail"), "left hand": at("J_Bip_L_Middle3", "tail"), "right hand": at("J_Bip_R_Middle3", "tail"), "left foot": now[balls[0]], "right foot": now[balls[1]]}
        if not re_.offscreen(edit, f):
            for part, p in parts.items():
                v = world_to_camera_view(scene, cam, p)
                if not (EDGE < v.x < 1 - EDGE and EDGE < v.y < 1 - EDGE):
                    outside.setdefault(part, f)
        high = max(("left hand", "right hand"), key=lambda h: parts[h].z)
        hands.append((parts[high].z, (room_scene.to_room(parts[high]) - panel).length, (room_scene.to_room(at("J_Bip_C_UpperChest")) - panel).length))
    for b, (f, d) in slid.items():
        bad("the %s foot slides %.1f cm along the floor (first at frame %d)" % ("left" if "_L_" in b else "right", d * 100, f))
    for what, f in places.items():
        bad("her %s (first at frame %d)" % (what, f))
    for part, f in outside.items():
        bad("her %s leaves the picture at frame %d, outside any offscreen stretch" % (part, f))
    for s in edit["swipes"]:
        end = s + re_.SWIPE_FRAMES
        z = lambda f: hands[f - 1][0]
        if z(end) < z(s) + SWIPE_RISE:
            bad("swipe at %d: her hand rises only %.2f m during the scroll" % (s, z(end) - z(s)))
        top = max(range(max(1, s - 12), min(edit["frames"], s + 30) + 1), key=z)
        if abs(top - end) > 3:
            bad("swipe at %d: her hand is highest at frame %d, not within 3 frames of the scroll's end (%d)" % (s, top, end))
        hand, chest = hands[end - 1][1:]
        if hand > chest - REACH:
            bad("swipe at %d: her hand is %.2f m from the hologram, her chest %.2f m: she is not reaching to it" % (s, hand, chest))
    print("ROOM MOTION checked", name, edit["frames"], "frames")
```

- [ ] **Step 2: The reel's edit list, then watch the check fail**

`reels/scroll_room/reel.json`: 15 s, three videos, two swipes, and the run's stretch out of frame. The beats are in `motion.py`'s header.

```json
{
  "width": 1080,
  "height": 1920,
  "frames": 360,
  "faces": [[1, "observing"], [20, "curious"], [64, "laugh"], [100, "observing"], [136, "startled"], [150, "sigh"], [176, "wonder"], [206, "laugh"], [218, "amused"], [276, "observing"], [322, "deadpan"], [344, "soft_smile"]],
  "feed": [
    { "file": "assets/model_v2/reel_samples/feed-1.webm", "offset": 3, "name": "Yourusernamewillbepublic2", "caption": "Cat discovers it was being spied on" },
    { "file": "assets/model_v2/reel_samples/feed-2.webm", "offset": 0, "name": "Garimabhandari007", "caption": "Birds chirping in Dehradun" },
    { "file": "assets/model_v2/reel_samples/feed-3.webm", "offset": 0, "name": "Yourusernamewillbepublic2", "caption": "Cute Colorful Bird on Walking on Ledge" }
  ],
  "swipes": [112, 300],
  "offscreen": [[230, 264]]
}
```

Run `room_motion` on it before `motion.py` exists:
```bash
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/checks/check_reel.py" -- room_motion "$M/reels/scroll_room" 2>&1 | grep -E "Error|PROBLEM|checked"
```
Expected: FAIL with `AssertionError: clip_scroll_room is missing or not a reel motion`.

- [ ] **Step 3: Write her motion**

First a probe (scratch, not committed) for the finger-curl axis: pose `J_Bip_L_Middle1..3` with `c.turn(axis, 60)` for each of X, Y, Z through `clips.build` on a throwaway clip, and keep the axis that moves the middle fingertip toward the palm (nearer `J_Bip_L_Hand`'s head). Ledger it as a ruling and use it for `CURL`.

`reels/scroll_room/motion.py`. Everything is eased (`smooth`). Every move is a weight envelope times a pose layered over `idle`, so moves overlap and blend rather than cut. Angles and timings are starting values for Ethan to correct from the preview.

```python
# Her motion for the first room reel: she watches the hologram on her left, leans in, points, laughs at the camera over her shoulder, swipes, recoils, facepalms,
# jumps and claps, runs off along the floor out of the picture and back, swipes again, shrugs at the camera and ends hands on hips.
# Beats (frames): watch 1-28 | lean in 20-48 | point 40-70 | laugh back at the camera 64-100 | swipe 1 at 112 | recoil 136-152 | facepalm 150-178 |
# jump 176-206 | clap 206-222 | run out and back 218-276 | swipe 2 at 300 | shrug at the camera 322-346 | hands on hips 344-360. Timed by reel.json.
# Written fresh for this reel (docs/orbit/o1-room-reel-spec.md); after Ethan approves it, its new moves are kept in reels/moves.py.
import math

from mathutils import Quaternion, Vector

import clips as c
import reel_edit as re_

CURL = "Z"  # finger-curl axis in her axes, from the Step 3 probe
FINGERS = ("Index", "Middle", "Ring", "Little")
LEAD, RECOVER = 12, 18  # frames of wind-up before a swipe's scroll, and of the arm coming down after it
# Her swiping (right) arm, frames from the scroll's start: upper arm forward (X), out (Y), turned in (Z), forearm bend (X). She faces the hologram, so forward is toward it.
SWIPE = ((-LEAD, 0, 0, 0, 0), (0, -70, 20, 0, -55), (re_.SWIPE_FRAMES, -150, 30, 10, -10), (re_.SWIPE_FRAMES + 3, -150, 30, 10, -10), (re_.SWIPE_FRAMES + RECOVER, 0, 0, 0, 0))
LOOK_BACK = {c.SPINE: 10, c.CHEST: 14, c.UPPER_CHEST: 18, c.NECK: 18, c.HEAD: 30}  # degrees each turns toward her left to face the camera over her left shoulder: 90 in all
RUN_TO = Vector((1.24, -1.24, 0))  # where the run takes her hips, in her own axes (her front-left): room space 1.75 m toward the left wall along the lane, out of the picture
RUN = (218, 242, 250, 276)  # leaves, reaches, turned back, home
STRIDE = 12  # frames per running cycle (two steps); the hips must travel one cycle's length per STRIDE frames, or the planted foot slides (Step 4)
RUN_FACING = 45  # degrees her hips turn to face the way out (her facing (0, -1) turned to her front-left)
JUMP = (176, 184, 192, 200, 206)  # crouch, take off, top, land, settled
JUMP_HEIGHT = 0.22


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def window(frame, a, b, c_, d):
    """0 before a, up to 1 by b, held, back to 0 from c_ to d."""
    return smooth((frame - a) / (b - a)) * (1 - smooth((frame - c_) / (d - c_)))


def keyed(t, keys):
    """Values between keys, eased in and out; zeros outside them."""
    for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / (t1 - t0))
            return [x + (y - x) * k for x, y in zip(a, b)]
    return [0.0] * (len(keys[0]) - 1)


def blend(turns, layer, weight):
    """Lays a layer of turns over the turns so far, at a weight."""
    if weight <= 0:
        return
    for bone, q in layer.items():
        turns[bone] = Quaternion().slerp(q, weight) @ turns.get(bone, Quaternion())


def arm_pose(side, forward, out, twist, bend):
    return {c.B(side, "UpperArm"): c.turn("Z", twist) @ c.turn("Y", out if side == "R" else -out) @ c.turn("X", forward), c.B(side, "LowerArm"): c.turn("X", bend)}


def fist(side, amount, keep_index=False):
    return {c.B(side, "%s%d" % (f, j)): c.turn(CURL, (1 if side == "L" else -1) * amount) for f in FINGERS if not (keep_index and f == "Index") for j in (1, 2, 3)}


def lean_in(f):
    return {c.SPINE: c.turn("X", 6), c.CHEST: c.turn("X", 6), c.UPPER_CHEST: c.turn("X", 5), c.HEAD: c.turn("X", 6) @ c.turn("Y", 8)}


def point(f):
    """Her left arm out toward the hologram, index finger straight, the others curled; a small jab in the middle."""
    jab = 6 * math.sin(math.pi * min(max((f - 48) / 10, 0), 1))
    layer = arm_pose("L", -78 - jab, 12, -20, -8)
    layer.update(fist("L", 75, keep_index=True))
    layer[c.HEAD] = c.turn("X", -4)
    return layer


def look_back(f):
    return {bone: c.turn("Z", deg) for bone, deg in LOOK_BACK.items()}


def laugh(f):
    shake = 3 * math.sin(math.tau * f / 7)
    return {c.SPINE: c.turn("X", 14), c.CHEST: c.turn("X", 10 + shake), c.UPPER_CHEST: c.turn("X", 8), c.HEAD: c.turn("X", -6), **arm_pose("L", -20, 0, 30, -70), **arm_pose("R", -25, 0, -30, -75)}


def recoil(f):
    return {c.SPINE: c.turn("X", -8), c.UPPER_CHEST: c.turn("X", -8), c.HEAD: c.turn("X", -10), **arm_pose("L", -35, 10, 0, -95), **arm_pose("R", -30, 10, 0, -90)}


def facepalm(f):
    """Her left hand to her forehead, head dropping into it."""
    return {c.HEAD: c.turn("X", 14), c.NECK: c.turn("X", 6), **arm_pose("L", -95, -20, 40, -135)}


def clap(f):
    together = 0.5 + 0.5 * math.cos(math.tau * (f - 206) / 6)  # 1 when the hands meet
    out = 6 + 14 * (1 - together)
    return {c.UPPER_CHEST: c.turn("X", 3), **arm_pose("L", -55, -out, 35, -80), **arm_pose("R", -55, -out, -35, -80)}


def shrug(f):
    return {c.HEAD: c.turn("Y", 10), c.B("L", "Shoulder"): c.turn("Y", 12), c.B("R", "Shoulder"): c.turn("Y", -12), **arm_pose("L", -10, 25, 0, -95), **arm_pose("R", -10, 25, 0, -95)}


def hands_on_hips(f):
    return {**arm_pose("L", 8, 35, -20, -100), **arm_pose("R", 8, 35, 20, -100)}


def swipe(f, s):
    forward, out, twist, bend = keyed(f - s, SWIPE)
    if not (forward or out or bend):
        return {}
    return arm_pose("R", forward, out, twist, bend)


def jump(f):
    """Crouch, spring up, land, absorb: the hips' height, and the arms swinging up."""
    crouch, off, top, land, done = JUMP
    if f < crouch or f > done:
        return 0.0, 0.0
    if f < off:
        return -0.12 * smooth((f - crouch) / (off - crouch)), smooth((f - crouch) / (off - crouch))
    if f < land:
        t = (f - off) / (land - off)
        return JUMP_HEIGHT * 4 * t * (1 - t) - 0.12 * (1 - smooth(t * 3)), 1.0
    return -0.1 * math.sin(math.pi * (f - land) / (done - land)), 1 - smooth((f - land) / (done - land))


def run(arm, f):
    """Out to RUN_TO and back: her hips travel, turned the way she runs, and her legs follow the walk's curves faster, so a planted foot keeps its place."""
    leave, reach, back, home = RUN
    if not leave <= f <= home:
        return None
    if f <= reach:
        along, facing = (f - leave) / (reach - leave), RUN_FACING * smooth((f - leave) / 4)  # steady speed, so the stride can match it
    elif f < back:
        along, facing = 1.0, RUN_FACING - 180 * smooth((f - reach) / (back - reach))
    else:
        along, facing = 1 - (f - back) / (home - back), (RUN_FACING - 180) * (1 - smooth((f - back) / (home - back)))
    hips = c.turn("Z", facing)
    at = RUN_TO * along
    p = ((f - leave) / STRIDE) % 1
    turns = {c.HIPS: hips, c.SPINE: c.turn("X", 8), c.HEAD: c.turn("Z", -facing * 0.5)}
    turns.update(arm_pose("L", 30 * math.cos(math.tau * p), 0, 0, -80))
    turns.update(arm_pose("R", -30 * math.cos(math.tau * p), 0, 0, -80))
    lowest = []
    for side, phase in (("L", p), ("R", (p + 0.5) % 1)):
        legs, low = c.gait_leg(arm, side, phase, hips, at)
        turns.update(legs)
        lowest.append(low)
    at.z = c.SOLE_Z - min(lowest)
    return turns, at


def motion(arm, frame, edit):
    f = frame
    ran, into = run(arm, f), window(f, RUN[0], RUN[0] + 4, RUN[3] - 4, RUN[3])  # the run eases in and out of her standing over 4 frames
    if ran and into >= 1:
        return ran
    turns, at = c.idle(arm, f)
    blend(turns, lean_in(f), window(f, 20, 30, 40, 48))
    blend(turns, point(f), window(f, 40, 50, 62, 70))
    back = max(window(f, 64, 74, 92, 100), window(f, 322, 330, 340, 346))
    blend(turns, look_back(f), back)
    blend(turns, laugh(f), window(f, 66, 74, 90, 100))
    for s in edit["swipes"]:
        blend(turns, swipe(f, s), 1.0)
    blend(turns, recoil(f), window(f, 136, 139, 146, 152))
    blend(turns, facepalm(f), window(f, 150, 158, 170, 178))
    rise, arms_up = jump(f)
    blend(turns, {**arm_pose("L", -60, 10, 0, -30), **arm_pose("R", -60, 10, 0, -30)}, arms_up)
    blend(turns, clap(f), window(f, 206, 210, 218, 222))
    blend(turns, shrug(f), window(f, 324, 330, 340, 346))
    blend(turns, hands_on_hips(f), window(f, 344, 352, 361, 362))
    at = at + Vector((0, 0, rise))
    for side in "LR":  # the feet stay where she stands; in the jump's air they hang under her and leave the floor
        ankle = c.head_of(arm, c.B(side, "Foot"))
        if rise > 0:
            ankle = ankle + Vector((0, 0, rise))
        turns.update(c.leg(arm, side, ankle, 0, turns[c.HIPS], at))
    if ran:
        blend(turns, ran[0], into)
        at = at.lerp(ran[1], into)
    return turns, at
```

- [ ] **Step 4: Build, check, and fix until it passes**

Restore the `room_motion` line in `run_room.sh`, then:
```bash
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/clips.py" -- reel:scroll_room 2>&1 | grep -E "Error|BUILT"
"$B" -b "$M/spica-v2-clips.blend" --python-exit-code 1 -P "$M/build/checks/check_reel.py" -- room_motion "$M/reels/scroll_room" 2>&1 | grep -E "Error|PROBLEM|checked"
```
Expected after fixing: `ROOM MOTION checked scroll_room 360 frames`. Each `PROBLEM` is fixed in `motion.py`, never by loosening the check:
- **A foot slides during the run:** the hips travel faster or slower than the stride carries the feet. Measure the cycle's length once (the ball of a foot's backward travel through its stance, from `c.gait_leg` with `at` zero), then set `STRIDE` so the hips cover that length per cycle. Ease-in and ease-out frames slide most: shorten them.
- **Her hips or feet are in a piece of furniture, or near a wall:** shorten `RUN_TO`, or change its direction.
- **A hand leaves the picture:** lower that move's arm.
- **The swipe doesn't reach the hologram:** more `forward` in `SWIPE`.

Then render four front stills from the clip (frames 50, 120, 190, 240, using `room_scene.py`'s still code with `sp.pose(arm, scene, "scroll_room", f)`) and look at them yourself, for the point, the swipe, the jump's top, and the run back.

- [ ] **Step 5: The preview**

Run in the background: `sh assets/model_v2/build/run_room.sh reels/scroll_room preview`.
Expected: everything `checked`, then `REVIEW checked 360 frames with sound`, `REEL done: .../scroll_room/preview.mp4`.

- [ ] **Step 6: Commit and hand it to Ethan**

```bash
git add assets/model_v2/reels/scroll_room assets/model_v2/build/checks/check_reel.py assets/model_v2/build/run_room.sh
git commit -m "feat(orbit): O1 room reel: her first room reel written and measured, preview rendered"
```

Give Ethan `renders/reels/scroll_room/preview.mp4` and ask him to look at:
- each move: does it read?
- the transitions between moves
- an arm through her body or hair
- the run and the jump

**Approval gate.** His corrections go into `motion.py` and `reel.json`. Re-run Step 4, then Step 5. After he approves, render the full size: `sh assets/model_v2/build/run_room.sh reels/scroll_room`.

---

### Task 6: Keep the moves, and the docs

**Files:**
- Create: `assets/model_v2/reels/moves.py`
- Modify: `assets/model_v2/reels/scroll_room/motion.py` (import its moves back from `moves.py`)
- Modify: `assets/model_v2/build/clips.py` (`add_reel` puts `REELS` on `sys.path` so a motion can `import moves`)
- Modify: `CLAUDE.md`, `docs/orbit/o1-room-reel-spec.md` (status), `DECISIONS.md`

Only after Ethan approves the `scroll_room` reel.

- [ ] **Step 1: Record the approved motion, then move the moves**

Before changing anything, write each bone's rotation at every frame of the built `clip_scroll_room` to a scratch JSON (a short Blender script: `sp.pose` per frame, then `pb.rotation_quaternion` and the hips' location). This is the reference.

Move the approved moves into `reels/moves.py`, with the helpers they use (`smooth`, `window`, `keyed`, `blend`, `arm_pose`, `fist`, `point`, `lean_in`, `look_back`, `laugh`, `recoil`, `facepalm`, `clap`, `shrug`, `hands_on_hips`, `jump`, `run`):
- Give each one its settings as arguments with this reel's values as defaults: the arm side, the size, the frames, `RUN_TO`.
- Start the file with a plain-English header: "Her moves kept from approved reels, as starting points a new reel varies; never played back unchanged."
- Give each function a line saying which reel it came from.

In `motion.py`, `from moves import ...` and keep only the reel's own timing and choreography. In `clips.py`'s `add_reel`, add `sys.path.insert(0, str(REELS))` before loading the module.

- [ ] **Step 2: Rebuild and compare**

Rebuild `reel:scroll_room`, write the same JSON, and compare it to the reference.
Expected: every value equal within 1e-6. Then run `room_motion`: `ROOM MOTION checked`.

- [ ] **Step 3: Docs**

- **`CLAUDE.md`:** a "Room reels" bullet. `sh assets/model_v2/build/run_room.sh reels/<name> [preview]` builds a room reel: the room (`room.py`), the panel pass and her in the room with the hologram, to `renders/reels/<name>/`. Kept moves are in `reels/moves.py`.
- **The spec's status line:** built, and approved on its date.
- **`DECISIONS.md` rows, dated:**
  - the room's width (3.0 m, for the vertical frame)
  - the panel pass at 720×1280
  - the two-pass hologram
  - the finger-curl axis
  - every ruling from the ledger that changes a value Ethan may revisit

- [ ] **Step 4: Run every suite, then commit**

Run `run_room.sh reels/scroll_room preview` again (proving nothing moved), `run_scroll.sh reels/scroll_test preview` (the previous proof of concept still works) and `python assets/model_v2/build/checks/test_reel_edit.py`.

```bash
git add assets/model_v2/reels CLAUDE.md docs/orbit/o1-room-reel-spec.md DECISIONS.md assets/model_v2/build/clips.py
git commit -m "feat(orbit): O1 room reel: approved moves kept in reels/moves.py; docs"
```
