// Her wandering and Ethan's steering, on her real live body: she stays on her floor, does each of her things in time,
// goes where she is clicked, walks while an arrow is held and looks up on L.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createBody } from "./body.js";
import { seeded } from "./face.js";
import { createWander } from "./wander.js";
import { DT, run, peakAcceleration, ownLimits, jumps } from "./motion-checks.js";

const read = async (name) => JSON.parse(await readFile(new URL(name, import.meta.url)));
const bodyConfig = await read("./body.config.json");
const rig = (await read("./body.fixture.json")).rig;
const config = await read("./wander.config.json");
const bounds = [-2, 2];

const body = () => createBody({ rig, config: bodyConfig });
const wander = (seed = 1) => createWander({ body: body(), config, random: seeded(seed), bounds });

test("left to herself for 5 minutes, she stays on her floor and does each of her things", () => {
  const w = wander(7);
  const kinds = new Set();
  for (let t = 0; t < 300; t += DT) {
    const frame = w.step(DT);
    if (w.doing) kinds.add(w.doing);
    assert.ok(
      frame.root.x >= bounds[0] - 0.03 && frame.root.x <= bounds[1] + 0.03,
      `at ${t.toFixed(1)} s she is at ${frame.root.x.toFixed(2)}`,
    );
  }
  assert.deepEqual([...kinds].sort(), Object.keys(config.choices).sort());
});

test("wandering, no bone is jerkier than in her moves done one at a time", () => {
  assert.deepEqual(jumps(peakAcceleration(run(wander(3), 60)), ownLimits(body)), []);
});

test("a click walks her there, clamped to her floor, and she faces the screen", () => {
  const w = wander();
  w.click(99);
  const settled = run(w, 12).find(
    (f) =>
      Math.abs(f.root.x - bounds[1]) < 0.03 &&
      Math.abs(f.root.yaw) < 2 &&
      f.walkWeight <= bodyConfig.live.settledAt,
  );
  assert.ok(settled, "never stood at the floor's edge facing the screen");
});

test("a held arrow walks her that way, and letting go stops her", () => {
  const w = wander();
  w.key("ArrowLeft", true);
  run(w, 3);
  const walked = w.step(DT).root.x;
  assert.ok(walked < -0.5, `walked to ${walked.toFixed(2)}`);
  w.key("ArrowLeft", false);
  const after = run(w, 4);
  assert.ok(!after.at(-1).walking, "still walking");
  assert.ok(after.at(-1).root.x > walked - 0.6, `ran on to ${after.at(-1).root.x.toFixed(2)}`);
});

test("L looks up, and Space stops her", () => {
  const w = wander();
  w.key("l", true);
  w.key("l", false);
  assert.ok(run(w, 2).at(-1).look > 0.9, "not looking up");
  w.key(" ", true);
  assert.ok(run(w, 2).at(-1).look < 0.1, "still looking up");
});

test("steered, she stays where Ethan left her, then wanders again after resumeAfter", () => {
  const w = wander();
  w.click(1);
  run(w, 6); // there, facing the screen
  assert.equal(w.doing, null);
  run(w, config.resumeAfter + 0.5);
  assert.notEqual(w.doing, null);
});

test("when her window loses the keys, a held arrow is let go and she stops", () => {
  const w = wander();
  w.key("ArrowRight", true);
  for (let t = 0; t < 1; t += DT) w.step(DT);
  w.release();
  for (let t = 0; t < 4; t += DT) w.step(DT);
  const x = w.step(DT).root.x;
  for (let t = 0; t < 1; t += DT) w.step(DT);
  assert.ok(Math.abs(w.step(DT).root.x - x) < 0.005, "she still walks after release");
  assert.ok(
    x < bounds[1] - 0.5,
    `she walked on to ${x.toFixed(2)}, as if the arrow were still held`,
  );
});

test("S sits her down, and S again stands her up", () => {
  const w = wander();
  w.key("s", true);
  let f;
  for (let t = 0; t < bodyConfig.sit.settle + 1; t += DT) f = w.step(DT);
  assert.ok(f.seat > bodyConfig.sit.seated, `seat ${f.seat}`);
  w.key("s", false);
  w.key("S", true);
  for (let t = 0; t < bodyConfig.sit.settle + 1; t += DT) f = w.step(DT);
  assert.ok(f.seat < 0.01, `seat ${f.seat}`);
});

test("picked up, she is held until dropped; she lands and in a while wanders again", () => {
  const w = wander(5);
  w.step(DT);
  w.grab(0, bodyConfig.held.chest);
  for (let t = 0; t < 1; t += DT) {
    w.drag(0.5, 2);
    assert.equal(w.step(DT).held, "held");
  }
  assert.equal(w.doing, null);
  w.drop();
  let wandered = false;
  for (let t = 0; t < 20; t += DT) {
    w.step(DT);
    wandered ||= w.doing !== null;
  }
  assert.ok(wandered, "she never wandered again");
});

test("left to herself, she sometimes sits, and gets up again", () => {
  const w = wander(11);
  let sat = false;
  let stood = false;
  for (let t = 0; t < 300; t += DT) {
    const f = w.step(DT);
    sat ||= f.seat > bodyConfig.sit.seated;
    stood ||= sat && f.seat < 0.01;
  }
  assert.ok(sat && stood, `sat ${sat}, stood again ${stood}`);
});
