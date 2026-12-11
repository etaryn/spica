# Orbit O2: live motion, her moving on a blank screen and on the desktop

Design doc, 2026-12-11. Status: settled with Ethan (2026-12-11); M1 built and passed Ethan's gate (2026-12-11); M2a built and passed Ethan's gate (2026-12-11); M2b built and passed Ethan's gate (2026-12-11: "the basics work for now"). Next: more physics and dynamic movement.

## Intent

Ethan, 2026-12-10: "now that the model is done, i want spica to actually be able to move around. before reel
formats, can i make her move arbitrarily on my desktop or on a blank screen."

His answers (2026-12-10/11):
- **Where:** a blank screen first, then the same page in a transparent desktop window.
- **Who decides:** she wanders on her own, and he can steer her (click a spot, press keys).
- **Motion:** smooth movement first. It runs **live in the player**, not baked in Blender. Imported VRM motion
  libraries (VRMA) get tested later, and her moves may be based on them if needed.

This comes before the reel formats. Reels gain from it (a recorded wander is a reel shot), but nothing here is a
reel.

## Where things stand (verified)

- **Her motion lives only in Blender.** Her four clips (`idle`, `walk`, `look_up`, `sit_edge`) are Python functions
  from a frame to bone turns (`assets/model_v2/build/clips.py:79-200`), keyed into `spica-v2-clips.blend`.
  Hair, ponytail and bust swing is simulated and baked in Blender (`build/spring.py`: chains `J_Sec_Pony1`, the
  bust, and 8 bob sectors `J_Sec_Bob%d`, which `clips.py` adds; they are not in `spica-v2.blend`).
- **The player had no body motion** (before M1). `o2/player/main.js` loaded `spica.vrm`, set her arms-down pose once
  from `pose.json` and ran only her face (`face.js`) through `window.step(dt)`, with no `requestAnimationFrame` loop:
  `record.js` drives it at a fixed 1/30 s. M1 adds the live loop below; recording is unchanged.
- **The VRM has no spring bones.** `o2/export/export_vrm.py` writes the humanoid, expressions and licence, and
  nothing for springs (it adds the bob's 8 swing bones, so the player can swing them). In the player her hair would hang rigid, so the player swings it itself (below).
- **Sitting needs Blender-made shapes.** `clips.py` adds seat shape keys (`add_seat_shapes`) so the parka sits right
  over a seat. The export doesn't carry them.
- **The libraries do what this needs** (checked in their docs 2026-12-11): three-vrm runs VRM spring bones every
  frame in `vrm.update(dt)`. `@pixiv/three-vrm-animation` loads `.vrma` files into an `AnimationMixer` clip, which is
  the later library seam. Electron makes a transparent, frameless, always-on-top window and passes clicks through
  with `setIgnoreMouseEvents(true, { forward: true })` (on Windows, forwarding pauses while an elevated window such
  as Task Manager has focus).
- **Licence:** her VRM in the bought parka is for videos only, and nothing made from it may be distributed
  (`o2-parka.md`). The desktop app runs on Ethan's machine, loading the git-ignored model. It is never packaged
  or shared.

## Assumptions

| Assumption | Status | If wrong |
|---|---|---|
| VRM's springs (three-vrm) can give her Blender swing | wrong, measured 2026-12-11: VRM springs have no cone or carry, so live her ponytail bones swung up to 124 degrees (her Blender cone is 8), and 16 times the stiffness still left 51 | her Blender solver (`spring.py`) ported to the player, `springs.js`; the VRM has no springs |
| The bob's 8 swing bones can be added at export time, reusing `clips.add_bob_bones` | verified: the export adds them and `check_vrm.py` finds every chain | — |
| Her look (brow pass, lining, composer) draws a full-HD window at 60 fps on this PC | verified 2026-12-11: about 89 fps in a 1920x1080 Chrome window, 99% of frames within 16.7 ms, worst 20.9 ms, 3.8 ms of script a frame | — |
| Electron is a new download | verified: Ethan approved and installed 45.7.0 (2026-12-11), a 1.2 MB package that fetches its 151 MB app on first run (358 MB unpacked, git-ignored) | — |
| A port of the clip functions to JS matches Blender's turns within 0.5 degrees | assumed; proved by a fixture test | fix the axis mapping until it does |

## Design

### The shape of it

```
wander.js   (what she does next: her own choices, or Ethan's click or key)
   -> body.js   (how her body moves: moves, gait, blends, turns; bone turns every frame)
   -> main.js   (applies the turns over her arms-down pose, vrm.update(dt) runs her face, springs.js swings her hair and bust)
   -> a live loop (requestAnimationFrame, real time)  or  record.js (fixed steps, unchanged)
```

`body.js` and `wander.js` are plain modules with no three.js scene, like `face.js`. They take time and return
numbers, so `node --test` covers them, and `record.js` drives the same code, which makes recorded wandering
repeatable (seeded).

### M1: the blank screen

1. **A live mode.** `?live` on the player: the canvas fills the window and resizes with it, and a
   `requestAnimationFrame` loop moves her by real time, each frame's time capped at `live.maxDt` (1/20 s) so a
   stalled tab doesn't jump.
   Fixed-step recording keeps working as it does now.
2. **Her stage.** One fixed camera, full body. A floor line sits near the bottom of the window, and she stands
   under half the window tall (the `stage` view in `views.json` shows 3.45 m top to bottom). The view is
   orthographic, so a click's x on screen is her floor's x. She walks left and right along the floor, turning
   to face where she goes and turning back toward the screen when she stops. Walking into and out of the screen is
   out of M1 (below). Background: a plain colour, chosen by the page as now.
3. **Moves, ported.** `body.js` holds `idle`, `walk` and `look_up` as functions of phase, ported from `clips.py` with
   the same numbers. Their timings and gait tables are in `o2/player/body.config.json`; each clip's pose amplitudes
   stay in `body.js` line for line as in `clips.py`, so a clip is changed in `clips.py`, ported and proved again. A **fixture test** proves the port: a
   Blender script writes each clip's bone turns at sampled frames to `body.fixture.json`, and `body.test.js` checks
   the JS within 0.5 degrees. This is the pattern `beats.fixture.json` already uses.
4. **Smooth, live.** Each of these follows a standard technique, and none is invented:
   - **Every changing quantity follows a critically damped spring** (her pace, how much walk and look are in her
     pose, her facing, her head's lead), its pull capped (`live.springs`). A change of move starts from wherever she
     is, never from rest, and nothing jumps in value or speed. Limits bend (a soft tanh limit on her head's lead)
     rather than stop.
   - **Distance matching:** her walk's phase is played by how far her planted foot has gone, not by time
     (`live.matchDistance`). Her clip carries her body unevenly through a step: played evenly in time, her body
     surged from 0.44 to 1.72 m/s every step. Played by distance it moves at an even 0.82 m/s.
   - **Planted feet:** her foot contacts are marked on the walk's phase (left heel strike at 0, right at 0.5). The
     foot that last struck is pinned and she moves over it, the switching frame split at the strike, so it never
     slides while she steps.
   - **Stride warping to arrive:** sent to a spot, she plans the fewest steps that reach it at a full stride and
     shortens them all alike, fitted on her own legs. After each heel strike she stops at that mid-stance if that's
     nearest; otherwise she takes one more fitted step. Her stride also shortens, eased, as she slows.
   - **Starts and stops at mid-stance:** a walk sets off from the foot she stands on. Asked to stop, she brakes her
     step evenly into the next mid-stance she can reach gently (`live.stopDecel`), so her arms and legs come to rest
     rather than halt.
   - **Turns:** she turns about her own centre once her step is done (stepping turns come later), and her head
     leads her body into the turn.
   - **Live springs**: her ponytail, bob and bust swing in `springs.js`, her Blender solver (`spring.py`) ported
     one for one: pull back toward where each bone hangs, its own inertia, bone length, a cone round its rest, a
     chain's first bone left behind and the rest carried, hang, and the ponytail kept out of her torso outline.
     It steps exactly as Blender does, once per frame of her clips (24 a second), whatever the page's frame
     rate. Between steps each bone is shown part way from its last step to the next (a fixed time step,
     interpolated), so her swing is one step (42 ms) late and never jumps. Each bone's turn is kept relative to
     where its parent carries it, so her hair stays on her head between steps. It runs in a space that follows
     her place on the floor but not her facing, since her Blender springs were set as she walked on the spot:
     her steps, bob and turns swing them and her travel doesn't. Two things of Blender's are left out: the
     clearance from her meshes (it needs them in Blender, and over her walk it moves no bone at all) and the
     torso drop for sitting (no sitting live yet).
   - **A breathing and sway layer always on**, under every move, so she never freezes between moves.
5. **She wanders.** `wander.js` picks her next move from weights and durations in config, using a seeded random
   source: stand a while, look somewhere, walk to a new spot on the floor, sometimes look up. She doesn't walk off
   the screen; she turns back at the edges.
6. **Ethan steers.** A click on the floor makes her walk there and face him. Keys: arrows walk her left or right
   while held, `L` look up, `Space` stop. Each one takes over from what she was doing through the same
   cross-fade, then she goes back to wandering.

**M1 gate:** Ethan watches her wander and steers her for a minute in a window on his screen. She has to look
smooth, the way she does in his judgement, not just by the numbers below.

### M2: the desktop

Ethan's answers (2026-12-11): she stands about a quarter of the screen tall; on the desktop he steers her by clicking
her and then using the keys; her sitting moves are made live, not in Blender (and from now on her whole motion
pipeline moves to the live player, see below); held, she dangles and lands softly. M2 is built in two parts.

**M2a: she lives on the desktop.**
1. **A small Electron app** in `o2/desktop/` (`npm run desktop`): a transparent, frameless window, always on top of
   other windows but under the taskbar, spanning the primary screen's work area from side to side, as tall as a
   strip above the taskbar (`desktop.strip` of the screen's height). It serves and loads the same player in live mode
   (`?live&desktop`), drawn at the screen's own pixel density with no background. A tray icon quits it. It follows the
   screen when its size, scaling or taskbar changes.
2. **Her floor is the taskbar's top edge**: the window's bottom. She stands `desktop.tall` (0.25) of the screen's
   height and walks the strip's width, turning back at its ends.
3. **Clicks pass through** to the desktop except over her. Over her is where the picture under the pointer is
   drawn: the page reads that one pixel's alpha from the frame it drew, so it is exactly her outline, hair and
   swing included. It reads without waiting for the GPU (the pixel is copied behind a fence and collected a frame
   later): a plain read stalled frames by 25 to 50 ms. The window lets clicks through (`setIgnoreMouseEvents(true, { forward: true })`, which still sends
   the page the pointer's moves) and takes them while the pointer is on her.
4. **Steering:** a click on her gives her window the keys; arrows, `L` and `Space` then work as in M1. A click on her
   doesn't walk her. When her window loses the keys, any arrow still held is let go.

**M2a gate:** she lives on his desktop while he works, for a few minutes, without getting in the way.

**M2b: she sits and is picked up.** Ethan, 2026-12-11: her window covers the whole screen, always (measured: about
128 fps, 99% of frames within 16.7 ms, against about 150 for the strip).
1. **Her window is the whole primary screen**, above the taskbar (`"pop-up-menu"`), one pixel short at the top so
   Windows doesn't take it for a full-screen app. Her floor is still the taskbar's top edge, now a line inside the
   window (`stage.js` takes where it is). Clicks still pass through everywhere but on her.
2. **She sits** on the taskbar's top edge with her legs over the taskbar: she crouches, then lowers herself onto the
   edge into her ported `sit_edge` pose, her whole body dropped by her seat height so her seat is on the edge; she
   stands up the same way back. Both are new live moves in `body.js`, every change on critically damped springs as
   in M1. Asked to walk or look while sitting, she stands up first. She sits on her own sometimes (a wander choice),
   and `S` sits her or stands her up. The parka's seat shape (`sit_seat`, Blender-made, as in her clips) comes in her
   export as a morph target, driven by how far she is seated.
3. **Picked up:** Ethan drags her by the body (a press on her that moves past a few pixels; a press that doesn't is
   the M2a click). Wherever he grabs, she is held at her chest. Held, she dangles: her body swings under the grab as
   a damped pendulum driven by how the pointer moves, her legs and arms follow it late, and her face is surprised.
   Dropped, she falls under gravity, keeping the pointer's sideways speed, rights herself as she falls, lands on the
   taskbar's edge with her knees giving (an impulse on her crouch's spring) and carries on. Her window keeps the
   pointer while she is held.

As built: her seat height is measured from her Blender sitting pose (`o2/export/seat_height.py`: her shorts' lowest
point under her seat, 0.445 m; her parka's hem drapes 3 cm lower, over the edge). She crouches only once her walk has
settled, her legs solved again for the crouch so her feet stay planted. Held, her chest follows the pointer itself;
only her swing's drive and the throw read a smoothed copy of it. Her swing's limit is soft. Falling, she straightens to
land; landing past her floor's ends, she walks back in. Her hair swings with her body's swing, not with being carried
(her springs' space follows her place). Sitting, her legs hang past the bottom of a screen with a 48 px taskbar: her
feet are cut off there (the gate judges it). Whether her window stays above the taskbar after the taskbar is clicked can't be
captured by the check (it sees only her page): the gate checks it.

### Her motion is live from now on

Ethan, 2026-12-11: "from now on i want to port the entire pipeline into live rendering instead of clips, tell me
when that becomes inefficient". New moves are made in `body.js`, which is now the source of her motion; her Blender
clips stay as they are until her reels move to the player (a change to the backend's reel seam, raised with him as its
own step). Her modelling (mesh, outfit, faces, baked look) stays in Blender. Where live would cost more than Blender
(cloth simulated against her meshes, sculpted shapes, offline-quality renders), say so when it comes up.

### Seam for the libraries later

A move in `body.js` is anything that returns bone turns for a time. A later move can be a `.vrma` clip played
through `@pixiv/three-vrm-animation`'s `AnimationMixer`, sampled into the same blend. Not built now: no VRMA
package, no downloads.

## Acceptance criteria

1. **Port matches Blender:** for `idle`, `walk`, `look_up` (and `sit_edge` in M2), every bone at every sampled frame is
   within 0.5 degrees of `clips.py`, and her hips are within 2 mm. Covered by `body.test.js` against
   `body.fixture.json`.
2. **No pops:** no bone's angular acceleration goes beyond 1.25 times the largest it reaches in her moves done one
   at a time (a walk to a spot with its turns, a look up and down, a walk one way let go, standing), stepped at
   1/60 s. A change of move, mid-stride or mid-blend, is never jerkier than her own moves. Covered by
   `body.test.js` (a scripted run of changes) and, once she wanders, by a seeded 60 s wander in `wander.test.js`.
3. **No foot slide, no surge:** while she steps, including speeding up and slowing down, her planted foot moves less
   than 1 cm along the floor, and walking steadily her body's speed varies by less than 2%. Covered by
   `body.test.js`.
4. **Springs as in Blender:** stepped once per frame of her clips, every swing bone is within 0.01 degrees of
   `spring.py` over her walk and her look up (`springs.test.js` against `springs.fixture.json`, the bake without
   mesh clearance), and at twice that frame rate each step still is. At an uneven 30 to 144 fps what she shows
   never turns faster than 1.25 times Blender's own fastest swing. Turned on the spot, no bone leaves its cone and
   each is back where it hangs 2 s after. Live, the page reports each kind's largest swing beside its cone.
5. **Steering:** sent to any floor x from -3 to 3 m, she stops within 3 cm of it (measured: within 0.4 cm). Sent
   1.2 m away, she is there facing the screen within the walk's own time plus 3.5 s: two quarter turns, setting off,
   slowing and her walk fading out (measured: 3.4 s over). Covered by `body.test.js`; a click doing the same, by
   `wander.test.js`.
6. **Speed:** the live page holds 60 fps at full HD on this PC, with frame times reported by the page. Measured
   once, and the number goes in the doc (measured 2026-12-11, a 1920x1080 window in Chrome over 20 s of wandering:
   about 89 fps, median frame 12.5 ms, 99% within 16.7 ms, worst 20.9 ms, 3.8 ms of script a frame).
7. **M2a:** her standing height on screen is `desktop.tall` of the screen's height within 2 px, her soles meet the
   window's bottom within 1 px (`stage.test.js`). The pointer counts as on her exactly where her picture's alpha
   passes `desktop.hitAlpha`: the desktop check finds her at her hips and not at the window's corner
   (`npm run desktop -- --check`). The desktop window holds 60 fps on the primary screen at its own pixel density
   (the same check, measured once, number here). A click off her reaching the window beneath is checked by hand at
   the gate. Measured 2026-12-11 on the primary screen (1707x1067 at 150%, a 1708x406 strip): she is 265 px tall
   for a 266.75 px target, her soles on the strip's bottom row; on her at her hips and off her at the corner, both read
   at once and through the live check; 148 fps with a pixel read every frame, 99% of frames within 16.6 ms, worst
   16.8 ms.
8. **M2b:**
   - Sent to sit from standing, she is seated (seat weight 0.99 or more, her root within 1 cm of her seat height
     below the floor) within `sit.settle` seconds; told to stand, she is back on her feet, both soles on the floor.
   - Sent to a spot while sitting, she stands up and walks there, stopping within 3 cm.
   - Sitting down and standing up, also mid-walk and mid-look, are never jerkier than her own moves (sitting down and
     standing up done alone join her own moves' limits).
   - Held and dragged to and fro, her chest is within 2 cm of the grab once its offset has settled, and her swing
     never passes `held.maxRoll`.
   - Dropped from 3 m, she lands and stands still facing the screen within her fall's own time plus 2 s, on her floor.
   Covered by `body.test.js` and `wander.test.js`. The desktop check: `S` seats her with her hips below the floor
   line; a drag by synthetic pointer moves her and she lands at the new place. Measured 2026-12-11 on the primary screen
   (a 1708x1066 window at 150%): `S` seats her and stands her up, a real drag (Electron input events) carried 300 px
   held her and she landed 319 px along on her floor; 155 fps with a pixel read every frame, 99% of frames within
   12.6 ms, worst 33.2 ms.

## Premortem

It's two weeks on and this failed. Why?
1. **The port drifts from her Blender motion** (axes, the arms-down pose underneath, the hips' offset), so the walk
   looks wrong and nobody can say why. *Mitigation:* the fixture test, which is criterion 1, comes before any
   blending.
2. **Transitions pop or feet slide**, which is exactly what Ethan asked not to happen. *Mitigation:* stride matching,
   blends from her current pose, and criteria 2 and 3 as tests, not eyeballing.
3. **Her hair flails or clips through her** because live springs don't behave as her Blender ones. It happened:
   VRM's springs swung her ponytail far past its cone. *Mitigation:* her Blender solver ported and tested against
   its own bake, frame for frame.
4. Her look is too heavy to draw at 60 fps full screen. *Mitigation:* measured in M1 (it isn't: about 89 fps), with
   a smaller canvas cropped round her as the fix if M2's transparent window costs more.
5. The arms-down corrective doesn't hold when her arms swing, and the parka creases at the shoulder. Her swing is
   small (15 degrees), so this is checked on a still mid-swing.
6. Wandering looks random rather than like her. *Mitigation:* weights and durations sit in config so they can be
   tuned with Ethan at the gate, the way tuning has worked before.
7. On Windows, click-through stops while Task Manager or an installer has focus. This is known, and it's a
   limitation, not a bug.

The top three (1, 2, 3) have their mitigations in the design.

## Scope and leak check

This is Orbit only: `o2/` and the export. No backend code, no user data and no model calls are touched. Nothing
reaches core or any user, so the leak canary is unaffected. The `pnpm` checks still run at close, to show nothing
moved.

## Checks and runs

`npm test` in `o2/` (the body, springs, wander, stage and face tests, and the server's); `npm run desktop -- --check`
in `o2/` (the desktop window: her place, size, hit test, also after a GPU reset, frame rate, sitting and standing
with `S`, and a drag and drop; saves `o2/renders/desktop.png` and `desktop-seated.png`); `sh o2/export/run.sh` (export and its checks); and Blender runs for the fixtures
(`body_fixture.py`, `spring_fixture.py`, and `seat_height.py` for her seat height). No paid runs. Ethan judges at each gate by watching her live.

## Out of scope

- **Walking into and out of the screen** (depth): later, if the left and right walk works.
- **Sitting on window tops** (needs other windows' positions from Windows): after M2.
- **VRMA library moves**: the seam is above. Testing them later needs his OK on downloads and licences.
- **Parka hem swing** (its 22 hem chains): still a later phase, per `o2-model-open.md`.
- **Her talking or reacting to anything on screen**: the backend isn't wired to this.
