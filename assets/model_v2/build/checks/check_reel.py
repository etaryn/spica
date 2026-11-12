# Tests her reels by measurement, and raises on any failure.
# Args after --: manifest | camera | wrap <abs scratch dir> | frames <abs frames dir> <reel.json> | scroll <abs reel dir> | feedfirst <abs scratch dir> run on spica-v2-clips.blend;
# pan <abs scratch dir> | review <mp4> <reel.json> | feed <abs scratch dir> | scroll_review <mp4> <abs reel dir> [preview] run in an empty session (--factory-startup).
# Room reels: panel <abs scratch dir> in an empty session; roomfirst <abs scratch dir> | room_motion <abs reel dir> on spica-v2-clips.blend.
import json
import math
import struct
import sys
import wave
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import reel_edit as re_

args = sys.argv[sys.argv.index("--") + 1:]
problems = []
MANIFEST = Path(__file__).resolve().parents[2] / "clips.json"
X_TOLERANCE = 0.08  # share of the frame width her alpha's centre may sit from x: she is not symmetric, and a side view moves her centre
SAME = 0.004  # mean difference per channel under which two renders are the same picture
FOOT_DRIFT = 0.003  # metres a planted foot may move through a scroll reel
EDGE = 0.01  # share of the picture kept clear at each edge
SWIPE_RISE = 0.15  # metres her swiping hand must rise during the scroll


def bad(message):
    problems.append(message)
    print("PROBLEM", message)


def read_png(path):
    """RGBA as stored in the file, top row first."""
    image = bpy.data.images.load(str(path))
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    bpy.data.images.remove(image)
    return a.reshape(h, w, 4)[::-1]


def check_manifest():
    import reel

    on_disk = json.loads(MANIFEST.read_text())
    live = reel.manifest()
    if on_disk != live:
        bad("clips.json differs from the clips in this file; run reel.py -- manifest")
    names = sorted(c["name"] for c in live["clips"])
    assert names == ["idle", "look_up", "sit_edge", "walk"], names
    assert {c["name"]: c["loops"] for c in live["clips"]} == {"idle": True, "look_up": False, "sit_edge": True, "walk": True}
    assert len(live["faces"]) == 32 and live["framings"] == ["full", "waist", "face"] and live["fps"] == 24
    print("MANIFEST checked", names)


def check_camera():
    """Where the camera puts her, measured by projection, for every clip, framing and a spread of angles."""
    import reel
    import sprites as sp
    from bpy_extras.object_utils import world_to_camera_view

    arm, scene = bpy.data.objects["Armature"], bpy.context.scene
    cam = sp.setup(scene, transparent=True)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    head = arm.pose.bones["J_Bip_C_Head"]
    count = 0
    for clip in [a.name[5:] for a in bpy.data.actions if a.name.startswith("clip_")]:
        sp.pose(arm, scene, clip, bpy.data.actions["clip_" + clip]["first"])
        for framing in reel.FRAMING:
            for azimuth in (-180, -90, -32, 0, 32, 90):
                for elevation in (-30, 0, 30):
                    for x in (0.3, 0.5, 0.7):
                        shot = {"clip": clip, "framing": framing, "azimuth": azimuth, "elevation": elevation, "x": x}
                        reel.place_camera(cam, arm, scene, shot)
                        at = lambda p: world_to_camera_view(scene, cam, arm.matrix_world @ p)
                        name = "%s %s az %d el %d x %.1f" % (clip, framing, azimuth, elevation, x)
                        aim = world_to_camera_view(scene, cam, reel.aim_point(arm, framing))
                        if abs(aim.x - x) > 0.005:
                            bad("%s: her aim point lands at x %.3f" % (name, aim.x))
                        top, base = at(head.tail), at(head.head)
                        if framing == "face" and not all(0 < v < 1 for p in (top, base) for v in (p.x, p.y)):
                            bad("%s: her head is not whole in the frame" % name)
                        if framing == "full":
                            low = min(at(arm.pose.bones["J_Bip_%s_Foot" % s].head).y for s in "LR")
                            if low <= 0 or top.y >= 1:
                                bad("%s: she runs off the frame (ankles at %.3f, head top at %.3f)" % (name, low, top.y))
                        count += 1
    print("CAMERA checked", count, "placements")


def check_frames(folder, edit):
    W, H = edit["width"], edit["height"]
    for n, shot in enumerate(edit["shots"], 1):
        pngs = sorted((folder / ("shot-%02d" % n)).glob("*.png"))
        if len(pngs) != shot["frames"]:
            bad("shot %d: %d frames, expected %d" % (n, len(pngs), shot["frames"]))
        for path in pngs[:: max(1, len(pngs) // 4)]:
            a = read_png(path)
            if a.shape != (H, W, 4):
                bad("shot %d %s: size %s" % (n, path.name, a.shape))
                continue
            alpha = a[:, :, 3]
            corners = [alpha[0, 0], alpha[0, -1]] + ([alpha[-1, 0], alpha[-1, -1]] if shot["framing"] == "full" else [])  # closer in, her body fills the bottom
            if max(corners) > 0.01:
                bad("shot %d %s: the corners are not transparent" % (n, path.name))
            solid = alpha > 0.5
            if solid.mean() < 0.02:
                bad("shot %d %s: she is nearly missing" % (n, path.name))
                continue
            centre = float(np.where(solid)[1].mean()) / W
            if abs(centre - shot["x"]) > X_TOLERANCE:
                bad("shot %d %s: her centre is at x %.2f, the edit list says %.2f" % (n, path.name, centre, shot["x"]))
        print("FRAMES shot", n, len(pngs))
    print("FRAMES checked", len(edit["shots"]), "shots")


def same(p, q):
    return float(np.abs(read_png(p) - read_png(q)).mean()) < SAME


def check_wrap(scratch):
    """A loop running past its clip comes back to the clip's first frame; a one-shot holds its last. Small renders, so it is quick."""
    import reel

    shot = lambda clip, start, frames: {"clip": clip, "start": start, "frames": frames, "face": "observing", "azimuth": -32, "elevation": 0, "framing": "full", "x": 0.5}
    edit = {"width": 270, "height": 480, "shots": [shot("walk", 94, 4), shot("walk", 1, 1), shot("look_up", 46, 3), shot("look_up", 47, 1)]}  # walk: idle moves too little to tell its frames apart
    reel.render(edit, scratch)
    d = lambda n, f: scratch / ("shot-%02d" % n) / ("%04d.png" % f)
    if not same(d(1, 4), d(2, 1)):
        bad("walk: two frames after the clip's last is not its second")
    if same(d(1, 1), d(2, 1)):
        bad("walk: frames 94 and 1 render the same, so the wrap test proves nothing")
    if not (same(d(3, 2), d(4, 1)) and same(d(3, 3), d(4, 1))):
        bad("look_up: does not hold its last frame")
    stale = scratch / "shot-09" / "0001.png"
    stale.parent.mkdir(exist_ok=True)
    stale.write_bytes(b"old")
    (scratch / "shot-01" / "0007.png").write_bytes(b"old")
    reel.render({"width": 270, "height": 480, "shots": [shot("idle", 0, 1)]}, scratch)
    left = sorted(p.relative_to(scratch).as_posix() for p in scratch.glob("shot-*/*.png"))
    if left != ["shot-01/0001.png"]:
        bad("stale frames survive a new render: %s" % left)
    print("WRAP checked")


def picture(path, size, first, second):
    """A plain test picture, one colour in the first half and another in the second, split across its longer side."""
    w, h = size
    a = np.zeros((h, w, 4), np.float32)
    a[:, :, 3] = 1
    if w > h:
        a[:, : w // 2, :3], a[:, w // 2 :, :3] = first, second
    else:
        a[: h // 2, :, :3], a[h // 2 :, :, :3] = first, second
    image = bpy.data.images.new(path.stem, w, h, alpha=True)
    image.pixels.foreach_set(a[::-1].ravel())  # Blender's rows run bottom up
    image.filepath_raw, image.file_format = str(path), "PNG"
    path.unlink(missing_ok=True)
    image.save()


def check_pan(scratch):
    """Pan 0 shows the left or top of the content, pan 1 the right or bottom; a video too short for its shot fails before rendering."""
    import reel_review as rr

    red, blue = (1, 0, 0), (0, 0, 1)
    picture(scratch / "wide.png", (1920, 480), red, blue)
    picture(scratch / "tall.png", (270, 1920), red, blue)
    for n in (1, 2):  # her frames: empty, so only the background shows
        (scratch / ("shot-%02d" % n)).mkdir(exist_ok=True)
        for k in (1, 2):
            image = bpy.data.images.new("empty", 270, 480, alpha=True)
            image.pixels.foreach_set(np.zeros(270 * 480 * 4, np.float32))
            image.filepath_raw, image.file_format = str(scratch / ("shot-%02d" % n) / ("%04d.png" % k)), "PNG"
            image.save()
    shot = lambda file: {"frames": 2, "background": {"file": str(scratch / file), "offset": 0, "pan": [0, 1]}}
    edit = {"width": 270, "height": 480, "shots": [shot("wide.png"), shot("tall.png")]}
    scene = bpy.context.scene
    rr.build(scene, edit, scratch, scratch)
    for frame, name, want in ((1, "wide first", red), (2, "wide last", blue), (3, "tall first", red), (4, "tall last", blue)):
        path = scratch / ("pan-%d.png" % frame)
        rr.still(scene, frame, path)
        mean = read_png(path)[:, :, :3].reshape(-1, 3).mean(axis=0)
        if mean[list(want).index(1)] < 0.8:
            bad("pan %s: expected mostly %s, got mean colour %s" % (name, "red" if want == red else "blue", np.round(mean, 2)))
    video = re_.ROOT / "assets/model_v2/reel_samples/video.webm"
    try:
        rr.build(bpy.data.scenes.new("short"), {"width": 270, "height": 480, "shots": [{"frames": 2, "background": {"file": str(video), "offset": 3600, "pan": [0, 1]}}]}, scratch, scratch)
        bad("a background video shorter than its shot was accepted")
    except ValueError as e:
        if "frames" not in str(e) or not str(e).startswith("shot 1:"):
            bad("short video: unclear error %r" % str(e))
    print("PAN checked")


def check_review(mp4, edit):
    clip = bpy.data.movieclips.load(str(mp4))
    total = sum(s["frames"] for s in edit["shots"])
    if clip.frame_duration != total:
        bad("the reel is %d frames, the edit list adds up to %d" % (clip.frame_duration, total))
    if tuple(clip.size) != (edit["width"], edit["height"]):
        bad("the reel is %s, the edit list says %dx%d" % (tuple(clip.size), edit["width"], edit["height"]))
    if abs(clip.fps - 24) > 0.01:
        bad("the reel is %.2f fps" % clip.fps)
    print("REVIEW checked", total, "frames")


def test_video(path, fps, frames, first, last, sound):
    """A test video, one colour fading linearly to another, with a tone if sound is on. Blender makes it: there is no ffmpeg here."""
    import reel_review as rr

    scene = bpy.data.scenes.new(path.stem)
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 270, 480, 100, fps
    scene.view_settings.view_transform = "Standard"
    strips = scene.sequence_editor_create().strips
    colour = strips.new_effect("colour", "COLOR", 1, 1, length=frames)
    for f, c in ((1, first), (frames, last)):
        colour.color = c
        colour.keyframe_insert("color", frame=f)
    for fc in scene.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    if sound:
        tone = path.with_suffix(".wav")
        with wave.open(str(tone), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(48000)
            w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(math.tau * 440 * i / 48000))) for i in range(48000 * (frames // fps + 1))))
        strips.new_sound("tone", str(tone), 2, 1)
    scene.frame_start, scene.frame_end = 1, frames
    rr.write_video(scene, path, audio=sound)
    return path


def check_feed(scratch):
    """The feed by pixel: a 30 fps video plays at real speed from its offset, a swipe slides the old video up as the next comes in, and bad videos fail first."""
    import reel_review as rr

    red, blue, green = (1, 0, 0), (0, 0, 1), (0, 1, 0)
    v1 = test_video(scratch / "ramp30.mp4", 30, 150, (0, 0, 0), red, True)  # 5 s, red rising frame by frame
    v2 = test_video(scratch / "blue24.mp4", 24, 120, blue, blue, True)
    v3 = test_video(scratch / "green25.mp4", 25, 125, green, green, True)
    silent = test_video(scratch / "silent24.mp4", 24, 120, blue, blue, False)
    (scratch / "shot-01").mkdir(exist_ok=True)
    for k in range(1, 151):  # her frames: empty, so only the feed shows
        image = bpy.data.images.new("empty", 270, 480, alpha=True)
        image.pixels.foreach_set(np.zeros(270 * 480 * 4, np.float32))
        image.filepath_raw, image.file_format = str(scratch / "shot-01" / ("%04d.png" % k)), "PNG"
        image.save()
        bpy.data.images.remove(image)
    edit = {"width": 270, "height": 480, "frames": 150, "faces": [[1, "observing"]], "swipes": [50, 100], "feed": [{"file": str(v1), "offset": 1.0}, {"file": str(v2)}, {"file": str(v3)}]}
    for change, words in ((lambda e: e["feed"][1].update(file=str(silent)), "feed video 2: silent24.mp4 has no sound"), (lambda e: e["feed"][0].update(offset=3.0), "feed video 1: ramp30.mp4 is too short")):
        broken = json.loads(json.dumps(edit))
        change(broken)
        try:
            rr.build_scroll(bpy.data.scenes.new("broken"), broken, scratch, scratch)
            bad("a bad feed was accepted: expected " + words)
        except ValueError as e:
            if not str(e).startswith(words):
                bad("bad feed: unclear error %r, expected %r" % (str(e), words))
    scene = bpy.context.scene
    rr.build_scroll(scene, edit, scratch, scratch)
    mean = lambda f, rows=slice(None): read_still(scene, scratch, f)[rows, :, :3].reshape(-1, 3).mean(axis=0)
    want = 2.0 * 30 / 149  # frame 25 is 1 s into the shot, from 1 s into the video: its 60th frame of 150
    if abs(mean(25)[0] - want) > 0.04:
        bad("feed: a 30 fps video does not play at real speed from its offset (red %.3f, expected %.3f)" % (mean(25)[0], want))
    if mean(49)[2] > 0.05:
        bad("feed: the next video shows before its swipe")
    top, bottom = mean(54, slice(0, 120)), mean(54, slice(360, 480))
    if not (top[0] > 0.3 and top[2] < 0.1 and bottom[2] > 0.8):
        bad("feed: halfway through a swipe the old video should be leaving the top and the next coming in below (top %s, bottom %s)" % (np.round(top, 2), np.round(bottom, 2)))
    if mean(58)[2] < 0.9 or mean(125)[1] < 0.9:
        bad("feed: after a swipe the next video should fill the frame")
    mp4 = scratch / "feed.mp4"
    rr.write_video(scene, mp4, audio=True)
    check_scroll_review(mp4, edit)
    print("FEED checked")


def read_still(scene, scratch, frame):
    import reel_review as rr

    path = scratch / ("feed-%d.png" % frame)
    rr.still(scene, frame, path)
    return read_png(path)


def check_scroll_review(mp4, edit):
    clip = bpy.data.movieclips.load(str(mp4))
    if clip.frame_duration != edit["frames"]:
        bad("the reel is %d frames, the edit list says %d" % (clip.frame_duration, edit["frames"]))
    if tuple(clip.size) != (edit["width"], edit["height"]):
        bad("the reel is %s, the edit list says %dx%d" % (tuple(clip.size), edit["width"], edit["height"]))
    if abs(clip.fps - 24) > 0.01:
        bad("the reel is %.2f fps" % clip.fps)
    if bpy.data.sounds.load(str(mp4)).samplerate == 0:
        bad("the reel has no sound")
    print("REVIEW checked", edit["frames"], "frames with sound")


def check_feed_first(scratch):
    """A scroll reel whose feed cannot play fails in reel.py, before any frame of her is rendered, not half an hour later in the review."""
    import reel

    folder, out = scratch / "scroll_test", scratch / "frames"  # named as a built reel motion, so without the check reel.py would render
    folder.mkdir(parents=True, exist_ok=True)
    silent = test_video(scratch / "silent.mp4", 24, 48, (0, 0, 1), (0, 0, 1), False)
    (folder / "reel.json").write_text(json.dumps({"width": 270, "height": 480, "frames": 2, "faces": [[1, "observing"]], "feed": [{"file": str(silent)}], "swipes": []}), newline="\n")
    for old in out.glob("shot-*/*.png"):
        old.unlink()
    try:
        reel.render_scroll(folder, out, False)
        bad("reel.py rendered a reel whose feed has no sound")
    except ValueError as e:
        if not str(e).startswith("feed video 1: silent.mp4 has no sound"):
            bad("feed first: unclear error %r" % str(e))
    if list(out.glob("shot-*/*.png")):
        bad("reel.py rendered her frames before finding the feed has no sound")
    print("FEEDFIRST checked")


def check_scroll(folder):
    """A scroll reel's motion, measured on her pose every frame: feet planted, all of her in the picture, each swipe's hand rising with the feed."""
    import reel
    import sprites as sp
    from bpy_extras.object_utils import world_to_camera_view

    edit, name = re_.load(folder / "reel.json"), folder.name
    shot = re_.scroll_shot(edit, name)["shots"][0]
    arm, scene = bpy.data.objects["Armature"], bpy.context.scene
    action = bpy.data.actions.get("clip_" + name)
    assert action and action.get("reel"), "clip_%s is missing or not marked as a reel motion; run clips.py -- reel:%s" % (name, name)
    if (action["first"], action["last"]) != (1, edit["frames"]):
        bad("clip_%s runs %d to %d, the reel is %d frames" % (name, action["first"], action["last"], edit["frames"]))
    cam = sp.setup(scene, transparent=True)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = edit["width"], edit["height"], 100
    at = lambda bone, end="head": arm.matrix_world @ getattr(arm.pose.bones[bone], end)
    feet = ("J_Bip_L_Foot", "J_Bip_R_Foot", "J_Bip_L_ToeBase", "J_Bip_R_ToeBase")
    start, worst, outside, hands = None, (0.0, 1), {}, []
    for f in range(1, edit["frames"] + 1):
        sp.pose(arm, scene, name, f)
        reel.place_camera(cam, arm, scene, shot)
        now = [at(b) for b in feet]
        start = start or now
        worst = max(worst, (max((a - b).length for a, b in zip(now, start)), f))
        parts = {"head top": at("J_Bip_C_Head", "tail"), "left hand": at("J_Bip_L_Middle3", "tail"), "right hand": at("J_Bip_R_Middle3", "tail"), "left foot": now[2], "right foot": now[3]}
        for part, p in parts.items():
            v = world_to_camera_view(scene, cam, p)
            if not (EDGE < v.x < 1 - EDGE and EDGE < v.y < 1 - EDGE):
                outside.setdefault(part, f)
        hands.append(max(parts["left hand"].z, parts["right hand"].z))
    if worst[0] > FOOT_DRIFT:
        bad("a planted foot moves %.1f mm (worst at frame %d)" % (worst[0] * 1000, worst[1]))
    for part, f in outside.items():
        bad("her %s leaves the picture (first at frame %d)" % (part, f))
    height = lambda f: hands[f - 1]
    for s in edit["swipes"]:
        end = s + re_.SWIPE_FRAMES
        if height(end) < height(s) + SWIPE_RISE:
            bad("swipe at %d: her hand rises only %.2f m during the scroll" % (s, height(end) - height(s)))
        top = max(range(max(1, s - 12), min(edit["frames"], s + 30) + 1), key=height)
        if abs(top - end) > 3:
            bad("swipe at %d: her hand is highest at frame %d, not within 3 frames of the scroll's end (%d)" % (s, top, end))
    print("SCROLL checked", name, edit["frames"], "frames; feet within %.1f mm" % (worst[0] * 1000))


def check_panel(scratch):
    """The panel pass by pixel: its size, the feed sliding at a swipe as before, the icons on the right, and a progress bar that grows."""
    import reel_review as rr

    red, blue = (1, 0, 0), (0, 0, 1)
    v1 = test_video(scratch / "red24.mp4", 24, 150, red, red, True)
    v2 = test_video(scratch / "blue24p.mp4", 24, 150, blue, blue, True)
    edit = {"width": 270, "height": 480, "frames": 120, "faces": [[1, "observing"]], "swipes": [60],
            "feed": [{"file": str(v1), "name": "first", "caption": "red"}, {"file": str(v2), "name": "second", "caption": "blue"}]}
    scene = bpy.context.scene
    rr.build_panel(scene, edit, scratch)
    if (scene.render.resolution_x, scene.render.resolution_y) != rr.PANEL:
        bad("the panel is %dx%d, not %dx%d" % (scene.render.resolution_x, scene.render.resolution_y, *rr.PANEL))
    W, H = rr.PANEL
    still = lambda f: read_still(scene, scratch, f)
    a, b = still(30), still(110)
    if a[H // 3, W // 3, 0] < 0.8 or b[H // 3, W // 3, 2] < 0.8:
        bad("the panel does not show the feed (red before the swipe, blue after)")
    heart = a[int(H * 0.55) - 3:int(H * 0.55) + 3, int(W * 0.9) - 3:int(W * 0.9) + 3, :3].mean()
    if heart < 0.85:
        bad("no white icon at the heart's place (mean %.2f)" % heart)
    bar = lambda img: int((img[H - rr.BAR_FROM_BOTTOM, :, :3].mean(axis=1) > 0.9).sum())
    if not bar(still(10)) < bar(still(50)):
        bad("the progress bar does not grow while a video plays (%d then %d pixels)" % (bar(still(10)), bar(still(50))))
    print("PANEL checked")


def check_room_first(scratch):
    """reel.py -- room fails before rendering any of her when the panel pass has not run."""
    import reel

    folder, out = scratch / "room_test", scratch / "out"
    folder.mkdir(parents=True, exist_ok=True)
    tone = test_video(scratch / "tone.mp4", 24, 72, (0, 0, 1), (0, 0, 1), True)
    (folder / "reel.json").write_text(json.dumps({"width": 270, "height": 480, "frames": 2, "faces": [[1, "observing"]], "swipes": [],
                                                   "feed": [{"file": str(tone), "name": "a", "caption": "b"}]}), newline="\n")
    for old in out.glob("room/*.png"):
        old.unlink()
    try:
        reel.render_room(folder, out, False)
        bad("reel.py rendered a room reel with no panel frames")
    except ValueError as e:
        if not str(e).startswith("the panel pass has 0 frames"):
            bad("room first: unclear error %r" % str(e))
    if list(out.glob("room/*.png")):
        bad("reel.py rendered her before finding the panel frames missing")
    print("ROOMFIRST checked")


def main():
    mode, *rest = args
    if mode == "manifest":
        check_manifest()
    elif mode == "camera":
        check_camera()
    elif mode == "frames":
        check_frames(Path(rest[0]), re_.load(rest[1]))
    elif mode == "wrap":
        scratch = Path(rest[0])
        scratch.mkdir(parents=True, exist_ok=True)
        check_wrap(scratch)
    elif mode == "pan":
        scratch = Path(rest[0])
        scratch.mkdir(parents=True, exist_ok=True)
        check_pan(scratch)
    elif mode == "review":
        check_review(Path(rest[0]), re_.load(rest[1]))
    elif mode == "scroll":
        check_scroll(Path(rest[0]))
    elif mode == "feedfirst":
        scratch = Path(rest[0])
        scratch.mkdir(parents=True, exist_ok=True)
        check_feed_first(scratch)
    elif mode == "feed":
        scratch = Path(rest[0])
        scratch.mkdir(parents=True, exist_ok=True)
        check_feed(scratch)
    elif mode in ("panel", "roomfirst"):
        scratch = Path(rest[0])
        scratch.mkdir(parents=True, exist_ok=True)
        (check_panel if mode == "panel" else check_room_first)(scratch)
    elif mode == "scroll_review":
        edit = re_.load(Path(rest[1]) / "reel.json")
        check_scroll_review(Path(rest[0]), re_.preview(edit) if rest[2:] == ["preview"] else edit)
    else:
        raise SystemExit("unknown mode " + mode)
    if problems:
        raise SystemExit("%d problems" % len(problems))


main()
