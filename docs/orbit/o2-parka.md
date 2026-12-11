# Orbit O2: the bought parka, refitted to her

Design doc, 2026-12-07. Status: built 2026-12-08, colours and fit settled with Ethan 2026-12-09. Clothes work is wrapped up there; further edits wait for a later phase. His choices are below.
The design sections below are as planned; where the build differs (clearance by a height field, masked faces deleted,
the drawstring and pocket bones folded into her UpperChest, the lining's own tint), `DECISIONS.md` (2026-12-08) has what
was built.

## Intent

Route 1: she keeps her own body and wears a bought, artist-made outfit refitted in Blender. Ethan chose the
**Simple Parka Set** (ボブキャット工房, booth.pm item 6232364) and bought the full set. Its files are in
`assets/references/outfits/simple_parka_set/`, which git ignores. The code-built outfit (`o2-outfit.md`) stays as the
fallback.

Ethan's choices:

- **Under the parka:** denim shorts, using the set's "Hot Pants" shape key. Her stocking, sock and sneakers stay.
- **Colours:** the white parka (`SimpleParka_WH`) tinted the palest blue, with its painted folds softened and dusty pink drawstrings (2026-12-09; first navy), and black denim (`Simple_Denim_Black`).
- **Look:** the creator's painted textures, under her toon shading and outlines.
- **Size** (2026-12-08): one size down, `SIZE = 0.9` in `parka.py`. At 1.0 the fit carried the cut's looseness onto
  her slim waist and arms (40 mm off her waist, 26–43 mm off her arms) and read too big. The setting grades girth and
  length together. 0.8 was tighter still, but its hem caught her thigh in stride.
- **Fit fixes** (2026-12-08, after his review "too big on her arms, crumpled, sits above her shoulders"; analysis
  and what was built in `o2-parka-fit-report.md`): the shoulders rest on her skin, the sleeves are `SLEEVE = 0.85`
  as wide, their folds are lightly smoothed (`SLEEVE_SMOOTH = 4`), and the outline thins into folds.

## Licence (VN3, read 2026-12-07)

| Use | Allowed? |
|---|---|
| Personal use, including commercial activity | Yes |
| Corporate use | Ask the creator first |
| Modifying it | Yes |
| Video and social posts | Yes |
| Distributing the modified model | **No** |
| Shipping it inside software | Ask the creator first |
| Violence (except private use) | No |
| Political or religious use | No |

So:

- Her VRM in this outfit stays on this machine and is used only to render reels.
- No bought file, and nothing made from one, goes into git. The .blend, .vrm, textures and renders are already git-ignored.
- The source path is read only at build time.

## Facts the design rests on

All of these are verified with the probes in the session scratchpad:

- **Seven versions, one per avatar body.** Each ships one fbx for the parka and one for the denim. Both are T-pose, in
  metres, with the front facing -Y like hers.
- **Michella's version is closest to her.** Each version was scaled to her size and its torso stretched to her
  hips-to-shoulder length. Michella's then has:
  - the same shoulder width (0.110 m against her 0.111 m);
  - the least torso stretch (1.13 against 1.07–1.41 for the others);
  - the parka resting 7 mm (bust) to 10 mm (waist) off her skin, with only a few points 0.6 mm inside.

  Her hips-to-neck ratio is 0.700; Michella's is also 0.700.
- **The parka is one mesh.** 6,976 points, 13,700 triangles, one material, its own UVs.
- **The parka's bones:**
  - humanoid bones;
  - 22 hem chains (`Parka_FA`–`FE` and `BA`–`BF` on each side), 3 weighted bones each;
  - drawstrings (`Pstring`);
  - a pocket (`Food`);
  - bust bones (`Breast_Parka`).
- **The parka's shape keys:** `Breast_big`, plus the roll-up animation keys.
- **Three versions won't import as sold** (Michella, Milltina, Shinano). Their roll-up keys are in-between shapes, which
  Blender's fbx importer rejects. Dropping only those channels at import fixes it; we don't use the roll-up.
- **The denim is one mesh.** 3,409 points, one material.
- **The denim's shape keys:** `Boyish`, `Thighs_wide`, `Thighs_slim`, `Hem_Slender`, `Front_Open`, `Patch_OFF`, `Hot Pants`.
- **Textures:** 2048² colour maps, one per colour, with folds and shading painted in. The denim also has an alpha mask
  and normal maps.
- **Her exporter keeps a mesh's own UVs** when its material reads an image. It bakes any toon material (one with a
  Shader-to-RGB node) into lit and shade textures (`o2/export/export_vrm.py`, `classify`, `bake_uvs`).

## Design

**Switch.** `outfit.py` gets `OUTFIT = "parka"`; `"o2"` builds the current code-made top, belt and skirt. The existing
`LOWER` switch only applies to `"o2"`. The parka path lives in a new `build/parka.py` that `outfit.py` calls, so both
paths share the stage and its save.

**Import.** The two Michella fbx files are read from the references folder, dropping in-between shape channels. The
source folder is a constant, the way `assets/references` is used now.

**Fit: bone matching, the standard way an outfit is moved to an avatar it wasn't made for** (Modular Avatar's Merge
Armature model, done once in Blender).

1. Each humanoid bone of the outfit is posed onto her matching bone: head on head, pointing along it, scaled along its
   length to hers. Across the bone it is scaled by her height ratio.
2. The pose is applied to the meshes as their new shape.
3. The outfit's humanoid weights are renamed to her bone names (`Chest` → `J_Bip_C_Chest` and so on). The outfit's own
   helper bones (`Spine_Parka`, `Hips_Parka`, twist bones) fold into the bone they follow.
4. The outfit's bust bones fold into her bust swing bones, so the parka moves with her bust.

**Clearance.**

- After the fit, any point closer to her skin than an ease (start at 3 mm) is pushed out along her skin's normal, with
  the push blurred over its neighbours so no dents form. The denim gets the same treatment against her skin.
- The parka is checked against the denim, with the parka kept outside.
- The skin under the parka and shorts is removed, as the current outfit does (`hidden_faces`).

**Arms down.** Each piece gets an `arms_down` shape carried from her skin's own `arms_down` shape, by nearest skin
points, as the top's shell does now (`carried`).

**Hem.**

- The 22 hem chains become her bones (`J_Sec_Parka<F|B><A–F>_<L|R>_<k>`), parented to her hips.
- `rig_poses.settle_skirt` is generalised from the skirt's 12 chains to a list of chains with their thigh clearance, so
  the hem lifts over her thighs when she walks and lies over her lap when she sits.
- The drawstrings and pocket bones stay as child bones that don't move for now, since nothing swings them yet; the player swings her bones with her own Blender solver ported (`o2/player/springs.js`), not VRM spring bones, which swung her ponytail far past its cone (DECISIONS 2026-12-11).

**Shorts.** `Hot Pants` is applied into the denim's base shape. The denim's alpha mask stays on its material, in case
it is what hides the cut-off legs; that gets checked on the first build. `Thighs_wide` or `Thighs_slim` are used only if
the fit needs them.

**Look.** A textured variant of `cloth_material` uses the colour map as both tones: lit is the map as it is, shade is the
map times her cloth shadow tint, so the toon step, outline and baking all work as they do now. Lining: the map darkened.
The normal maps and metal matcap are not used; her toon look has no specular. The parka's print slots stay off.

**Kept as is:** her hair, face, binary star, stocking, sock and sneakers.

**Not worn with the parka:** the top, belt, buckle, strap, skirt and briefs.

**Export.** `BIG` gets `parka: 2048` and `denim: 2048`.

## Acceptance criteria

1. **Builds cleanly.** With `OUTFIT = "parka"`, `run.sh` builds through to `spica-v2.blend` with no traceback. With
   `OUTFIT = "o2"`, the outfit check gives the same counts as the current build.
2. **Nothing sinks through.** `check_outfit` with the parka's pieces, in all 12 poses: the parka and denim sink 0
   points into the layer below. Sit is reported, not failed, as it is now.
3. **The hem clears her legs.** In stride and sit, no hem chain bone ends inside her thigh.
4. **The VRM works.** The VRM export and `check_vrm` pass, and the player's `reel_vs` render matches Blender's.
5. **The licence is kept.** `git status` after a build lists no file under `assets/references/` or `o2/model/`, and
   nothing made from the bought files.
6. **Ethan can judge it.** A sample sheet: front, three-quarter, side and back, plus stride, sit and arms up.

## Premortem

What could make this fail, with the top three mitigated in the design:

1. **Her body pokes through the parka at the bust, shoulders or armpits** after bone matching, because VRoid's shoulder
   bone sits high. *Mitigation:* the clearance push and its blur, measured by criterion 2.
2. **The hem cuts through her thighs** in stride and sit. *Mitigation:* the generalised `settle_skirt`, criterion 3.
3. **The painted shading fights her toon step** (double shadows). *Mitigation:* Ethan judges the samples; a flat-colour
   fallback is one material switch.

Other risks:

- The hood collides with her side ponytail. Check in the back and three-quarter renders; push the hood out if needed.
- The shorts' cut-off legs show. Check the alpha mask on the first build.
- The weights look wrong at her wrists, where the outfit's twist bones fold in. Check arms up and arms forward.
- Derived data gets committed by accident. No data files are written outside the git-ignored blends.

## Out of scope

- Physics (asked 2026-12-09, for a later phase): the parka moves only with her bones. Its 22 hem chains are already
  her bones but nothing swings them: `spring.py` bakes only her ponytail, bust and bob, and the VRM export writes no
  spring bones. Next step when wanted: add the hem chains to `spring.py` for the Blender reels, and add them to
  `o2/player/springs.config.json` for the player, whose `springs.js` is her Blender solver ported (VRM spring bones
  were measured and dropped 2026-12-11). The drawstrings would follow the same way.
- The face overhaul.
- Asking bobcat about corporate use, or about putting her VRM inside the app. Ethan does this when Spica needs it.

## Build order

1. Import and fit with bone matching. Render the raw fit.
2. Clearance push and hidden skin. Run `check_outfit` on rest and arms down.
3. `arms_down` shapes. Then the hem bones and the generalised settle. Run `check_outfit` in all poses.
4. Textured toon material and the shorts' mask.
5. Full build, the rig checks that apply, the VRM export and player renders.
6. The sample sheet for Ethan.
7. `DECISIONS.md` rows.
