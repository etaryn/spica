# Orbit O2: plan, Kyndred's setup and format first

> **Since 2026-12-07 there is one repo:** orbit's files live on `main` beside the backend, which reads
> `assets/model_v2/clips.json` and the renderer in place. Wording below about separate branches or
> copying by hand is from before then.

How O2 rebuilds her reels from scratch on the setup and format that work for Kyndred, keeping only
her model. Findings behind it: `o2-rigging-research.md`.
Nov 30, 2026. Status: plan, nothing built.

## Ethan's direction (Nov 30, 2026)

- Start from scratch, **except the model**. O1's reel code, clips, scroll reel and `reel.json`
  format are not carried over.
- Use the **established working setup and format** first, then adapt from there. Earlier choices
  (full body most of the time, the feed filling the frame, no room) are paused until we adapt.
- He suspects the framing is part of why O1 looks static. Measured below: it is.

## What we are copying

### The format (measured on their frames)

| | Kyndred | O1 scroll reel |
|---|---|---|
| Frame | 1080x1920, 30 fps | 1080x1920, 24 fps |
| Shot | chest up or closer, one fixed camera | full body, she is half the frame's height |
| Her head's height in frame | about 31% (Maya hero) to 55% (Rin close-up) | about 8% |
| Background | a blurred painted room: lamp, window, city lights | the feed, sharp, full frame |
| Sound | her own voice, talking | the feed's sound only |
| What moves | face, eyes, mouth, head, a little body | the whole body, travelling |

Her face is 4 to 7 times bigger in their frame. A blink, a glance or a smile is a few pixels in
ours and a clear event in theirs. On a phone, the face is the reel. That is the framing problem.

### The setup

- The model as **VRM 1.0** (humanoid skeleton, expressions, look-at; no spring bones: the player swings her bones with her own Blender solver ported (`o2/player/springs.js`), not VRM spring bones, which swung her ponytail far past its cone (DECISIONS 2026-12-11)).
- Run in **three.js with `@pixiv/three-vrm`**, MToon shading, a soft rim, bloom.
- Motion in **layers that run every frame**: idle (breath, sway), blinks, eye movement, look-at,
  expressions on cues, lip sync from her voice, gestures blended with cross-fades.
- Video = a **recording of the running character**. Ours is recorded frame by frame in headless
  Chrome at a fixed step, so every run is the same and nothing drops.

### What their reels are

Short clips of the character talking: a hot take, a rant, a reaction, a reply to someone. Her voice
carries it, with captions. One shot, no edits, her looking at the viewer most of the time and away
when thinking.

## What O2 builds

All new code in `o2/` at the repo root, its own `package.json` (three, @pixiv/three-vrm,
puppeteer). Model files stay git-ignored. Blender is used only to export the model.

```
line.json  (what she says, with cues)
   -> voice:  audio .wav + word timings
   -> performance: per frame, mouth shapes, expressions, gestures, gaze, blinks, idle
   -> player: three.js page renders each frame in headless Chrome
   -> ffmpeg: frames + voice + captions -> reel.mp4
```

`line.json`, the one input per reel:

```json
{
  "room": "rooms/bedroom-night.png",
  "lines": [
    { "text": "okay, people who walk slowly in the middle of the pavement?", "face": "annoyed" },
    { "text": "the worst.", "face": "deadpan", "gesture": "shrug" }
  ]
}
```

## Stages

Each stage ends with something Ethan judges as a render or a video. Nothing in a later stage starts
before the gate before it passes.

### Stage 0: her model as VRM (one session)
- Install the VRM add-on for Blender; check it supports 5.2 (else export from 4.5 LTS).
- Export `spica-v2.blend` with her arms-down pose to `o2/model/spica.vrm` (git-ignored).
- Map her VRoid-named bones to VRM's humanoid set; a check asserts every required bone.
- Expressions: VRM presets (blink, blink L/R, look up/down/left/right, `aa ih ou ee oh`, happy,
  angry, sad, relaxed, surprised) from her `Fcl_` keys; the 32 as custom expressions.
- Swing for ponytail, bob and bust: her Blender solver ported to the player (`springs.js`, 2026-12-11).
- Brows over the fringe and her layered eyes by `renderOrder`; hoodie arm shapes as morphs set
  from the arm angle in JS.
- **Gate:** a still of her in the player, chest-up, next to her current Blender render. Ethan
  approves the MToon look, or we tune the material before anything else.

**Stage 0 status (Nov 30, 2026): built, waiting for Ethan's gate.** `sh o2/export/run.sh` exports, checks
(`check_vrm.py`) and writes `o2/renders/<view>_vs.png`, the player left and Blender right. A still takes about 7 s in the
player against about 8 s in Blender for one frame, most of it page load; frames after the first are milliseconds.
How it differs from the plan above:
- **Not MToon's look, her own.** Every procedural material is baked to lit, shadow and lining textures; MToon only switches
  between them, with Blender's light cut measured exactly (`DECISIONS.md`). So her look carries over unchanged rather than
  being re-tuned.
- Her swing, look-at and the arms-down pose live in the player, not the VRM (tunable without re-exporting).
- Three export faults found by measuring and fixed: shape keys through subdivision, more than 4 bone weights, and Blender
  bending the cage before subdividing (an arms-down corrective, up to 2.5 cm on the hoodie).
- Left for later stages: the 32 expressions (their drawn mouths and tears are textures and objects Blender swaps), the binary
  star's spin, tears, the sculpted mouth. The hoodie shows less of Blender's mottled crease shading (a known O1 flaw).

### Stage 1: the player and the alive idle
- `o2/player/`: a page that loads her, a room image as a blurred backdrop (depth of field), the
  camera chest-up with a very slow drift.
- `o2/record.js`: Puppeteer steps time at exactly 1/30 s, captures each frame, pipes to ffmpeg.
- Idle layer: breathing; smooth noise (several frequencies that never line up) on hips, spine,
  neck, head; blinks every 2 to 6 s, sometimes double; eye saccades; looks at the camera, glances
  away now and then with eyes first, head about 4 frames later; relaxed fingers.
- **Gate:** 10 seconds of her just being there, silent. If this does not look alive, nothing on
  top will fix it.

### Stage 2: voice and lip sync
- A voice step that turns each line into a `.wav` plus word timings. The rest of the pipeline only
  sees those two files, so the voice can change later without touching anything else.
- Lip sync: word timings turned into VRM's five mouth shapes, smoothed and scaled by loudness;
  head nods on stressed words.
- **Gate:** one spoken line, chest-up. Mouth matches the sound.

### Stage 3: performance from cues
- `face` on a line cross-fades her expression over 6 to 10 frames.
- A small gesture library, written once by Claude as clips with the rules O1 lacked: overlap
  (each joint down a limb trails its parent by 2 to 6 frames), uneven ease in and out,
  anticipation, overshoot and settle. First set: nod, shake, shrug, hand to chest, lean in, wave,
  laugh, thinking (look up and away). Gestures blend over the idle, never replace it.
- **Gate:** a 3-line reel using every cue type.

### Stage 4: the first real reel, a copy
- Captions burned in, word by word in time with her voice, large, centred low.
- Pick one Kyndred reel and copy its structure shot for shot: length, hook in the first second,
  where she looks, when she gestures. Our model, our words.
- **Gate:** Ethan watches the two side by side on a phone.

### Stage 5: adapt (Ethan decides what)
Only after stage 4 passes. Candidates from his earlier vision: her backdrops become the internet
instead of a room; the feed behind her as something she reacts to; wider shots for some reels;
full-body moves and trend dances (captured or video-to-motion motion on the same skeleton); her
own Vocaloid-tuned voice; reels made by `main`'s engine.

## What O1 work is dropped or parked

- Dropped for O2: `reel.py`, `reel_review.py`, `clips.py` clips, the scroll reel and its
  `reel.json`, `brow_over`'s two-pass render. They stay in git history and on disk.
- Kept: everything that builds her model (`run.sh`, palette, expressions) and its checks.
- `main`'s reel engine (`o1-reels-main`) talks to O1's `clips.json`. It is not touched now; the seam
  is redone once O2's format settles.

## Open for Ethan

1. **Her voice for now.** Lip sync and the whole format need one. Options: a hosted text-to-speech
   (ElevenLabs, which Kyndred uses, gives word timings directly), or a free local one as a
   stand-in until her Vocaloid voice. Any choice works with the plan; it changes cost and how
   she sounds.
2. **Who writes her lines** for the first reels: Ethan, or Claude drafts and Ethan edits.
3. **Two or three `@lilavtube` reels** to copy in stage 4 (Instagram was not readable from here).
4. **Rooms:** painted backdrops like theirs need images. Draw or generate them, or use free
   licensed photos blurred heavily for now.

## Risks

- The VRM add-on may lag Blender 5.2: export from 4.5 LTS if so.
- The Expression Pack's licence forbids redistribution: the VRM stays private to the player.
- The VRoid sample re-export (modification and commercial use) is still needed before she is public.
- Headless Chrome needs a GPU-backed WebGL on this machine; check first thing in stage 1.
