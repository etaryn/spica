# Writes the fixture the player's body.js is checked against: what each of her clip functions (clips.py) gives at sampled frames,
# and the normalised bone turns Blender's posed bones show for it, so the port and its conversion are both proved against Blender.
#   blender -b assets/model_v2/spica-v2.blend -P o2/export/body_fixture.py -- o2/player/body.fixture.json
# Also writes the rig numbers body.js needs (rest joints, her standing turns), so its tests run without the model.
import json
import sys
from pathlib import Path

import bpy

BUILD = Path(bpy.data.filepath).parent / "build"
sys.path.insert(0, str(BUILD))
import clips  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--") + 1])
ARM = bpy.data.objects["Armature"]
EVERY = 4  # sample frames 1, 5, 9 ...
LEG = ("UpperLeg", "LowerLeg", "Foot", "ToeBase")


def q(v):
    return [round(x, 6) for x in (v.x, v.y, v.z, v.w)]  # three.js order: x, y, z, w


def v3(v):
    return [round(x, 6) for x in v]


def to_gltf(r):
    return [round(x, 6) for x in (r.x, r.z, -r.y, r.w)]  # Blender (x, y, z) is glTF (x, z, -y)


def world_turns():
    """Each bone's turn from its rest, in world axes: the player's normalised bones hold these as parent-relative turns."""
    return {pb.name: pb.matrix.to_quaternion() @ pb.bone.matrix_local.to_quaternion().inverted() for pb in ARM.pose.bones}


down, standing = clips.stance(ARM)
rig = {
    "rest": {n: v3(ARM.data.bones[n].head_local) for n in [clips.HIPS] + [clips.B(s, b) for s in "LR" for b in LEG]},
    "standing": {pb.name: q(standing[pb.name]) for pb in ARM.pose.bones if pb.name.startswith("J_Bip")},
    # each bone's arms-down turn in world axes, relative to its parent: rest @ basis @ rest^-1
    "down": {},
    "parent": {pb.name: pb.parent.name for pb in ARM.pose.bones if pb.name.startswith("J_Bip") and pb.parent},
}
for pb in ARM.pose.bones:
    if pb.name.startswith("J_Bip"):
        rest = pb.bone.matrix_local.to_quaternion()
        d = rest @ down[pb.name] @ rest.inverted()
        if abs(d.angle) > 1e-6:
            rig["down"][pb.name] = q(d)

out = {"rig": rig, "clips": {}}
for name, (function, length, _) in clips.CLIPS.items():
    samples = []
    for f in range(1, length + 1, EVERY):
        turns, at = function(ARM, f)
        for pb in ARM.pose.bones:  # back to her stance first: a clip leaves bones it doesn't turn where they stand
            pb.rotation_quaternion = down[pb.name]
        clips.pose_frame(ARM, turns, at, down, standing)
        bpy.context.view_layer.update()
        w = world_turns()
        normalised = {}
        for pb in ARM.pose.bones:
            if not pb.name.startswith("J_Bip"):
                continue
            local = (w[pb.parent.name].inverted() @ w[pb.name]) if pb.parent else w[pb.name]
            if abs(local.angle) > 1e-6:
                normalised[pb.name] = to_gltf(local)
        samples.append({"frame": f, "turns": {b: q(t) for b, t in turns.items()}, "at": v3(at), "normalised": normalised})
    out["clips"][name] = samples
    print("fixture", name, len(samples))
OUT.write_text(json.dumps(out, separators=(",", ":")) + "\n", newline="\n")
print("wrote", OUT)
