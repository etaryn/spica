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

// ---- Sitting on her floor's edge.

test("told to sit, she crouches and lowers herself onto the edge, then stands back up on her feet", () => {
  const b = body();
  const sat = run(b, config.sit.settle + 1, [{ at: 0.5, run: (x) => x.sit() }]).at(-1);
  assert.ok(sat.seat >= config.sit.seated, `seat ${sat.seat}`);
  assert.ok(Math.abs(sat.root.y + config.sit.seatHeight) < 0.01, `root ${sat.root.y}`);
  const up = run(b, config.sit.settle + 1, [{ at: 0, run: (x) => x.stand() }]).at(-1);
  assert.ok(up.seat <= 0.01 && Math.abs(up.root.y) < 0.002, `seat ${up.seat}, root ${up.root.y}`);
  const standing = run(body(), 0.5).at(-1);
  for (const i of [0, 1])
    assert.ok(
      Math.abs(up.feet[i][1] - standing.feet[i][1]) < 0.01,
      `ankle ${i} at ${up.feet[i][1]}`,
    );
});

test("sent to a spot while sitting, she stands up first and walks there", () => {
  const b = body();
  run(b, config.sit.settle + 1, [{ at: 0, run: (x) => x.sit() }]);
  const end = run(b, 14, [{ at: 0, run: (x) => x.walkTo(1.2) }]).at(-1);
  assert.ok(
    Math.abs(end.root.x - 1.2) < 0.03 && end.seat < 0.01,
    `at ${end.root.x}, seat ${end.seat}`,
  );
});

test("sitting down and standing up, mid-walk and mid-look too, are never jerkier than her own moves", () => {
  const changes = peakAcceleration(
    run(body(), 20, [
      { at: 0.5, run: (b) => b.walkTo(1.5) },
      { at: 1.3, run: (b) => b.sit() }, // mid-stride
      { at: 6, run: (b) => b.lookUp() }, // stands her up, then looks
      { at: 7, run: (b) => b.sit() }, // mid-look
      { at: 12, run: (b) => b.walkDir(-1) }, // stands her up, then walks
      { at: 16, run: (b) => b.walkDir(0) },
    ]),
  );
  assert.deepEqual(jumps(changes, ownLimits(body)), []);
});

// ---- Picked up, held, dropped.

const chestOf = (f) => {
  const r = (f.root.roll * Math.PI) / 180;
  return [f.root.x - Math.sin(r) * config.held.chest, f.root.y + Math.cos(r) * config.held.chest];
};

test("held and dragged to and fro, her chest stays at the grab and her swing stays within its limit", () => {
  const b = body();
  b.step(DT);
  b.grab(0.1, 1.3);
  let worst = 0;
  let roll = 0;
  for (let t = 0; t < 8; t += DT) {
    const x = Math.sin(t * 3) * 0.8;
    const y = 2 + 0.3 * Math.sin(t * 2);
    b.drag(x, y);
    const f = b.step(DT);
    roll = Math.max(roll, Math.abs(f.root.roll));
    if (t > 2) worst = Math.max(worst, Math.hypot(chestOf(f)[0] - x, chestOf(f)[1] - y));
  }
  assert.ok(worst < 0.02, `her chest strays ${worst.toFixed(3)} m from the grab`);
  assert.ok(roll > 2, "she doesn't swing at all");
  assert.ok(roll <= config.held.maxRoll + 1e-9, `she swings ${roll.toFixed(1)} degrees`);
});

test("dropped from 3 m, she falls, lands on her floor and stands facing the screen", () => {
  const b = body();
  b.step(DT);
  b.grab(0, config.held.chest);
  for (let t = 0; t < 1; t += DT) {
    b.drag(0, config.held.chest + 3 * Math.min(t * 2, 1));
    b.step(DT);
  }
  b.drop();
  const frames = run(b, Math.sqrt((2 * 3) / config.fall.gravity) + 2.5);
  const end = frames.at(-1);
  assert.equal(end.held, null);
  assert.ok(
    Math.abs(end.root.y) < 0.002 && Math.abs(end.root.roll) < 0.5 && Math.abs(end.root.yaw) < 1,
  );
  assert.ok(!b.busy, "still busy after landing");
  for (const f of frames) assert.ok(f.root.y >= -0.005, `she went through her floor: ${f.root.y}`);
  assert.ok(
    frames.some((f) => f.held === "falling"),
    "she never fell",
  );
});

test("held, falling and landing, she never jumps from one frame to the next", () => {
  const b = body();
  run(b, 1, [{ at: 0.2, run: (x) => x.walkTo(1) }]); // grabbed mid-stride
  const at = b.state().root;
  b.grab(at.x + 0.3, 1.0); // grabbed off her chest: the offset closes smoothly
  const frames = [b.state()];
  for (let t = 0; t < 3; t += DT) {
    b.drag(at.x + 0.3 + t, 1.0 + t);
    frames.push(b.step(DT));
  }
  b.drop();
  frames.push(...run(b, 4));
  for (let k = 1; k < frames.length; k++) {
    const [a, c] = [frames[k - 1].root, frames[k].root];
    const moved = Math.hypot(c.x - a.x, c.y - a.y);
    assert.ok(moved < 0.15, `a ${moved.toFixed(3)} m jump at frame ${k}`);
    assert.ok(
      Math.abs(c.roll - a.roll) < 5,
      `a ${Math.abs(c.roll - a.roll)} degree jump at frame ${k}`,
    );
  }
});

test("dropped below her floor or past its end, she rises onto it and walks back in", () => {
  const b = createBody({ rig, config, bounds: [-1, 1] });
  b.step(DT);
  b.grab(0, config.held.chest);
  for (let t = 0; t < 1; t += DT) {
    b.drag(1.6 * Math.min(t * 2, 1), config.held.chest - 0.3);
    b.step(DT);
  }
  b.drop();
  const frames = run(b, 12);
  const end = frames.at(-1);
  assert.ok(Math.abs(end.root.y) < 0.002, `root ${end.root.y}`);
  assert.ok(end.root.x <= 1 + 0.03, `she stays past her floor's end at ${end.root.x}`);
  for (let k = 1; k < frames.length; k++)
    assert.ok(Math.abs(frames[k].root.y - frames[k - 1].root.y) < 0.05, `a jump at ${k}`);
});

// ---- What can happen to her while she is held.

test("keys while she is held do nothing: S, arrows and looks wait for her own feet", () => {
  const b = body();
  b.step(DT);
  b.grab(0, config.held.chest);
  b.sit();
  b.walkDir(1);
  b.lookUp();
  for (let t = 0; t < 3; t += DT) {
    b.drag(0, config.held.chest + 0.5);
    b.step(DT);
  }
  b.drop();
  const frames = run(b, 4);
  for (let k = 1; k < frames.length; k++)
    assert.ok(Math.abs(frames[k].root.y - frames[k - 1].root.y) < 0.15, `a jump at ${k}`);
  assert.ok(frames.at(-1).seat < 0.01 && Math.abs(frames.at(-1).root.x) < 0.05);
});

test("snatched from her seat and dropped below her floor, she rises onto it without a jump", () => {
  const b = body();
  run(b, config.sit.settle + 1, [{ at: 0, run: (x) => x.sit() }]);
  const r = b.state().root;
  b.grab(r.x, r.y + config.held.chest);
  const frames = [b.state()];
  for (let k = 0; k < 6; k++) {
    b.drag(r.x, r.y + config.held.chest - (0.1 * (k + 1)) / 6); // a quick flick down
    frames.push(b.step(DT));
  }
  b.drop();
  frames.push(...run(b, 5));
  for (let k = 1; k < frames.length; k++)
    assert.ok(
      Math.abs(frames[k].root.y - frames[k - 1].root.y) < 0.05,
      `a ${frames[k].root.y} jump at ${k}`,
    );
  assert.ok(Math.abs(frames.at(-1).root.y) < 0.002, `she ends at ${frames.at(-1).root.y}`);
});

test("held through slow frames, the pointer's smoothed copy never overshoots, and a zero step breaks nothing", () => {
  const b = body();
  b.step(DT);
  b.grab(0, config.held.chest);
  b.drag(0.3, config.held.chest);
  b.step(0);
  let f;
  for (let k = 0; k < 20; k++) f = b.step(config.live.maxDt);
  assert.ok(Number.isFinite(f.root.x) && Number.isFinite(f.root.roll), "her state went NaN");
  assert.ok(
    Math.abs(f.root.roll) < 10,
    `a pointer move of 0.3 m on slow frames swung her ${f.root.roll} degrees`,
  );
});
