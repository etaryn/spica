# Lays her rendered shots over their backgrounds and writes an MP4 for Ethan to watch: silent for an edit list, with the feed's sound for a scroll reel.
# A plain overlay on purpose: tint, rim light, grain and music are main's editing. Its recipe (fill, pan, offset, cuts, swipes) is what main copies.
# Args after --: <reel.json> <abs frames dir> <abs out.mp4> | scroll <abs reel dir> <abs frames dir> <abs out.mp4> [preview].
# Room reels: panel <abs reel dir> <abs panel dir> | room <abs reel dir> <abs room frames dir> <abs out.mp4> [preview] (docs/orbit/o1-room-reel-spec.md). Run in an empty session: blender -b --factory-startup.
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reel_edit as re_

FPS = 24
FPS_SLACK = 0.05  # the Sequencer plays a video frame for frame, so a 25 fps one runs 4% slow; anything further off fails (main retimes with ffmpeg)
VIDEO = {".mp4", ".webm", ".mov", ".mkv", ".avi"}
MANIFEST = Path(__file__).resolve().parent.parent / "clips.json"
PANEL = (720, 1280)  # the panel pass's size, preview or not: it is a texture in the room
BAR_FROM_BOTTOM = 26  # pixels from the panel's bottom to its progress bar's middle row


def source_size(path):
    """Width, height and, for a video, fps and length in frames."""
    if path.suffix.lower() in VIDEO:
        clip = bpy.data.movieclips.load(str(path), check_existing=True)
        return clip.size[0], clip.size[1], clip.fps, clip.frame_duration
    image = bpy.data.images.load(str(path), check_existing=True)
    return image.size[0], image.size[1], None, None


def background(strips, n, shot, t0, W, H, root):
    bg = shot["background"]
    path = re_.resolve(bg["file"], root)
    w, h, fps, length = source_size(path)
    frames = shot["frames"]
    if fps is None:
        strip = strips.new_image("bg-%02d" % n, str(path), 1, t0, fit_method="ORIGINAL")
        strip.frame_final_duration = frames
    else:
        if abs(fps - FPS) > FPS * FPS_SLACK:
            re_.fail(n, "background video is %.2f fps; the review needs about %d (retiming is main's job)" % (fps, FPS))
        skip = round(bg.get("offset", 0) * FPS)
        if skip + frames > length:
            re_.fail(n, "background video has %d frames; the shot needs %d from frame %d" % (length, frames, skip))
        strip = strips.new_movie("bg-%02d" % n, str(path), 1, t0 - skip, fit_method="ORIGINAL")
        strip.frame_final_start, strip.frame_final_end = t0, t0 + frames
    s = max(W / w, H / h)  # fill the frame; the overflow is what pan moves through
    strip.transform.scale_x = strip.transform.scale_y = s
    over_x, over_y = w * s - W, h * s - H
    # ponytail: Blender's default easing on the keys, so a pan eases in and out; linear keys if Ethan wants a steady scroll
    for f, c in ((t0, bg["pan"][0]), (t0 + frames - 1, bg["pan"][1])):
        if over_x > 1:
            strip.transform.offset_x = (0.5 - c) * over_x  # pan 0 shows the left edge
            strip.transform.keyframe_insert("offset_x", frame=f)
        elif over_y > 1:
            strip.transform.offset_y = (c - 0.5) * over_y  # pan 0 shows the top edge
            strip.transform.keyframe_insert("offset_y", frame=f)


def build(scene, edit, frames, root=re_.ROOT):
    """The whole reel in the Sequencer: background on channel 1, her on channel 2, shots end to end. Returns its length."""
    re_.validate_backgrounds(edit, root)
    W, H = edit["width"], edit["height"]
    strips = setup(scene, W, H)
    t0 = 1
    for n, shot in enumerate(edit["shots"], 1):
        background(strips, n, shot, t0, W, H, root)
        her_strip(strips, "her-%02d" % n, Path(frames) / ("shot-%02d" % n), 2, t0, shot["frames"])
        t0 += shot["frames"]
    scene.frame_start, scene.frame_end = 1, t0 - 1
    return t0 - 1


def setup(scene, W, H):
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = W, H, 100, FPS
    scene.view_settings.view_transform = "Standard"  # the empty scene's default (AgX) would shift her colours
    return scene.sequence_editor_create().strips


def her_strip(strips, name, folder, channel, t0, frames):
    her = strips.new_image(name, str(folder / "0001.png"), channel, t0, fit_method="ORIGINAL")
    for k in range(2, frames + 1):
        her.elements.append("%04d.png" % k)
    her.blend_type = "ALPHA_OVER"


def has_sound(path):
    return bpy.data.sounds.load(str(path), check_existing=True).samplerate > 0  # a video with no sound track loads at rate 0


def check_feed(edit, root=re_.ROOT):
    """What only Blender can tell about the feed: each file is a video with sound that lasts its time on screen from its offset."""
    for k, (video, (t0, end)) in enumerate(zip(edit["feed"], re_.feed_spans(edit)), 1):
        path = re_.resolve(video["file"], root)
        w, h, fps, length = source_size(path)
        if fps is None:
            raise ValueError("feed video %d: %s is not a video" % (k, path.name))
        if not has_sound(path):
            raise ValueError("feed video %d: %s has no sound track" % (k, path.name))
        offset = video.get("offset", 0)
        need = offset + (end - t0) / FPS
        if need > length / fps + 1e-6:
            raise ValueError("feed video %d: %s is too short: it lasts %.2f s and the feed needs it to %.2f s" % (k, path.name, length / fps, need))


def feed_video(strips, name, path, channel, t0, end, offset, W, H):
    """A feed video on screen from t0 to end (exclusive), from offset seconds in, at its own speed, filling the frame."""
    w, h, fps, length = source_size(path)
    strip = strips.new_movie(name, str(path), channel, 1, fit_method="ORIGINAL")
    strip.retiming_keys.add(timeline_frame=1)
    strip.retiming_keys[-1].timeline_frame = 1 + round(length * FPS / fps)  # the Sequencer plays a video frame for frame; this stretches it to real time
    strip.frame_start = t0 - round(offset * FPS)
    strip.frame_final_start, strip.frame_final_end = t0, end
    strip.transform.scale_x = strip.transform.scale_y = max(W / w, H / h)
    strip.blend_type = "ALPHA_OVER"
    return strip


def feed_sound(strips, name, path, channel, t0, end, offset):
    sound = strips.new_sound(name, str(path), channel, 1)
    sound.frame_start = t0 - round(offset * FPS)
    sound.frame_final_start, sound.frame_final_end = t0, end


def slide(strip, at, H, leaving):
    """Over a swipe's scroll the feed moves up one screen, easing in and out: the old video from 0 to H, the next from -H to 0."""
    for f, y in zip((at, at + re_.SWIPE_FRAMES), (0, H) if leaving else (-H, 0)):
        strip.transform.offset_y = y
        strip.transform.keyframe_insert("offset_y", frame=f)


def build_scroll(scene, edit, frames, root=re_.ROOT):
    """A scroll reel in the Sequencer: the feed on channels 1..n (the next video above the one it pushes out), her on n + 1, each video's sound above her.
    Every strip has a channel of its own, since a strip made over another is moved aside by Blender. All the videos are retimed before any sound is added:
    in Blender 5.2 a sound strip made first hands its retiming keys to the next video's, and writing to them crashes."""
    re_.validate_scroll(edit, json.loads(MANIFEST.read_text())["faces"], root)
    check_feed(edit, root)
    W, H = edit["width"], edit["height"]
    strips = setup(scene, W, H)
    n = len(edit["feed"])
    videos = feed_strips(strips, edit, root, W, H)
    for k, ((path, offset), (t0, heard)) in enumerate(zip(videos, re_.sound_spans(edit))):
        feed_sound(strips, "sound-%d" % (k + 1), path, n + 2 + k, t0, heard, offset)
    her_strip(strips, "her", Path(frames) / "shot-01", n + 1, 1, edit["frames"])
    scene.frame_start, scene.frame_end = 1, edit["frames"]


def feed_strips(strips, edit, root, W, H):
    """The feed's videos on channels 1..n, each retimed, sliding at the swipes; returns the videos' (path, offset)."""
    swipes = edit["swipes"]
    videos = [(re_.resolve(v["file"], root), v.get("offset", 0)) for v in edit["feed"]]
    for k, ((path, offset), (t0, end)) in enumerate(zip(videos, re_.feed_spans(edit))):
        strip = feed_video(strips, "feed-%d" % (k + 1), path, 1 + k, t0, end, offset, W, H)
        if k > 0:
            slide(strip, swipes[k - 1], H, leaving=False)
        if k < len(swipes):
            slide(strip, swipes[k], H, leaving=True)
    return videos


def ui_image(path, W, H):
    """The panel's fixed interface as a transparent PNG: a shade at the bottom for the text, and our own heart, comment and share icons down the right."""
    import numpy as np

    y, x = (np.mgrid[0:H, 0:W] + 0.5) / W  # in widths, top row first
    alpha = np.clip((y * W / H - 0.74) / 0.26, 0, 1) * 0.55  # the shade
    white = np.zeros((H, W), bool)
    r = 0.035
    for k, cy in enumerate((0.55, 0.65, 0.75)):
        u, v = (x - 0.9) / r, (y - cy * H / W) / r
        if k == 0:  # heart: (u² + v² - 1)³ - u² v³ <= 0, upside up
            v = -v * 1.1 + 0.25
            white |= (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0
        elif k == 1:  # speech bubble with a tail
            white |= (u * u + v * v <= 1) | ((v > 0.4) & (v < 1.25) & (u < -0.2) & (u > -0.2 - (1.25 - v) * 0.7))
        else:  # paper plane
            white |= (u > -1) & (u < 1) & (np.abs(v) < (1 - u) * 0.55) & ~((u > -0.6) & (np.abs(v) < 0.08))
    px = np.zeros((H, W, 4), np.float32)
    px[:, :, 3] = alpha
    px[white] = (1, 1, 1, 1)
    image = bpy.data.images.new(path.stem, W, H, alpha=True)
    image.pixels.foreach_set(px[::-1].ravel())
    image.filepath_raw, image.file_format = str(path), "PNG"
    path.unlink(missing_ok=True)
    image.save()
    bpy.data.images.remove(image)


def linear_keys(scene):
    for fc in scene.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        if "scale_x" in fc.data_path:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def build_panel(scene, edit, root=re_.ROOT):
    """The panel pass: the feed at PANEL, sliding at each swipe, with the interface over it. Each video's name, caption and progress show while its sound plays."""
    re_.validate_room(edit, json.loads(MANIFEST.read_text())["faces"], root)
    check_feed(edit, root)
    W, H = PANEL
    strips = setup(scene, W, H)
    videos = feed_strips(strips, edit, root, W, H)
    n, top = len(videos), len(videos) + 1
    ui = Path(bpy.app.tempdir or ".") / "panel_ui.png"
    ui_image(ui, W, H)
    overlay = strips.new_image("ui", str(ui), top, 1, fit_method="ORIGINAL")
    overlay.frame_final_duration, overlay.blend_type = edit["frames"], "ALPHA_OVER"
    for k, (video, (path, offset), (t0, end)) in enumerate(zip(edit["feed"], videos, re_.sound_spans(edit))):
        ch = top + 1 + 4 * k
        for i, (text, size, row) in enumerate(((("@" + video["name"]), 34, 0.115), (video["caption"], 28, 0.075))):
            t = strips.new_effect("text-%d-%d" % (k + 1, i), "TEXT", ch + i, t0, length=end - t0)
            t.text, t.font_size, t.location, t.color, t.use_shadow = text, size, (0.05, row), (1, 1, 1, 1), True
            t.anchor_x, t.wrap_width = "LEFT", 0.75
        track = strips.new_effect("track-%d" % (k + 1), "COLOR", ch + 2, t0, length=end - t0)
        bar = strips.new_effect("bar-%d" % (k + 1), "COLOR", ch + 3, t0, length=end - t0)
        track.color, bar.color = (0.45, 0.45, 0.45), (1, 1, 1)
        length = source_size(path)[3] / source_size(path)[2]  # the video's length in seconds
        for s in (track, bar):
            s.blend_type = "ALPHA_OVER"
            s.transform.origin = (0, 0.5)  # scale from the left edge
            s.transform.scale_y = 4 / H
            s.transform.offset_y = -(H / 2 - BAR_FROM_BOTTOM)
        for f, seconds in ((t0, offset), (end, offset + (end - t0) / FPS)):
            bar.transform.scale_x = min(seconds / length, 1)
            bar.transform.keyframe_insert("scale_x", frame=f)
    linear_keys(scene)
    scene.frame_start, scene.frame_end = 1, edit["frames"]
    return n


def render_panel(scene, out):
    """The panel's frames as PNGs, 0001.png on."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    scene.render.filepath = str(out) + "/"
    with bpy.context.temp_override(scene=scene):
        bpy.ops.render.render(animation=True, scene=scene.name)


def assemble(scene, edit, frames, root=re_.ROOT):
    """The room reel's video: the room frames, with each feed video's sound while it is on screen."""
    W, H = edit["width"], edit["height"]
    strips = setup(scene, W, H)
    her_strip(strips, "room", Path(frames), 1, 1, edit["frames"])
    for k, (video, (t0, heard)) in enumerate(zip(edit["feed"], re_.sound_spans(edit))):
        feed_sound(strips, "sound-%d" % (k + 1), re_.resolve(video["file"], root), 2 + k, t0, heard, video.get("offset", 0))
    scene.frame_start, scene.frame_end = 1, edit["frames"]


def still(scene, frame, path):
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(frame)
    scene.render.filepath = str(path)
    path.unlink(missing_ok=True)
    bpy.ops.render.render(write_still=True)


def write(scene, edit, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for old in out.parent.glob(out.stem + "-shot-*.png"):
        old.unlink()  # a longer earlier reel's stills would land on the sheet
    t0 = 1
    for n, shot in enumerate(edit["shots"], 1):
        still(scene, t0 + shot["frames"] // 2, out.parent / ("%s-shot-%02d.png" % (out.stem, n)))
        t0 += shot["frames"]
    write_video(scene, out, audio=False)


def write_video(scene, out, audio):
    """The scene's Sequencer as H.264, with its sound strips as AAC when audio is on."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    r = scene.render
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec = "MPEG4", "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.audio_codec = "AAC" if audio else "NONE"
    if audio:
        r.ffmpeg.audio_channels, r.ffmpeg.audio_mixrate, r.ffmpeg.audio_bitrate = "STEREO", 48000, 192
    for old in out.parent.glob(out.stem + "_*.mp4"):
        old.unlink()
    r.filepath = str(out.parent / (out.stem + "_"))
    with bpy.context.temp_override(scene=scene):
        bpy.ops.render.render(animation=True, scene=scene.name)
    made = sorted(out.parent.glob(out.stem + "_*.mp4"))
    assert len(made) == 1, "expected one video, found %s" % made
    out.unlink(missing_ok=True)
    made[0].rename(out)  # Blender adds the frame range to a video's name


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    scene = bpy.context.scene
    if args[0] == "panel":
        folder, out = Path(args[1]), Path(args[2])
        build_panel(scene, re_.load(folder / "reel.json"))
        render_panel(scene, out)
        print("PANEL", out)
        return
    if args[0] == "room":
        folder, frames, out = (Path(a) for a in args[1:4])
        edit = re_.load(folder / "reel.json")
        assemble(scene, re_.preview(edit) if args[4:] == ["preview"] else edit, frames)
        write_video(scene, out, audio=True)
    elif args[0] == "scroll":
        folder, frames, out = (Path(a) for a in args[1:4])
        edit = re_.load(folder / "reel.json")
        build_scroll(scene, re_.preview(edit) if args[4:] == ["preview"] else edit, frames)
        write_video(scene, out, audio=True)
    else:
        reel_json, frames, out = args
        build(scene, re_.load(reel_json), Path(frames))
        write(scene, re_.load(reel_json), Path(out))
    print("REEL", out)


if __name__ == "__main__":
    main()
