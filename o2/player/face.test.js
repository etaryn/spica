// The alive layer: blinks, darts, face fades and the speaking duck, against Kyndred's numbers in face.config.json.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createFace, seeded } from "./face.js";

const config = JSON.parse(await readFile(new URL("./face.config.json", import.meta.url)));
// as the real face.json has them: cry closes her lids fully and is no symbol face; teary's water is drawn to its open lids
const faces = {
  observing: { upper: "observing", mouth: "observing_m", closure: 0.2, symbol: false },
  wonder: { upper: "wonder", mouth: "wonder_m", closure: 0, symbol: false },
  fond: { upper: "fond", mouth: "fond_m", closure: 0.9, symbol: false },
  cry: { upper: "cry", mouth: "cry_m", closure: 1, symbol: false },
  teary: { upper: "teary", mouth: "teary_m", closure: 0, symbol: true },
  tongue_mischief: {
    upper: "tongue_mischief",
    mouth: "tongue_mischief_m",
    closure: 0.3,
    symbol: false,
  },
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
    if ((w.weights.blink ?? 0) > 0.5 && (all[i - 1]?.weights.blink ?? 0) <= 0.5)
      starts.push(i / 30);
  });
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

test("a lid-closing face scales the blink down, and the lids never pass shut", () => {
  const peak = Math.max(...run("fond", 30).map((w) => w.weights.blink ?? 0));
  assert.ok(peak <= 0.1 + 1e-9, `blink peak ${peak} under fond (closure 0.9)`);
});

test("a symbol face never blinks", () => {
  assert.ok(run("teary", 30).every((w) => (w.weights.blink ?? 0) === 0));
});

// Fades from each face to the next many times; on every frame the lids' closure from all the faces still showing,
// plus the blink, stays at or under shut, and no blink lands while a symbol face is still over half on.
test("a blink during a fade never pushes her lids past shut, nor under a fading face's tears", () => {
  const f = createFace({ config, faces, random: seeded(7) });
  const names = Object.keys(faces);
  const pick = seeded(8);
  for (let change = 0; change < 2000; change++) {
    f.setFace(names[Math.floor(pick() * names.length)]);
    const frames = 1 + Math.floor(pick() * 20);
    for (let i = 0; i < frames; i++) {
      const { weights } = f.step(1 / 30);
      const shut = Object.values(faces).reduce(
        (sum, face) => sum + (weights[face.upper] ?? 0) * face.closure,
        0,
      );
      assert.ok(
        Math.min(1, shut) + weights.blink <= 1 + 1e-9,
        `closure ${shut} + blink ${weights.blink}`,
      );
      if ((weights.teary ?? 0) > 0.5) assert.equal(weights.blink, 0, "blink under teary's water");
    }
  }
});

test("talking ducks only the mouth half to 0.35", () => {
  const frames = run("tongue_mischief", 2, true);
  const last = frames.at(-1).weights;
  assert.equal(last.tongue_mischief, 1);
  assert.ok(Math.abs(last.tongue_mischief_m - 0.35) < 1e-6);
  const vowels = ["aa", "ih", "ou", "ee", "oh"];
  assert.ok(
    frames.some((w) => vowels.some((v) => (w.weights[v] ?? 0) > 0.3)),
    "the mock mouth moves",
  );
  assert.ok(
    run("tongue_mischief", 2, false).every((w) => vowels.every((v) => !w.weights[v])),
    "silent: no vowels",
  );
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
