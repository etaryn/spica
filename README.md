# Spica

A standalone AI best friend. Source of truth: `spica-design-spec-v3.md`. Agent context: `CLAUDE.md`.

## Run locally

1. Prerequisites: Node LTS, pnpm, Docker Desktop.
2. `cp .env.example .env`. Set `BETTER_AUTH_SECRET` and `ANTHROPIC_API_KEY`. After signing up, put your user id in `INSPECTOR_ADMIN_USER_IDS` to open `/inspector` (see `.env.example`).
3. `pnpm install`
4. `pnpm db:up && pnpm db:migrate`. Re-run `pnpm db:migrate` after pulling new migrations: tests migrate their own database, the dev database does not.
5. `pnpm dev` (app on http://localhost:3000) and `pnpm worker` (background jobs)

## Checks

- `pnpm typecheck`, `pnpm lint`, `pnpm test` (needs `pnpm db:up`)
- `pnpm eval --llm=fake --compare`: eval harness against the committed baseline
- `pnpm eval --llm=real`: same scripts against the real models (costs money)
- `pnpm eval --llm=real --runs 3` needs `ANTHROPIC_API_KEY` and `VOYAGE_API_KEY`, and a Voyage account rate-limit tier that can absorb the embedding calls from a full run back to back — the last attempt errored on every script with an HTTP 429 before any assertion ran

## Her model and reels (Orbit)

Her visual design and social-media pipeline: `assets/model` (v1), `assets/model_v2` (her current model, clips and reels), `o2/` (her VRM in three.js) and `docs/orbit/`. It needs Blender 5.2, Python with Pillow and numpy, and Node; `o2/` has its own npm package (`cd o2 && npm install`).

Rebuild v1 (her expressions also need `assets/references/`, see `docs/orbit/o1-model.md`):
`sh assets/model/build/run.sh`. Switch her face in any Blender session: `face_expr.use("smug")` (`assets/model/build/face_expr.py`).
Check it: `blender -b assets/model/spica-v1.blend -P assets/model/build/check_model.py -- assets/model/renders/check`.
Source models and outputs (`assets/model/{base,renders}`, `assets/model_v2/{base,renders}`, `assets/references`, `*.blend`, `*.vrm`) are git-ignored.

Her current model is v2 (`docs/orbit/o1-v2-spec.md`, rig in `docs/orbit/o1-v2-rig-spec.md`, choices in `DECISIONS.md`): `sh assets/model_v2/build/run.sh` builds it from nothing, using its `base/` folder, v1's `spica-v1.blend` and v1's `tex/face` pictures, and renders her to `assets/model_v2/renders/current/`. `sh assets/model_v2/build/run_rig_check.sh` runs every check (`build/checks/`) and renders her poses.
Renders live in `assets/model_v2/renders/`: `current/` (her), `expressions/` (the 32), `rig/` (poses and swing), `references/`, `clips/`, `sprites/`, `reel/` and `reels/`.
In any Blender session on `assets/model_v2/spica-v2.blend`: `face_expr2.use("smirk")` switches her face (32 faces, each an upper and a mouth recipe in `face_recipes.py`), and `rig_poses.apply(arm, "arms_down")` stands her in her resting pose. Render faces with `blender -b assets/model_v2/spica-v2.blend -P assets/model_v2/build/checks/face_sheet.py -- <folder> faces=smirk,fond`.

The backend renders her reels with `assets/model_v2/build/reel.py` on `assets/model_v2/spica-v2-clips.blend` and reads the clip manifest `assets/model_v2/clips.json` (`posts.reel` in `config/default.json`).

Credits, required wherever she is shared:

- This work is based on "hoodie and skirt" (https://sketchfab.com/3d-models/hoodie-and-skirt-3a3d8d3fc80c42baab590a63b180a65e) by Takeru (https://sketchfab.com/takeru1124) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/)
- This work is based on "Demix sneakers with different laces" (https://sketchfab.com/3d-models/demix-sneakers-with-different-laces-83426311cc3c43709a0556a496bdf61b) by TadenStar (https://sketchfab.com/tadenstar) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/)
