# Renders her in Blender at a view from o2/views.json, arms down, with the toon review light and brows over the fringe, to compare with the player.
# blender -b assets/model_v2/spica-v2.blend -P o2/export/blender_still.py -- <view> <out.png> [pose|none]
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
view_name, out = args[:2]
pose = args[2] if len(args) > 2 else "arms_down"  # "none" keeps her T-pose rest
O2 = Path(__file__).resolve().parent.parent
view = json.loads((O2 / "views.json").read_text())[view_name]
sys.path.insert(0, str(Path(bpy.data.filepath).parent / "build"))
import brow_over  # noqa: E402
import rig_poses  # noqa: E402

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
if pose != "none":
    rig_poses.apply(bpy.data.objects["Armature"], pose)

# The toon review light from render.py.
world = bpy.data.worlds.new("review")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.84, 0.84, 0.89, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy, sun.data.angle = 3.0, 0.03
sun.rotation_euler = (math.radians(33), 0, math.radians(-22))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.clip_end = 40
a = math.radians(view["az"])
d = Vector((math.sin(a), -math.cos(a), 0))
centre = Vector(view["centre"])
cam.location = centre + d * 6
cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
w, h = view["w"], view["h"]
cam.data.ortho_scale = view["height"] * max(w, h) / h  # Blender's ortho scale spans the longer side
scene.render.resolution_x, scene.render.resolution_y = w, h
scene.render.filepath = str(Path(out).resolve())
brow_over.render(scene)
