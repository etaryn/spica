// The alive layer: blinks, darts, face fades and the speaking duck, against Kyndred's numbers in face.config.json.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createFace, seeded } from "./face.js";

const config = JSON.parse(await readFile(new URL("./face.config.json", import.meta.url)));
const faces = {
  observing: { upper: "observing", mouth: "observing_m", closure: 0.2, symbol: false },
  fond: { upper: "fond", mouth: "fond_m", closure: 0.9, symbol: false },
  cry: { upper: "cry", mouth: "cry_m", closure: 1, symbol: true },
  tongue_mischief: { upper: "tongue_mischief", mouth: "tongue_mischief_m", closure: 0.3, symbol: false },
};
const run = (face, seconds, speaking = false, seed = 1) => {
  const f = createFace({ config, faces, random: seeded(seed) });
  f.setFace(face);
  f.setSpeaking(speaking);
  const frames = [];
  for (let t = 0; t < seconds; t += 1 / 30) frames.push(f.step(1 / 30));
  return frames;
};

test("blinks land 2.2-5.5 s apart, some doubled", () => {
  const starts = [];
  run("observing", 120).forEach((w, i, all) => {
    if ((w.weights.blink ?? 0) > 0.5 && (all[i - 1]?.weights.blink ?? 0) <= 0.5) starts.push(i / 30);
  });
  const gaps = starts.slice(1).map((t, i) => t - starts[i]);
  assert.ok(gaps.every((g) => g < 5.6), "no gap over 5.5 s");
  assert.ok(gaps.filter((g) => g > 2.1).length > 10, "most gaps are 2.2 s or more");
  assert.ok(gaps.some((g) => g < 1), "some blinks are doubled");
});

test("a lid-closing face scales the blink down, and the lids never pass shut", () => {
  const peak = Math.max(...run("fond", 30).map((w) => w.weights.blink ?? 0));
  assert.ok(peak <= 0.1 + 1e-9, `blink peak ${peak} under fond (closure 0.9)`);
});

test("a symbol face never blinks", () => {
  assert.ok(run("cry", 30).every((w) => (w.weights.blink ?? 0) === 0));
});

test("talking ducks only the mouth half to 0.35", () => {
  const frames = run("tongue_mischief", 2, true);
  const last = frames.at(-1).weights;
  assert.equal(last.tongue_mischief, 1);
  assert.ok(Math.abs(last.tongue_mischief_m - 0.35) < 1e-6);
  const vowels = ["aa", "ih", "ou", "ee", "oh"];
  assert.ok(frames.some((w) => vowels.some((v) => (w.weights[v] ?? 0) > 0.3)), "the mock mouth moves");
  assert.ok(run("tongue_mischief", 2, false).every((w) => vowels.every((v) => !w.weights[v])), "silent: no vowels");
});

test("a new face fades in over 0.4 s", () => {
  const f = createFace({ config, faces, random: seeded(2) });
  f.setFace("observing");
  for (let i = 0; i < 30; i++) f.step(1 / 30);
  f.setFace("fond");
  const at = (n) => {
    let w;
    for (let i = 0; i < n; i++) w = f.step(1 / 30);
    return w.weights;
  };
  const mid = at(6);
  assert.ok(mid.fond > 0.3 && mid.fond < 0.7 && mid.observing > 0.3 && mid.observing < 0.7);
  assert.equal(at(12).fond, 1);
});

test("darts stay within 8 degrees yaw and 4 pitch", () => {
  for (const w of run("observing", 60)) {
    assert.ok(Math.abs(w.gaze.yaw) <= 8 && Math.abs(w.gaze.pitch) <= 4);
  }
});
