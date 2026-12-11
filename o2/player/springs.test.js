// Checks springs.js against her Blender spring solver: the fixture (o2/export/spring_fixture.py) is spring.py baked over her walk and
// her look up, each frame's parent bones in, each swing bone's keyed turn out.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Matrix4, Quaternion, Vector3 } from "three";
import { createSprings } from "./springs.js";

const fixture = JSON.parse(readFileSync(new URL("./springs.fixture.json", import.meta.url)));
const config = JSON.parse(readFileSync(new URL("./springs.config.json", import.meta.url)));
const M = (a) => new Matrix4().fromArray(a);
const turnOf = (m) => new Quaternion().setFromRotationMatrix(m);
// the angle between two turns, read from the sine of its half: from the cosine, near zero, it is lost in rounding
const degreesApart = (a, b) => {
  const d = a.clone().invert().multiply(b);
  return 2 * Math.atan2(Math.hypot(d.x, d.y, d.z), Math.abs(d.w)) * (180 / Math.PI);
};
const still = new Matrix4();

// each chain's parent bone as a deform: from where it rests in her armature to where the frame has it
function parentsOf(frame) {
  const out = {};
  for (const c of fixture.chains)
    out[c.parent] = M(frame.parents[c.parent]).multiply(M(c.parentRest).invert());
  return out;
}

// each swing bone's deform in Blender, built down its chain from the keyed turns
function keyed(frame) {
  const out = {};
  for (const c of fixture.chains) {
    let posed = M(frame.parents[c.parent]);
    let parentRest = M(c.parentRest);
    for (const b of c.bones) {
      const rest = M(b.rest);
      const [x, y, z, w] = frame.turns[b.name];
      posed = posed
        .clone()
        .multiply(parentRest.clone().invert().multiply(rest))
        .multiply(new Matrix4().makeRotationFromQuaternion(new Quaternion(x, y, z, w).normalize()));
      parentRest = rest;
      out[b.name] = posed.clone().multiply(rest.clone().invert());
    }
  }
  return out;
}

const playing = (clip, f) => fixture.clips[clip][Math.min(f, fixture.clips[clip].length - 1)];

test("her springs swing as her Blender springs do, step for step", () => {
  for (const clip of Object.keys(fixture.clips)) {
    const springs = createSprings({ rig: fixture, config });
    let most = 0;
    fixture.clips[clip].forEach((frame) => {
      const bones = springs.advance(1 / config.fps, parentsOf(frame), still).latest();
      const want = keyed(frame);
      for (const name in want)
        most = Math.max(most, degreesApart(turnOf(bones[name]), turnOf(want[name])));
    });
    assert.ok(most < 0.01, `${clip}: ${most.toFixed(4)} degrees off`);
  }
});

// her clip's parent bones at a time between its frames, as the live page gives them at its own frame rate
function parentsAt(clip, t) {
  const f = t * config.fps;
  const [a, b] = [
    parentsOf(playing(clip, Math.floor(f))),
    parentsOf(playing(clip, Math.floor(f) + 1)),
  ];
  const out = {};
  for (const name in a) {
    const [pa, qa, pb, qb, s] = [
      new Vector3(),
      new Quaternion(),
      new Vector3(),
      new Quaternion(),
      new Vector3(),
    ];
    a[name].decompose(pa, qa, s);
    b[name].decompose(pb, qb, s);
    out[name] = new Matrix4().compose(
      pa.lerp(pb, f % 1),
      qa.slerp(qb, f % 1),
      new Vector3(1, 1, 1),
    );
  }
  return out;
}

// her springs played over the walk at the given frame times: how far each step lands from Blender's, and how fast what she shows turns
function play(dts) {
  const clip = "walk";
  const springs = createSprings({ rig: fixture, config });
  let t = 0;
  let shown = springs.advance(0, parentsAt(clip, 0), still).bones; // she starts on her clip's first frame
  let [stepsOff, steps, fastestShown] = [0, 0, 0];
  for (const dt of dts) {
    t += dt;
    if (t * config.fps >= fixture.clips[clip].length - 1) break;
    const before = Math.floor((t - dt) * config.fps + 1e-6);
    const out = springs.advance(dt, parentsAt(clip, t), still);
    const step = Math.floor(t * config.fps + 1e-6);
    if (step > before) {
      // the step just taken is her clip's frame `step`: each bone's swing from where its parent carries it, beside Blender's
      for (const [name, [x, y, z, w]] of Object.entries(playing(clip, step).turns)) {
        const blender = 2 * Math.atan2(Math.hypot(x, y, z), Math.abs(w));
        stepsOff = Math.max(stepsOff, (Math.abs(out.swing[name] - blender) * 180) / Math.PI);
      }
      steps++;
    }
    for (const name in out.bones)
      fastestShown = Math.max(
        fastestShown,
        degreesApart(turnOf(shown[name]), turnOf(out.bones[name])) / dt,
      );
    shown = out.bones;
  }
  return { stepsOff, steps, fastestShown };
}

// the most a swing bone turns between two of Blender's frames, per second
function fastestInBlender() {
  let fastest = 0;
  const frames = fixture.clips.walk;
  frames.slice(1).forEach((frame, f) => {
    const [a, b] = [keyed(frames[f]), keyed(frame)];
    for (const name in a)
      fastest = Math.max(fastest, degreesApart(turnOf(a[name]), turnOf(b[name])) * config.fps);
  });
  return fastest;
}

test("at twice her clips' frame rate, each step is Blender's", () => {
  const { stepsOff, steps } = play(Array(600).fill(1 / (2 * config.fps)));
  assert.ok(steps > 100);
  assert.ok(stepsOff < 0.01, `a step lands ${stepsOff.toFixed(3)} degrees from Blender's`);
});

// An uneven frame rate, as a browser gives: 30 to 144 frames a second. Her steps then take her pose between frames, and her
// swing, held in its cones, answers small differences in kind, so it is checked for jumps, not frame for frame.
test("at an uneven frame rate, what she shows never turns faster than Blender's swing does", () => {
  const { fastestShown } = play(
    Array.from({ length: 600 }, (_, i) => 1 / (30 + ((i * 7919) % 115))),
  );
  const fastest = fastestInBlender();
  assert.ok(
    fastestShown <= fastest * 1.25,
    `shown turning ${fastestShown.toFixed(0)} deg/s, Blender's fastest ${fastest.toFixed(0)}`,
  );
});

test("turned on the spot, every bone stays in its cone and settles back where it hangs", () => {
  const springs = createSprings({ rig: fixture, config });
  const standing = parentsOf(fixture.clips.look_up[0]);
  const yaw = (t) =>
    Math.PI * Math.min(1, Math.max(0, t - 1)) ** 2 * (3 - 2 * Math.min(1, Math.max(0, t - 1))); // half a turn, from 1 s to 2 s
  const cone = {};
  for (const c of fixture.chains) for (const b of c.bones) cone[b.name] = config.kinds[c.kind].cone;
  let hung = null;
  let worstCone = 0;
  let after = 0;
  for (let t = 0; t < 5; t += 1 / 60) {
    const facing = new Matrix4().makeRotationZ(yaw(t));
    const parents = {};
    for (const name in standing) parents[name] = facing.clone().multiply(standing[name]);
    const { swing } = springs.advance(1 / 60, parents, facing);
    if (t > 0.9 && !hung) hung = { ...swing };
    for (const name in swing)
      worstCone = Math.max(worstCone, (swing[name] * 180) / Math.PI - cone[name]);
    if (t > 4)
      for (const name in swing)
        after = Math.max(after, (Math.abs(swing[name] - hung[name]) * 180) / Math.PI);
  }
  assert.ok(worstCone < 1e-6, `a bone ${worstCone.toFixed(3)} degrees past its cone`);
  assert.ok(
    after < 0.5,
    `2 s after the turn, a bone still ${after.toFixed(2)} degrees from where it hangs`,
  );
});
