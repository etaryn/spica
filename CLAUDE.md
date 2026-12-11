# Spica — Project Context

**Source of truth: `spica-design-spec-v3.md`** (2026-10-01, test phase). Pre-v3 material lives
only at the git tag `v2-final`: history, never built from or cited.

The spec is ~2,800 lines: never read it whole. List its sections with
`grep -n '^##' spica-design-spec-v3.md`, then read only the range you need (the router below names
the sections). Re-read the relevant section before any task that touches the mind, memory, scope,
turn-taking, relationship state, persona, the world or outreach.

Folders with their own `CLAUDE.md` (loaded when you work there): `src/mind/`, `src/db/`,
`tests/`, `evals/`, `prompts/`.

## Router: task → spec → code → prompts
Code paths are under `src/mind/` unless rooted; tests mirror the code under `tests/mind/`; job
handlers are in `src/worker/<engine>-jobs.ts`; every number is in `config/default.json`.

| Area | Spec | Code | Prompts |
|---|---|---|---|
| Behaviour rules, guard | §2, §10.5, §18 | `process/guard/` | `guard/` |
| Crisis | §10.2, §18 | `process/crisis/` | `safety/`, `guard/crisis/` |
| Scope, leak canary | §4 | `platform/core.ts`, `platform/deps.ts`, `tests/exit/mind-split.test.ts` | — |
| Data model | §6 | `src/db/schema.ts`, `src/db/repos/{user,core,world,admin}/` | — |
| Persona, snapshot, drift | §7 | `platform/persona.ts`, `process/core/{render-snapshot,drift-watch}.ts` | `persona/`, `core/snapshot/`, `core/drift/` |
| World, day plan, events | §8.3 | `world/`, `process/core/{world-tick,resolve}.ts`, `src/db/repos/world/` | `life/` |
| Core loops, core state | §8 | `process/core/`, `state/core/`, `memory/core/` | `core/`, `core-state/` |
| User mind | §9 | `process/user/` | `user-mind/` |
| Turn-taking, pacing | §10.1 | `process/turn-taking/`, `process/receive/` | `turn-judge/` |
| Availability | §10.6, §8.4 | `process/availability/` | `life/availability/` |
| Reply (hot path), voice | §10.3 | `process/hot-path/`, `process/deliver.ts` | `reply/`, `voice/` |
| Cold path, extraction | §10.4 | `process/cold-path/`, `memory/user/`, `memory/shared/` | `extract/`, `reconcile/` |
| Relationship | §11 | `state/user/relationship/` | `relationship/` |
| Memory mechanics | §12 | `memory/{core,user,shared}/` | `judge/` |
| Outreach | §13 | `process/outreach/` | `reach-out/` |
| Onboarding | §14 | `process/onboarding/`, `src/app/onboarding/` | `onboarding/` |
| Module bus, public persona | §16 | `platform/{modules,social}.ts`, `src/modules/`, `process/core/public-persona.ts` | — |
| Post engine, reels | §16a | `process/core/{browse,post*,reel-*}.ts`, `runtime/reel-tools.ts`, `formats/reels/`, `assets/model_v2/` (her renderer, see Orbit) | `post/` |
| Evals, review runs, inspector | §17 | `evals/`, `src/app/inspector/`, `src/db/repos/admin/` | `eval/` |
| HTTP, SSE, push | §5 | `src/app/api/`, `src/server/`, `src/runtime/` | — |
| Phases · open questions · backlog | §20 · §21 · §25 | `docs/spec-v3-history.md` (built-phase detail, done items) | — |

## Workflow
Skills in `.claude/skills/`, the reviewer in `.claude/agents/`, hooks in `.claude/settings.json`.
- **Start** every task that changes behaviour with `spica-intake`: it routes the task, separates
  verified facts from assumptions and asks Ethan only what changes the build. A fix gets three
  lines and no brainstorming or design doc; a slice gets a design doc, then a plan.
- **Build** test-first for logic. While working, run targeted tests (`pnpm test <path>`,
  `pnpm test --changed`); the full suite (~10 min) runs once, at close.
- **Close** with `spica-close`: definition of done, `scope-reviewer` on the diff, spec
  write-back, commit.
- **Paid runs** go through `review-run`; a hook makes any command that calls a real model ask
  first. Another hook runs ESLint on every edited TS file, so a boundary break shows at the edit.
- **Intent over assumption:** a choice the code, spec or memory doesn't settle, and that Ethan
  would notice, gets asked (batched, recommended option first). Anything else: state it in one
  line, take the simplest option within the scope rules, log it in `DECISIONS.md`.
- **Cost:** read the spec by section and run reviews from the review markdown, never whole logs.
  Execute plans inline; one reviewer subagent per task, not one per plan step, unless Ethan picks
  subagent-driven execution. No subagent for what one grep answers.

## How to read the spec (v3 §0)
- **DECIDED**: implement as written. **LEANING**: the default behind a config flag; "provisional
  (test phase)" means expect change. **PROPOSED**: Claude's suggestion; implement in its phase and
  flag it in the summary or PR. **OPEN**: don't decide; build so every option works, and ask Ethan.
- Build status: **Built** (the code is the detailed record), **Changes in v3**, **New**.
- Build only the **current phase**; later phases stay possible but aren't built early.
- `code style` names are canonical. Every numeric constant goes in config. Every prompt is a
  versioned file under `prompts/`.
- An uncovered choice gets the simplest option that respects the scope rules, plus a one-line entry
  in `DECISIONS.md`. (Spec §26 logs Ethan's design decisions; `DECISIONS.md` logs implementation
  choices the spec doesn't cover.)
- **Test phase: functionality over accuracy.** Get the pipeline working end to end; quality is
  reviewed by hand and tuned together later.
- **A working product first.** Postpone the real framework, security hardening, frontend, DB
  tuning and scaling, but never design them out: keep the seam (an interface, a config key, a
  `ponytail:` comment or a §25 backlog entry). Simplest code that works; delete before adding.
  **Scale target (v3 §0.3):** one user now, never unscalable: rows `user_id`-scoped, work in jobs,
  one-user-only corners marked for "before users".
- **Replace from the ground up** (v3 §0.2): a phase that replaces a module deletes the old module,
  its config keys, prompts, tests, eval scripts and DB columns in the same phase. No shims, no
  flags keeping the old path alive, no dead code.
- **Comments say why, not where from:** never cite spec sections, phases or review item numbers in
  code.
- **Definition of done:** typecheck, lint and tests pass, the phase's exit test passes, **the leak
  canary passes**, and every new field, job, config key or prompt is added back into v3.

## Product (v3 §1)
Spica is a **best friend**, standalone, meant to feel human. Chatbots feel inhuman because they are
over-forgiving, over-agreeable and nothing has consequences, so Spica has opinions, moods, limits,
stakes and **a life of her own**. **One fixed Spica (she/her)**: same core values and voice for
every user; her core self evolves from her own life, never from a user. A relationship changes how
she is *with that person*, not who she is.

## Behavioural rules (v3 §2): enforced in code, not only in prompts
The guard is **on**. The line: **feeling vs tool**, **behaviour vs person**. Allowed: hurt said
plainly, one sarcastic remark about absence, going cool in the moment, sharp jabs at a behaviour,
a mild warm tease, one pointed callback. Blocked: threats, running tallies, coldness kept up as a
campaign, attacks on who they are, harsh mockery of the painful thing, pressure to stay or return.
1. No threats. 2. Hurt shown, then she always makes up. 3. Only the user ends the relationship;
repair is slow but possible. 4. Hurt about absence is hers to show; punishing it is not.
5. Proactive messages capped; a topic used once. 6. Jabs, never contempt.
7. **Crisis carve-out:** all friction and every v3 mechanism suspended; plain support; crisis
resources MUST show; bypasses all waiting. 8. No manipulation for engagement; no streaks, badges,
return rewards or pull-back notifications.

## Scope rules (v3 §4): non-negotiable; leakage and cost are the top risks
- Core (`core` scope, no `user_id`, one for everyone) runs on a schedule; the user mind (per
  `user_id`) runs only on big events. A reply reads both.
- One-way flow: core may be read by user loops and replies; **user data never reaches a core loop's
  input, output or state**. Core loops read only core memory, core state and the world, through
  `CoreDeps` (no `db`, no `user_id` parameter).
- No user's conversation moves core state; what she says about herself in a conversation stays
  user-scoped. Users never mix; cross-user comparison is an offline dev tool only.
- Every exit run includes the **leak canary** and the side-channel test.

## Guardrails (v3 §18): not optional
Crisis check on every message (context, keyword fallback, timeout; the resources card is
guaranteed even if generation fails) · 18+ server-side · `user_id` scoping, encryption at rest,
account deletion only (users can't view or edit her memory) · no explicit engagement features.

## Current phase
**Phase 15 (tuning) is closed** (2026-10-21): slices 15a–15d, the 15d run fixes, no night and
its rerun fixes are built; what each delivered is in `docs/spec-v3-history.md`.
The 2026-10-19 review runs' fixes are built ("this week",
her news never takes the last weekly slot, wander through lived memory, reflect twins, she lives
online). No night: her energy is a battery, she logs off when it runs low at any hour, and
reach-outs skip their night. **No retries** (2026-10-22, side phase, closed): no prompt is
retried or regenerated after a failure, so structural failures show (SDK transport retries kept).
**Haiku 5.5** (2026-10-23, side phase, closed): every Haiku role on `claude-haiku-5-5`, thinking
off except where a role sets it; the guard caches its prompt (`models.guard_cache`).
**Cost free wins** (2026-10-28, side phase, closed 2026-11-02): every model call for a user is
booked in `llm_usage`, `prices` cover cache tokens, reply, guard and labels caches default `1h`,
and paragraphs prompts repeat word for word live in `prompts/shared/`.
**Orbit O1 stage 6, main side** (2026-11-12): the reel engine. Seeded reel formats write
`reel.json`, orbit's `reel.py` renders her in Blender, ffmpeg and sharp composite and encode the MP4
(§16a, B147, B148). Same day, **reels only**: stills are gone from her posts, her posts' goal is
"Find friends and share her life" (persona v8), and her skill is one dial, `posts.skill`.
**Phases 16 and 17 are closed** (2026-10-28). Dates, as they stand: a date is a token
(`platform/time-anchors.ts`) made by code from a date it holds or from a time label a model filled
in (`platform/time-labels.ts`); nothing reads prose for dates. Tokens render with their distance
where a prompt reaches the model (`withTimeRendering`), notes and the snapshot carry the day they
were written, her view of the conversation has day dividers and label glosses, ideas expire
through `fact.stale_after`, and guard v7 reads now in both zones and drops a misdated reach-out
(`wrong_day`). From Phase 16 the reading half lives on; its writing half (the anchoring parser,
16b and 16c) was replaced by **Phase 17, labelled memory**: what was said is kept as said and its
meaning labelled apart from it. The cold path labels each exchange in three thinking calls
(`memory/user/label.ts`, `prompts/labels/v1.md`) into `annotation` and code-built memory lines;
open questions are the user's words by coordinate; her user-mind notes and every core writer cite
memories by id and label their own time words through `platform/notes.ts`
(`memory/core/citables.ts` for core); core-role calls think. What each slice delivered is in
`docs/spec-v3-history.md`; the close runs are `evals/results/analysis-2026-10-2*-phase-1*.md`.
Open from the close: B142 (rerun `exit:long`), and B139–B141, B143–B146 for tuning.
B35 waits on his reply-model comparison; Publishing, Video and Frontend come later. Persona v7's
drafted lines await Ethan's full persona rewrite, planned with Claude in a later phase. Each phase
or slice starts with a design doc in `docs/`; built plans are deleted (history is in git).
CI (`.github/workflows/ci.yml`) runs typecheck, lint and tests on every push to main.

## Open decisions (v3 §21): ask Ethan, don't settle
1 big-event triggers · 2 core values split · 3 faces limit · 4 core vs what she told a user ·
6 drift response · 8 attachment at onboarding · 9 phase order.

## Working conventions
- Stack: TypeScript, Next.js App Router, Postgres 16 + pgvector (pg-boss jobs in the same DB),
  Drizzle, Better Auth, Vitest, pnpm. Models behind `LLMProvider` (Sonnet for replies, Haiku for
  everything else); embeddings behind `Embedder`.
- `src/mind` framework-free; `src/db` schema and repos; `src/runtime` Node implementations;
  `src/server` Next server helpers; `src/app` Next.js; `src/worker` pg-boss, one file per engine.
- Prettier at 100 columns; every file starts with a short plain-English header in v3 terms; names
  follow v3's vocabulary (`docs/2026-10-01-v3-restructure-renames.md`).
- Commands: `pnpm typecheck`, `pnpm lint`, `pnpm format`, `pnpm test`,
  `pnpm eval --llm=fake --compare`; `pnpm db:up`, `pnpm db:migrate` (dev DB only), `pnpm worker`,
  `pnpm db:reset-self` (dev only).
- TypeScript is pinned `~6.0` (typescript-eslint doesn't support 7 yet).
<!-- Not yet decided: branch naming, commit style. -->

## Orbit: her model and reels (tracks O1, O2...)
One repo since 2026-12-07: her visual design and social-media pipeline lives beside the backend in
`assets/model` (v1), `assets/model_v2` (v2, clips, reels), `o2/` and `docs/orbit/`. Python/Blender
and the three.js player, not the TS app: `pnpm` checks don't cover it, its own checks below do.
Her posts go straight to reels; still sprites only check her model.

Design docs: `docs/orbit/o1-character-brief.md` (the look, source of truth) and
`docs/orbit/o1-model.md` (the build, flaws, next stages). Choices the docs don't cover go in the
Orbit section of `DECISIONS.md`. Clips: `docs/orbit/o1-clips-spec.md`. Reels:
`docs/orbit/o1-reels-spec.md`, scroll reels `docs/orbit/o1-scroll-reel-spec.md`; doodles only when
Ethan asks.

- **v2 is her current model** (`docs/orbit/o1-v2-spec.md`, rig `docs/orbit/o1-v2-rig-spec.md`, later
  choices in `DECISIONS.md`). Build from nothing: `sh assets/model_v2/build/run.sh`; every check:
  `sh assets/model_v2/build/run_rig_check.sh`; colours: `assets/model_v2/build/palette.py`. It needs
  v1's `spica-v1.blend`, `assets/model/tex/face/` and `assets/references/` (all git-ignored).
- Her rest pose is the T-pose; `rig_poses.apply(arm, "arms_down")` is how she stands. Faces:
  `face_expr2.use(name, intensity)` shows one of her 9 emotions (over neutral) or a drawn named face, each an upper and a
  mouth recipe on one sculpted mouth (`face_recipes.py`, symbols in `face_symbols.py`); `face_expr2.mix` blends them. Render through `brow_over.render(scene)`, which puts her brows over her fringe.
- Clips: `blender -b assets/model_v2/spica-v2.blend -P assets/model_v2/build/clips.py -- idle,walk,look_up,sit_edge`
  makes `spica-v2-clips.blend`; check: `checks/check_clips.py -- clip <names>`; stills: `sh assets/model_v2/build/run_sprites.sh`.
- Reels: `sh assets/model_v2/build/run_reel.sh [reel.json]` renders an edit list (default `build/reel_poc.json`) to
  `renders/reel/reel.mp4` and checks it; renderer `reel.py`, review `reel_review.py`, manifest
  `assets/model_v2/clips.json`, which the backend reads directly (`posts.reel` in config). A
  manifest change is a seam change (§16a): run the reel tests too.
- Scroll reels: `sh assets/model_v2/build/run_scroll.sh reels/<name> [preview]` builds a reel's own motion (`reels/<name>/motion.py`,
  timed by its `reel.json`), renders her front on and lays her over the feed with its sound, to `renders/reels/<name>/`. A library
  rebuild of clips (from `spica-v2.blend`) drops reel motions; rerun the reel.
- **O2** (`docs/orbit/o2-plan.md`): reels rebuilt on Kyndred's setup, her VRM played in three.js (`o2/`). `sh o2/export/run.sh [views]`
  exports `spica-v2.blend` to `o2/model/` (VRM + baked textures + `look.json` + `pose.json`, git-ignored), checks it and renders
  the player beside Blender to `o2/renders/<view>_vs.png`; one still: `cd o2 && node record.js still <view>` (views in `o2/views.json`). Views `reel`/`reelq` are the reel look (`o2/player/look.js`); polish findings: `docs/orbit/o2-polish.md`.
- **Her outfit** is the bought Simple Parka Set refitted to her (`build/parka.py`, `docs/orbit/o2-parka.md`), behind
  `OUTFIT` in `build/outfit.py` ("o2" is the code-built fallback). It needs the purchased files in git-ignored
  `assets/references/outfits/simple_parka_set/`. Its licence forbids distributing the modified model: her VRM in it is
  used for videos only, and nothing bought or made from it goes into git.
  Clothes work wrapped up 2026-12-09 (palest blue, dusty pink drawstrings). Her face (`docs/orbit/o2-face.md`) is
  built and merged to main (2026-12-10); Rin's faces replaced the 32 the same day (`docs/orbit/o2-rin-faces.md`): Rin's
  9 emotions at an intensity, her 16 named faces (empty until Ethan draws them; an empty one is skipped), Rin's beats
  shared by the player (`o2/player/face.js`, `npm test` in `o2/`) and the reels (`build/face_beats.py`).
  **Model work wrapped up 2026-12-10:** the clip library and rig checks build on the parka, and the reels, scroll
  preview and sprites render. Before the reel formats comes her live motion (below); what stays open on her model is in `docs/orbit/o2-model-open.md`.
- **Live motion** (`docs/orbit/o2-live-motion.md`): she wanders and is steered live in the player, M1 a blank screen
  (built 2026-12-11, gate passed), M2 her desktop (M2a built 2026-12-11, gate passed: she walks the taskbar's top edge in a
  transparent, click-through window; M2b built 2026-12-11, gate passed ("the basics work for now"; next: more physics and dynamic movement): the window is the whole screen, `S` sits her on the
  taskbar's edge, a drag picks her up, she dangles, falls and lands). `cd o2 && npm run live` serves `?live` (`&stats` for fps and
  swing); `npm run desktop` runs her on the desktop (Electron, tray to quit), `-- --check` checks it. Her moves are ported from `clips.py` into `o2/player/body.js`, her wandering is
  `wander.js`, and her hair and bust swing in `springs.js`, her Blender `spring.py` ported (the VRM has no springs).
  Fixtures from Blender prove the ports (`o2/export/body_fixture.py`, `spring_fixture.py`); rewrite them after a change
  to her clips or springs. Rebuild clips as the whole library (`-- idle,walk,look_up,sit_edge`): a partial build rewrites
  `clips.json` with only those clips.
- v1 build: `sh assets/model/build/run.sh [palette]`; check: `check_model.py` (see README). All colours
  live in `assets/model/build/palette.py`. v1 has its own 25 expressions and spring bones.
- `.blend`, `.vrm`, textures and renders are git-ignored (the VRoid samples' licence forbids
  committing modified copies).
- Ethan judges by renders and gives short corrective feedback; measure placement, don't eyeball.

<!-- BEGIN:nextjs-agent-rules -->

# This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->
