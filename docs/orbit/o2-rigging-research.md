# Orbit O2: how others rig and animate a 3D character for video

What Kyndred (the reference Ethan picked) and the AI-VTuber world do to make an anime 3D character
move on video, how that differs from our O1 pipeline, and what O2 should copy.
Nov 30, 2026. Status: research done, recommendation waiting for Ethan.

## What Kyndred does (measured, Nov 30 2026)

Sources: getkyndred.com pages `/meet`, `/licenses`, `/careers`, `/updates/kyndred-1-0`, `1-1`,
`1-2`, their blog, and frames from nine videos they host. Their socials are `@lilavtube` on
Instagram, TikTok and YouTube (the site's own link list). Instagram itself was not read: the Chrome
extension was not connected.

- **Two kinds of character.** Maya is **Live2D** (2D layered art, mesh deform), run in the browser
  through PixiJS and `pixi-live2d-display-lipsyncpatch` with bloom, glow and drop-shadow filters
  (their licences page). Rin and Yuki are **3D**, added in 1.0 ("Rin moves in 3D").
- **The 3D models are bought, not built.** Every 3D shot says "3D model by ＠ぽんでろ", a booth.pm
  creator. Rin is a stock VRChat-market anime avatar: cat ears, strand hair, toon shading with a soft
  rim. Their careers page wants a "Tech Artist / Rigger" for "Live2D and VRM rigging", so the 3D
  format is almost certainly **VRM** (the page's 3D code loads lazily; I did not see the loader
  itself).
- **Everything is real time.** The character runs live in the app (browser, phone, desktop: "Rin
  uses a lighter 3D setting on phones", "60 or 30 fps"). Their videos are **screen recordings of
  the app**, some filmed off a monitor with a phone. Nothing is rendered offline.
- **The motion is a layered "alive" system, not choreography.** "Face, lips and gestures follow what
  they are saying, while they say it." Release notes: "Lips match the sound better", "No more
  snapping from one move to the next". From the frames: she stands still, waist up or closer,
  arms mostly down; what moves is a slow body sway, head tilts, blinks, eye direction, expression
  changes and lip sync. Their AI-VTuber article spells out the standard stack: the language model
  tags an emotion, the tag picks an expression, audio drives the mouth shapes.
- **The look is cheap and consistent:** one fixed camera, medium close-up, the character sharp over
  a blurred painted room (bookshelves, fairy lights, a neon city window). Rooms are picked from a
  list.
- **Reach is small.** Their YouTube shorts mostly sit at 100 to 1,600 views. The format (a talking
  character in a room) is what they ship; it is not proven to grow an account.

## How this differs from O1

| | Kyndred / VTubers | Spica O1 |
|---|---|---|
| Model | bought VRM avatar | built in Blender from VRoid parts |
| Skeleton | VRM humanoid | VRoid humanoid names (close to VRM already) |
| Face | VRM expressions + 5 mouth shapes | 58 VRoid `Fcl_` keys + 32 custom expressions |
| Hair, cloth swing | spring bones in the engine | our own solver (`spring.py`), baked |
| Motion | live layers: idle, blink, look, sway, gestures with cross-fades, lip sync | Claude writes every keyframe per reel |
| Render | real-time engine, screen-captured | Blender, about 4 s a frame, 25 to 30 min a reel |

The big gap is not the rig, it is **the runtime**. Their character is alive by default and a video
is just a recording; ours is posed by hand frame by frame and rendered offline.

## Recommendation for O2

Copy the standard, not the stock model: keep Spica's own model, move her into the VRM pipeline
everyone else uses.

1. **Export her as VRM 1.0** from Blender with the VRM add-on. Her bones already carry VRoid's
   humanoid names and her face carries VRoid's keys, so mapping is mostly naming.
2. **Face as VRM expressions:** the standard presets (blink, look, the five mouth shapes `aa ih ou
   ee oh`, happy, angry, sad, relaxed, surprised) plus the 32 as custom expressions.
3. **Swing as VRM spring bones** (ponytail, bob, bust) in place of `spring.py`.
4. **Render in three.js with `@pixiv/three-vrm`** in headless Chrome, stepping time frame by frame
   and saving each frame, then ffmpeg. Frames take milliseconds, so a reel takes seconds to a
   minute, not half an hour.
5. **Motion in layers, the way Kyndred does:** an idle base (breath, sway), procedural blink, eye
   saccades and look-at, gesture clips (`.vrma`) blended with cross-fades, expressions on cues, lip
   sync from her voice once she has one. Claude still writes clips and whole-reel keyframes when a
   reel needs real choreography (hops, waves), exported as `.vrma` instead of baked into Blender.

**What this costs or risks:**

- **Her look changes.** Blender's shading becomes MToon (toon shader). It needs Ethan's side by
  side review before anything else is built on it.
- **Two Blender-only tricks need a runtime version:** the hoodie's arm-angle cloth shapes (a few
  lines of JS reading the arm angle and setting morph weights) and brows over the fringe (render
  order on the brow material, simpler than today's two renders).
- **Licences:** the VRoid sample re-export with modification and commercial use allowed (already
  on the list before she goes public); the Expression Pack's keys may not be redistributed, and a
  VRM file is a redistributable copy, so the published VRM must stay private to our renderer.

**Fallback if her look in MToon is rejected:** stay in Blender but copy the motion layers (idle,
blink, look, sway, cross-faded gestures) so Claude writes cues, not every frame. That fixes the
stiffness, not the render time.

## Open for Ethan

1. VRM + three.js (recommended), or keep Blender and copy only the motion layers?
2. Do reels move toward Kyndred's format (waist-up, still camera, blurred room, talking), or keep
   O1's full-body scroll-the-feed format with the new rig underneath?
3. Can you send two or three specific `@lilavtube` reels you want matched? Instagram was not
   readable from here.

Reference frames (Kyndred's, not for the repo) are in the session scratchpad only.
