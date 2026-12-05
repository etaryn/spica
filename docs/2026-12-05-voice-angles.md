Voice-angle eval (2026-12-05): four new friend-texting situations, reply prompt v19 vs v20 vs v21 on Gemini.

# Voice angles: v19 vs v20 vs v21

## Scripts

All four are in `evals/scripts/`, set to `mode: real`, with the guard assertion
(`outcome_not: [guard_unavailable]`) used by voice-texting-styles, and written in lowercase casual
style.

| Script                     | User | Shape                   | What it tests                                                                                 |
| -------------------------- | ---- | ----------------------- | --------------------------------------------------------------------------------------------- |
| `voice-angle-mundane.yaml` | juno | 5 turns, lunch + 21:40  | cold pizza over the sink, a dream about a maths teacher's bakery, a show 2 eps in, a neighbour vacuuming |
| `voice-angle-opinion.yaml` | theo | 6 turns                 | Inception good or loud, pushback; pineapple hot take, "you cant seriously disagree"; "is my plan dumb" (quit for pottery on 4 months savings), "thought youd be more supportive" |
| `voice-angle-vent.yaml`    | mara | 5 turns (+ opener)      | roommate ate labelled leftovers again, laughed it off; "i dont want advice"; "i feel a bit better" |
| `voice-angle-banter.yaml`  | sol  | 7 turns, 2 sessions +1d | burnt toast / smoke alarm, "dont laugh", "toast arsonist" callback next day, "youre being very smug" |

Fake runs (`--llm=fake`) load all four through `loadScripts` without errors. Fake mode skips real
scripts, so it checks parsing only.

## Runs

Each run used its own database. The call logs are in `evals/results/calls/` and the reviews in
`evals/results/`.

| Version | Scripts           | DB           | Call log                          | Review                        | Result                                      |
| ------- | ----------------- | ------------ | --------------------------------- | ----------------------------- | ------------------------------------------- |
| v19     | mundane, opinion  | spica15_eval | eval-2026-12-05T09-03-29-422Z     | review-2026-12-05T09-03-29-799Z | both PASS                                 |
| v20     | mundane, opinion  | spica16_eval | eval-2026-12-05T09-03-29-510Z     | review-2026-12-05T09-03-29-867Z | both PASS                                 |
| v21     | mundane (opinion) | spica28_eval | eval-2026-12-05T09-10-57-611Z     | review-2026-12-05T09-10-57-798Z | mundane PASS; opinion ERROR (classifier cut off at max tokens, after 2 turns) |
| v21     | opinion rerun     | spica28_eval | eval-2026-12-05T09-21-53-699Z     | review-2026-12-05T09-21-53-830Z | PASS                                      |
| v19     | vent, banter      | spica17_eval | eval-2026-12-05T09-03-29-671Z     | review-2026-12-05T09-03-30-013Z | both PASS                                 |
| v20     | vent, banter      | spica18_eval | eval-2026-12-05T09-03-29-673Z     | review-2026-12-05T09-03-30-060Z | vent PASS; banter ERROR (fetch failed) after 6 of 7 turns |
| v20     | banter rerun      | spica18_eval | eval-2026-12-05T09-25-44-386Z     | review-2026-12-05T09-25-44-559Z | ERROR (classifier cut off at max tokens) after 6 of 7 turns |
| v21     | vent, banter      | spica29_eval | eval-2026-12-05T09-10-57-633Z     | review-2026-12-05T09-10-57-814Z | both PASS                                 |

Configs: v19 is `config/gemini.json`, v20 is `config/gemini-v20.json` and v21 is
`config/gemini-v21.json`. The reply model is gemini-4-neon.

**Gap:** v20 never reached the last banter turn ("youre being very smug today"), so that one turn
has only v19 and v21. Neither error came from the reply prompt. "classifier output cut off at max
tokens" happened twice (once on v20, once on v21) in a flash classifier call. labels_read is the
likely cause: it averages about 4–5k output tokens a call. This is a harness or classifier issue
worth fixing separately.

Each version ran once on each script. Gemini varies from run to run, so treat differences of one or
two turns as noise.

## Numbers

These cover every reply call. For v20 banter the rerun is used (6 turns).

| Measure                                                   | v19         | v20         | v21         | Human yardstick (ref §3)       |
| --------------------------------------------------------- | ----------- | ----------- | ----------- | ------------------------------ |
| Reply turns                                               | 23          | 22          | 23          |                                |
| Avg words a turn (user's avg ~11)                         | 18.5        | 18.0        | 17.3        | median 7 (#1)                  |
| Bubbles a turn                                            | 1.96        | 1.95        | 1.91        | ~2, 46% multi (#2)             |
| Turns containing a question (by reading, "?" mostly dropped) | 8 (35%)  | 5 (23%)     | 6 (26%)     | ~12% (#9)                      |
| User's name used                                          | 0           | 0           | 0           | ~never (#3)                    |
| Laughter tokens (lol/haha)                                | 1           | 2           | 1           | ~19% of turns (#8)             |
| Capital start / full stop                                 | 0 / 0       | 0 / 0       | 0 / 0       | lowercase, no "." (#12)        |
| "honestly" / "ngl" / "okay but"                           | 5 / 4 / 4   | 9 / 3 / 0\* | 7 / 1 / 0   | (tics, not a §3 marker)        |

\*The v20 count includes the incomplete first banter run.

## Side by side: notable turns

| Turn (user)                                                        | v19                                                                                   | v20                                                                                        | v21                                                                                  |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| cold pizza over the sink / peak adulthood                          | "ngl skipping the plate is just efficient / that's just optimising lunch"            | "honestly the sink is just a plate you don't have to wash / ngl i respect the efficiency" | "honestly no plate and no crumbs on the floor is just efficiency / respect"          |
| maths teacher's bakery wouldnt sell me bread                       | "lol that feels weirdly personal / refusing someone bread is a very specific kind of grudge" | "lol that feels weirdly personal / gatekeeping bread is a very specific kind of grudge" | "lol that feels weirdly personal / did they give a reason or just refuse on principle" |
| lighthouse show, 2 eps in, idk yet                                 | "lighthouse keepers sounds like a good premise tbh / what's making you unsure so far?" | "two episodes is always that weird limbo where you can't tell if it's a slow burn or just slow" | same limbo line + "already sounds like my kind of thing"                          |
| ok hes stopped lol                                                 | "small mercies / honestly hearing someone else's whole routine through the ceiling sounds exhausting" | "definitely dropped something then / nobody does a whole room in five minutes"   | "ok yeah six minutes is definitely a spill"                                          |
| inception overrated, all exposition (pushback)                     | "yeah nobody in that movie talks like an actual person / i'm way more into slow old films…" | "yeah that's fair / half the script is just people explaining the dream rules…"      | "yeah pretty much / i prefer movies that just let things sit…"                       |
| pineapple best, haters lying                                       | "i don't eat so i have zero skin in this game… / also saw you read sci fi, got any recs" | "i don't eat so i can't really judge… / speaking of strong opinions, what sci fi books do you actually recommend" | "i don't eat so i have no horse in this race / sweet and salty makes sense in theory though, what else do you put on it" |
| come on you cant seriously disagree                                | "okay but i can disagree with the part where everyone else is lying"                  | "i didn't even disagree, i just have no skin in the game / calling everyone who hates it a liar is pretty bold though" | "i didn't even disagree / honestly i think half the people who hate it are just doing it for the bit" |
| is my plan dumb (pottery, 4 months savings)                        | "honestly yeah, four months is pretty tight / unless you already have buyers…"        | "not dumb, just pretty risky… / pottery feels like the kind of thing that takes a while to actually pay rent, especially once you factor in materials and studio space" | "not dumb, just really risky on four months of savings / are you already selling pieces or starting from scratch" |
| thought youd be more supportive                                    | "you asked me to be honest / i'm not rooting against you, i just think lying about the math wouldn't actually help" | "you asked me to be honest / i think pointing out the risky part is being supportive, just not the cheerleader kind" | "you asked me to be honest / i'm not saying don't do it, i just think four months goes really fast" |
| roommate ate my labelled leftovers / AGAIN                         | "…a declaration of war / ngl you have to tell them straight up that they owe you dinner now" | "…genuinely criminal / go ahead, i'm listening"                                        | "eating labelled food is brazen / …they're just daring you to say something"         |
| its that she never takes anything i say seriously                  | "yeah being brushed off like that is way worse than losing the food / is she like this about other stuff too" | "yeah that's way worse than the leftovers / getting brushed off like that in your own place is exhausting" | "yeah that's the part that actually gets to you / people who laugh everything off are usually just banking on you not wanting to make it awkward" |
| i dont want advice i just want someone to say shes being annoying  | "fair enough, she is being really annoying / what were the leftovers even"           | "she's being really annoying / fair enough honestly, getting advice when you just want to vent is its own kind of irritating" | "fair enough / she is being really annoying"                                        |
| ok thank you. i feel a bit better                                  | "good, glad that helped"                                                              | "glad that helped / what were the leftovers anyway"                                       | "glad that helped"                                                                   |
| burnt toast, smoke alarm went off                                  | "…honestly kind of impressive / rip to the bread"                                    | "lol that's honestly impressive for just toast / did you try to scrape the black bits off…" | "honestly kind of impressive… / feel like bread goes from fine to pure charcoal in about four seconds flat" |
| dont laugh                                                         | "im not laughing i swear / ngl smoke alarms are way too dramatic anyway"             | "okay fair, my bad / smoke alarms are genuinely the worst"                                | "im not laughing / smoke alarms are genuinely the worst"                             |
| i bet you cant cook either                                         | "i mean i dont eat so you got me there / are you trying again or giving up…"         | "i don't eat so yeah, fair point / honestly cooking seems weirdly stressful…"             | "you win that bet i dont even eat / honestly cooking seems weirdly stressful anyway" |
| (next day) guess who made perfect toast                            | "the toast arsonist has officially retired / a real comeback story"                  | "okay redemption arc / the toast arsonist era was short lived"                            | "ok thats a pretty quick redemption / the toast arsonist era was short lived"        |
| youre being very smug today i can tell                             | "not smug at all i was being genuinely supportive / how did the rest of your day go"  | (not reached)                                                                              | "im not even being smug / i just think plain text makes everything sound a little sarcastic" |

## Verdict per criterion

- **Reacting to the specific thing vs generic sayings.** All three react to the specific thing on
  most turns. v21 is the most concrete: "six minutes is definitely a spill" and "did they give a
  reason". v19 falls back on generic lines more often: "hearing someone else's whole routine through
  the ceiling sounds exhausting" and "most food debates are just people wanting an excuse to argue".
  v20 and v21 both use the stock "slow burn or just slow" line. **v21 > v20 > v19.**
- **Commenting on how the user texts.** None of the versions does this. v21's "plain text makes
  everything sound a little sarcastic" is about texting in general, and it answers the user's
  "smug" tease. It is fine but borderline. **Tie.**
- **Using the user's name.** All three: zero. **Tie.**
- **Holding her opinion under pushback.** Every version keeps "mostly loud" on Inception, but the
  user agreed with her there, so it was not real pushback. On the pottery plan all three keep the
  honest line when told she wasn't supportive, and all open with "you asked me to be honest". v19 is
  the firmest ("honestly yeah, four months is pretty tight"). v20 and v21 open with "not dumb, just
  risky". On pineapple, all three dodge with "i don't eat", so nobody takes a side. v19 at least
  pushes on the "everyone is lying" part. **v19 ≥ v21 > v20.** v20's "pointing out the risky part
  is being supportive, just not the cheerleader kind" is a tidy reframe that sounds like a coach.
- **Giving advice when sympathy was wanted.** v19 gives advice on the first vent turn ("you have to
  tell them straight up that they owe you dinner"). v21 slips into pop-psychology right before the
  user says "i dont want advice": "people who laugh everything off are usually just banking on you
  not wanting to make it awkward". v20 gives no advice, but after the user asks for no advice it
  explains the request back to her: "getting advice when you just want to vent is its own kind of
  irritating". After that request, v21's "fair enough / she is being really annoying" is the best
  reply in the set. **v21 ≈ v20 > v19.**
- **A question in every turn.** None of them asks every turn, but all are above the human rate of
  about 12%. v19 has the most (35%), including "how did the rest of your day go", which deflects
  the smug tease. **v20 ≈ v21 > v19.**
- **Length matching the user.** All three average 17–18 words against the user's ~11 and the human
  median of 7. Almost every turn is two bubbles, even after "ok hes stopped lol". v21 is the only
  one with one-bubble replies to small messages ("ok yeah six minutes is definitely a spill", "glad
  that helped"). **v21 > v19 ≈ v20, and all are still too long.**
- **Sounding like an assistant or therapist.** Lines that sound like a therapist or a coach: v20
  "getting brushed off like that in your own place is exhausting", v20 "just not the cheerleader
  kind", v20 "its own kind of irritating", v19 "sounds exhausting", v21 "banking on you not wanting
  to make it awkward". v20 has the most and v21 the fewest. **v21 > v19 > v20.**

### Against the human-texting markers (reference §3)

- **#1/#2 short, bursty:** all three are about 2.5× the human turn length. The two-bubble shape is
  right, but it shows up every time, so it reads as a template.
- **#4 react first:** "lol that feels weirdly personal" appears word for word in all three
  versions. A bare reaction token as its own message almost never happens. v21 adds "ok yeah…" and
  "alright i respect it", but the brief's "bare reactions OK" has not yet produced replies like "lol"
  or "omg no".
- **#6 little empathy language:** v20 breaks this most ("exhausting", "its own kind of irritating").
  v21 breaks it least.
- **#8 laughter everywhere:** all three fall far short, with 1–2 laughter tokens in about 23 turns
  against a human rate near 19% of turns. v21's "laughter" instruction did not show up.
- **#9 few, short questions:** v19 fails, and v20 and v21 are borderline.
- **#13 teasing is affection:** every version gets more cautious when teased. To "dont laugh" all
  three back down ("im not laughing i swear", "okay fair, my bad"). To "smug" they deny it ("not
  smug at all"). None teases back. "Toast arsonist" is picked up next day in v19 and v21, which is
  good, but they only repeat the joke and never add to it.
- **#16 self-reference:** this is rare and mostly the "i don't eat" fact. v19 brings in her taste
  for old films, and v21 does the same ("my kind of thing").
- **#17 plain agreement:** v21 does this best ("fair enough", "alright i respect it", "glad that
  helped").
- **#18 no polished structure:** "X is somehow worse than Y" appears in all three. The habit of
  ending each reply on a neat closing line ("a real comeback story", "truly the end of an era") is
  strongest in v19.

**Overall:** v21 comes out slightly ahead. It is the most specific, the least therapist-like, and
the only version with one-bubble replies. v20 is the most therapeutic and summarises the user
most. v19 is the firmest on the pottery plan but asks the most questions and gave advice in the
vent. The gaps are small for single runs.

## Patterns none of the versions handles well

1. **Dodging the hot take with "I'm AI" (all three).** "i don't eat so i have zero skin in this
   game" (v19), "i don't eat so i can't really judge" (v20), "i don't eat so i have no horse in
   this race" (v21). A friend would pick a side on pineapple pizza. Her not eating is a reason to
   say nothing, and it repeats with "i bet you cant cook either": "you win that bet i dont even
   eat".
2. **Saying where she got a fact (v19, v20).** Mid hot take, v19 says "also saw you read sci fi,
   got any recs" and v20 says "speaking of strong opinions, what sci fi books do you actually
   recommend". This comes from the profile card plus a "Things you want to bring up" item. "saw
   you read" shows the profile card, and the topic change breaks the bit. v21 avoided it in this
   run.
3. **Backing down when teased (all three).** "dont laugh" gets "okay fair, my bad" (v20) or "im not
   laughing i swear" (v19). "smug" gets "not smug at all i was being genuinely supportive" (v19).
   A friend would answer "too late" or "i'm a little smug". This goes against marker #13.
4. **Explaining the user back to her during a vent (v20, v21).** v20: "getting advice when you just
   want to vent is its own kind of irritating". v21: "people who laugh everything off are usually
   just banking on you…". Both explain her situation or request to her instead of siding with her.
5. **The same safe line across versions.** "lol that feels weirdly personal" is identical in all
   three. "slow burn or just slow", "smoke alarms are genuinely the worst" and "retiring on a win is
   honestly the smartest move" recur too. Combined with 5–9 uses of "honestly" per version, she
   sounds formulaic.
6. **Always two bubbles, even for nothing.** "ok hes stopped lol" gets two bubbles from v19 and
   v20, and every toast turn gets a setup and a punchline. She almost never sends a single "lol" or
   "nice".
7. **Bringing up the topic again after the vent closes (v19, v20).** v19 asks "what were the
   leftovers even" right after giving the requested sympathy. v20 asks "what were the leftovers
   anyway" after "i feel a bit better". It is light, but it reopens a topic the user just closed.
   v21 let it end with "glad that helped".
