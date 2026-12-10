// Rin's beats, as Kyndred's player plays them: a new emotion takes the next face from its pool, round robin, and holds
// it for beats.hold seconds; setting the same emotion again changes nothing, and any change ends a beat still showing.
// A face that can't play (a named face still empty) is left out of its pool. The Blender reels run the same rule
// (face_beats.py) against the same fixture.
//   const b = createBeats(config, (face) => face in faces); b.set(0, "happy") // { face: "smile_1", start: 0, end: 2.4 }

export function createBeats(config, playable = () => true) {
  const { pools, hold } = config.beats;
  const turn = {};
  let emotion = null;
  let beat = null;
  return {
    get beat() {
      return beat;
    },
    get emotion() {
      return emotion;
    },
    set(t, next) {
      if (next === emotion) return beat;
      emotion = next;
      const pool = (pools[next] ?? []).filter(playable);
      if (!pool.length) return (beat = null);
      const i = turn[next] ?? 0;
      turn[next] = i + 1;
      return (beat = { face: pool[i % pool.length], start: t, end: t + hold });
    },
  };
}

const round = (n) => Math.round(n * 1e4) / 1e4;

/** Every beat over a run of emotion cues ([t, emotion]), as [start, end, face]. */
export function schedule(config, cues, playable = () => true) {
  const beats = createBeats(config, playable);
  const out = [];
  for (const [t, emotion] of cues) {
    const before = beats.beat;
    const after = beats.set(t, emotion);
    if (after === before) continue;
    const last = out.at(-1);
    if (last && last[1] > t) last[1] = t;
    if (after) out.push([after.start, after.end, after.face]);
  }
  return out.map(([s, e, f]) => [round(s), round(e), f]);
}
