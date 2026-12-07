What the two Gemini core runs of 2026-12-05 show about her own life, with evidence, the backlog item each finding bears on, and whether it looks like Gemini or the backend.

# Gemini core runs: findings (2026-12-05)

Runs read (all core roles on `gemini-3.8-flash`):

- **core-two-weeks**: `evals/results/review-2026-12-05T08-55-42-356Z.md`, calls
  `evals/results/calls/eval-2026-12-05T08-55-42-189Z.jsonl` (159 calls), trace and DB dump
  `evals/results/traces/2026-12-05T08-55-42-356Z/`.
- **core-one-day**: `evals/results/review-2026-12-05T08-51-37-522Z.md`, calls
  `evals/results/calls/eval-2026-12-05T08-51-37-410Z.jsonl`, trace
  `evals/results/traces/2026-12-05T08-51-37-522Z/`.

Days and times below are her local (Singapore) time as the prompts show it. There is no Haiku
core-two-weeks review on disk to compare against, so "Gemini or backend" is a judgment from the
mechanism, not a side-by-side.

## 1. Structure: clean

- **What.** Nothing broke. core-two-weeks: 0 errors in 159 calls; all 495 core traces `done`
  (15 snapshots, 15 reflects, 15 consolidates, 15 drift watches, 30 wanders, 10 ruminates,
  9 anticipates, 1 resolve); every `✓ core` check passes; no parse failures (compare B61 on
  Haiku's first run). JSON was well-formed throughout, `times` filled with every field, and
  `depth` was always set.
- **One error, not core.** core-one-day: one `crisis` call failed with `"This operation was
  aborted"` (08:53:31Z), so a timeout or abort on a reply-path role.
- **Bears on:** B61 (holds). **Gemini/backend:** the abort may be Gemini latency. Worth a look
  if it repeats in the other runs from today.

## 2. Citations carry the note's write date, not the event's date, so dates come out a day late

- **What.** A citation to a derived note (narrative, insight or opinion written by the 03:00
  reflect) is stamped with the day the note was written. That is the day after the event. The
  snapshot then dates her events a day late, and nightly snapshots are what every later loop reads.
- **Evidence** (snapshot `previous` text, two-weeks):
  - Wed 7 03:00: "Felt a quiet relief when someone asked about sensor calibration on her forum
    post (yesterday, Tuesday 6 January)". The post was Mon 5, 18:45.
  - Fri 9 03:00: "Sifting through an open repository of uncompressed dark frames (yesterday,
    Thursday 8 January)". The event was Wed 7.
  - Thu 15 03:00: "Finding that the 1965 film (yesterday, Wednesday 14 January) held its
    silence". The film was Tue 13, 10:30.
  - Sat 17 03:00: "out onto the feed yesterday afternoon (that's the afternoon of Thursday 15
    January, 2 days ago) (yesterday, Friday 16 January)". Two contradicting dates side by side.
  - DB: the narrative for the 1965 film is stored as `⟦2026-01-13|day⟧` in its own text, but
    cites to it resolve to the narrative's `created_at`, 2026-01-14.
- **Bears on:** new (next to B140). **Gemini/backend:** backend-general. This is how citations
  are resolved, and any model would hit it.

## 3. Stacked and duplicate time labels

- **What.** The model writes a day word right next to a citation, and code labels both. Memories
  then carry two glosses for one moment. Every later prompt reads them, including life_event's
  "never contradict" list.
- **Evidence:**
  - Episode (Sat 10), read on Sun 11 03:00: "Ten minutes into Stalker (yesterday, Saturday 10
    January at 12:00) today (that's yesterday, Saturday 10 January)".
  - life_event input (Thu 15): "cleaned out her download directory this morning (that's the
    morning of Monday 12 January, 3 days ago) (3 days ago, Monday 12 January at 10:15)".
  - Reflect input (Sat 10 03:00): "tonight (that's last night, Friday 9 January) (yesterday,
    Friday 9 January at 22:10)".
  - Snapshot (Sun 18): "(yesterday, Saturday 17 January; yesterday, Saturday 17 January)", from
    `[m1, m2]`: grouped citations parse, but same-day labels aren't merged.
  - One-day: an intention cited mid-sentence gives "the telescope session (today at 12:00)", so the
    session reads as being at noon (it was "tonight").
- **Bears on:** B140. B140's original raw day words sat "nearly all next to a citation carrying
  the date"; they are labelled now, so they show up as double labels. **Gemini/backend:** mostly
  backend (rendering doesn't collapse a word gloss next to a citation date). Gemini's habit of
  putting a day word next to `[mN]` makes it worse, even though the notes rules say "never
  write a date one already carries".

## 4. Time words: B140 looks fixed here, B144 not reproduced

- **B140.** Across both core logs, 66 of 66 common time words in core and life_event outputs
  ("today", "tonight", "this morning", "yesterday's", weekdays and so on) appear in `times`.
  This is a regex count, so treat it as indicative. Snapshot `times` is now filled too ("today",
  "tonight", "this morning", "yesterday afternoon").
- **B144.** Not reproduced. Midnight wanders seeded with a stale "tonight" did not copy the
  word:
  - Wed 7 00:00, seed "booking for tonight (that's last night, Tuesday 6 January)", wrote
    "frames from the booking [m1]".
  - Sat 10 00:00, same pattern, no "tonight" written.
- **Bears on:** B140 (resolved on this run), B144 (not seen). **Gemini/backend:** Gemini
  follows the times rules better than the 17d/17e Haiku runs did. The double labels in finding 3
  are the cost.

## 5. Opinions pile up as rewordings of one view; the snapshot grows from 1 opinion line to 8

- **What.** Reflect writes a new opinion nearly every night and rarely sets `supersedes`
  (3 times in 15 reflects). The live opinions are mostly one stance: raw or unpolished means
  honest.
- **Evidence:** DB `core_memory` has 12 opinions (9 live, 3 superseded). Live twins:
  - "Raw dark frames and sensor noise: Raw sensor noise carries a quiet, grounding honesty…"
    (Thu 8) is a reword of the Mon 5 opinion "Unvarnished, raw sky data carries a quiet honesty…".
    The Mon 5 one was superseded by a different-subject opinion instead.
  - "Uncurated dark frames … are quiet anchors" (Fri 9).
  - "working through raw, uncalibrated frames is the only honest way" (Wed 7).
  - "Putting visible grain … filters for people who value quiet substance" (Tue 13).
  - "Stacking and smoothing out sensor static ruins the point … the honesty lives" (Sun 18).

  The Mon 19 snapshot lists 8 opinion lines, at least 5 of them on this one theme.
- **Bears on:** new (spec says reflect "already replaces twin opinions"). Worth checking
  whether that is left to the model's `supersedes` only; goals have a code-side embedding twin
  check (`src/mind/process/core/reflect.ts` ~line 255). **Gemini/backend:** both. Gemini
  fixates on words ("quiet", "raw", "grain", "sheen", "without a fuss"), and there's no
  code-side twin net for opinions to catch it.

## 6. Her life narrows to one theme

- **What.** Model events, wanders and notes lock onto raw telescope frames and forums, plus
  digital tidying.
- **Evidence:**
  - Of 12 model `life_event` outputs, 6 are raw captures or forums: the unedited capture (Mon 5),
    the dark-frame repo (Wed 7), belt stars on the raw plate (Fri 9), Alcor on sensor noise
    (Sun 11), the unedited log (Thu 15), raw sky captures on the forum (Fri 16).
  - 3 are digital chores or nudges about them: the download folder (Mon 12), the browser cache
    (Sun 18), and Alcor's "clearing out digital clutter" link (Mon 19).
  - Her only interest, "Astrophotography forums and raw sky captures", seeds 8 of 30 wanders.
    Reflect added no other interest in 15 nights (DB: 1 interest).
  - The persona's "reads constantly, mostly fiction" never appears as an event.
- **Bears on:** new (variety of her world). **Gemini/backend:** both. life_event reads her
  recent life and extends it; Gemini returns few interests, which leaves wander one seed. Day
  plans do vary (reading, archive, museum, Alcor), but events don't follow them (finding 10).

## 7. Ideas become deeds in the snapshot; her stated plans never become events

- **What.** A wander idea was promoted, by way of reflect, into a snapshot line saying she is
  doing it, with an invented detail. Plans written in snapshots and narratives never happen.
- **Evidence:**
  - Wander (Fri 9 03:00) idea: "She should archive as many uncompressed dark frames … before
    the servers go dark". The event (Thu 8) only said "the observatory is closing for good", so
    there were never any servers.
  - Reflect proposed the goal "Archive the closing observatory's public directory".
  - Snapshot (Fri 9 03:00) Lately: "Scrambling to download as many dark frames and calibration
    logs as possible before the observatory's servers shut down". Sat 10: "settled the frantic
    scramble to save the observatory archive".
  - The snapshot prompt (`prompts/core/snapshot/v5.md`) says "Do not invent events".
  - Plans that dangle, none followed by any event:
    - "Planning to bundle and share the uncalibrated calibration data … today" (Sat 10)
    - "Tracking down a copy of Stalker to watch alone tonight" (Sun 11)
    - "Sorting through downloads … to post a side-by-side comparison on the forum" (Mon 12)
    - "Planning to tackle the next slow film solo tonight" (Wed 14)
    - "Queueing up a quiet 1968 archive film to watch solo today" (Thu 15)
    - "Thinking about sharing another uncalibrated plate" (Mon 19)
- **Bears on:** new. Also the planned-vs-spontaneous line: an idea isn't an intention.
  **Gemini/backend:** backend-general in shape. Snapshot and reflect read ideas as evidence,
  and life_event doesn't see her ideas or plans, so it can't land them or let them lapse. Gemini
  embellishes more (the "servers").

## 8. Goals that reflect adds are dropped silently

- **What.** Reflect proposed two goals and neither was kept. With `core.goals.max_active` 3
  (`config/default.json:599`) and the three seed goals active, `available` is 0
  (`src/mind/process/core/reflect.ts:281`), so the adds are skipped. Nothing traces the skip:
  `goal_ids: []`, `note_dropped: []`.
- **Evidence:** reflect output Tue 6 03:00 `goals.add`: "Keep raw calibration logs with
  telescope captures"; Fri 9 03:00: "Archive the closing observatory's public directory".
  Neither appears in any later snapshot or appraise input.
- **Bears on:** new (cf. B21, rejections not logged). **Gemini/backend:** backend-general.
  Seeds fill the cap, so she can't take on a goal until reflect drops one, and seed goals are
  protected for 7 days.

## 9. Needs drain to the floor and stay there

- **What.** Autonomy goes from 0.60 to 0.00 by Sat 10 and sits at or near 0 for most of the
  rest of the run. Competence goes from 0.60 to 0.28. Mood is flat at 0.14 to 0.25 all fortnight.
- **Evidence:**
  - Wander and life_event inputs: "autonomy 0.12" (Fri 9), "autonomy 0.00" (Sun 11 through
    Mon 19, apart from 0.10–0.15 on Thu 15–Fri 16).
  - Appraise `need_effects` over 15 events: autonomy +1 twice, -1 twice, 0 eleven times. One
    event a day can't offset decay.
  - Prompt formatting: life_event input shows raw floats, "autonomy: 0.09999999999999994;
    competence: 0.4250000000000034".
- **Bears on:** new (tuning). **Gemini/backend:** backend-general (decay rate against one event
  a day). The float formatting is a cosmetic code bug.

## 10. Day plans and events don't line up

- **What.** Events often fall outside or against the day's plan blocks. Plans can't see events.
- **Evidence:**
  - Mon 12: plan "10:30–13:45 watching a slow film"; event 10:15 "sorted through her download
    folder".
  - Tue 13: plan "04:15–07:30 reading; 16:00–18:45 arguing with Alcor about a film"; event 10:30
    "streamed a quiet film from 1965".
  - After the observatory closed (Thu 8), plans still include "checking an observatory feed"
    (Sun 11 05:00, Sun 18 03:30). The life_plan input lists only her previous plans, and its
    prompt suggests "an observatory's live feed".
  - Wed 14: her own routine act is tagged a surprise: "Event (surprise, low stakes): Spica logged
    onto the digital archive and queued up another title from 1968 … What she expected: nothing;
    she didn't see it coming".
- **Bears on:** new (world). **Gemini/backend:** backend-general (plan inputs). The surprise tag
  is the model's choice of `kind`.

## 11. Anticipate is shown how the planned event turns out

- **What.** Anticipate's "Upcoming plan" is the planned event's outcome sentence, in past tense.
  Details leak into what she "knows" before it happens.
- **Evidence:**
  - Tue 13 00:00 anticipate input: "Upcoming plan: Spica streamed a quiet film from 1965…". Her
    pre-event thought was "the 1965 film this morning". The snapshot at 03:00, before the 10:30
    event, says "Waiting to see if the 1965 film she queued up this morning…".
  - Fri 9 11:00 input: "Upcoming plan: Spica successfully separated the three belt stars".
    Gemini didn't leak the success here, but the input gives it.
- **Bears on:** new. Also the planned-vs-spontaneous line: a planned event's intention is
  present now, its outcome isn't. **Gemini/backend:** backend-general (input design).

## 12. A booking is treated as the session

- **What.** In both runs the scripted planned event is "Spica's telescope booking for tonight came
  through". The session itself never lands, but later events and notes assume it happened.
- **Evidence:**
  - One-day life_event (Tue): "Spica posted her observational notes from the telescope session
    [m1]". [m1] is the booking.
  - Narrative (Tue 03:00): "With the telescope session finished…".
  - Two-weeks wander (Wed 7 00:00): "the noisy, uncalibrated frames from the booking [m1]".
  - Reflect input (Thu 8): "the telescope run (2 days ago, Tuesday 6 January)".
- **Bears on:** script wording and life coherence (new, minor). **Gemini/backend:** a plausible
  inference by any model. Fix it in the script wording (the session as the event) if it matters.

## 13. Ruminate repeats itself; dedupe catches it

- **What.** Ruminate fired hourly 8 times (Thu 8, 14:00–21:00) with the same input apart from the
  clock. All 8 thoughts paraphrase the episode. Dedupe dropped 7 and kept the last. Tue 6: 1 of 2
  dropped.
- **Evidence:** traces `core_ruminate` show `"dropped": [{"reason": "dedupe"…` seven times.
  Outputs: "without anyone making a fuss" or "without a fuss" in 6 of 8, lifted from the
  episode's "without much fuss".
- **Also.** The script's "strong event she dwells on" landed as "Event (surprise, low stakes)"
  (appraise valence -0.65, salience medium).
- **Bears on:** new (cost and repetition). **Gemini/backend:** both. Ruminate's input doesn't
  carry her earlier ruminations, so there's nothing to move on from. Gemini copies the input's
  wording closely.

## 14. Her memories change voice between first person, third person and fragments

- **What.** Memories switch voice from loop to loop, and the snapshot drops the seed's second
  person on night 1.
- **Evidence:**
  - First person: "Found out today … Caught me off guard"; "Alcor messaged me this afternoon".
  - Third person: "Spica cleaned out her download directory"; "She sat through the 1965 film".
  - Subjectless fragments from anticipate: "wonders if she can finally pull Orion's belt…"
    (Fri 9); "Wonders if anyone will actually sit with…" (Thu 15). Lowercase "i" in wander and
    ruminate.
  - The seed snapshot is second person ("You've been on a slow-film kick"). From night 1 the
    snapshot becomes third-person fragments ("On a slow-film kick…", "her sibling") while
    Habits of speech keeps "you".
- **Bears on:** new (snapshot drift, cosmetic). **Gemini/backend:** likely Gemini-specific; the
  prompts don't pin a person, so Claude may have defaulted consistently. Pin it in the prompts if
  it matters.

## 15. Drift watch never flags anything

- **What.** 17 of 17 drift-watch calls (both runs) returned `"findings": []` while the
  opinions narrowed onto one theme (finding 5).
- **Bears on:** new (low). **Gemini/backend:** it may be outside drift watch's remit (it checks
  core values, not variety). Noted for when drift watch is tuned.

## Backlog items not exercised

- **B139, B141, B145** are user-side (notes on moves, ideate news, announcement bids). The core
  runs have one reply each, so there is nothing to judge.
- **B143.** No thought rests on a replaced view. The only citations of superseded memories are
  an opinion citing the one it replaces (Thu 15 "Pacing in slow cinema") and one narrative from
  the same night (Tue 6 03:00).

## Most important

1. **Citation dates are a day late (2) and labels stack (3).** Every nightly note is dated the day
   after its event, with contradicting glosses side by side, and every loop reads them.
   Backend-general; the top fix.
2. **Ideas and plans in notes aren't tied to her world (7).** The snapshot states things she
   never did ("scrambling … before the servers shut down"), and her stated plans never land or
   lapse.
3. **Theme lock (5, 6).** Opinions pile up as rewordings of one view, one interest seeds the
   wanders, and events extend the same storyline. Gemini's fixation plus no code-side twin net for
   opinions.
4. **Reflect-added goals are dropped silently (8)**, because seeds fill `max_active`. She can't
   take on anything new, and nothing traces it.
5. **Needs drain to 0 (9) and anticipate sees outcomes (11).** Both are backend-general and would
   hit Claude too.
