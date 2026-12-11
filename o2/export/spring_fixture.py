# Writes the fixture the player's springs.js is checked against: her spring solver (spring.py) baked over her clips, every
# frame's input (the world place of the bones her chains hang from) and output (each swing bone's keyed turn).
#   blender -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P o2/export/spring_fixture.py -- o2/player/springs.fixture.json
# The bake keeps everything but the clearance from her meshes, which the player cannot do (it needs her meshes in Blender):
# a second bake with it on says how much that leaves out.
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

BUILD = Path(bpy.data.filepath).parent / "build"
sys.path.insert(0, str(BUILD))
import clips  # noqa: E402
import spring  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--") + 1])
ARM = bpy.data.objects["Armature"]
CLIPS = ("walk", "look_up")


def q(r):
    return [round(x, 6) for x in (r.x, r.y, r.z, r.w)]  # three.js order: x, y, z, w


def m4(m):
    return [round(m[r][c], 6) for c in range(4) for r in range(4)]  # column by column, as three.js Matrix4.fromArray reads


def baked(name):
    """Each frame of a built clip: its chains' parent bones in the world, and every swing bone's turn."""
    ARM.animation_data.action = bpy.data.actions["clip_" + name]
    act = ARM.animation_data.action
    frames = []
    for f in range(1, act["last"] + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        frames.append(
            {
                "parents": {p: m4(ARM.matrix_world @ ARM.pose.bones[p].matrix) for p in parents},
                "turns": {b.name: q(ARM.pose.bones[b.name].rotation_quaternion) for c, _ in chains for b in c},
            }
        )
    ARM.animation_data.action = None
    return frames


clips.add_bob_bones(ARM)
chains = spring.chains(ARM)
parents = sorted({c[0].parent.name for c, _ in chains})
kind_of = {id(k): n for n, k in (("pony", spring.PONY), ("bust", spring.BUST), ("bob", spring.BOB))}
out = {
    "kinds": {"pony": spring.PONY, "bust": spring.BUST, "bob": spring.BOB},
    "torso": spring.TORSO.tolist(),
    "world": m4(ARM.matrix_world),
    "chains": [
        {
            "kind": kind_of[id(k)],
            "parent": c[0].parent.name,
            "parentRest": m4(c[0].parent.matrix_local),
            "bones": [{"name": b.name, "rest": m4(b.matrix_local), "length": round(b.length, 6)} for b in c],
        }
        for c, k in chains
    ],
    "clips": {},
}

# The bake without clearance: her torso outline, cone, carry, hang, stiffness and drag all as spring.py has them.
with_meshes = spring.solid_tree, spring.clearance
spring.solid_tree = lambda names=None: None
spring.clearance = lambda tree, p: (Vector((0, 0, 1)), 1e9)
for name in CLIPS:
    clips.build(ARM, name)
    out["clips"][name] = baked(name)
    print("fixture", name, len(out["clips"][name]))

# The same walk with clearance on: how far it moves any swing bone, for the record.
spring.solid_tree, spring.clearance = with_meshes
clips.build(ARM, "walk")
full = baked("walk")
turn = lambda t: Quaternion((t[3], t[0], t[1], t[2]))  # noqa: E731
apart = max(
    turn(a["turns"][n]).rotation_difference(turn(b["turns"][n])).angle
    for a, b in zip(out["clips"]["walk"], full)
    for n in a["turns"]
)
out["clearanceMoves"] = round(math.degrees(apart), 3)
print("clearance moves a swing bone by up to", out["clearanceMoves"], "degrees")
OUT.write_text(json.dumps(out, separators=(",", ":")) + "\n", newline="\n")
print("wrote", OUT)
