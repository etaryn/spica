# Orbit O2: a professional, standard joint system for her base body

Ethan, Dec 1, 2026: "her shoulder joints are not working properly … I want Spica's model to have standard joint
movements before worrying about the outfit". The goal: a base body tuned for the software she runs in (VRM, three-vrm),
professional, and standard compared with other avatars. The outfit (`o2-outfit.md`) waits at its prototype; every
piece of it copies her skin's weights, so it inherits whatever this fixes.

## What is wrong now

Her bones are already the standard VRM humanoid set with VRoid's names (`J_Bip_*`). Her skin's weights are Blender's
automatic weights plus smoothing (`rig.heat_weights`, `rig.Skin`), and one hand-made shape (`arms_down`) that fixes
exactly one arm position. Away from that position her shoulder cap flattens, her upper arm thins, and her armpit
stretches flat (`o2/renders/outfit_proto.png`, arms up and overhead).

## How it is done professionally, and what we take

| Layer | Professional practice | Spica |
|---|---|---|
| Skeleton | The VRM humanoid | Already has it |
| Weights | Painted by artists; VRoid's are the de facto VRM standard | Copied from a VRoid body, fitted to her proportions |
| Helper bones | Twist bones in the upper arm and forearm, driven as VRM 1.0 node constraints (`VRMC_node_constraint`, supported by three-vrm and the Blender VRM add-on) | Added |
| Corrective shapes | Not drivable in VRM | Her `arms_down` shape kept only if her resting pose still needs it |
| Testing | A range-of-motion (ROM) set of poses after every change | Added: a ROM sheet with measured thinning per joint |

No auto-rigger: VRoid's weights are more standard for VRM than any auto-rigger's, they map onto her bones by name, and
the transfer runs inside her scripted build. The VRoid samples' licence applies to the copied weights as it already
does to her hair and face.

## The ROM set

From her T-pose: arm raised to the side, arm lowered (raw, without the `arms_down` shape), arm forward, arm back, upper
arm twisted, elbow bent, wrist bent, neck tilted, head turned, spine bent forward and to the side, spine twisted, hip
raised forward and to the side, knee bent. Each pose is rendered close on the joint it tests, and measured: how far
the skin near the joint shrinks toward the bone, compared with rest (thinning), as a percentage.

## Order, each judged by Ethan on the ROM sheet

1. **Baseline:** her body and the three VRoid sample bodies (`assets/model_v2/base/hair_bob.glb`, `hair_pony.glb`,
   `vroid_head.glb`) through the same ROM set. The best VRoid body becomes the reference (it must measure better than
   hers, or the premise is wrong).
2. **Fit and transfer:** pose the reference skeleton onto her joints, deform the reference body to her proportions
   with its own weights, copy its weights to her skin from the nearest surface. Her head and face weights, her eyes,
   her ponytail and bust bones stay hers.
3. **Twist bones:** upper arm and forearm on each side, as roll constraints; their share of each limb tuned by the ROM
   sheet.
4. **Resting pose:** with the new weights, check whether `arms_down` still needs its hand-made shape; drop it if not.
5. **Back to the outfit:** rebuild, every check, the outfit's prototype renders again, then the outfit plan resumes
   (`o2-outfit-plan.md`, Task 6's gate).

Her rest-look reference (`renders/rig/before`) changes once Ethan approves.

## Baseline result (Dec 1, 2026)

`o2/renders/rom_baseline.png` (her body and the three VRoid samples through the ROM set, `checks/rom.py`, numbers on
each tile) and `o2/renders/rom_collarbone.png`.

- **VRoid's weights are not better than hers overall.** Spine, wrist, arm back and elbow measure about the same; her
  spine twist is better. The samples are also clothed in the same mesh and a quarter of her resolution.
- **VRoid is clearly better at two joints:** the neck (tilting stretches her skin 54% against their 13 to 21%) and the
  front of the hip when the leg lifts (9.5% of her faces collapse against their 1 to 2%).
- **Her shoulder deforms like theirs.** What looked wrong is the pose: every arm pose so far turned the upper arm alone.
  Raised above her shoulder, a real arm brings the collarbone with it; turned with it (25 of 80 degrees), her shoulder
  rises naturally, as the VRoid body's does.
- Neither body pinches when the upper arm twists 80 degrees (limb thinning about 1%), so twist bones are not needed for
  that; the forearm's twist is untested.

## What was done (Dec 1, 2026)

- **Collarbone follows the arm (kept).** `rig_poses.raise_arms` shares an arm raise between her Shoulder and UpperArm
  bones by the scapulohumeral rhythm (Inman, Saunders and Abbott 1944: no shoulder-blade turn for the first 30 degrees
  of elevation, then 2:1, so 60 of 180), the rule rigs encode as an "auto clavicle". `arms_up` and `arms_overhead` use
  it; `o2/renders/rig_collarbone_outfit.png` shows the difference. Stage 1's gestures follow the same rule.
- **VRoid weights at the neck and hips (tried, reverted).** Copied with Blender's Data Transfer after posing the sample
  onto her skeleton, first plainly, then only where her skin truly matched the sample's (Abdrashitov et al. 2023, 1 cm
  and 30 degrees). Neither helped: the sample's hips differ in shape from hers (median 9 mm apart, up to 5 cm), and at
  the neck the blend toward her face seam made head turns stretch more (47% to 88%, then 47% with squash 16 to 30%).
  Weights belong to their own mesh; VRoid's better neck and hips come from weights and shape together.
- **Twist bones (not added).** Rolling the hand 90 degrees narrows her wrist about as much as VRoid's (which has no
  twist bones either); the upper arm shows no pinch.
- `checks/rom.py` stays: the range-of-motion test and its numbers, for any later weight change.
- **Neck weights smoothed (kept, Ethan's option 2).** Blender's Smooth Vertex Weights (each point's weights averaged with
  its neighbours, all groups), 60 passes over her neck (`rig.neck_zone`, `rig.NECK_SMOOTH_ROUNDS`, in `tpose.py`),
  the face seam held fixed. Of 10, 30 and 60 passes, 60 measured best: neck tilt squash 37% to 26%, stretch 54% to
  34%; head turn stretch 47% to 28%. Nothing outside the neck changed; the seam to her face stays within 0.02 mm
  tilted and turned (`o2/renders/rig_neck_smoothing.png`).
  The zone stops just under the neck's base, and the outfit now keeps one ring of skin under its edges, not two:
  with the head carrying more of the neck, skin kept under the band's top edge folded through the band as she turned.
- **Hip weights smoothed (tried, not kept):** no strength changed the hip lift's collapse (about 9.5%); it comes from
  the shape there, not the weights. Left for an artist if large movements ever need it (`DECISIONS.md`).
