// Her moves against Blender: body.js's port of her clip functions, and its conversion to the player's normalised bones, at
// every frame the fixture sampled (o2/export/body_fixture.py writes it from clips.py and her posed rig).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { Quaternion } from "three";
import { createBody, moves, normalise } from "./body.js";
import { DT, run, peakAcceleration, ownLimits, jumps } from "./motion-checks.js";

const config = JSON.parse(await readFile(new URL("./body.config.json", import.meta.url)));
const fixture = JSON.parse(await readFile(new URL("./body.fixture.json", import.meta.url)));
const rig = fixture.rig;
const FPS = 24; // her clips' rate

export function degreesApart(a, b) {
  const qa = Array.isArray(a) ? new Quaternion(...a) : a;
  const qb = Array.isArray(b) ? new Quaternion(...b) : b;
  return (2 * Math.acos(Math.min(1, Math.abs(qa.dot(qb)))) * 180) / Math.PI;
}

// Each clip's frame as the time or phase its move takes.
const at = {
  idle: (f) => moves.idle(rig, config, (f - 1) / FPS),
  walk: (f) => moves.walk(rig, config, ((f - 1) / config.walk.cycleFrames) % 1),
  look_up: (f) => moves.lookUp(rig, config, (f - 1) / FPS),
  sit_edge: (f) => moves.sitEdge(rig, config, (f - 1) / FPS),
};

for (const [clip, samples] of Object.entries(fixture.clips)) {
  test(`${clip}: turns and hips match clips.py within 0.5 degrees and 2 mm`, () => {
    for (const s of samples) {
      const pose = at[clip](s.frame);
      assert.deepEqual(
        Object.keys(pose.turns).sort(),
        Object.keys(s.turns).sort(),
        `frame ${s.frame}`,
      );
      for (const [bone, q] of Object.entries(s.turns)) {
        const d = degreesApart(pose.turns[bone], q);
        assert.ok(d < 0.5, `${clip} frame ${s.frame} ${bone}: ${d.toFixed(3)} degrees`);
      }
      const gap = Math.hypot(...s.at.map((v, i) => v - pose.at.getComponent(i)));
      assert.ok(gap < 0.002, `${clip} frame ${s.frame} hips ${(gap * 1000).toFixed(2)} mm`);
    }
  });

  test(`${clip}: normalised bones match Blender's posed rig within 0.5 degrees`, () => {
    const I = [0, 0, 0, 1];
    for (const s of samples) {
      const out = normalise(rig, at[clip](s.frame));
      for (const bone of new Set([...Object.keys(out.bones), ...Object.keys(s.normalised)])) {
        const d = degreesApart(out.bones[bone] ?? I, s.normalised[bone] ?? I);
        assert.ok(d < 0.5, `${clip} frame ${s.frame} ${bone}: ${d.toFixed(3)} degrees`);
      }
    }
  });
}

// ---- Her live body: blends, walking on the ground, turning.

const body = () => createBody({ rig, config });

test("changes of move are never jerkier than her moves done one at a time, bone by bone", () => {
  const changes = peakAcceleration(
    run(body(), 40, [
      { at: 1, run: (b) => b.walkTo(1.5) },
      { at: 2.5, run: (b) => b.stop() }, // mid-stride
      { at: 2.6, run: (b) => b.walkDir(-1) }, // mid-blend, the other way
      { at: 5, run: (b) => b.walkDir(0) }, // the arrow let go
      { at: 5.2, run: (b) => b.lookUp() },
      { at: 5.5, run: (b) => b.stop() }, // before the look is up
      { at: 7, run: (b) => b.lookUp() },
      { at: 10, run: (b) => b.walkTo(-2) },
      { at: 11, run: (b) => b.walkTo(2) }, // turned round mid-walk
      { at: 20, run: (b) => b.lookUp() },
      { at: 23, run: (b) => b.stop() },
    ]),
  );
  assert.deepEqual(jumps(changes, ownLimits(body)), []);
});

test("her body's turn never jumps in speed", () => {
  const frames = run(body(), 12, [
    { at: 0.5, run: (b) => b.walkDir(1) },
    { at: 1.0, run: (b) => b.walkDir(-1) },
    { at: 4, run: (b) => b.walkDir(0) },
  ]);
  const T = config.live.springs.turn;
  const limit = T.omega ** 2 * T.cap + 2 * T.omega * 360; // the most her turn's spring can pull in degrees/s^2
  for (let k = 2; k < frames.length; k++) {
    const v1 = (frames[k - 1].root.yaw - frames[k - 2].root.yaw) / DT;
    const v2 = (frames[k].root.yaw - frames[k - 1].root.yaw) / DT;
    assert.ok(
      Math.abs(v2 - v1) / DT <= limit,
      `frame ${k}: ${(Math.abs(v2 - v1) / DT).toFixed(0)} deg/s^2`,
    );
  }
});

test("a planted foot stays where it is, walking, speeding up and slowing down", () => {
  const frames = run(body(), 16, [
    { at: 0, run: (b) => b.walkDir(1) },
    { at: 4, run: (b) => b.walkDir(0) },
    { at: 6, run: (b) => b.walkTo(-1.5) },
  ]);
  let worst = 0;
  for (let k = 1, start = 0; k < frames.length; k++) {
    // a turn on the spot swivels her feet under her by design: only her steps keep a foot planted
    if (frames[k].planted !== frames[k - 1].planted || !frames[k].walking) start = k;
    const a = frames[start].feet[frames[k].planted];
    const b = frames[k].feet[frames[k].planted];
    worst = Math.max(worst, Math.hypot(b[0] - a[0], b[2] - a[2]));
  }
  assert.ok(worst < 0.01, `slid ${(worst * 100).toFixed(2)} cm`);
});

test("walking steadily, her body moves at an even speed, step after step", () => {
  const frames = run(body(), 10, [{ at: 0, run: (b) => b.walkDir(1) }]).slice(6 * 60);
  const v = frames.slice(1).map((f, k) => (f.root.x - frames[k].root.x) / DT);
  const mean = v.reduce((a, b) => a + b) / v.length;
  const worst = Math.max(...v.map((x) => Math.abs(x - mean)));
  assert.ok(worst < 0.02 * mean, `speed ${mean.toFixed(3)} m/s, off by up to ${worst.toFixed(3)}`);
});

test("sent to a spot, she walks there, stops within 3 cm and turns back to the screen", () => {
  const walking = run(body(), 14, [{ at: 0, run: (b) => b.walkDir(1) }]);
  const pace = (walking.at(-1).root.x - walking[8 * 60].root.x) / (walking.length / 60 - 8); // her steady pace, m/s
  assert.ok(pace > 0.5 && pace < 1.6, `pace ${pace.toFixed(2)} m/s`);
  const frames = run(body(), 12, [{ at: 0, run: (b) => b.walkTo(1.2) }]);
  const settled = frames.findIndex(
    (f, k) =>
      k > 0 &&
      Math.abs(f.root.x - 1.2) < 0.03 &&
      Math.abs(f.root.yaw) < 2 &&
      f.walkWeight <= config.live.settledAt,
  );
  assert.ok(
    settled > 0,
    `never settled: x ${frames.at(-1).root.x.toFixed(3)} yaw ${frames.at(-1).root.yaw.toFixed(1)}`,
  );
  assert.ok(
    settled * DT < 1.2 / pace + 3.5, // her walk, her turns there and back, setting off, slowing, her walk fading out
    `took ${(settled * DT).toFixed(1)} s at ${pace.toFixed(2)} m/s`,
  );
  assert.ok(
    Math.abs(frames.at(-1).root.x - 1.2) < 0.03,
    `ended at ${frames.at(-1).root.x.toFixed(3)}`,
  );
});

test("anywhere she is sent, from -3 to 3 m, she stops within 3 cm of it", () => {
  for (let goal = -3; goal <= 3.001; goal += 0.1) {
    if (Math.abs(goal) < config.live.minWalk) continue;
    const b = body();
    b.walkTo(goal);
    let k = 0;
    while (k++ < 20 * 60 && (k < 10 || b.busy)) b.step(DT);
    const miss = Math.abs(b.state().root.x - goal);
    assert.ok(miss < 0.03, `sent to ${goal.toFixed(2)}, stopped ${(miss * 100).toFixed(1)} cm off`);
  }
});

test("a stalled step moves her no further than one capped step", () => {
  const [a, b] = [body(), body()];
  for (const x of [a, b]) run(x, 3, [{ at: 0, run: (y) => y.walkDir(1) }]);
  assert.equal(a.step(3).root.x, b.step(config.live.maxDt).root.x);
});
