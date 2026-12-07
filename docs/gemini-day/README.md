What is kept from the Gemini day (2026-12-05) after the Gemini work was dropped, and what was done with each part.

# Gemini day: what was kept

On 2026-12-05 the backend ran on Gemini for a day of free credits (`gemini-tuning-design.md`). On
2026-12-07 Ethan called the Gemini work obsolete. These findings are kept because most of them are
about the backend and her voice, not about Gemini.

## Where things are

- **These docs:** the run report, the core-run findings, the voice-angle eval, the human texting
  reference and the day's design, as they were written. Paths inside them point to the old branch
  (`docs/2026-12-05-*.md`) and to `evals/results/...` files.
- **The code, configs and prompts** (the Gemini provider, `config/gemini*.json`, reply v20–v23,
  how-to-text v2, the four `voice-angle-*` eval scripts) are only in git at the tag
  `gemini-day-2026-12-05`. Run `git show gemini-day-2026-12-05:prompts/reply/v22.md` to read one.
- **The raw run records** (the 2026-12-05 call logs, reviews and traces in `evals/results/`) are
  gone. They were deleted while the folders were merged, so the evidence quoted in these docs can't
  be opened again.

## What was done with each finding

| Finding | Decision |
|---|---|
| The rounding fix for her needs in the life-event prompt (`src/mind/world/events.ts`) | Brought onto `main`: it isn't specific to any provider. |
| Backend bugs B149–B153 (run report, "Proposed backlog items") | Added to spec §25 so they're tested on Claude. Bugs that only showed up on Gemini (bugs 1, 2, 4, 5, 6) are not carried over. |
| Voice findings and reply v22 (the report recommended it) | Not adopted. They feed the planned persona rewrite as input, and v22 can be read at the tag. Whether v22 helps on Sonnet was never tested. |
| The human texting reference | Kept as the yardstick for judging her replies. |
| The Gemini provider, overlays and timeouts | Dropped. They stay at the tag only. |
