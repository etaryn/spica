# Face slice F1: can her sculpted mouth hold her closed shapes? Renders each closed mouth part on the sculpted mouth alone
# (drawn line hidden), plus today's drawn line at rest for comparison, and measures where the lip seam shows a line.
# With "lip", her painted lip line (lip_line.py) is laid on first and the outline shell stays hidden.
# Read-only on the .blend. Args after --: <output dir> [lip]
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import brow_over
import face_expr
import lip_line

args = sys.argv[sys.argv.index("--") + 1:]
out = Path(args[0])
LIP = "lip" in args
WIDE = "wide" in args  # the whole face, as her expression sheets frame it
OPT = dict(a.split("=", 1) for a in args[1:] if "=" in a)  # thick=1.6 (stroke scale), line=HEX, corner=HEX, only=a,b
lip_line.THICK *= float(OPT.get("thick", 1))
lip_line.CORNER_THICK *= float(OPT.get("thick", 1))
lip_line.pal.LIP_LINE = OPT.get("line", lip_line.pal.LIP_LINE)
lip_line.pal.LIP_CORNER = OPT.get("corner", lip_line.pal.LIP_CORNER)
out.mkdir(parents=True, exist_ok=True)

# Kyndred's closed mouth parts, each from keys her face already has.
SHAPES = {
    "rest": {},
    "close": {"Fcl_MTH_Close": 100},
    "neutral": {"Fcl_MTH_Neutral": 100},
    "smile": {"mouthSmileLeft": 100, "mouthSmileRight": 100},
    "smile_fun": {"Fcl_MTH_Fun": 100},
    "corners_down": {"mouthFrown": 100},
    "pout": {"Fcl_MTH_Angry": 100},
    "cat": {"mouthPress+CatMouth": 100},
    "smirk": {"mouthSmileLeft": 100},
    "widen": {"mouthStretchLeft": 100, "mouthStretchRight": 100},
    "press": {"mouthPressLeft": 100, "mouthPressRight": 100},
    "small": {"Mouth_Small": 100},
}
if LIP:  # open shapes too: the painted line should split onto both lips
    SHAPES.update({"aa": {"Fcl_MTH_A": 100}, "oh": {"Fcl_MTH_O": 100}, "ee": {"Fcl_MTH_E": 100}})
    # Her lips sit slightly apart at rest, which splits the line around her teeth; VRoid's Fcl_MTH_Close shuts them.
    for n in ("smile", "smirk", "corners_down", "cat", "small", "press", "widen"):
        SHAPES[n + "+close"] = {**SHAPES[n], "Fcl_MTH_Close": 100}

face = bpy.data.objects["Face"]
keys = face.data.shape_keys.key_blocks
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.render.resolution_x = sc.render.resolution_y = 700
world = bpy.data.worlds.new("review")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.84, 0.84, 0.89, 1)
sc.world = world
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 3.0, 0.03
sun.rotation_euler = (math.radians(33), 0, math.radians(-22))
sc.collection.objects.link(sun)

# Centre on the sculpted mouth: the faces using the mouth material slot.
mw = face.matrix_world
pts = [mw @ face.data.vertices[v].co for p in face.data.polygons if p.material_index == 0 for v in p.vertices]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
centre = (lo + hi) / 2
print("MOUTH_BOX", tuple(round(c, 4) for c in lo), tuple(round(c, 4) for c in hi))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type, cam.data.ortho_scale = "ORTHO", 0.30 if WIDE else 0.11
cam.location = Vector((centre.x, -6.05, 1.445 if WIDE else centre.z + 0.012))
cam.rotation_euler = (math.radians(90), 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam


def sculpted(shape):
    for k in keys:
        if k.name != "Basis":
            k.value = 0.0
    keys["Fcl_EYE_Close"].value = 0.2  # her resting lid
    for key, percent in shape.items():
        keys[key].value = percent / 100.0
    for follower in face_expr.FOLLOWERS:
        for k in bpy.data.objects[follower].data.shape_keys.key_blocks:
            if k.name != "Basis":
                k.value = keys[k.name].value
    face.material_slots[0].material = bpy.data.materials[face_expr.MOUTH]
    bpy.data.objects["mouth_outline"].hide_render = LIP
    bpy.data.objects["accent_face_mouth"].hide_render = True
    bpy.data.objects["accent_water"].hide_render = bpy.data.objects["accent_water_back"].hide_render = True
    face_expr.set_overlay([], face_expr.TEX)


# Today's resting face, drawn line and all, for comparison.
face_expr.use("neutral")
sc.render.filepath = str(out / "00_today_drawn.png")
brow_over.render(sc)
if LIP:
    lip_line.paint(face, highlight=False)
    sculpted({})
    sc.render.filepath = str(out / "rest_nohighlight.png")
    brow_over.render(sc)
    lip_line.paint(face)

for name, shape in SHAPES.items():
    if "only" in OPT and name not in OPT["only"].split(","):
        continue
    sculpted(shape)
    sc.render.filepath = str(out / ("%s.png" % name))
    brow_over.render(sc)
# The same with the lip outline shell hidden, to tell its line from the gap between the lips.
for name in () if LIP else ("rest", "smile", "cat"):
    sculpted(SHAPES[name])
    bpy.data.objects["mouth_outline"].hide_render = True
    sc.render.filepath = str(out / ("nohull_%s.png" % name))
    brow_over.render(sc)
mo = bpy.data.objects["mouth_outline"]
print("HULL", [m.name for m in mo.data.materials], [(md.type, getattr(md, "thickness", None)) for md in mo.modifiers])
print("RENDERED", len(SHAPES) + 4)
