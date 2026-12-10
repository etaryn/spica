// Rin's beat rule against the fixture the Blender reels read too, so the player and the reels play the same beats.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createBeats, schedule } from "./beats.js";

const config = JSON.parse(await readFile(new URL("./face.config.json", import.meta.url)));
const fixture = JSON.parse(await readFile(new URL("./beats.fixture.json", import.meta.url)));

test("the schedule matches the shared fixture", () => {
  assert.deepEqual(schedule(config, fixture.cues), fixture.schedule);
});

test("the same emotion again keeps its beat; a pool runs round robin", () => {
  const b = createBeats(config);
  const first = b.set(0, "relaxed");
  assert.equal(first.face, "nagomi_1");
  assert.equal(b.set(1, "relaxed"), first);
  b.set(2, "sad");
  assert.equal(b.beat, null);
  assert.equal(b.set(3, "relaxed").face, "nagomi_2");
});

test("a face that can't play (empty until drawn) is skipped", () => {
  const b = createBeats(config, (face) => face !== "smile_1");
  assert.equal(b.set(0, "happy").face, "zito_joy");
  b.set(1, "sad");
  assert.equal(b.set(2, "happy").face, "zito_joy");
  assert.equal(createBeats(config, () => false).set(0, "happy"), null);
});
