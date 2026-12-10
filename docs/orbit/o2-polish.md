# Orbit O2: why her model looks less polished than Kyndred's, and the fixes

Spica side by side with Kyndred's 3D characters (Rin and Yuki, bought booth.pm VRM avatars by ＠ぽんでろ),
from frames of the videos on their site. Comparison image: `o2/renders/polish_compare.png` (Rin, Spica as
she is, Spica in the reel look, the reel look turned 25°).
Nov 30, 2026. Status: presentation built in the player; mouth and hair done; outfit redesign, eyes and the rest next.

## The short answer

About half the gap is **how she is shown** and half is **the model itself**.

- **How she is shown:** a model-sheet render (flat, pale grey, orthographic, one hard light) against their
  lit scene. Fixed this session in the player's reel look, without changing her design.
- **The model:** their hair and eyes are drawn with far more detail and depth. Hers are flat shapes
  with heavy outlines. This is where the "unpolished" read comes from now, and it needs model work.

## What Ethan sees (Nov 30, 2026)

"Main difference in clothes, hair, expressions": the hair (as below); their clothes fit better and are
layered, not one shell; their expressions are dynamic, eyes and mouth moving all the time.

**Her mouth can't talk yet** (measured: `o2/renders/expr_sheet.png`, every VRM preset in the player,
`?expr=` on any view). Blinks and the eyes work. The mouth doesn't:
- Her drawn mouth (the dash, `face_decal`) never goes away, so every mouth shape has the dash on top.
- The open mouth is a flat dark purple hole: no lip colour, teeth or tongue. `ih` is a line, `ou` a dot.
- `happy` and `angry` don't change the mouth; `sad` gives two mouths.

**Fixed the same day:** Blender swaps the inside of her sculpted mouth for an invisible material whenever a
drawn mouth shows, and the export caught her at rest, so an open mouth was a hole to the back of her head.
The exporter now keeps the mouth's inside (VRoid's mouth texture) and the sculpted mouth's outline. The player
shows them, and hides the drawn line, while an expression that opens the mouth is on (`aa ih ou ee oh happy
sad surprised`); `angry` and `relaxed` keep the drawn line, since their mouth stays closed. Every preset now
has one mouth (`expr_sheet.png`; in the reel look, `reel_mouths.png`). Still flat pink inside: no darker
throat, teeth or tongue showing yet.

Ethan's choices: **mouth first**; clothes get a **full outfit redesign with him** (the hoodie may not stay),
not layers added to the hoodie.

Lip sync and "mouth moving all the time" needed this first. The constant movement itself (blinks,
eye darts, glances, head sway, breathing) is stage 1's idle layer and stage 2's lip sync: nothing moves
yet because the player only makes stills.

## What differs, ranked by how much it shows

| # | Area | Kyndred (Rin, Yuki) | Spica | Where it's fixed |
|---|---|---|---|---|
| 1 | Hair | Hundreds of fine strands with tapered tips, strand lines painted in, a darker under-layer, flyaways, a soft ring-shaped highlight, thin grey outlines | About 20 flat slabs, a fringe cut square like comb teeth, flat colour, white "torn paper" highlight patches, a thick navy outline on every slab edge | Model (proposed) |
| 2 | Eyes | Dark top fading to a bright bottom on the iris, two or three sharp highlights, a heavy upper lash that throws a shadow on the eye white | Bright flat blue with concentric target rings (VRoid's iris), flat white eye whites, a thin lash line | Model (proposed) |
| 3 | Light and shadow | Hair shadows the forehead, neck shaded under the chin, soft coloured shadows | **Skin and hair never shade.** Their Blender cut (0.38 to 0.40) is below the ambient level (0.67), so their shadow textures are identical to their lit ones. Only the cloth shades | Player, done |
| 4 | Outlines | Thin, near the surface colour, hardly any inside the face | One heavy dark line everywhere: hair slabs, jaw continuing down the neck, the hoodie's silhouette | Model or export (proposed) |
| 5 | Clothes | Designed: contrast (black and white), bows, collars, belts, pleats | Plain cream sack. The crease shading was speckled blotches (a per-point `fold` value that jumps point to point) | Blotches fixed in export; design detail proposed |
| 6 | Camera and scene | Perspective, chest-up, a lit, blurred room, rim light, bloom | Orthographic, pale grey, one hard sun | Player, done |
| 7 | Skin | Strong blush on cheeks and nose, warm pink shadow | Faint blush, no shadow colour | Shadow tone done in player; blush proposed |
| 8 | Value contrast | Dark clothes against light hair, a dark room | Everything pale (periwinkle, cream, pale skin) on pale grey | A dark room fixes most of it; her palette is not up for change |
| 9 | Small faults | — | A faint second line under her mouth (the face outline shell at the lip crease, player only); the hood's collar crumpled into a jagged edge | Model (proposed) |

## Built this session

**The reel look** (`o2/player/look.js`, views `reel` and `reelq` in `o2/views.json`). Player only; the stage 0
views still match her Blender render.
- Perspective camera (24° vertical), chest-up: her head (with hair) about 45% of the frame's height, as Rin's is.
- A stand-in night room, blurred: a cool window, a warm lamp, out-of-focus lights. Real room images are still
  open question 4 in `o2-plan.md`.
- Light: a soft warm key from in front and above, a cool rim on every toon material, bloom only on the
  brightest things (the binary star, the room's lights), a light vignette.
- **Skin shades.** A warm pink shadow tone and a cut that lets it shade (her hair now shades in its own model,
  below). Her face is the exception: it takes only her hair's cast shadow, never shading from the light
  direction, because her face's normals are a sculpt's and shading crosses the cheek and nose in patches.
  This is how drawn-anime faces are lit.
- The hoodie's normals are averaged over 12 rings of neighbours (her draped cloth is lumpy).

**Export:** the hoodie's `fold` values are smoothed (40 passes) before baking (`FOLD_SMOOTH` in
`export_vrm.py`). Valleys stay; the blotches go.

## Proposed model work, in order

Each needs Ethan's yes. They change her design, not just how she's shown.

1. **Hair: done** (`hair.py`, decisions in `DECISIONS.md`, renders `o2/renders/hair_step*.png`):
   - it shades, and the bob's under-layer always takes the shadow tone;
   - one highlight ring round her head instead of torn patches;
   - a 0.6 mm outline (Ethan's pick);
   - strand detail from the VRoid samples' own textures at 45% (Ethan's pick).

   Lock ends stay as built: a taper and cut-out strand points were both built and shown, then reverted.
2. **Eyes.** Repaint the iris: a dark top, a bright bottom, a clear pupil, two sharp highlights, no target
   rings. Add a lash shadow across the top of the eye white and a heavier upper lash.
3. **Outlines: done** (2026-12-10; `materials.py`, `check_outlines.py`, renders `o2/renders/outlines/`): half the width
   (skin 0.65 mm, clothes and face 0.55 mm; hair keeps Ethan's 0.6 mm), each surface with its own line drawn from its
   shadow tone by the step from her hair's shade to Ethan's hair line, and her body's line fades out up her neck.
4. **Blush.** Stronger cheeks and nose. Move the reel look's skin and hair shadow tones into the model so
   Blender and the player agree.
5. **Hoodie.** Rebuild the hood's collar; add design detail (drawstrings, cuff ribbing, seams).
6. The lip-crease line.

Not proposed: copying their characters' features (ears, braids), or changing her palette or proportions.
