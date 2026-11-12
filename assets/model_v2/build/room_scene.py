# Brings her bedroom into her clips file for a room reel: the room is turned round her so she stands in her spot, and its camera, light and hologram are used.
# She stays at the origin facing -Y, as every clip is written; only the room moves. Args after --: still <abs out.png> [face]. Run on spica-v2-clips.blend; never saves it.
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import room


def placement():
    """Her place in room space: in her spot, turned by YAW (see the plan's placement math)."""
    return Matrix.Translation((*room.SPOT, 0)) @ Matrix.Rotation(math.radians(room.YAW), 4, "Z")


def to_room(p):
    return placement() @ Vector(p)


def bring(scene):
    if "room" not in bpy.data.collections:
        with bpy.data.libraries.load(str(room.OUT), link=False) as (src, dst):
            dst.collections, dst.worlds = ["room"], ["room"]
        scene.collection.children.link(bpy.data.collections["room"])
    for name in ("cam", "sun"):  # sprites.setup's, if it ran
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name])
    bpy.data.objects["room_root"].matrix_world = placement().inverted()
    scene.camera, scene.world = bpy.data.objects["room_cam"], bpy.data.worlds["room"]
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.render.film_transparent = False
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    bpy.context.view_layer.update()
    return scene.camera


def show_panel(folder, frames):
    """The hologram plays the panel pass's frames, frame f on scene frame f."""
    first = Path(folder) / "0001.png"
    picture = bpy.data.images.load(str(first))
    picture.source = "SEQUENCE"
    node = bpy.data.materials["hologram"].node_tree.nodes["feed"]
    node.image = picture
    node.image_user.frame_start, node.image_user.frame_duration, node.image_user.use_auto_refresh = 1, frames, True


def main():
    import brow_over
    import sprites as sp

    args = sys.argv[sys.argv.index("--") + 1:]
    out, face = Path(args[1]), args[2] if len(args) > 2 else "observing"
    scene, arm = bpy.context.scene, bpy.data.objects["Armature"]
    bring(scene)
    sp.pose(arm, scene, "stance", 1)
    sp.set_face(face, "left", "stance")
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    scene.render.filepath = str(out)
    brow_over.render(scene)
    print("STILL", out)


if __name__ == "__main__":
    main()
