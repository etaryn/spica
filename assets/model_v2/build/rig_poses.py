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


SKIRT_CLEAR = 0.02  # how far the skirt's chains stay off her thighs: the cloth between two chains runs straight, so it dips about 1 cm closer
FULL_CLEAR_AT = 15  # degrees a thigh turns from where it was built before the skirt keeps the full clearance off it; less, a share of it
SPREAD = 0.6  # how much of a chain's lift the chains either side of it share
SWING = (-30, 110)  # the angles a skirt bone may take in its plane: from straight down (0) out past level, never straight up
HELD_SWING = 25  # degrees a hem bone lying on her hips may swing from as built: cloth sewn that high can't fan out
SAMPLES = (0.25, 0.5, 0.75, 1.0)  # where along a skirt bone it is tested against her thighs
ROUNDING = 1e-4  # metres a test may miss by


def point(arm, pb, direction):
    """Turns a bone about its head so it points this way (armature space)."""
    head = pb.head.copy()
    turn = (pb.tail - pb.head).normalized().rotation_difference(Vector(direction).normalized())
    pb.matrix = Matrix.Translation(head) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def settle_skirt(arm):
    """Settles each chain of a hem (the skirt's, or the parka's) off her thighs in the pose she is in, bone by bone from
    her waist down. A bone that meets a thigh swings, in its own upright plane out from her middle, to the nearest
    angle that clears both thighs along its length: so the hem's front lies over her lap when she sits, and lifts over
    her thigh as she walks, rather than sliding round or between her legs. The chains are listed round her in order
    (arm["skirt_bones"]), so a lift spreads to the chains either side."""
    if "skirt_legs" not in arm:
        return
    bpy.context.view_layer.update()
    legs = json.loads(arm["skirt_legs"])  # [bone, [her thigh's radius at even steps from hip to knee]]
    caps = [(arm.pose.bones[n].head.copy(), arm.pose.bones[n].tail.copy(), radii) for n, radii in legs]
    rest_caps = [(arm.data.bones[n].head_local.copy(), arm.data.bones[n].tail_local.copy(), radii) for n, radii in legs]

    def gap(at, cap):
        """How far a point lies outside her thigh (negative inside)."""
        a, b, radii = cap
        ab = b - a
        s = max(0.0, min(1.0, (at - a).dot(ab) / ab.dot(ab)))
        i = min(int(s * (len(radii) - 1)), len(radii) - 2)
        f = s * (len(radii) - 1) - i
        return (at - (a + ab * s)).length - (radii[i] + (radii[i + 1] - radii[i]) * f)

    hips = arm.pose.bones["J_Bip_C_Hips"]
    hip_turn = (hips.matrix @ hips.bone.matrix_local.inverted()).to_3x3()
    # How far each thigh turned from where it was built, as a share of FULL_CLEAR_AT: the clearance grows with it, so a
    # small step doesn't snap the skirt from as built to fully cleared.
    moved = [min(1.0, math.degrees((hip_turn @ (r[1] - r[0])).angle(p[1] - p[0])) / FULL_CLEAR_AT) for p, r in zip(caps, rest_caps)]
    down = Vector((0, 0, -1))
    bones = json.loads(arm["skirt_bones"])  # [[a chain's bone names, from her waist down]], in order round her
    chains = len(bones)
    outs = []
    for c in range(chains):
        root = arm.data.bones[bones[c][0]].head_local - hips.bone.head_local
        out = hip_turn @ Vector((root.x, root.y, 0))
        outs.append(Vector((out.x, out.y, 0)).normalized())  # the chain's own upright plane, out from her middle

    def at(c, angle):
        return down * math.cos(math.radians(angle)) + outs[c] * math.sin(math.radians(angle))

    def angle_of(c, direction):
        return math.degrees(math.atan2(direction.dot(outs[c]), direction.dot(down)))

    for k in range(len(bones[0])):  # a level at a time round her, so a lift can spread to the chains either side like cloth
        lift, rest_angles, now_angles, pick, tests, held = [0.0] * chains, [], [], [None] * chains, [], [False] * chains
        for c in range(chains):
            pb = arm.pose.bones[bones[c][k]]
            head, length = pb.head.copy(), pb.length
            rest = pb.bone.tail_local - pb.bone.head_local
            # In a hem sewn into a garment over her hips (the parka's, arm["skirt_on_hips"]), a bone that starts within
            # the clearance of her thigh as built lies on her hips, not over her legs: it only keeps as far off her
            # thighs as it was built, so it doesn't flare out.
            held[c] = arm.get("skirt_on_hips", False) and any(gap(pb.bone.head_local, cap) < SKIRT_CLEAR for cap in rest_caps)
            # As far off each thigh as the skirt is at rest, growing to the full clearance as that thigh turns away from
            # where it was built: poses that leave her legs as built leave the skirt as built. Along the bone the need
            # ramps up from where its head now lies, since no swing about the head can move the head.
            need = []
            for s_ in SAMPLES:
                row = []
                for cap, posed, share in zip(rest_caps, caps, moved):
                    built = min(SKIRT_CLEAR, gap(pb.bone.head_local + rest * s_, cap))
                    full = built + (SKIRT_CLEAR - built) * (0.0 if held[c] else share)
                    start = gap(head, posed)
                    row.append(min(full, start + (full - start) * s_) - ROUNDING)
                need.append(row)
            rest_angles.append(angle_of(c, (hip_turn @ rest).normalized()))
            now = (pb.tail - head).normalized()
            now_angles.append(angle_of(c, now))

            def margin(direction, head=head, length=length, need=need):
                """How far the bone this way stays outside the clearance it needs, at its tightest (negative: inside)."""
                return min(gap(head + direction * length * s_, cap) - n for s_, row in zip(SAMPLES, need) for cap, n in zip(caps, row))

            def clear(direction, margin=margin):
                return margin(direction) >= 0

            tests.append(clear)
            if clear(now):
                continue
            reach = range(SWING[0], SWING[1] + 1)
            if held[c]:  # (as built, when it was built past the swing's ends)
                reach = [a for a in reach if abs(a - rest_angles[c]) <= HELD_SWING] or [round(rest_angles[c])]
            angle = min((a for a in reach if clear(at(c, a))), key=lambda a: abs(a - rest_angles[c]), default=None)
            if angle is None:  # no angle clears her thigh: the one that comes closest
                angle = max(reach, key=lambda a: margin(at(c, a)))
            pick[c] = angle
            lift[c] = angle - rest_angles[c]
        for c in range(chains):
            if held[c] and pick[c] is None:
                continue
            # A neighbour's lift is shared only where it lifts this bone further and still clears her thighs.
            shared = rest_angles[c] + SPREAD * max(lift[(c - 1) % chains], lift[(c + 1) % chains])
            angle = pick[c] if pick[c] is not None else now_angles[c]
            if shared > angle and tests[c](at(c, shared)):
                angle = shared
            if pick[c] is not None or angle != now_angles[c]:
                point(arm, arm.pose.bones[bones[c][k]], at(c, angle))


def apply(arm, name):
    reset(arm)
    bpy.context.view_layer.update()
    if name in LOWERED:
        lower_arms(arm, LOWERED[name])  # her legs are as built: the skirt already clears them, so it is not settled (the player's
        return  # arms-down pose then matches Blender's exactly)
    for bone, axis, degrees in POSES[name]:
        turn(arm, bone, axis, degrees)
    settle_skirt(arm)
