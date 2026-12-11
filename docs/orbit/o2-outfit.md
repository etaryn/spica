# Orbit O2: her new outfit (option 1, night-sky casual)

The outfit Ethan chose on Dec 1, 2026, and how it gets built. It replaces the cream zip hoodie, and a skirt replaces
the denim shorts.

Why:
- Next to Kyndred's Rin and Yuki her clothes read as one flat shell.
- The hoodie's folds are built into the mesh, so they stay put and stretch when she moves (`o2-polish.md`).

What "layered" means here (Ethan): not more garments, but the detail that makes theirs look built up:
- overlapping edges at the neck;
- a bold belt with a buckle and a hanging end;
- blocks of contrasting colour;
- something that flares or hangs and moves.

Reels show her full body, so the whole outfit counts.

Mockups he chose from are in `o2/renders/`:
- `outfit_skirts_mockup.png` (this is option 1);
- `outfit_accessories_mockup.png`;
- `outfit_sleeves_mockup.png`.

Status (2026-12-07): prototype built and reviewed. Ethan's changes are in: the skirt's front lies over her lap when
she sits, the hem stays at 1.10 of her hips, outlines are lighter, and the pleats show by creased folds and a soft
ice-blue band instead of navy lines (`DECISIONS.md`). Finishing (Task 7 of the plan) is on hold: Ethan wants paid,
artist-made outfits for a VRoid body researched first, and this outfit stays as the fallback. Since 2026-12-08 she
wears the bought parka (`o2-parka.md`); this outfit builds with `OUTFIT = "o2"` in `build/outfit.py`. `check_rig`,
`check_drape` and `check_spring` measure whichever outfit is built (since 2026-12-09); `check_outfit` covers its layers.

## What she wears

| Piece | Design |
|---|---|
| Top | Navy, sleeveless, tight. A soft high neck (a band about 3.5 cm up her neck, no collar flaps, no bow). Deep armholes cut in toward the neck, so her shoulders and arms are bare. Periwinkle edging round both armholes. A short gold zip at the throat, closed, from the top of the neck band about 10 cm down, with a small pull. Tucked in under the belt. |
| Belt | Wide (about 4 cm) and dark, at her natural waist. A big square gold buckle a little to her left of centre. A loose strap end hangs from the buckle about 10 cm down, with a small gold star charm at its tip. The strap end and charm swing. |
| Skirt | Pale ice blue, pleated (about 24 knife pleats round her), with a navy line along each pleat's fold. High-waisted from under the belt, flaring out to mid-thigh: the hem is about 1.5 times as wide as her hips and about 4.5 cm above the top of her stocking. It swings when she moves, and it is kept off her legs. |
| Under the skirt | Plain full-coverage briefs in navy, tight to her (a shell of her skin like the socks), with a thin waistband line. Out of sight unless the skirt swings up or she sits. |
| Shorts | Not worn with the skirt. Their code stays in `clothes.py` as a fallback: one switch in `outfit.py` (`LOWER = "shorts"`) puts them back in place of the skirt and briefs. |
| Unchanged | Thigh-high star stocking on her left leg, ankle sock on her right, sneakers, hair, face, binary star. |
| Removed | The hoodie, its hood, zip and lining. |

### Colours

New entries in `assets/model_v2/build/palette.py`:

| Role | Hex | Shadow |
|---|---|---|
| Top | `#232C6E` | `#161D4F` |
| Edging | `#8E9BE0` | `#7280C8` |
| Belt | `#20243F` | `#14172B` |
| Skirt | `#E4E8F5` | `#C3CBE3` |
| Briefs | `#232C6E` | `#161D4F` |
| Pleat lines | `#232C6E` | |
| Zip, buckle, charm | `ZIP` / `ZIP_DARK` as now | |

The glowing cyan stays on her eyes, hair strip and stars, as the brief keeps it.

### Defaults to judge on the prototype

- Neck band 3.5 cm.
- Zip 10 cm.
- Belt 4 cm.
- Skirt from the waist (about 1.00 m up) to mid-thigh (about 0.75 m), hem 1.5 times her hip width.
- 24 pleats.
- Strap end 10 cm.

## How it's built

All of it is made in a new build stage, `outfit.py`. It runs on her rigged T-pose body after `tpose.py` and
before `drape.py`.

**Top and belt: shells of her own skin**, the way her socks are made:
- cut from her skin along smooth placement lines and pushed off it a few millimetres;
- each point takes the bone weights and `arms_down` shape correction of the skin under it, so it bends as she
  does and cannot clip;
- the skin under them is removed;
- edging, zip teeth and seams are drawn in the toon material, never built in as folds.

**Skirt: a modelled piece on its own bones**, since a flared skirt can't follow her skin:
- a ring at her waist (under the belt) flares to the hem in rows, with real knife pleats in its shape;
- 12 chains of 3 bones hang from her hips round the skirt, and each point is weighted to its two nearest
  chains;
- **in the player:** the chains swing in `o2/player/springs.js` (her Blender solver ported, as her hair does since
  2026-12-11; VRM spring bones were dropped) kept off her thighs and hips (it keeps only her torso outline so far), so the skirt swings and stays off her legs;
- **in Blender stills and the pose checks:** the same chains are set per pose so each tip clears her thigh
  colliders. That is enough for still poses and walking; sitting is the hardest pose and is judged on the
  prototype.

**Briefs:** a shell of her skin over her hips, cut along the crease of each leg (where her leg bones take
over), with the skin under them removed.

**Small pieces:**
- the buckle and zip pull are rigid on the belt and top;
- the strap end lies on the skirt and takes the weights of the skirt under it, so it swings with the skirt
  and can never end up inside it; the charm hangs from its tip.

**The hoodie comes out of the build** (the shorts stay as the fallback):
- `clothes.py`: the hoodie block and the cuffs.
- `tpose.py`: the hoodie carry and settling.
- `drape.py`: the cloth simulation goes; it keeps only removing covered skin.
- `rig.py`: the hoodie weights and covered-skin search.
- The checks.
- `export_vrm.py`: the hoodie's texture size and fold smoothing.
- `look.js`: the hoodie's normal smoothing.

Git history keeps the hoodie. The O1 clip library and reels (paused) show the new outfit after a rebuild.

## Order, each with renders for Ethan

1. **Prototype:**
   - the top, belt, skirt (rigged, set per pose), briefs, buckle, strap end and charm, in flat colours with
     edging and pleat lines;
   - the hoodie removed in the outfit stage only.
   - Renders:
     - full body front, 3/4, side and back;
     - the reel views in the player;
     - the stress poses: arms up, arms overhead, twist, walking stride, sit.
   - Ethan's changes come here.
2. **Finish:**
   - drawn detail (zip teeth, belt stitching);
   - the swing setup for the skirt and strap in the player (`springs.js`);
   - the hoodie removed from the build;
   - the checks moved to the new pieces.
3. **Rebuild from nothing,** then:
   - every check: no skin through any layer, the skirt off her legs in every pose;
   - the O2 export with `check_vrm`;
   - the player beside Blender.
   - Her rest-look reference is refreshed once Ethan approves.
4. **Docs:**
   - `DECISIONS.md`;
   - the v2 spec's clothes section;
   - the brief's outerwear, inner-layer and legs rows;
   - CLAUDE.md if commands change.

## Risks

- **Skirt and legs.** Walking and sitting push her thighs into a static skirt. The per-pose settling and the
  player's colliders handle walking. Sitting may need the skirt to spread wider or a dedicated shape, judged on
  the prototype.
- **Her hands.** Her arms hang close to her hips, and a 1.5× flare reaches them. The prototype shows whether
  the hem must narrow or her resting arms move slightly out.
- **Armpits and shoulders** bend hardest. With deep armholes the top barely reaches them; her skin already
  passes the pose checks.
