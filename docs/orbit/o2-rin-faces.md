# Orbit O2: her faces and mouth, the way Rin does them

Design doc, 2026-12-10. Status: built 2026-12-10 on branch `orbit-rin-faces` (gate M, E, N, P, R; gates M, F and A
passed with Ethan). The named faces are deliberately empty (see Built).

## Built (2026-12-10)

- **M, the mouth:** Rin-like closed line, fitted vowels and closed shapes (`face_recipes.VISEMES`, `MOUTHS`,
  `mouth_paint.py`, `skin_paint.py`).
- **E, emotions:** her nine, Rin's (`face_recipes.EMOTIONS`), shown at an intensity over neutral
  (`face_expr2.use(name, intensity)`, `mix(weights)`). Happy and relaxed are softened to Rin's two captures; the other
  six are drawn from their meaning (Ethan: keep them, the reels need them).
- **N, named faces:** all sixteen names kept, **every recipe empty** (`NAMED = {name: None}`). Ethan: "rather an empty
  expression than an unfitting one"; Rin's page showed none of them, and he revisits them later. An empty face is
  **skipped** everywhere it is asked for (a beat, a reaction, a reel accent): she stays on her emotion. Drawing one in
  switches it on with no seam change. Their eye symbols are built: `> <` (hau, on her shut lash line, ray cast over her
  closed lids), sparkles (kirakira) and swirls (guruguru) on one eye patch (`symbol_draw.py`, `face_symbols.py`); her
  tears and paleness are gone.
- **P, the player:** Rin's beat rule shared by the player and the reels (`o2/player/beats.js`, `build/face_beats.py`,
  one fixture `o2/player/beats.fixture.json`), the alive layer (`o2/player/face.js`: emotion at an intensity, beats,
  reactions, accents, Kyndred's viseme table, her lips alone while she talks), the export (`face.json` with `emotions`,
  `named`, `empty`, every symbol mesh) and the recorder's cues (`emotion`, `react`, `accent`, `speak`).
- **R, reels:** a shot names `emotion` and `intensity` (the manifest lists `emotions` and `named`); a scroll reel's
  timelines are `emotions` and `accents`; `reel.py` renders her face frame by frame from `face_beats.frame_weights`, fading as
  the player does within a shot and opening each shot on its own face (Ethan, 2026-12-10: a fade carried over a cut
  read as a glitch; the reels spec's "a cut is where her face changes"). The backend writes an emotion at `posts.reel.intensity` (0.8) from `drift`'s `emotions.warm` / `emotions.low`.
- **Rulings:** no `_s` expression, because symbols ride in face.json; reactions have no valence check yet, because
  nothing sends reactions; beats scale with the emotion's intensity (a beat at 0.8 is 0.8 over neutral), accents
  are always full. **Backlog:** intensity from the find's strength.
- **Rendered 2026-12-10:** the clip library rebuilds on the parka (the sit_edge seat shape pushes the parka out over
  the shorts and stockings), and the proof-of-concept reel, the scroll_test preview and the sprites render and pass
  their checks.

## Intent

Ethan (2026-12-10): "change the mouth to be more natural and more like rin. i also want to copy how rin does
expressions, instead of my old expression sheet."

His choices (2026-12-10):
- Rin's 8 emotions **replace the 32**. The 32 names and their recipes go, and the backend's face lists switch.
- The mouth matches Rin in **both the closed line and the open shapes**.
- **Both of Rin's layers:** emotions with an intensity, plus named faces that cycle as beats and pop in on
  reactions.
- **Tears are dropped.** Rin has none. Teary, weeping and cry go, with their water and streams.

## How Rin does expressions (read 2026-12-10)

Source: the public player code getkyndred.com/meet ships to the browser. Rin's own pack (her model, her face
recipes, her clips) is encrypted and was not opened, so her exact weights are not known. Her faces are copied by
look, from captures, never from her data.

- **Mood: one of 8 emotions at an intensity.** The emotions are happy, sad, angry, relaxed, surprised, excited,
  concerned and flustered, plus neutral. The language model picks one per line with an intensity from 0 to 1
  (0.8 when none is given). Every weight of the emotion's face is multiplied by the intensity.
- **An emotion's base face is `upper` + `mouth`,** from the model's `face.json`. It fades in with
  `1 - exp(-dt / (0.5 * blend))`; blend is 0.4 s. When the model has a face profile, the emotion's mouth half
  drops to **0** while she talks (not 0.35, which is only for models without one). Her lip shapes play alone.
- **Beats: named faces cycle within an emotion.** When an emotion is set, its pool gives the next face, round
  robin. That face holds **2.4 s** with a **0.1 s** blend, then she returns to the emotion's base face. Setting
  the same emotion again changes nothing. Rin's pools:
  - happy: Smile_1, Zito joy
  - excited: Kirakira, Smile_3
  - surprised: Suprised_1, Kyoton
  - flustered: Cheeks, Shy_3
  - relaxed: Nagomi_1, Nagomi_2
  - angry: Boo
  - sad, concerned: none, so the base face only.
- **Reactions pop a named face** as an accent. It holds for the sound's length + 0.6 s (at least 0.4 s), and is
  skipped when it fights the mood (valence check). Rin's map:
  - laugh → Hau_joy; giggle → Smile_3; chuckle and snort → Zito joy
  - delight → Kirakira; smug → Doya_1; shy → Cheeks
  - curious and gasp → Kyoton; startle → Suprised_1; pout → Boo

  Extras on call: Guruguru_eye, Wink_2, Hau_sad.
- **A named face has three parts:** upper (eyes, brows, cheeks), symbols (shown on/off; one at 0.8 eye closure
  or more blocks blinks) and mouth. Kirakira takes its symbols from Kirakira_eye.
- **Lip sync:** the 15 visemes map onto the five vowels with these weights:
  - FF ih .4 aa .1; TH aa .35 oh .15; DD ih .6 aa .3; kk aa .55 ih .35; CH ih .6 ou .4
  - SS ih .8; nn ih .6 aa .25; RR ou .4 ih .3; aa aa 1; E ee 1
  - ih ih .9 aa .15; oh oh .9 aa .15; ou ou 1; sil and PP closed

  A pulse is damped by `1 - 0.7 * mouthOpenness` so it never fights her talking.
- Also per emotion, out of scope here: head tilt (happy .6, excited .45, relaxed .5, flustered .85,
  concerned .7, sad .55, surprised .25, angry -.2) and gesture beat offsets.

## Spec and settled lines

- §16a (post engine, reels): DECIDED, reels only; the manifest is a seam, so a manifest change runs the reel
  tests.
- Her look is the character brief (`docs/orbit/o1-character-brief.md`): flat colour, clean lines. The symbol
  eyes (> <, sparkle, swirl) follow it.
- Memory: referenced techniques only; show renders every time; Ethan picks from renders beside a reference,
  step by step.
- Ethan's tear direction (orbit-o1-v2-expressions) is **superseded** by his 2026-12-10 choice to drop tears.

## Assumptions

- **verified:** the face names reach the backend through:
  - `clips.json` "faces", built by `reel.py:36` from `face_expr2.NAMES`;
  - `reel-edit.ts:51` (a format's warm and low lists, picked by valence);
  - `reel-library.ts:71` (checks a format's faces against the manifest);
  - `formats/reels/drift.json`;
  - `reel.py:81`, which sets a face per shot or per frame (`faces`).
- **verified:** her current mouth keys (sculpted mouth, the VRoid `Fcl_MTH_*` vowels, ARKit mouth keys) can
  carry the vowels and the smile and pout (∧) shapes; no mix makes a cat (ω) mouth, which was dropped. Missing shapes are new keys, per the face slice's
  rule.
- **assumed, decided here:** Spica's named faces keep Rin's names, lowercased and snake-cased (`smile_1`,
  `zito_joy`, `kirakira`, `suprised_1` → `surprised_1`, `kyoton`, `cheeks`, `shy_3`, `nagomi_1`, `nagomi_2`,
  `boo`, `hau_joy`, `hau_sad`, `doya_1`, `guruguru`, `wink_2`, `smile_3`). That keeps the mapping to Rin
  readable.
- **assumed, for Ethan at the first gate:** Rin's 8 base faces and her named faces can be captured live at a
  usable size. The landing page plays her intro and tap reactions without signing in. Where a face can't be
  captured, Spica's version follows the standard meaning of its name, and Ethan sees two options for it.
- **assumed, decided here:** a reel shot names an **emotion and an intensity**. The engine picks the emotion
  from the format's warm or low list as now, with intensity 0.8, Rin's default. Beats run in the renderer from
  one schedule, the same in Blender and the player.

## Design

**M: the mouth (first, gated).**
- Capture Rin's closed mouth and her talking frames.
- Rework Spica's closed line against Rin: width, thickness, colour, corner weight and curve. Her line is
  `lip_line.py`/`skin_paint`, with numbers in palette and config.
- Rework the open vowels (a i u e o) and the smile and ∧ mouths against Rin's shape and inside colour.
- Ethan picks from side-by-side sheets, one step at a time.
- Captured 2026-12-10 (`renders/look/mouth/rin/`, git-ignored): the landing page's canvas at a 2400 px viewport,
  copied into an enlarged overlay and zoomed; a tap zooms her camera in and she talks.
  - Closed: dark maroon (#643A37) and thickest at the corners (5% of the line's width), thinning to 2% and fading
    to a faint rose (#B97B7C at 30%) in the middle; no highlight below. Spica's was a uniform 5%, orange-red, with
    dark dot ends and a highlight.
  - Open: no drawn lips or teeth; a dark maroon rim, thick along the top and thin along the bottom; inside dark
    at the top, coral pink lower, a lighter tongue, a soft pale line inside the lower rim. Flat top, round bottom.
- Built 2026-12-10: Ethan picked the tapered closed line (A) and the middle dark band; the inside is coloured by
  rest height (`mouth_paint.py`); the five vowels are key mixes fitted to Rin's outlines (`face_recipes.VISEMES`).
  Her closed mouths (`face_recipes.MOUTHS`): rest as it was, a smile on Rin's curve, a small ^ pout; no ω (no key mix
  makes one, and Rin's faces need none). Gate M is done.

**E: the 8 emotions.**
- `face_recipes.py` holds 9 bases (neutral + 8). Each base is upper + mouth + symbols, built from Spica's parts
  and matched by eye to Rin's capture.
- The 32 recipes, `face_expr2.NAMES` of the 32, and the tear symbols, water and streams (`expr2_lids.py`, the
  water pictures, `tears_*`) are deleted. `pale` goes too, since no face of Rin's uses it.
- The blush symbols stay: flustered and Cheeks use them.

**N: the named faces.**
- 16 named faces, each upper + symbols + mouth, in `face_recipes.py` under their own key.
- New symbol meshes: `hau` (> < squeezed eyes), `kirakira` (sparkle eyes) and `guruguru` (swirl eyes). They are
  drawn like the existing symbols, in flat colour, and block blinks.
- `face.config.json` gains:
  - Rin's pools: `beats` (pool per emotion, hold 2.4, blend 0.1);
  - `reactions` (the map above, the +0.6 s and the 0.4 s minimum);
  - the viseme table;
  - `speakingMouth` 0.

**P: the player and the export.**
- `face.js` changes:
  - `setFace(name)` becomes `setEmotion(name, intensity)`, which scales by intensity;
  - add the beat cycle, `accent(face, hold)` for reactions and the pulse damping;
  - the emotion mouth drops to 0 while speaking.
- The VRM exports `face_<emotion>` / `_m`, `face_<named>` / `_s` / `_m`. face.json lists both kinds.
- `check_vrm` asserts all of them.

**R: Blender reels and the backend.**
- `reel.py` plays a shot's emotion at its intensity. Over the shot it runs the same beat schedule from
  `face.config.json`: round robin, 2.4 s holds.
- The manifest lists `emotions` and `named`, replacing `faces`.
- Backend: `reel-library.ts` validates a format's emotions against the manifest. `reel-edit.ts` writes
  `emotion` + `intensity` per shot. `drift.json`'s lists become emotions (warm: happy, relaxed, excited;
  low: concerned, sad). Reel tests updated.

## Acceptance criteria

1. **Recipes:** `check_recipes` passes with exactly neutral + the 8 emotions and the 16 named faces. Every part
   sits in its region, and every symbol face blocks blinks.
2. **Player** (`npm test` in `o2/`):
   - intensity 0.5 halves every weight;
   - an emotion's pool cycles round robin with 2.4 s holds and returns to its base;
   - a laugh accent holds its length + 0.6 s;
   - the emotion mouth is 0 while speaking;
   - closure + blink stays ≤ 1.
3. **Export:** `check_vrm` passes with the new expression names, and face.json lists 9 emotions and 16 named
   faces.
4. **Seam:** the reel tests and `pnpm typecheck` pass. A grep for the 32 old names outside git history and
   `docs/spec-v3-history.md` finds 0. `run_reel.sh` renders the default reel with no missing face.
5. **Look:** Ethan approves:
   - the mouth sheets (closed, the five vowels, smile, ∧ beside Rin);
   - an emotion sheet (9 beside Rin);
   - a named-face sheet (16, beside Rin where captured);
   - one alive clip of an emotion's beats with talking.
6. **Scope:** the reel engine stays a core loop. It reads only formats and the manifest; no user data enters.
   The leak canary is unchanged and passes.

## Premortem

Causes: captures of Rin too small or too few; symbol eyes that look pasted on; old names left in the backend;
Blender and player beats diverging; a talking mouth that looks dead at 0; the mouth sheet going round in
circles; tears missed by people who liked them; the VRM growing past the morph limits.

Top 3 and their mitigations:
1. **Rin's faces can't all be captured at a useful size.** First gate: capture. Use the canvas capture from the
   blush rounds (800 px) and her tap reactions. Any face not captured gets two options drawn by its name's
   meaning, for Ethan to pick.
2. **Stragglers from the 32** (formats, checks, sprites, docs, `clips.json`). Criterion 4's grep is the gate,
   run before close. Sprites and clips' face lists are rebuilt from the new manifest.
3. **Beats diverge between Blender reels and the player.** One schedule in `face.config.json`, read by both.
   A test runs the same emotion and seed through both and compares the face sequence.

## Scope and leak check

Orbit only (Python/Blender, the three.js player), plus the reel engine's face fields in `src/mind/process/core`.
That engine is a core loop reading formats and the manifest; no user scope is touched. Leak canary and
side-channel test run at close.

## Exit test and review run

No model calls. Exit:
- the Blender checks (`run_rig_check.sh`, `check_recipes`);
- `npm test` in `o2/`, `check_vrm`;
- the reel tests, `run_reel.sh`, typecheck;
- Ethan's picks from the sheets and the alive clip.

## Out of scope

- Head tilt per emotion and the gesture beat offsets (body, later with gestures).
- Real lip sync from audio (needs her voice).
- The backend choosing an intensity from the find's strength rather than 0.8 (backlog, with B-number at close).
