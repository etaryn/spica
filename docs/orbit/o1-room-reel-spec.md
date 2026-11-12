# Orbit O1 v2: the room reel

What comes after the scroll reel (`o1-scroll-reel-spec.md`): she stands in her bedroom, turned toward a floating
hologram that plays the feed inside an app panel, and watches, swipes, points, jumps, runs and reacts with her whole
body. Her motion is written fresh for each reel; the moves that work are kept for later reels to vary.
Nov 12, 2026. Status: designed with Ethan, waiting for his review of this spec.

## Why it changed (Ethan, Nov 12, after watching the scroll reel preview)

- **She took up the whole frame and faced forward,** which made watching the screen behind her awkward, and her
  swipes were aimed at a screen in front of her. She should take about a quarter of the screen, in a bottom corner,
  turned toward the screen, and swipe it where it is: behind her.
- **The feed filled the whole background.** It should sit inside an interface.
- **Her motion lacked variety and life.** She needs pointing, jumping, running around and body language. That is
  more motion work; it is rendered locally and written by Claude, so the cost is time.

## Choices (Ethan, Nov 12)

- **She stands three-quarter back:** turned 135° from the camera toward the screen, so we see her back and the side
  of her face; she turns round to react to the camera. Only for this format; in others she can face the front.
- **Bottom-right corner.** Turned toward a screen up and to her left, she shows the camera her left side: the cyan
  hair strip, the star tattoo, the binary star and the starry stocking. (First said as bottom left; that turn would
  show her right side, the bun and the plain sock, so Ethan moved her to the bottom right.)
- **An app-like panel:** the reel in a rounded panel with like, comment and share icons, a name, a caption and a
  progress bar. A generic look of our own, nothing borrowed from Instagram.
- **Her room behind it:** a cozy bedroom, warm and light, with a bed and desk, shelves of books, star touches, a
  window, plants and fairy lights.
- **The screen is a floating hologram** in the room, so she swipes the air in front of it.
- **Motion is written per reel, and good moves are kept** (Ethan: "keep a library of these dynamic movements, and
  rewrite the transitions or any new movements, slowly accumulating movements"). Not a library stamped onto a
  timeline: that would make every reel alike, the problem this stage fixes.

## Her motion

- **Each reel's `motion.py` is written fresh:** the whole flow, the moves, the transitions between them and anything
  new. She is never still; a pause still has her weight shifting, breathing and small head moves over her `idle`.
- **`reels/moves.py` keeps the moves that work.** When Ethan approves a reel, its new dynamic moves (a jump, a point,
  a run) are copied there as functions with their settings (where, how big, which arm). A later reel may start from
  one, but varies it and writes its own way in and out of it; nothing is played back unchanged.
- **Moves for the first room reel:**
  - **swipe:** she reaches up and out toward the hologram behind her and flicks upward;
  - **point** at something in the feed;
  - **jump** in excitement;
  - **run** off to one side of the room and back;
  - **body language:** leaning in, recoiling, a shrug, a facepalm, hands on hips, laughing doubled over, clapping.
- Her rig already has what this needs (15 finger bones a hand; the hips and legs move freely, as `walk` does); a run
  starts from `walk`'s foot placement, faster.

## Her room

- **Built by a script into a file of its own:** `build/room.py` makes `spica-room.blend`; reel renders bring the room
  in, so her model files are unchanged. Every piece is a simple bevelled shape with flat colours and the same dark
  outlines as hers. No downloaded assets: the style matches and there are no licences to track.
- **Size:** about 3.6 m wide, 3.6 m deep and 2.6 m high. The camera stands where the front wall would be, so the back
  wall, both side walls and the floor show.
- **Layout, as the camera sees it:**
  - back wall: a window with curtains right of centre, a small telescope beside it, fairy lights along the top, a
    star-map poster and a few glow-star stickers;
  - left wall: the desk and chair, and the bookshelves;
  - right wall: the bed with blankets and cushions, a plant at its foot; a second plant by the window;
  - the hologram floats in front of the back wall, centre left;
  - clear floor at the front right (her spot) and across the middle (room to run).
- **Colours:** sage-green walls (first cream; Ethan changed them after the still with her in it, as her hoodie is cream) and light warm wood; soft blues and violets in the bedding and the book spines, a nod to
  her palette; warm-white fairy lights. The lights and stickers glow only dimly: her cyan and pale-yellow glows stay
  the brightest points in the picture, as her brief requires. The room's colours live in `room.py`, as hers in
  `palette.py`.
- **Light:** a warm, soft daytime light from the window, and the hologram's cyan spill on her and the floor near it.
- **Approval:** a still of the empty room, then one with her in her spot. Every piece is shown to Ethan before it
  stays.

## The hologram and the feed

- **Two passes:**
  1. **The panel pass:** the Sequencer makes the panel as its own video: the feed, retimed and sliding at each swipe
     with its sound (all as the scroll reel does now), with the interface over it. It writes the panel's frames and
     the sound mix.
  2. **The room pass:** the hologram is a flat panel in the 3D room, and the panel's frames play on it as a glowing,
     slightly see-through picture, frame for frame in step with her. Being a real object in the room, it lights her
     and the floor in cyan, the camera sees it in perspective, and she covers it when she is in front of it.
- **The panel:** 9:16, about 1.1 m wide and 2 m tall, its bottom about 0.5 m off the floor, centre left, about 30 cm
  in front of the back wall. It holds still, so her swipes and points land on it. A thin glowing cyan edge and a
  faint glow round it make it read as a hologram.
- **The interface:** our own generic heart, comment and share icons down its right side; `@name` and a one-line
  caption at the bottom left; a progress bar along the bottom filling as each video plays.
- **`reel.json` gains, per feed video,** `name` and `caption`. The placeholders use their Commons authors and titles
  (`reel_samples/SOURCES.txt`).
- **The final video:** the room pass's frames with the panel pass's sound, 1080×1920, 24 fps, AAC, as now.

## Camera and framing

Static and front on, with a perspective lens so the room has depth. It frames the hologram, her spot, the clear
floor and the edges of the desk and bed. She stands bottom right, about a metre in front of and to the right of the
hologram, turned 135° toward it. Her standing height is about half the frame's height, measured; Ethan sets the
exact framing from a still.

## Build order

Each step ends with something Ethan approves before the next:

1. **The room:** a still of it empty.
2. **Her in it:** a still with her in her spot, the camera, and the hologram showing a still panel.
3. **The two passes:** a few seconds of the feed playing on the hologram, with the interface and sound. Render time
   per frame is measured here and reported before any long render.
4. **The first room reel, `scroll_room`:** about 15 seconds, three feed videos and two swipes, with point, jump, run
   and body language written fresh. A half-size preview for Ethan's review, then the full size.
5. **After his approval,** its new moves go into `reels/moves.py`.

## Checks

Measured, not eyeballed:

- **Feet:** a foot on the floor does not slide (it may lift, for a jump or a step).
- **Floor:** she stays on clear floor, never inside the bed, desk, chair or shelves.
- **In frame:** her head top, hands and feet project inside the picture every frame, except in a run's stretch
  `reel.json` marks as leaving the frame.
- **Size:** in her spot, her standing height is within the range set from the approved still.
- **Swipe in step with the feed:** through each swipe's scroll window her swiping hand moves toward the panel and
  upward, and is at its highest within 3 frames of the window's end.
- **Output:** the panel video and the final video have the edit list's length, size and frame rate, and sound.
- **Left to Ethan's review:** an arm or hand through her body or hair, and whether the motion reads well.

## What stays

The full-frame layout (`scroll_test`, `run_scroll.sh`) keeps working as the previous proof of concept, as
`run_reel.sh` did before it; it is no longer the default.

## Out of scope (this stage)

Camera moves, other formats (where she can face the front), the room for anything beyond this camera, and real
Instagram content and its rights.
