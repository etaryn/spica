// The alive layer against Kyndred's numbers in face.config.json: emotions at an intensity over neutral, Rin's beats,
// reactions, blinks, darts, and her lip shapes alone while she talks. A named face still empty (absent from face.json)
// is skipped wherever it is asked for.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createFace, seeded, visemeWeights } from "./face.js";

const config = JSON.parse(await readFile(new URL("./face.config.json", import.meta.url)));
const fixture = JSON.parse(await readFile(new URL("./beats.fixture.json", import.meta.url)));
const face = (kind, name, closure, symbol = false) => ({
  kind,
  upper: "face_" + name,
  mouth: "face_" + name + "_m",
  closure,
  symbol,
  symbols: [],
  iris: 1,
});
// as a drawn face.json would have them: smile_1 closes her lids nearly shut; hau's > < sit on her closed lids
const faces = {
  neutral: face("emotion", "neutral", 0.2),
  happy: face("emotion", "happy", 0.08),
  sad: face("emotion", "sad", 0.58),
  relaxed: face("emotion", "relaxed", 0.45),
  smile_1: face("named", "smile_1", 0.9),
  zito_joy: face("named", "zito_joy", 0.5),
  nagomi_1: face("named", "nagomi_1", 1),
  nagomi_2: face("named", "nagomi_2", 0.6),
  hau_joy: face("named", "hau_joy", 1, true),
};
const VOWELS = ["aa", "ih", "ou", "ee", "oh"];
const start = (seed = 1, shown = faces) =>
  createFace({ config, faces: shown, random: seeded(seed) });
const steps = (f, seconds) => {
  let w;
  for (let t = 0; t < seconds - 1e-9; t += 1 / 30) w = f.step(1 / 30);
  return w;
};

test("blinks land 2.2-5.5 s apart, some doubled", () => {
  const f = start();
  const starts = [];
  let before = 0;
  for (let i = 0; i < 120 * 30; i++) {
    const b = f.step(1 / 30).weights.blink ?? 0;
    if (b > 0.5 && before <= 0.5) starts.push(i / 30);
    before = b;
  }
  const gaps = starts.slice(1).map((t, i) => t - starts[i]);
  assert.ok(
    gaps.every((g) => g < 5.6),
    "no gap over 5.5 s",
  );
  assert.ok(gaps.filter((g) => g > 2.1).length > 10, "most gaps are 2.2 s or more");
  assert.ok(
    gaps.some((g) => g < 1),
    "some blinks are doubled",
  );
});

test("a lid-closing face scales the blink down", () => {
  const f = start();
  f.accent("smile_1", 60);
  steps(f, 1);
  let peak = 0;
  for (let i = 0; i < 30 * 30; i++) peak = Math.max(peak, f.step(1 / 30).weights.blink ?? 0);
  assert.ok(peak <= 0.1 + 1e-9, `blink peak ${peak} under smile_1 (closure 0.9)`);
});

test("a symbol face never blinks", () => {
  const f = start();
  f.accent("hau_joy", 60);
  steps(f, 0.2);
  for (let i = 0; i < 30 * 30; i++) assert.equal(f.step(1 / 30).weights.blink, 0);
});

test("intensity 0.5 halves the emotion; the rest of her face stays neutral", () => {
  const f = start();
  f.setEmotion("sad", 0.5);
  const w = steps(f, 2).weights;
  assert.equal(w.face_sad, 0.5);
  assert.equal(w.face_neutral, 0.5);
  assert.equal(w.face_sad_m + w.face_neutral_m, 1, "her lips stay closed: the mouths add to one");
});

test("an emotion takes its pool's faces round robin, each held 2.4 s, then shows its base", () => {
  const f = start();
  f.setEmotion("happy", 1);
  assert.equal(steps(f, 0.3).weights.face_smile_1, 1);
  const after = steps(f, 2.4).weights;
  assert.equal(after.face_happy, 1);
  assert.ok(!after.face_smile_1);
  f.setEmotion("happy", 1);
  assert.ok(!steps(f, 0.3).weights.face_smile_1, "the same emotion again changes nothing");
  f.setEmotion("sad", 1);
  f.setEmotion("happy", 1);
  assert.equal(steps(f, 0.3).weights.face_zito_joy, 1);
});

test("the player plays the shared fixture's frames", () => {
  const { fps, cues, accents, at } = fixture.frames;
  const f = start();
  const todo = [
    ...cues.map(([t, name, i]) => [t, () => f.setEmotion(name, i)]),
    ...accents.map(([t, name, s]) => [t, () => f.accent(name, s)]),
  ].sort((a, b) => a[0] - b[0]);
  const last = Math.max(...Object.keys(at).map(Number));
  for (let i = 0; i <= last; i++) {
    while (todo.length && todo[0][0] <= i / fps + 1e-9) todo.shift()[1]();
    const { weights } = f.step(1 / fps);
    if (at[i]) {
      for (const [name, w] of Object.entries(at[i]))
        assert.ok(Math.abs((weights["face_" + name] ?? 0) - w) < 1e-6, `frame ${i} ${name}`);
    }
  }
});

test("a laugh pops hau_joy for its length + 0.6 s; an unknown sound does nothing", () => {
  const f = start();
  assert.equal(f.react("laugh", 1), true);
  assert.equal(steps(f, 1.5).weights.face_hau_joy, 1);
  assert.ok(!steps(f, 0.3).weights.face_hau_joy);
  assert.equal(f.react("grunt", 1), false);
  f.react("laugh", 0.1); // shorter than 0.4 s: held 0.4 + 0.6
  assert.equal(steps(f, 0.9).weights.face_hau_joy, 1);
});

test("a named face still empty is skipped: no beat, no reaction, no accent", () => {
  const empty = ["smile_1", "zito_joy", "hau_joy"];
  const drawn = Object.fromEntries(Object.entries(faces).filter(([n]) => !empty.includes(n)));
  const f = start(1, drawn);
  f.setEmotion("happy", 1);
  const w = steps(f, 0.6).weights;
  assert.equal(w.face_happy, 1, "she stays on her emotion");
  assert.equal(f.react("laugh", 1), false);
  assert.equal(f.accent("hau_joy", 1), false);
  assert.equal(steps(f, 0.3).weights.face_happy, 1);
  f.setEmotion("relaxed", 1);
  assert.equal(steps(f, 0.3).weights.face_nagomi_1, 1, "a pool's drawn faces still play");
});

test("while she talks her emotion's mouth is 0 and her lips close between sounds", () => {
  const f = start();
  f.setEmotion("happy", 1);
  steps(f, 3);
  f.setSpeaking(true);
  let moved = false;
  for (let i = 0; i < 90; i++) {
    const { weights } = f.step(1 / 30);
    assert.equal(weights.face_happy_m, 0);
    assert.equal(weights.face_happy, 1, "the upper half stays");
    const open = Math.min(
      1,
      VOWELS.reduce((s, v) => s + (weights[v] ?? 0), 0),
    );
    assert.ok(
      Math.abs(weights.face_neutral_m - (1 - open)) < 1e-9,
      "lips meet as far as the vowels allow",
    );
    if (open > 0.3) moved = true;
  }
  assert.ok(moved, "the mock mouth moves");
  f.setSpeaking(false);
  assert.ok(
    VOWELS.every((v) => !steps(f, 1).weights[v]),
    "silent: no vowels",
  );
});

test("an accent's mouth gives way to her talking", () => {
  const f = start();
  f.accent("smile_1", 60);
  f.setSpeaking(true);
  for (let i = 0; i < 90; i++) {
    const { weights } = f.step(1 / 30);
    const open = Math.min(
      1,
      VOWELS.reduce((s, v) => s + (weights[v] ?? 0), 0),
    );
    if (i > 6) assert.ok(Math.abs(weights.face_smile_1_m - (1 - 0.7 * open)) < 1e-9);
  }
});

test("a new emotion with no pool fades in over 0.4 s", () => {
  const f = start();
  f.setEmotion("sad", 1);
  const mid = steps(f, 0.2).weights;
  assert.ok(
    mid.face_sad > 0.3 && mid.face_sad < 0.7 && mid.face_neutral > 0.3 && mid.face_neutral < 0.7,
  );
  assert.equal(steps(f, 0.4).weights.face_sad, 1);
});

test("her lips stay closed through a fade between two intensities", () => {
  const f = start();
  const closed = (w) => Object.values(faces).reduce((sum, x) => sum + (w[x.mouth] ?? 0), 0);
  for (const [from, to] of [
    [
      ["happy", 0.8],
      ["sad", 1],
    ],
    [
      ["sad", 0.3],
      ["relaxed", 0.9],
    ],
    [
      ["happy", 1],
      ["sad", 0.5],
    ],
  ]) {
    f.setEmotion(...from);
    steps(f, 3);
    f.setEmotion(...to);
    for (let i = 0; i < 30; i++) {
      const w = closed(f.step(1 / 30).weights);
      assert.ok(Math.abs(w - 1) < 1e-9, `${from} -> ${to}: mouths add to ${w}`);
    }
  }
});

test("closure plus blink never passes shut, and no blink lands under hau", () => {
  const f = createFace({ config, faces, random: seeded(7) });
  const pick = seeded(8);
  const emotions = ["neutral", "happy", "sad", "relaxed"];
  for (let change = 0; change < 2000; change++) {
    if (pick() < 0.2) f.accent(pick() < 0.5 ? "hau_joy" : "smile_1", pick() * 2);
    else f.setEmotion(emotions[Math.floor(pick() * emotions.length)], pick());
    for (let i = 0, n = 1 + Math.floor(pick() * 20); i < n; i++) {
      const { weights } = f.step(1 / 30);
      const shut = Object.values(faces).reduce(
        (s, x) => s + (weights[x.upper] ?? 0) * x.closure,
        0,
      );
      assert.ok(
        Math.min(1, shut) + weights.blink <= 1 + 1e-9,
        `closure ${shut} + blink ${weights.blink}`,
      );
      if ((weights.face_hau_joy ?? 0) > 0.5) assert.equal(weights.blink, 0);
    }
  }
});

test("a viseme maps onto her five vowels as Kyndred's table", () => {
  assert.deepEqual(visemeWeights(config, "kk", 1), { aa: 0.55, ih: 0.35 });
  assert.deepEqual(visemeWeights(config, "sil", 1), {});
});

test("darts stay within 8 degrees yaw and 4 pitch", () => {
  const f = start();
  for (let i = 0; i < 60 * 30; i++) {
    const { gaze } = f.step(1 / 30);
    assert.ok(Math.abs(gaze.yaw) <= 8 && Math.abs(gaze.pitch) <= 4);
  }
});
