# Range of motion: puts a body through the standard joint poses, measures how the skin near each tested joint deforms
# (edges squashed and stretched, faces collapsed to under a third of their area, the limb's cross-section thinned at
# mid-length), and renders each pose close
# on that joint in plain grey, so only the shape shows. Works on her (a .blend with "Body" and "Armature") or on a
# VRoid sample (a .glb imported into an empty scene: its "Body" mesh and armature). Writes <out>/<pose>.png and rom.json.
# blender -b assets/model_v2/spica-v2-tpose.blend -P rom.py -- <out dir>
# blender -b --factory-startup -P rom.py -- <out dir> <sample.glb>
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rig_poses as rp  # noqa: E402

L, R = "J_Bip_L_%s", "J_Bip_R_%s"
ROM = {  # pose: (turns from the T-pose about world axes, the joint it tests, how far round that joint is measured, the frame's size)
    "arm_side_up": ([(L % "UpperArm", "Y", -80), (R % "UpperArm", "Y", 80)], L % "UpperArm", 0.09, 0.36),
    "arm_up_with_collarbone": (rp.raise_arms(80), L % "UpperArm", 0.09, 0.36),
    "arm_down_raw": ([(L % "UpperArm", "Y", 70), (R % "UpperArm", "Y", -70)], L % "UpperArm", 0.09, 0.36),
    "arm_forward": ([(L % "UpperArm", "Z", -85), (R % "UpperArm", "Z", 85)], L % "UpperArm", 0.09, 0.36),
    "arm_back": ([(L % "UpperArm", "Z", 40), (R % "UpperArm", "Z", -40)], L % "UpperArm", 0.09, 0.36),
    "arm_twist": ([(L % "UpperArm", "X", 80), (R % "UpperArm", "X", 80)], L % "UpperArm", 0.16, 0.40),
    "forearm_twist": ([(L % "Hand", "X", 90), (R % "Hand", "X", -90)], L % "Hand", 0.12, 0.40),  # turning the palm over is a roll of the hand (VRM humanoid)
    "elbow": ([(L % "LowerArm", "Z", -130), (R % "LowerArm", "Z", 130)], L % "LowerArm", 0.06, 0.30),
    "wrist": ([(L % "Hand", "Y", -60), (R % "Hand", "Y", 60)], L % "Hand", 0.045, 0.20),
    "neck_tilt": ([("J_Bip_C_Neck", "Y", 20), ("J_Bip_C_Head", "Y", 20)], "J_Bip_C_Head", 0.07, 0.36),
    "head_turn": (rp.POSES["head_turn"], "J_Bip_C_Head", 0.07, 0.36),
    "spine_bend": (rp.POSES["lean"], "J_Bip_C_Chest", 0.14, 0.70),
    "spine_side": ([("J_Bip_C_Spine", "Y", 15), ("J_Bip_C_Chest", "Y", 15), ("J_Bip_C_UpperChest", "Y", 10)], "J_Bip_C_Chest", 0.14, 0.70),
    "spine_twist": (rp.POSES["twist"], "J_Bip_C_Chest", 0.14, 0.70),
    "hip_forward": ([(L % "UpperLeg", "X", -90), (R % "UpperLeg", "X", -90)], L % "UpperLeg", 0.10, 0.55),
    "hip_side": ([(L % "UpperLeg", "Y", -40), (R % "UpperLeg", "Y", 40)], L % "UpperLeg", 0.10, 0.55),
    "knee": ([(L % "UpperLeg", "X", -60), (R % "UpperLeg", "X", -60), (L % "LowerLeg", "X", 120), (R % "LowerLeg", "X", 120)], L % "LowerLeg", 0.07, 0.45),
}


def scene_parts(glb):
    """Her body and armature, or the sample's, with everything else hidden from the render."""
    if glb:
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)
        bpy.ops.import_scene.gltf(filepath=glb)
        bpy.context.view_layer.update()
        rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        if (rig.matrix_world @ rig.data.bones["J_Bip_L_UpperArm"].head_local).x < 0:  # facing +y: turn it to face -y like her
            for ob in bpy.data.objects:
                if ob.parent is None:
                    ob.matrix_world = Matrix.Rotation(3.141592653589793, 4, "Z") @ ob.matrix_world
            bpy.context.view_layer.update()
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["Body"]
    for ob in bpy.data.objects:
        ob.hide_render = ob is not body
    for m in body.modifiers:
        if m.type == "SOLIDIFY":
            m.show_render = m.show_viewport = False
    return arm, body


def posed_points(body):
    e = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    p = np.array([(body.matrix_world @ v.co)[:] for v in me.vertices])
    e.to_mesh_clear()
    return p


def segments(arm, bones):
    out = []
    for n in bones:
        pb = arm.pose.bones[n]
        out.append((np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail)))
    return out


def distance_to(points, segs):
    best = np.full(len(points), np.inf)
    for a, b in segs:
        ab = b - a
        t = np.clip((points - a) @ ab / (ab @ ab), 0, 1)
        best = np.minimum(best, np.linalg.norm(points - (a + t[:, None] * ab), axis=1))
    return best


def weights_of(body, names):
    index = {g.name: g.index for g in body.vertex_groups}
    w = np.zeros(len(body.data.vertices))
    for v in body.data.vertices:
        for g in v.groups:
            if any(index.get(n) == g.group for n in names):
                w[v.index] += g.weight
    return w


def setup_render(out_size=480):
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.light = "STUDIO"
    s.display.shading.color_type = "SINGLE"
    s.display.shading.single_color = (0.85, 0.82, 0.8)
    s.display.shading.show_cavity = True
    s.display.shading.show_object_outline = True
    s.display.shading.background_type = "VIEWPORT"
    s.display.shading.background_color = (1, 1, 1)
    s.render.resolution_x = s.render.resolution_y = out_size
    s.render.film_transparent = False
    cam = bpy.data.objects.get("rom_cam") or bpy.data.objects.new("rom_cam", bpy.data.cameras.new("rom_cam"))
    if cam.name not in s.collection.objects:
        s.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    s.camera = cam
    return cam


def aim(cam, target, side, size):
    direction = Vector((0.55 * side, -1.0, 0.25)).normalized()
    cam.location = Vector(target) + direction * 3.0
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = size


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    arm, body = scene_parts(args[1] if len(args) > 1 else None)
    cam = setup_render()
    rp.reset(arm)
    bpy.context.view_layer.update()
    rest = posed_points(body)
    results = {}
    edges = np.array([e.vertices[:] for e in body.data.edges])
    faces = [f.vertices[:] for f in body.data.polygons]
    tris = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)])

    def areas(p):
        return 0.5 * np.linalg.norm(np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]]), axis=1)

    rest_len, rest_area = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1), areas(rest)
    for name, (turns, joint, reach, size) in ROM.items():
        parent = arm.data.bones[joint].parent.name
        rp.reset(arm)
        bpy.context.view_layer.update()
        head = np.array(arm.matrix_world @ arm.pose.bones[joint].head)
        tail = np.array(arm.matrix_world @ arm.pose.bones[joint].tail)
        weighted = weights_of(body, (parent, joint)) > 0.3
        dist = np.linalg.norm(rest - head, axis=1)
        region = weighted & (dist < reach)
        if region.sum() < 50:  # the joint's bone sits off her mesh: take the weighted points nearest to it
            region = np.zeros(len(rest), bool)
            region[np.argsort(np.where(weighted, dist, np.inf))[:300]] = True
        mid = (weights_of(body, (joint,)) > 0.6) & np.isfinite(dist)
        along = (rest - head) @ (tail - head) / ((tail - head) @ (tail - head))
        mid &= (along > 0.3) & (along < 0.7)
        r0 = distance_to(rest, [(head, tail)])
        for bone, axis, degrees in turns:
            rp.turn(arm, bone, axis, degrees)
        posed = posed_points(body)
        in_edges = region[edges[:, 0]] & region[edges[:, 1]]
        ratio = np.linalg.norm(posed[edges[in_edges, 0]] - posed[edges[in_edges, 1]], axis=1) / rest_len[in_edges]
        in_tris = region[tris].all(1)
        area_ratio = areas(posed)[in_tris] / np.maximum(rest_area[in_tris], 1e-12)
        ph, pt = np.array(arm.matrix_world @ arm.pose.bones[joint].head), np.array(arm.matrix_world @ arm.pose.bones[joint].tail)
        thin = distance_to(posed, [(ph, pt)])[mid] / np.maximum(r0[mid], 1e-6) if mid.any() else np.ones(1)
        results[name] = {
            "joint": joint,
            "points": int(region.sum()),
            "squash_pct": round(float((1 - np.percentile(ratio, 5)) * 100), 1),
            "stretch_pct": round(float((np.percentile(ratio, 95) - 1) * 100), 1),
            "collapsed_pct": round(float((area_ratio < 1 / 3).mean() * 100), 1),
            "limb_thinning_pct": round(float((1 - np.percentile(thin, 10)) * 100), 1),
        }
        side = 1 if "_L_" in joint else 0.4
        aim(cam, arm.matrix_world @ arm.pose.bones[joint].head, side, size)
        bpy.context.scene.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True)
        print("ROM", name, results[name])
    rp.reset(arm)
    (out / "rom.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
