// Checks on her live body shared by its tests: running it on a script, and how hard each bone accelerates.
import { Quaternion } from "three";

export const DT = 1 / 60;

// Runs a body for `seconds`, calling script entries ({ at: seconds, run: (body) => ... }) on time; returns every frame's output.
export function run(body, seconds, script = []) {
  const frames = [];
  const todo = [...script].sort((a, b) => a.at - b.at);
  for (let t = 0; t < seconds - 1e-9; t += DT) {
    while (todo.length && todo[0].at <= t + 1e-9) todo.shift().run(body);
    frames.push(body.step(DT));
  }
  return frames;
}

// Each bone's largest angular acceleration (degrees/s^2) over a run, from its turn's rotation vector frame to frame.
export function peakAcceleration(frames, from = 0) {
  const peaks = {};
  const omega = (a, b) => {
    const d = new Quaternion(...b).multiply(new Quaternion(...a).invert());
    if (d.w < 0) d.set(-d.x, -d.y, -d.z, -d.w);
    const angle = 2 * Math.acos(Math.min(1, d.w));
    const s = Math.sqrt(Math.max(1 - d.w * d.w, 1e-12));
    return [d.x / s, d.y / s, d.z / s].map((v) => (v * angle * 180) / Math.PI / DT);
  };
  for (let k = from + 2; k < frames.length; k++) {
    for (const bone of Object.keys(frames[k].bones)) {
      const w1 = omega(frames[k - 2].bones[bone], frames[k - 1].bones[bone]);
      const w2 = omega(frames[k - 1].bones[bone], frames[k].bones[bone]);
      const a = Math.hypot(...w2.map((v, i) => v - w1[i])) / DT;
      if (a > (peaks[bone]?.a ?? 0)) peaks[bone] = { a, at: k * DT };
    }
  }
  return peaks;
}

// Each bone's limit: 1.25 times the most it accelerates in her moves done one at a time, from standing to standing.
export function ownLimits(body) {
  // each move once on its own, from standing to standing: a walk to a spot (her turns there and back, setting off,
  // arriving), a look up and back down, a walk one way let go once it is steady, standing, and sitting down and up
  const alone = [
    peakAcceleration(run(body(), 10, [{ at: 0.5, run: (b) => b.walkTo(1.5) }])),
    peakAcceleration(
      run(body(), 8, [
        { at: 0.5, run: (b) => b.lookUp() },
        { at: 4, run: (b) => b.stop() },
      ]),
    ),
    peakAcceleration(
      run(body(), 14, [
        { at: 0, run: (b) => b.walkDir(1) },
        { at: 8, run: (b) => b.walkDir(0) }, // the arrow let go
      ]),
      4 * 60,
    ),
    peakAcceleration(run(body(), 8)),
    // sitting down on her floor's edge and standing back up
    peakAcceleration(
      run(body(), 12, [
        { at: 0.5, run: (b) => b.sit() },
        { at: 6, run: (b) => b.stand() },
      ]),
    ),
  ];
  const FLOOR = 300; // degrees/s^2: below this a bone that barely moves in her own moves isn't jumping
  const limits = {};
  for (const peaks of alone)
    for (const [bone, { a }] of Object.entries(peaks))
      limits[bone] = Math.max(limits[bone] ?? 0, a);
  return (bone) => Math.max(1.25 * (limits[bone] ?? 0), FLOOR);
}

// The bones of a run that accelerate past their limits, as readable lines (none when it is smooth).
export function jumps(peaks, limit) {
  return Object.entries(peaks)
    .filter(([bone, { a }]) => a > limit(bone))
    .map(
      ([bone, { a, at }]) =>
        `${bone} ${a.toFixed(0)} > ${limit(bone).toFixed(0)} at ${at.toFixed(2)} s`,
    );
}
