# Orbit O2: what stays open on her model

Wrap-up, 2026-12-10. Her model work (outfit 2026-12-09, face and Rin's faces 2026-12-10) is closed, and work moves on
to the reel formats. Nothing below blocks a reel. Each item needs Ethan's yes before it is built.

## Waiting on Ethan

- **Her 16 named faces are empty** (`face_recipes.NAMED`). Rin's page showed none of them, and Ethan would rather have an
  empty face than an unfitting one. An empty face is skipped everywhere it is asked for, so a reel plays her emotion
  instead. To fill one in, write its recipe; no seam changes. Kyndred's models are closed (their terms forbid
  extracting them). A free MMD or VRChat model with the same standard names (なごみ, はぅ, キラキラ, ぐるぐる, ジト目,
  きょとん, ドヤ, ぶー) could serve as a reference; downloading one needs Ethan's OK.
- **Her voice** (`o2-plan.md`, open question 1). Real lip sync from audio waits for it; until then the player's
  visemes run from text.
- **Skin tone against Rin's.** Rin's skin is darker and greyer with soft shading; hers is near-white peach. This was
  explained to Ethan, not changed.

## Small and known

- `check_clips.py -- state` (run by hand, no runner calls it) still expects a sideways glance on neutral, which Rin's
  faces don't have. It should check her emotions instead.
- The deferred minors from the Rin faces close: an emotion change
  doesn't end a reaction still showing; a shot's own timelines aren't validated in `validate()`; old `face` fields get
  a "missing" error before "unknown field"; `record.js` ignores an old `face` cue; `?emotion=` with no intensity is 1
  in the player; `run_rig_check.sh` hides the SYMBOLS pass line; the iris is picked differently in the player and in
  Blender; two settings hold the 0.8 intensity (`posts.reel.intensity` and the player's `face.config.json`).
- The backend always writes intensity 0.8; choosing it from the find's strength is backlogged.

## Later phases

- **Outlines** (`o2-polish.md` item 3): about half the width, tinted toward each surface, none down the neck. Not yet
  built. Items 1, 2 and 4 there are done; 5 and 6 (hoodie, lip crease) are gone with the parka and the new mouth.
- **Parka physics:** hem swing on its 22 hem chains (`o2-parka.md`); clothes work waits for a later phase.
- **Head tilt per emotion and gesture beat offsets** come with gestures.
- **Before she is public:** the VRoid sample re-export (modification and commercial use) is still needed
  (`o2-plan.md` risks). Her VRM in the bought parka stays private to the videos.
