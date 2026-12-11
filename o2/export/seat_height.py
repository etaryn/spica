"""Her seat height: in her sit_edge pose (clips.py), how high the lowest point of what she sits on (her shorts, under
her hips and the backs of her thighs, not her hanging legs) is above the floor; her parka's hem drapes lower, over the
edge, and is printed for reference. Live, she sits on the
taskbar's edge with her whole body dropped by this, so her seat is on the edge. Prints SEAT_HEIGHT <metres>.
  blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P o2/export/seat_height.py"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "assets" / "model_v2" / "build"))
import clips  # noqa: E402

SEAT = (-0.25, 0.20)  # metres from her hips along y (she faces -y): the backs of her thighs to behind her seat
SIDE = 0.2  # metres either side of her hips

ARM = bpy.data.objects["Armature"]
down, standing = clips.stance(ARM)
turns, at = clips.sit_edge(ARM, 1)
clips.pose_frame(ARM, turns, at, down, standing)
bpy.context.view_layer.update()
hips = ARM.matrix_world @ ARM.pose.bones[clips.HIPS].head
graph = bpy.context.evaluated_depsgraph_get()
lowest = []
for name in ("denim", "parka"):
    ob = bpy.data.objects.get(name)
    if ob is None:
        continue
    ev = ob.evaluated_get(graph)
    me = ev.to_mesh()
    co = np.array([tuple(ev.matrix_world @ v.co) for v in me.vertices])
    ev.to_mesh_clear()
    near = co[(np.abs(co[:, 0] - hips.x) < SIDE) & (co[:, 1] > hips.y + SEAT[0]) & (co[:, 1] < hips.y + SEAT[1])]
    lowest.append(float(near[:, 2].min()))
    print(name, "lowest under her seat", round(lowest[-1], 4))
print("SEAT_HEIGHT", round(lowest[0], 3), "hips at", round(hips.z, 3))
