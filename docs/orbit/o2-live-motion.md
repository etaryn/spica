# Orbit O2: live motion, her moving on a blank screen and on the desktop

Design doc, 2026-12-11. Status: settled with Ethan (2026-12-11); M1 built (2026-12-11), waiting on Ethan's gate; M2 next.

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
| Electron is a new download (about 100 MB, from npm) | known; asked before installing in M2 | — |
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

1. **A small Electron app** in `o2/desktop/`: a transparent, frameless, always-on-top window covering the primary
   screen's work area, loading the same player in live mode with a transparent background. A tray icon quits it.
2. **Clicks pass through** to the desktop except over her. The page tests the pointer against her (a raycast to
   her meshes) and turns `setIgnoreMouseEvents` off while the pointer is on her, so she can be clicked or dragged
   and everything else works as normal.
3. **Her floor is the taskbar's top edge.** She walks along it.
4. **She sits.** `sit_edge` is ported (fixture-tested, as above) and its seat shapes are exported, so she can sit on
   the bottom edge of the screen with her legs over the taskbar. Ethan can drag her by the body and drop her, and she
   lands and carries on.
5. If M1's measurement asked for it: the window shrinks to a box round her and moves with her, instead of covering
   the screen.

**M2 gate:** she lives on his desktop while he works, for a few minutes, without getting in the way.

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
7. **M2:** a click anywhere off her reaches the window beneath, and a click on her does not. Checked by hand at
   the gate.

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

`npm test` in `o2/` (the body, springs, wander and face tests), `sh o2/export/run.sh` (export and its checks),
and Blender runs for the fixtures (`body_fixture.py`, `spring_fixture.py`). No paid runs. Ethan judges at each gate by watching her live.

## Out of scope

- **Walking into and out of the screen** (depth): later, if the left and right walk works.
- **Sitting on window tops** (needs other windows' positions from Windows): after M2.
- **VRMA library moves**: the seam is above. Testing them later needs his OK on downloads and licences.
- **Parka hem swing** (its 22 hem chains): still a later phase, per `o2-model-open.md`.
- **Her talking or reacting to anything on screen**: the backend isn't wired to this.
