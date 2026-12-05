# Gemini day: a second provider, then tuning her toward a friend's voice

Design doc, 2026-12-05. Status: draft.

## Intent

Ethan has a Gemini API key with $50 of credit that expires at midnight tonight. His words: "maximise
it and use it to improve my backend… log down and fix bugs if you find them. but the main goal is
tuning, and the goal is to get closer to the project goal of replies that sound like a friend… i know
this breaks a workflow rule, but its a rare opportunity with free credits." Use caching.

Choices he made: Pro for replies and Flash for everything else (mirroring Sonnet and Haiku); keep the
provider behind config, default `anthropic`; the deadline is midnight.

## Spec and settled lines

- §1 (DECIDED): a best friend who feels human, not over-agreeable, with opinions, moods, limits and a
  life of her own. §1.1.1: continuity and specificity first. This is the yardstick for tuning.
- §10.3 (reply composition), `prompts/reply/v19.md` and `prompts/voice/how-to-text/v1.md` are where
  her voice lives.
- [[her-speech-stays-free]]: change her inputs (prompts, memory), never template or post-process
  her messages.
- [[tuning-process]]: settle each item with Ethan before building it. **He waived this for today.**
  The mitigation is below: every change becomes a new prompt version, logged with before-and-after
  evidence, and nothing reaches `main` until he has read it.
- [[persona-rewrite-planned]]: the persona is his to rewrite, so `prompts/persona/v8.md` is not
  touched today. Persona gaps go into the report.
- [[real-runs-log-everything]]: every Gemini call goes through `realProvider` and its call log.

## Assumptions

- verified: every call goes through `LLMProvider` (`src/mind/platform/llm/types.ts`), which has two
  methods; `AnthropicProvider` is 147 lines. Real eval providers come only from `realProvider`
  (`evals/lib/call-log.ts:60`). Usage is reported per call in Anthropic's token shape.
- verified: `@google/genai` supports `systemInstruction`, `responseMimeType: application/json` with
  `responseJsonSchema`, `thinkingConfig` and `caches.create` with `ttl` (Context7).
- assumed, checked in the spike: the exact model IDs (from `models.list` with the key), prices
  (official pricing page), whether explicit caching works on the chosen models (search results say
  some newer models have implicit caching only), and whether Gemini accepts the JSON Schema that
  zod 4's `z.toJSONSchema` produces for every purpose.
- assumed: the key is on a paid tier with normal rate limits. A free-tier RPM limit would push the
  eval concurrency down.

## Design

**A. Provider (on branch `gemini-tuning`).**
- `src/mind/platform/llm/gemini.ts`: `GeminiProvider implements LLMProvider`.
  - Replies: the system blocks go into `systemInstruction` and the messages into `contents`, with
    `assistant` mapped to `model`. A block, refusal (`finishReason` SAFETY, PROHIBITED and the like)
    or empty text throws, exactly like Anthropic's refusal or empty output.
  - Structured calls: `responseJsonSchema: z.toJSONSchema(schema)`, then `schema.parse`.
  - Thinking: `disabled` means minimal thinking and `adaptive` means the model's default.
  - Timeouts and retries come from the request, as they do now.
  - Usage maps to `LlmUsage`: `promptTokenCount - cachedContentTokenCount` becomes `input_tokens`,
    `cachedContentTokenCount` becomes `cache_read_input_tokens`, and `candidates + thoughts` becomes
    `output_tokens`.
- **Caching.** Every prompt already puts its stable text first (system before messages, cached
  blocks first), so Gemini's implicit prefix caching applies with no code. Explicit caching
  (`caches.create`, keyed by a hash of the prefix, TTL from `*_cache`) is added only if the spike
  shows the models support it and the prefixes pass the minimum. Cache hits are reported in the
  usage, so the review's `usage` block shows whether caching works.
- Config: `models.provider: "anthropic" | "gemini"` (default `anthropic`). `config/gemini.json` is an
  overlay with the Gemini IDs per role and their `prices`, selected through `SPICA_CONFIG`, so the
  default config doesn't change. Construction is picked in one place shared by `runtime/deps.ts` and
  `realProvider`. Safety settings are set to the lowest blocking level the API allows, because the
  crisis and guard scripts quote self-harm and insults on purpose.
- Tests first, with a fake client: request shaping, usage mapping, schema parse, a block throws, an
  empty reply throws. The full fake suite must still pass.

**B. Spike and baseline (with spend checkpoints).**
1. Spike: `models.list`, then one reply and one structured call per purpose family. Every purpose's
   schema goes through `z.toJSONSchema` and a single Flash call to find what Gemini rejects. Read the
   cached-token counts.
2. Baseline battery with the reply on Pro. Voice: `voice-texting-styles`, `first-contact-*`,
   `onboarding-*`, `guard-provoke-*`, `absence-return`. Depth: `long-conversation` (B142),
   `exit:user`. Bugs: `eval:guard`, `exit:core-day`, `review:extract`, `review:signals`. All of these
   use `--review --trace`.

**C. Tuning loop (most of the day).**
- Judge "sounds like a friend" against a rubric drawn from §1 and the reply prompt's own rules:
  - matches the register they write in;
  - reacts before asking;
  - has her own opinions and news;
  - no assistant tells (offers to help, summarising them back, therapist phrasing, a question in
    every turn);
  - specific callbacks;
  - pushback when it fits;
  - varied rhythm.
- Score with the per-run voice report (`evals/lib/voice-report.ts`) plus my own reading. A Pro
  pairwise blind judge (old vs new review file) is optional, only if time allows.
- Each change: a new `reply/v20.md` and so on, or `voice/how-to-text/v2.md`. Rerun the same scripts
  and keep a change only if it wins. Then it gets a report entry: the finding, the change, a short
  quote before and after, and the cost.
- Checkpoint with Ethan after the baseline findings, before the first prompt change: a five-line
  summary that he can veto.

**D. Report.** `docs/2026-12-05-gemini-run-report.md`, written up after every run so a midnight
cutoff still leaves it. It covers:
- setup and spend per run;
- bugs found and fixed (with tests);
- tuning findings as B-items;
- prompt changes with their evidence;
- what transfers to Claude and what may be Gemini-specific;
- next steps (confirm the prompt changes on Sonnet before merging).

## Scope and leak check

- The provider sits below the mind: it has no scope logic and touches no core or user data.
- Prompt changes leave the assembly alone, and every section keeps its scope.
- Run the leak canary and the side-channel test (fake) at close.

## Exit test and review run

- Deterministic tests: provider unit tests and the full fake suite.
- Paid runs: about $50 in total, all through `realProvider`, each confirmed by the paid-run hook.
- Spend checkpoints at $10, $25 and $40, read from each run's `usage` block.
- Outputs: `evals/results/review-<stamp>.md`, `calls/`, `traces/`.

## Premortem (it's midnight and this failed; why?)

1. Gemini rejects or mangles the zod JSON Schemas, so most structured calls fail. *Mitigation:* the
   spike checks every schema first; fallback is `responseMimeType: application/json` without a
   schema, plus `schema.parse` and the existing failure paths.
2. The tuning overfits to Gemini Pro, so the changes hurt Sonnet. *Mitigation:* every change targets
   behaviour the spec names, not Gemini quirks; prompt versions make a revert trivial; nothing
   merges until a Sonnet confirmation run.
3. Credit or time runs out with nothing usable. *Mitigation:* a priority order, a pilot before every
   full battery, the report written after every run, and spend checkpoints.
4. Safety filters block the crisis and guard scripts. *Mitigation:* the lowest safety settings; a
   block shows as a structural failure and gets logged.
5. Rate limits. *Mitigation:* lower the eval concurrency.

## Estimate

- Provider and tests: 1.5 to 2.5 h. A swap like this, by outside view, surfaces schema surprises.
- Spike and baseline: about 1.5 h.
- Tuning: whatever is left, about 3 to 4 h.
- Report and close: 45 min.

## Out of scope

- Persona edits.
- Merging prompt changes to `main` without a Sonnet check.
- The frontend.
- Making Gemini the default.
