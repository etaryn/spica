# The poses for checking her rig, as turns of bones about world axes from her rest pose, the T-pose.
import json
import math

import bpy
from mathutils import Matrix, Quaternion, Vector


def B(side, name):
    return "J_Bip_%s_%s" % (side, name)


def both(name, axis, left):
    """The same turn on both sides; a turn about Y or Z is mirrored, a turn about X is not."""
    return [(B("L", name), axis, left), (B("R", name), axis, left if axis == "X" else -left)]


SCAPULA_SHARE = 60 / 150  # Inman's 2:1 over the 150 degrees of elevation above 30


def raise_arms(degrees, start=90):
    """Both arms raised to the side by this many degrees from the T-pose (where each arm is already raised 90 degrees
    from hanging), shared between collarbone and upper arm by the scapulohumeral rhythm (Inman, Saunders and Abbott 1944):
    no shoulder-blade turn for the first 30 degrees of elevation, then the arm and shoulder blade share the rest 2:1, so
    the shoulder blade turns 60 of a full 180. Her Shoulder bone carries the shoulder blade's share."""
    blade = SCAPULA_SHARE * (max(start + degrees, 30) - max(start, 30))
    return [(B("L", "Shoulder"), "Y", -blade), (B("L", "UpperArm"), "Y", -(degrees - blade)), (B("R", "Shoulder"), "Y", blade), (B("R", "UpperArm"), "Y", degrees - blade)]


POSES = {  # from her rest pose, the T-pose. Arms lowered go through lower_arms
    "rest": [],
    "arms_down": [],
    "a_pose": [],
    "arms_forward": [(B("L", "UpperArm"), "Z", -85), (B("R", "UpperArm"), "Z", 85)],
    "arms_crossed": [(B("L", "UpperArm"), "Z", -110), (B("R", "UpperArm"), "Z", 110), (B("L", "LowerArm"), "Z", -45), (B("R", "LowerArm"), "Z", 45)],
    "arms_up": raise_arms(60),
    "arms_overhead": raise_arms(85),
    "sit": both("UpperLeg", "X", -90) + both("LowerLeg", "X", 90),
    "lean": [("J_Bip_C_Spine", "X", 20), ("J_Bip_C_Chest", "X", 15), ("J_Bip_C_UpperChest", "X", 10), ("J_Bip_C_Neck", "X", 10)],
    "head_turn": [("J_Bip_C_Neck", "Z", 15), ("J_Bip_C_Head", "Z", 40), ("J_Bip_C_Head", "X", 20), ("J_Bip_C_Head", "Y", 15)],
    "stride": [(B("L", "UpperLeg"), "X", -35), (B("R", "UpperLeg"), "X", 25), (B("L", "LowerLeg"), "X", 20), (B("R", "LowerLeg"), "X", 40)],
    "twist": [("J_Bip_C_Spine", "Z", 25), ("J_Bip_C_Chest", "Z", 20), ("J_Bip_C_UpperChest", "Z", 15)],
}
LOWERED = {"arms_down": 1.0, "a_pose": 40 / 75}  # how far her arms have come down from the T-pose to her resting pose


def set_down_shapes(value):
    """The shapes that hold her approved arms-down look, on the meshes that have one."""
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data.shape_keys and "arms_down" in ob.data.shape_keys.key_blocks:
            ob.data.shape_keys.key_blocks["arms_down"].value = value


def reset(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    set_down_shapes(0.0)


def turn(arm, bone, axis, degrees):
    pb = arm.pose.bones[bone]
    head = arm.matrix_world @ pb.head
    spin = Matrix.Translation(head) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-head)
    pb.matrix = arm.matrix_world.inverted() @ spin @ arm.matrix_world @ pb.matrix
    bpy.context.view_layer.update()


def lower_arms(arm, share):
    """Brings her arms down from the T-pose: 1 is her resting pose, stored on the armature by tpose.py, and her collarbones come with them."""
    for bone, (rotation, location) in json.loads(arm["arms_down"]).items():
        arm.pose.bones[bone].rotation_quaternion = Quaternion().slerp(Quaternion(rotation), share)
        arm.pose.bones[bone].location = [v * share for v in location]
    set_down_shapes(share)
    bpy.context.view_layer.update()


SKIRT_CLEAR = 0.012  # how far the skirt's chains stay off the surface of her thighs


def point(arm, pb, direction):
    """Turns a bone about its head so it points this way (armature space)."""
    head = pb.head.copy()
    turn = (pb.tail - pb.head).normalized().rotation_difference(Vector(direction).normalized())
    pb.matrix = Matrix.Translation(head) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def settle_skirt(arm):
    """Pushes each skirt chain off her thighs in the pose she is in, bone by bone from her waist down. Each bone is
    tested along its length, and pushed to the side of the thigh it starts from, so the skirt goes over her lap when
    she sits rather than under her thigh."""
    if "skirt_legs" not in arm:
        return
    bpy.context.view_layer.update()
    caps = [(arm.pose.bones[n].head.copy(), arm.pose.bones[n].tail.copy(), r + SKIRT_CLEAR) for n, r in json.loads(arm["skirt_legs"])]

    def off_axis(at, a, b):
        ab = b - a
        return at - (a + ab * max(0.0, min(1.0, (at - a).dot(ab) / ab.dot(ab))))

    for c in range(int(arm["skirt_chains"])):
        for k in range(3):
            pb = arm.pose.bones["J_Sec_Skirt%02d_%d" % (c, k)]
            for _ in range(8):
                head, tail = pb.head.copy(), pb.tail.copy()
                target = None
                for share in (0.5, 1.0):
                    at = head.lerp(tail, share)
                    for a, b, r in caps:
                        d, side = off_axis(at, a, b), off_axis(head, a, b)
                        if d.length < r:
                            away = side if d.dot(side) < 0 else d  # through the leg: back to the side it came from; otherwise straight out
                            out = at - d + away.normalized() * r
                            target = head + (out - head) / share
                            break
                    if target is not None:
                        break
                if target is None:
                    break
                point(arm, pb, target - head)


def apply(arm, name):
    reset(arm)
    bpy.context.view_layer.update()
    if name in LOWERED:
        lower_arms(arm, LOWERED[name])  # her legs are as built: the skirt already clears them, so it is not settled (the player's
        return  # arms-down pose then matches Blender's exactly)
    for bone, axis, degrees in POSES[name]:
        turn(arm, bone, axis, degrees)
    settle_skirt(arm)
