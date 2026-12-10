# Orbit O2: her face, built the way Kyndred builds faces

> **Her faces are now Rin's emotions and named faces** (`docs/orbit/o2-rin-faces.md`, 2026-12-10); the 32 and any face named below are history.

Design doc, 2026-12-09. Status: built 2026-12-10, merged to main (F1-F6; the plan is in git history); Ethan's marks on the F4 sheets and a replacement for tongue_focus are open.

## Intent

Ethan: "start work on her facial features, basing it on how kyndred does expressions."
His earlier read of the gap (o2-polish.md): Kyndred's expressions are dynamic, eyes and mouth always
moving; hers look double-layered (2026-12-07: "leave it for the full face overhaul").

## How Kyndred does expressions (read 2026-12-09)

Source: the player code and data getkyndred.com/meet ships to the browser (Rin's live page). Read only, nothing
downloaded or kept; their bought model was not fetched.

- **Faces are parts, not whole faces.** Their player knows the standard avatar morph names of the
  booth/VRChat market (MMD-style Japanese names) and sorts each into a region:
  - mouth: the five vowels; wide open (ワ); pout (∧); cat (ω); small triangle (▲); shout (□); smirk
    (にやり); smile (にっこり); corners up, corners down, widened; tongue out (ぺろっ).
  - eyes: blink; smiling arcs (笑い); four winks; calm, softly closed (なごみ); wide (びっくり);
    half-lidded stare (じと目); sharp (キリッ); small pupils (瞳小); highlights off.
  - brows: serious, troubled, happy, angry, raised, lowered.
  - cheeks: blush (照れ).
  - symbols, which pop in rather than blend: > < squeezed eyes (はぅ), tears (涙), pale shock (青ざめ).
  - It reads VRoid's `Fcl_` keys, ARKit names and VRChat visemes into the same regions.
  Each part carries how far it closes the eyes (blink 1, smiling arcs 0.9, calm 0.7, half-lidded 0.4,
  sharp 0.15) and whether it is a symbol.
- **An emotion is a recipe of parts,** kept per model in a `face.json`: an `upper` list (eyes, brows,
  cheeks) and a `mouth` list, each part with a weight, plus tagged `extras`. Eight emotions: happy, sad,
  angry, relaxed, surprised, excited, concerned, flustered. The player registers each as two VRM
  expressions, upper and mouth.
- **Faces mix with talking.** Emotions fade in over 0.4 s. While she speaks, the emotion's mouth drops
  to 0.35 so the lip shapes show; the upper face stays. An upper face that closes the lids reduces the
  blinks by that much; symbol eyes block blinking. Flustered on a model with no blush part gets a blush
  overlay at 0.9.
- **Something always moves** (their defaults): blinks every 2.2-5.5 s lasting 0.15 s, 12% doubled (the
  second at 0.8); eye darts up to 8 degrees sideways and 4 up or down, holding on the camera 1.2-3.2 s and
  on a glance 0.35-0.9 s, on the camera 70% of the time (55% while speaking), looking away at the start
  of 45% of lines, blinking on 25% of big eye moves; breathing 13 a minute; with no audio, a mock mouth
  at 4.2 syllables a second.
- **Lip sync** data is the 15 Oculus visemes (sil PP FF TH DD kk CH SS nn RR aa E ih oh ou) timed from the
  audio, played through the five VRM mouth shapes.
- The language model picks the emotion (and up to two gestures with intensities) per line.

## Ethan's choices (2026-12-09)

1. **Parts and their look together:** rebuild her face as parts and redo the art the polish review
   flagged (iris dark top to bright bottom, sharp highlights, lash shadow on the eye white, stronger
   blush) in the same pass.
2. **One sculpted mouth.** Every closed shape is a morph of the sculpted mouth; the drawn ink-line
   mouth goes. This removes the doubled look.
3. **The 32 rebuilt as part recipes** (upper + mouth). The old whole-face builds go; his art direction
   carries over (minimal flat tears, mostly quiet, cute rarer but not less intense).
4. **The alive layer is in this slice,** with Kyndred's numbers as the starting values.

## Spec and settled lines

- Orbit docs: o1-character-brief.md (the look), o2-plan.md (stages; this slice pulls stage 1's face
  idle and stage 3's face cues forward), o2-polish.md rows 2, 7, 9.
- Memory: her 32 and Ethan's direction for them (orbit-o1-v2-expressions); referenced techniques only;
  show renders after every change; brows always over the fringe.
- §16a seam: the backend picks faces by name from `assets/model_v2/clips.json` (`faces`, 32 names,
  `reel-edit.ts`). DECIDED there; this slice keeps every name.

## Assumptions

- **verified:** her face already carries most parts as keys: VRoid `Fcl_*`, the Expression Pack's keys,
  ARKit-style `brow*`/`mouth*`/`eye*`, her own `Gaze_*` and `Highlight_Big` (`expr2_defs.py`).
- **verified:** 22 of the 32 hide the sculpted mouth and draw a line (`mouth=False`, `expr2_draw.py`);
  blush, tears on the skin and the frightened shadow are pictures through one overlay slot; tears are
  `accent_water` meshes fitted per expression (`expr2_lids.py`), dropped from the VRM export.
- **verified:** `reel.py` and `sprites.py` (O1 reels, still the backend's renderer) call
  `face_expr2.use(name)`.
- **verified:** the player swaps the drawn line and the sculpted mouth by preset (`o2/player/main.js`
  `showMouth`); stage 1's idle is not built.
- **assumed, checked first (F1):** a closed sculpted mouth can hold her closed shapes. v1 found "a flat mesh
  mouth collapses", which is why the drawn lines exist. Measured before anything is built on it.
- **assumed:** tongue_focus (a drawn tongue pointing up) has no 3D equivalent; the 3D tongue only hangs
  down. If F1 finds no referenced way to point it up, Ethan picks a replacement face part.

## Design

One source of truth: `assets/model_v2/build/face_parts.py` (every part: its keys, region, eye closure,
symbol) and `face_recipes.py` (the 32 as `upper` and `mouth` part lists with weights). Blender's
`face_expr2.use(name)` applies a recipe, so O1 reels and sprites keep working; the VRM export writes the
same recipes as VRM custom expressions (`face_<name>` and `face_<name>_m`, named in `face.json`); the player reads them by name.

- **F1, measure the mouth.** Closed shapes on the sculpted mouth: rest, smile, corners down, pout ∧,
  cat ω, smirk, from her keys at a reel close-up and the chest-up view. Measure the lip seam's line
  width and where it breaks. Reference: VRoid's own closed mouth (`Fcl_MTH_Close`, `Fcl_MTH_Neutral`) and
  MMD-style closed-mouth morphs. **Gate:** Ethan sees the closed mouths before anything else.
  **F1 result (2026-12-09, `build/checks/face_f1.py`, renders `renders/face_f1/`):** with the drawn dash off, every
  closed line comes from the lip outline shell (`mouth_outline`, a 1.3 mm solidify shell); hidden, rest shows no
  line, only a white sliver of teeth through the lip gap. Of 12 closed shapes, 7 draw a thin maroon line (rest, smile,
  smirk, corners down, cat, press, small) and 5 draw nothing (close, neutral, pout, smile_fun, widen): their lips
  press together and the shell goes under the skin. VRoid's face skin texture carries no lip line. Rin's closed
  mouth is a short, soft brown line about half her width, with a pale lower lip.
  **Ethan chose a painted lip line** (2026-12-09). Reference: VRoid's own face skin texture paints it (AvatarSample_D).
  `build/lip_line.py` traces her lips' inner rim in UV and paints a flat stroke with darker corners and a small
  lower-lip highlight; closed shapes add `Fcl_MTH_Close` so the lips meet. Every closed and open shape now shows one
  line. At VRoid's size it reads faint at full-face scale, so strengths A/B/C went to Ethan.
- **F2, the look.** Iris dark top to bright bottom with a clear pupil and two or three sharp highlights,
  no target rings; a lash shadow across the top of the eye white and a heavier upper lash; blush on
  cheeks and nose. In her Blender materials and palette, baked by the export as today. **Gate:** renders,
  two or three options where it's taste.
- **F3, parts.** `face_parts.py` names her parts on Kyndred's regions: mouth (vowels, wide, ∧, ω, ▲, □,
  smirk, smile, corners up/down, widen, tongue), eyes (blink, smile arcs, winks, calm, wide, half-lidded,
  sharp, small pupils, highlights off, gaze), brows (serious, troubled, happy, angry, up, down), cheeks
  (blush), symbols (> < eyes, tears, pale). Existing keys first. A missing part is a new shape key;
  symbols are meshes hidden by a key that scales them to nothing, the standard MMD way, so blush, tears
  and pale become parts and the overlay slot goes. Tears keep Ethan's look (9CE6FF, flat, no highlight).
- **F4, the 32 as recipes.** Each face split into upper and mouth parts with weights, on the sculpted
  mouth. **Gate:** one sheet, old and new side by side for all 32; Ethan marks the ones to fix.
- **F5, the alive layer** in the player: blinks, eye darts and glances, 0.4 s fades, the mouth easing to
  0.35 while she talks, lid-closing faces scaling the blink down, symbol eyes blocking it, the mock mouth
  until a voice exists. Every number in one config file, `o2/player/face.config.json`, Kyndred's values to start.
  **Gate:** a 10 s silent clip that moves through four faces, and 5 s of mock talking under one face.
- **F6, delete what the parts replace:** the drawn mouth lines and the decal mouth, the overlay slot and
  its pictures, the per-expression water fitting, the player's mouth swap, `PRESETS` mapping whole-face
  `Fcl_ALL_*` keys (presets become recipes too), and the original 25 (`face_expr.py`) if nothing still
  reads them. v1 (`assets/model/`) is left alone.

## Acceptance criteria

1. Every one of the 32 names in `clips.json` resolves to a recipe with an upper and a mouth part list;
   `face_expr2.use` and the VRM export both read it (check script: names, keys exist, weights in range).
2. No drawn mouth exists in the build or the VRM: no decal mouth object, no `mouth=False`; at rest and in
   every face exactly one mouth renders (checked on the 32-face sheet by Ethan, and a check that the
   decal mouth is gone).
3. The VRM has one custom expression per recipe half, every symbol part pops (binary), and
   `check_vrm.py` passes with the new list.
4. The player, given a face and the mock mouth, keeps the face's upper part at full weight and its mouth
   at 0.35 while talking; blinks land 2.2-5.5 s apart; a lid-closing face scales the blink; a symbol face
   never blinks (a frame-sampled test in `record.js` or a small node test).
5. O1 still renders: `run_reel.sh` on `reel_poc.json` passes its review, and the backend reel tests pass
   (the §16a seam is unchanged).
6. Every model check passes (`run_rig_check.sh`, `check_expressions.py` rewritten for recipes), and Ethan
   has approved the gate renders of F1, F2, F4 and F5.
7. Scope: nothing made from the Expression Pack or the parka goes into git, and the VRM stays private to
   the player (the licences, as today).

## Premortem

Listed: the closed mouth collapses again; the 32 lose their character moving off drawn lines; O1 reels
break; the alive layer looks twitchy; the eye repaint fights Ethan's taste; symbol meshes show at rest
through the outline; lid-closer blink scaling leaves eyes half shut; the tongue face has no 3D form; the
slice grows too big to review; brows lose their place over the fringe in the player.

Top three and their mitigations (in the design above):
1. **The closed mouth collapses or reads wrong** (it happened in v1). F1 measures it first and Ethan
   gates it before anything is built on it; the fallback that keeps one mouth is a line drawn on the
   sculpted mouth's own seam texture, not a second mouth.
2. **The 32 lose their character.** F4's gate is a side-by-side sheet of all 32, old and new; names and
   Ethan's direction stay.
3. **O1 reels break.** One recipe source read by `face_expr2.use`; criterion 5 runs the reel and the
   backend's reel tests before close.

## Scope and leak check

Orbit only: Blender build, export and player. No mind, user data or backend code changes; the
`clips.json` face names are unchanged, so the leak canary and side-channel tests are untouched (run at
close anyway as part of the definition of done if any TS changes).

## Exit test and review run

No model calls. Exit: the checks in criteria 1-6 and Ethan's four gates. No paid run.

## Out of scope

Voice and real lip sync from audio (o2-plan stage 2), gestures and body idle (stages 1 and 3 body side),
the language model picking her emotion per line (the reel writer, later), hem physics, hair spring
tuning.
