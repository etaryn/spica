# Orbit O2: why the parka looks too big on her, and the plan

Report, 2026-12-08; built the same day (see "What was built" at the end). Ethan's review of the size-0.9 parka: "still feels too big on her arms especially, with it
being very crumpled. it also sits above her shoulders instead of falling naturally which makes it look big."

Everything below was measured on the build at the time (`SIZE = 0.9`), with one-off probe scripts that were not kept. The
pictures are in `assets/model_v2/renders/analysis/` (git-ignored):

- `parka_crumple.png`: arms down, front and three-quarter. Three columns: as built, without outlines, and with the
  sleeve folds smoothed.
- `parka_crumple_chest.png`: the same comparison at the chest and hood.

## What the creator meant

The shop's pictures (booth.pm item 6232364) show a deliberately oversized parka:

- dropped shoulders: the fabric runs from the neck over the shoulder in one downward slope, and the shoulder seam sits
  on the upper arm;
- wide sleeves that hang as smooth tubes and gather at the cuff;
- a long body.

So the width is the design. Three things are not: the shoulders standing up, the crumpled look, and sleeves much
wider on her slim arms than on the creator's avatars.

## Finding 1: the shoulders sit 3–7 cm above her skin

The parka's top over her shoulder line, measured straight up from her skin:

| Along her shoulder (neck → shoulder tip) | T-pose | Arms down |
|---|---|---|
| near the neck | 46 mm | 35 mm |
| middle | 49 mm | 34–38 mm |
| shoulder tip | 31–41 mm | 56–66 mm |

Cloth hangs from the shoulders, so a parka's shoulder rests on them. Here it floats. In arms-down it stays level at
about z 1.34 while her shoulder slopes 3.4 cm down to its tip, so the gap is largest at the tip.

**Cause: the two skeletons put the shoulder joints in different places.** Bone matching puts each of the outfit's
joints on hers. Spica is a VRoid body, and its shoulder joints sit high in the shoulder. Michella's sit low:

| | Michella (the outfit's body) | Spica |
|---|---|---|
| Shoulder bone's start, against the neck joint | 42 mm below | 10 mm above |
| Upper-arm joint, against the neck joint | 44 mm below | 10 mm above |
| Parka top (Michella) / skin top (Spica) above the upper-arm joint | 63 mm | 22 mm |

So the cloth that follows her shoulder and arm bones lands about 5 cm higher against the collar than the creator
made it. The shoulder's downward slope is lifted flat. The design doc's premortem named this risk ("VRoid's shoulder
bone sits high"); the clearance push only stops cloth going *into* her, so it never caught cloth standing *off* her.

**A knock-on effect when her arms come down.** The clothes take her skin's weights only where they lie within 2 cm of
her. Because the shoulder floats about 5 cm off, it keeps the creator's weights instead: on average 51% upper arm and
23% shoulder. It doesn't drop with her collarbone (24.5°) the way her skin does. The arms-down corrective shape only
lifts (12.6 mm here), so nothing brings it back down. That's why the gap grows to 66 mm at the shoulder tip.

## Finding 2: the sleeves are 2–3.5 times as wide as her arms

The sleeve's radius around her arm bone, against her arm's (T-pose, left arm):

| Place | Sleeve | Her arm | Ratio |
|---|---|---|---|
| upper arm, near the shoulder | 95 mm | 48 mm | 2.0 |
| upper arm, middle | 78 mm | 39 mm | 2.0 |
| forearm, middle | 70 mm | 25 mm | 2.8 |
| forearm, near the cuff | 72 mm | 21 mm | 3.5 |

**Cause:** the sleeves are scaled across by her height (1.08 at size 0.9), not by her arm girth. Her VRoid arms are
slim, so the same sleeve that is loose on a VRChat avatar is very loose on her: a forearm about 5 cm across in a
sleeve about 14 cm across. The raised shoulder adds to it, because the sleeve's top starts about 5 cm too high and
balloons out from there.

## Finding 3: the crumpling is in the outlines and the folds, not in a broken fit

- **The cloth isn't crushed.** When her arms come down, the sleeve's edges keep their length: the median edge is
  unchanged, the 5th–95th percentiles are 0.97–1.14 of the T-pose length, and no edge shrinks below 0.7. So it isn't
  a skinning collapse.
- **The outline shell pokes through the folds.** Her outlines are a shell pushed out along each point's normal. In a
  fold that turns inward, the shell comes out on the near side as dark, jagged slivers. These are the "crushed
  paper" marks at her elbows and along the hood rim. Without outlines (middle column) they are gone.
- **The creator's folds read harder under toon shading.** The creator modelled the sleeves full of folds, for the
  soft shading of their avatars (lilToon with normal maps). Under her hard toon step every fold casts a sharp dark
  patch, on top of the folds already painted into the texture. With the sleeve folds smoothed (right column) the
  sleeves read like the shop's pictures, and the painted folds still show.

## Plan

Each step is measured and rendered, and Ethan picks where the look is his call. The order matters: the shoulders come
first because they also make the sleeves look puffy.

**Step 1: rest the shoulders on her skin.** After the bone fit, measure the parka's inner surface over her skin along
her shoulder line, from the side of her neck to the shoulder tip. Then lower the shoulder region onto her skin, at the
3 mm ease the rest of the parka keeps:

- the full drop along the shoulder line;
- fading to nothing down her chest and back before the pocket, so the body and hem stay where they are;
- fading down the sleeve cap, so the sleeve still hangs centred round her arm.

This fits the garment by her body's own shoulder points, the way patterns are measured (ISO 8559-1 defines the side
neck point and shoulder point on the body's surface), rather than by joints placed differently in two skeletons.

Once the shoulder lies on her skin, it takes her skin's weights and follows her collarbone when her arms come down,
so the arms-down gap should close too.

- *Measured by:* the parka over her skin along the shoulder line ≤ 10 mm in T-pose and arms down (now 31–66 mm).
  `check_outfit` still passes.
- *Risk:* the collar and hood come down with the shoulder and may crowd her neck. Check the neck and hood views.

Choice considered and not taken: moving the outfit's shoulder and arm joints down to match Michella's offsets. That
keeps the cloth's own shape, but it would also move the sleeve tube off-centre, about 5 cm below her arm.

**Step 2: sleeve width from her arm, with Ethan's pick.** Add a sleeve across-scale (`SLEEVE`) on top of the height
scale. Render three widths for Ethan, for example now, 0.85 and 0.7 of now: at 0.7 the upper arm is about 1.4 times
her arm and the forearm about 2–2.5 times. The cuff stays wide enough to pass her hand.

- *Measured by:* the sleeve-to-arm ratios at the six places above, reported for each width.

**Step 3: stop the crumpling.**

- *(a) Outlines:* thin the outline where the cloth folds inward. Each point's outline width comes from how sharply
  its surface turns inward, through the outline weight group the shell already reads. Per-point outline width is the
  standard way to keep an inverted-hull outline out of creases (Arc System Works, "GuiltyGearXrd's Art Style", GDC
  2015). The exporter applies the shell as geometry, so the player gets the same fix.
  - *Measured by:* renders. No outline sliver inside the sleeves' or hood's silhouette, and the outer silhouette line
    kept.
- *(b) Folds:* smooth the sleeve geometry a little after the fit (Laplacian smoothing, which the right column
  previews), so the painted folds carry the detail. Three strengths for Ethan to pick from (none, light, strong),
  since it softens the creator's modelling.

**Step 4: rebuild and check everything.** The full build, `check_outfit` in every pose, the VRM export with
`check_vrm`, the player beside Blender, and a new sample sheet. Each choice goes in `DECISIONS.md`.

## Also seen

The hood's front rim is jagged (saw-toothed) in the close-ups, partly from the outline and partly in the shape. Step
3(a) fixes the outline part. If the shape part still shows after that, it gets its own look.

## What was built (2026-12-08)

**Step 1 found a different cause.** Lowering the shoulder region (the plan above) moved it only 5 mm, because the
parka's innermost layer there already lay on her skin. The cross-sections showed what stands up: the parka is two
loose parts, the parka itself and its hood, folded down round her neck. The creator tucks the hood's edge under the
parka's shoulders. Before the clearance lift, the fitted parka's shoulders already sat a median 8 mm over her skin.
The fit had put the hood's tucked edge 2 cm *under* her skin, and the lift raised every layer over a place alike, so
lifting that edge out of her lifted the shoulders 2–4 cm with it. The skeletons' different joints made the edge sink;
the lift turned that into floating shoulders.

**Fix:** the lift lets each layer rest on the one under it (a point rises with a point under it only as far as the
room between them past the 3 mm ease runs out). Cloth on the hem chains still lifts with the cloth beside it, so the
hem hangs as before: resting it too made the hem hug her thighs at 3 mm and dip into the stocking in stride. The
stocking is now a layer under the hem, like the shorts. The shoulder-lowering step was deleted.

The parka itself over her shoulder line, from the side of her neck out to her shoulder tip, final build:

| | Before | Now |
|---|---|---|
| T-pose | 31–46 mm | 6 mm on top, 12–20 mm at the tip |
| Arms down | 34–66 mm | 7–9 mm on top, 15–23 mm at the tip |

It is at most 10 mm along the top of her shoulder. It rises to its widest at the shoulder tip, where the sleeve
starts: that is the sleeve's own girth. The hood lying folded on top adds about 26 mm, as the creator made it.

**Step 2:** `SLEEVE = 0.85` (Ethan's pick of 1.0, 0.85 and 0.7). At the middle of each bone the sleeve is now 1.7
times her upper arm (65 mm against 39 mm; it was 2.0) and 2.4 times her forearm (60 mm against 25 mm; it was 2.8).

**Step 3:** (a) the outline's width per point is 1 minus the fold depth the code-built hoodie already measures, so it
thins to nothing at the bottom of a fold. Most of the dark crumples are gone. (b) 4 rounds of Taubin smoothing on the
sleeves (Ethan's pick of none, 4 and 12). The sleeve keeps its girth: 66.9 mm before and 64.9 mm after, at mid upper arm.

**Step 4:** the full build (`run.sh`) passed. `check_outfit` passes in every pose, both for the parka and for the
code-built fallback. Sit is reported, not failed: 8 shorts points and 67 parka points for the parka. In `run_rig_check`,
`check_fit`, `check_tee` and `check_expressions` pass. `check_rig`, `check_drape` and `check_spring` still stop on
the missing `hoodie`, a known gap since the outfit swap (closed 2026-12-09: they measure either outfit now). `compare_rest` reports her look changed, as it must until its
reference renders are refreshed. The VRM exports and `check_vrm` passes; the player matches Blender in the full,
three-quarter, back and reel views. A new sample sheet (arms down, arms up, sit, stride) was rendered for
Ethan; like every render of the bought outfit it is not kept in git.
