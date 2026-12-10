# Her motion for the second scroll reel: she moves across the screen. Quiet poses on the right, a swipe, bunny hops to the middle,
# a clapping laugh, a shuffle to the left, a jump, a second swipe, a hop back and a wave. The reel.json beside it times the swipes, her emotions and accents.
# motion(arm, frame, edit) gives bone turns in her own axes and a hips offset, the form of the clips in build/clips.py. Her feet move only
# through "flights" (lift, travel, land), so a foot on the floor never slides; her hips follow the feet. Arm poses were found by measuring
# where each puts her hand (hand on hip, fingers at her lips...); timings and sizes are starting values Ethan corrects from the preview.
import math

from mathutils import Quaternion, Vector

import clips as c

# Her right arm's pose as (twist Z, out Y, forward X, forearm bend X), degrees in her axes; the left arm mirrors (Y and Z negated).
ARMS = {
    "down": (0, 0, 0, 0),
    "clasp": (60, 0, 0, -20),  # hands together in front of her tummy
    "finger_lips": (75, 0, 20, -150),  # fingertips at her lips, elbow down (her cheek is out of reach without bending her wrist)
    "chin": (60, 30, 15, -150),  # both: her chin on her hands
    "hip": (75, 40, 30, -70),  # hand on hip, elbow out
    "wave": (-45, 50, 10, -120),  # hand up beside her head
    "up": (75, -20, -160, 0),  # straight up, a V with the other
    "back": (-30, -10, 40, -40),  # swung back for a jump
    "clap": (60, 50, -30, -80),  # both: hands meet in front of her chest
    "paws": (45, 40, 20, -120),  # both: elbows down at her sides, hands up at her chest, for the bunny hops
    "windup": (0, 25, -75, -30),  # a swipe: arm out and forearm open, so her hand rises beside her face, not across it
    "flick": (0, 28, -160, -12),
}
X_RIGHT, X_MID, X_LEFT = 0.5, 0.0, -0.5  # where she stands, metres across her floor: the stage framing shows about +-0.93
WALK_YAW = -55  # degrees she turns to her right (toward screen left) to walk there
LIFT, HOP, JUMP = 0.05, 0.07, 0.2  # how high a stepping foot, a hop and the jump rise
POINT = 20  # degrees a foot in the air points its toes at the top of a hop's arc; lower flights point less, so her toes never dip under the floor
STAND_DIP = 0.008  # her hips sit this much under straight legs, so a stance or a step never runs out of leg

# Each foot moves only in a flight: (side, first frame, last frame, centre x her stance lands round, facing, height).
FLIGHTS = []
DIPS = []  # (frame, depth, half width): her hips sink, for a crouch before a hop or a landing


def hop(t, x, air=8, height=HOP, depth=0.05, width=4, yaw=0):
    for side in "LR":
        FLIGHTS.append((side, t, t + air, x, yaw, height))
    DIPS.extend([(t - 1, depth, width), (t + air + 1, depth * 0.9, width)])


for i, t in enumerate((118, 132, 146)):  # three bunny hops, right spot to the middle
    hop(t, X_RIGHT + (X_MID - X_RIGHT) * (i + 1) / 3)
for k, x in enumerate((-0.1, -0.2, -0.3, -0.4, -0.5, -0.5)):  # a shuffle to the left, right foot first, turned that way
    FLIGHTS.append(("RL"[k % 2], 202 + 7 * k, 208 + 7 * k, x, WALK_YAW, LIFT))
FLIGHTS += [("R", 245, 251, X_LEFT, 0, 0.03), ("L", 251, 257, X_LEFT, 0, 0.03)]  # two small steps turn her back to the front
hop(270, -0.42, air=12, height=JUMP, depth=0.10, width=7)  # the jump, a little toward the middle
hop(330, -0.3)  # a hop back toward the middle before the wave
FLIGHTS.sort(key=lambda fl: fl[1])

# Her arms: (frame, pose) keys, eased between; right then left.
RIGHT = [(1, "clasp"), (40, "clasp"), (52, "finger_lips"), (72, "finger_lips"), (84, "windup"), (96, "windup"), (104, "flick"), (107, "flick"),
         (116, "paws"), (156, "paws"), (162, "clap"), (198, "clap"), (204, "down"), (248, "down"), (262, "back"), (270, "back"), (276, "up"),
         (282, "up"), (292, "windup"), (304, "windup"), (312, "flick"), (315, "flick"), (328, "down")]
LEFT = [(1, "clasp"), (44, "clasp"), (80, "hip"), (110, "hip"), (116, "paws"), (156, "paws"), (162, "clap"), (198, "clap"), (204, "down"),
        (248, "down"), (262, "back"), (270, "back"), (276, "up"), (282, "up"), (294, "down"), (338, "down"), (344, "wave")]
CLAP = (162, 198, 8)  # first, last, frames per clap: her hands open by 18 degrees between claps
WAVE = (344, 360, 10)  # her left hand waves, 22 degrees each way
WALK = (202, 246)  # her arms swing while she shuffles

LOOK = {c.HIPS: 8, c.SPINE: 12, c.CHEST: 12, c.UPPER_CHEST: 14, c.NECK: 22, c.HEAD: 32}  # turned toward her left to glance back at the feed, as scroll_test
GLANCES = [(6, 18, 34, 46), (82, 90, 106, 114), (296, 302, 316, 324)]  # windows (in, full, holding until, out) she looks back at the feed
# Body reactions: a window and (bone, axis, degrees) at full strength. X positive leans her forward, Y tilts her head.
REACTIONS = [
    ((46, 54, 76, 84), [(c.HEAD, "Y", 10), (c.NECK, "Y", 4)]),  # curious tilt with her fingers at her lips
    ((116, 122, 152, 158), [(c.HEAD, "Y", -6)]),  # a happy tilt through the hops
    ((158, 166, 192, 200), [(c.SPINE, "X", 10), (c.CHEST, "X", 8), (c.HEAD, "X", 6)]),  # bent over laughing
    ((252, 255, 260, 264), [(c.UPPER_CHEST, "X", -6), (c.HEAD, "X", -5)]),  # startled, pulls back
    ((272, 276, 280, 284), [(c.CHEST, "X", -6), (c.HEAD, "X", -6)]),  # arches in the air
    ((338, 346, 360, 361), [(c.HEAD, "Y", -8), (c.NECK, "Y", -3)]),  # fond tilt with the wave
]
FADE = 6


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def window(frame, a, b, c_, d):
    """0 before a, up to 1 by b, held, back to 0 from c_ to d."""
    return smooth((frame - a) / (b - a)) * (1 - smooth((frame - c_) / (d - c_)))


def arm_pose(keys, frame):
    """Her arm's (twist, out, forward, bend) at a frame, eased between its keys and held past either end."""
    if frame <= keys[0][0]:
        return ARMS[keys[0][1]]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if frame <= t1:
            k = smooth((frame - t0) / (t1 - t0))
            return tuple(x + (y - x) * k for x, y in zip(ARMS[a], ARMS[b]))
    return ARMS[keys[-1][1]]


def arm_turns(side, twist, out, forward, bend):
    m = 1 if side == "R" else -1
    return {c.B(side, "UpperArm"): c.turn("Y", m * out) @ c.turn("X", forward) @ c.turn("Z", m * twist), c.B(side, "LowerArm"): c.turn("X", bend)}


def stance(arm, side, x, yaw):
    """Where her ankle stands with her centred at x, turned yaw degrees toward her left."""
    rest = c.head_of(arm, c.B(side, "Foot"))
    return Vector((x, 0, rest.z)) + c.turn("Z", yaw) @ Vector((rest.x, rest.y, 0))


def foot(arm, side, frame):
    """A foot at a frame: its ankle point, its facing and how far its toes point."""
    at, yaw = stance(arm, side, X_RIGHT, 0), 0.0
    for s, t0, t1, x, to_yaw, height in FLIGHTS:
        if s != side:
            continue
        if frame <= t0:
            break
        u = (frame - t0) / (t1 - t0)
        target = stance(arm, side, x, to_yaw)
        if u < 1:
            k, arc = smooth(u), math.sin(math.pi * u)
            return at.lerp(target, k) + Vector((0, 0, height * arc)), yaw + (to_yaw - yaw) * k, POINT * min(height / HOP, 1) * arc
        at, yaw = target, to_yaw
    return at, yaw, 0.0


def dip(frame):
    return sum(depth * math.cos(0.5 * math.pi * min(abs(frame - t) / w, 1)) ** 2 for t, depth, w in DIPS)


def motion(arm, frame, edit):
    turns, sway = c.idle(arm, frame)
    feet = {side: foot(arm, side, frame) for side in "LR"}
    rest_z = c.head_of(arm, c.B("L", "Foot")).z
    lifted = min(p.z for p, _, _ in feet.values()) - rest_z  # her hips rise only as far as both feet leave the floor
    centre = sum((p for p, _, _ in feet.values()), Vector()) / 2
    sink = dip(frame)
    at = Vector((centre.x + sway.x, centre.y, lifted - STAND_DIP - sink))
    body_yaw = sum(yaw for _, yaw, _ in feet.values()) / 2

    extra = {}
    look = max([window(frame, *w) for w in GLANCES], default=0.0)
    for bone, degrees in LOOK.items():
        extra[bone] = c.turn("Z", degrees * look)
    extra[c.SPINE] = c.turn("X", 120 * sink) @ extra[c.SPINE]  # a crouch leans her forward
    for w, parts in REACTIONS:
        weight = window(frame, *w)
        for bone, axis, degrees in parts:
            extra[bone] = c.turn(axis, degrees * weight) @ extra.get(bone, Quaternion())
    laugh = window(frame, 158, 166, 192, 200)
    extra[c.UPPER_CHEST] = c.turn("X", 2.5 * laugh * math.sin(math.tau * frame / 7)) @ extra[c.UPPER_CHEST]  # shoulders shake

    for side, keys in (("R", RIGHT), ("L", LEFT)):
        twist, out, forward, bend = arm_pose(keys, frame)
        out += 18 * window(frame, CLAP[0], CLAP[0] + 4, CLAP[1] - 4, CLAP[1]) * (0.5 - 0.5 * math.cos(math.tau * (frame - CLAP[0]) / CLAP[2]))
        swing = 14 * window(frame, WALK[0], WALK[0] + 6, WALK[1] - 6, WALK[1]) * math.sin(math.tau * (frame - WALK[0]) / 14)
        forward += swing if side == "R" else -swing
        if side == "L":
            twist += 22 * window(frame, WAVE[0], WAVE[0] + 4, WAVE[1], WAVE[1] + 1) * math.sin(math.tau * (frame - WAVE[0]) / WAVE[2])
        turns.update(arm_turns(side, twist, out, forward, bend))

    turns[c.HIPS] = c.turn("Z", body_yaw) @ turns[c.HIPS]
    for bone, q in extra.items():
        turns[bone] = q @ turns.get(bone, Quaternion())
    for side, (ankle, yaw, point) in feet.items():
        turns.update(c.leg(arm, side, ankle, point, turns[c.HIPS], at, yaw))
    return turns, at
