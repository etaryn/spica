# Checks an O2 export: every VRM 1.0 required bone, every preset the player uses bound to her face, the arms-down
# shape keys present, every texture look.json names on disk, and her emotions and named faces (face.json) as custom expressions.  python o2/export/check_vrm.py [model dir]
import json
import struct
import sys
from pathlib import Path

MODEL = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "model")
REQUIRED = """hips spine chest head neck leftUpperArm leftLowerArm leftHand rightUpperArm rightLowerArm rightHand
leftUpperLeg leftLowerLeg leftFoot rightUpperLeg rightLowerLeg rightFoot leftEye rightEye""".split()  # chest, neck, eyes: required by the player
PRESETS = "aa ih ou ee oh blink blinkLeft blinkRight lookLeft lookRight lookUp lookDown happy angry sad relaxed surprised".split()


def gltf(path):
    b = path.read_bytes()
    assert b[:4] == b"glTF", "not a glb"
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20 : 20 + n])


j = gltf(MODEL / "spica.vrm")
vrm = j["extensions"]["VRMC_vrm"]
bones = vrm["humanoid"]["humanBones"]
missing = [b for b in REQUIRED if b not in bones]
assert not missing, f"missing humanoid bones: {missing}"
unbound = [p for p in PRESETS if not vrm["expressions"]["preset"].get(p, {}).get("morphTargetBinds")]
assert not unbound, f"presets with no binds: {unbound}"
# By node (Blender object) name: mesh data names change when the exporter's modifiers are applied.
targets = {n["name"]: j["meshes"][n["mesh"]].get("extras", {}).get("targetNames", []) for n in j["nodes"] if "mesh" in n}
outfit = ("parka", "denim") if "parka" in targets else ("top", "belt", "skirt")  # the bought parka, or the code-built fallback
for mesh in ("Body",) + outfit:
    assert "arms_down" in targets.get(mesh, []), f"{mesh} has no arms_down shape key"
# Seated, her parka's seat is pushed out over what is under it: the player drives this shape by how far she sits.
assert any("sit_seat" in t for t in targets.values()), "no mesh has the sit_seat shape key"
look = json.loads((MODEL / "look.json").read_text())
files = {v for e in look.values() for k, v in e.items() if k in ("lit", "shade", "lining_lit", "lining_shade")}
absent = sorted(f for f in files if not (MODEL / "tex" / f).exists())
assert not absent, f"textures named in look.json but missing: {absent}"
pose = json.loads((MODEL / "pose.json").read_text())["arms_down"]
nodes = {i: n["name"] for i, n in enumerate(j["nodes"])}
human_nodes = {nodes[b["node"]] for b in bones.values()}
stray = [b for b in pose["bones"] if b not in human_nodes]
assert not stray, f"arms-down turns on bones outside the humanoid: {stray}"
face_json = json.loads((MODEL / "face.json").read_text())
faces = face_json["faces"]
assert face_json["emotions"] == ["neutral", "happy", "sad", "angry", "relaxed", "surprised", "excited", "concerned", "flustered"]
assert len(face_json["named"]) == 16 and set(face_json["empty"]) <= set(face_json["named"])
drawn = [n for n in face_json["named"] if n not in face_json["empty"]]  # a named face still empty is left out, and skipped
assert set(faces) == set(face_json["emotions"]) | set(drawn), sorted(set(faces) ^ (set(face_json["emotions"]) | set(drawn)))
assert all(faces[n]["kind"] == "emotion" for n in face_json["emotions"]) and all(faces[n]["kind"] == "named" for n in drawn)
assert "hau_joy" not in faces or faces["hau_joy"]["symbol"]
assert not faces["happy"]["symbol"]
# every symbol mesh, named by a face or not: the player hides them all and shows only the ones its face names
assert face_json["symbols"] == sorted(["blush", "blush_light", "flush", "hau", "kirakira", "guruguru"]), face_json.get("symbols")
custom = vrm["expressions"].get("custom", {})
for name in faces:
    assert faces[name]["upper"] in custom and faces[name]["mouth"] in custom, name
    for half in (custom[faces[name]["upper"]], custom[faces[name]["mouth"]]):
        assert all(0 <= b["weight"] <= 1 for b in half.get("morphTargetBinds", [])), (name, "weights must be 0-1")
assert faces["neutral"]["closure"] == 0.2
look_at = vrm["lookAt"]
assert look_at["type"] == "expression", "her eye bones sit on the iris: darts must turn her eyes through her Gaze keys"
for side in ("rangeMapHorizontalInner", "rangeMapHorizontalOuter", "rangeMapVerticalDown", "rangeMapVerticalUp"):
    assert look_at[side] == {"inputMaxValue": 20, "outputScale": 1}, (side, look_at[side])
for name, key in (("lookLeft", "Gaze_L"), ("lookRight", "Gaze_R"), ("lookUp", "Gaze_Up"), ("lookDown", "Gaze_Down")):
    keys = [b["weight"] for b in vrm["expressions"]["preset"][name]["morphTargetBinds"]]
    assert keys and all(w == 1 for w in keys), (name, "binds", key)
node_names = set(nodes.values())
absent = sorted({s for f in faces.values() for s in f["symbols"]} - node_names)
assert not absent, f"symbols with no mesh in the VRM: {absent}"
assert not {"accent_face_mouth", "mouth_outline"} & node_names, "the drawn mouth and the lip shell are retired"
# Her swing runs live in the player (o2/player/springs.js), on her own swing bones: none of VRM's springs.
assert "VRMC_springBone" not in j["extensions"], "her swing is the player's, not VRM's springs"
chains = json.loads((Path(__file__).parents[1] / "player" / "springs.config.json").read_text(encoding="utf-8"))["chains"]
assert not set(chains) - node_names, f"swing bones missing from the VRM: {sorted(set(chains) - node_names)}"
print(f"ok: {len(bones)} humanoid bones, {len(PRESETS)} presets, {len(faces)} faces, {len(files)} textures, {len(pose['bones'])} posed bones, {len(chains)} swing chains")
