# Renders her face for review: named faces at a face crop, an eye crop or a mouth crop, after repainting her face
# with any painter settings overridden (to show options side by side). Read-only on the .blend.
# Args after --: <output dir> [faces=neutral,happy] [crop=face|eyes|mouth] [paint=none] [set=module.NAME=value ...]
#   e.g. set=eye_paint.LASH_DROP=50 set=skin_paint.BLUSH_ALPHA=0.6 set=blush_shape.SOFT=1.0 set=palette.BLUSH=F5A0A8
import ast
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import brow_over
import eye_paint
import face_expr2
import palette
import blush_shape
import skin_paint

args = sys.argv[sys.argv.index("--") + 1:]
out = Path(args[0])
out.mkdir(parents=True, exist_ok=True)
opt = dict(a.split("=", 1) for a in args[1:] if "=" in a and not a.startswith("set="))
modules = {"eye_paint": eye_paint, "skin_paint": skin_paint, "blush_shape": blush_shape, "palette": palette}
for a in args[1:]:
    if a.startswith("set="):
        target, value = a[4:].split("=", 1)
        module, name = target.split(".")
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            pass  # a hex colour stays a string
        assert hasattr(modules[module], name), target
        setattr(modules[module], name, value)

face = bpy.data.objects["Face"]
if opt.get("paint") != "none":  # paint=none shows the file as built
    skin_paint.paint(face)
    eye_paint.paint()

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
CROPS = {"face": (0.30, 1.445), "eyes": (0.17, 1.440), "mouth": (0.09, 1.380)}  # ortho width, height of the centre
width, z = CROPS[opt.get("crop", "face")]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type, cam.data.ortho_scale = "ORTHO", width
cam.location = Vector((0, -6.05, z))
cam.rotation_euler = (math.radians(90), 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam

names = opt.get("faces", "neutral").split(",")
for name in names:
    face_expr2.use(name)
    sc.render.filepath = str(out / ("%s.png" % name))
    brow_over.render(sc)
print("RENDERED", len(names))
