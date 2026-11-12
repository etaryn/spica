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
        slack = room.LINE + 0.001  # bounds include the outline hull, which is drawn line, not solid
        for c in corners(ob):
            if not (-room.WIDTH / 2 - slack <= c.x <= room.WIDTH / 2 + slack and -slack <= c.y <= room.DEPTH + slack and room.GROUND - slack <= c.z <= room.GROUND + room.HEIGHT + slack):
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
