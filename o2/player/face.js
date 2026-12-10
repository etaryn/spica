// Keeps her face alive the way Kyndred's player keeps Rin's: one emotion at an intensity (the rest of her face stays
// neutral), a beat from the emotion's pool when it changes, reactions as short accents, blinks every 2.2-5.5 s (some
// doubled), eye darts, and while she talks her lip shapes alone, her lips meeting between sounds. A named face not in
// `faces` (still empty until drawn) is skipped wherever it is asked for. Pure: no three.js; step(dt) returns expression
// weights and a gaze in degrees. Its numbers are Kyndred's, in face.config.json.
//   const f = createFace({ config, faces, random: seeded(1) }); f.setEmotion("happy", 0.8); f.step(1 / 30)
import { createBeats } from "./beats.js";

export function seeded(seed) {
  // mulberry32: a small seeded generator, so a recorded clip comes out the same every time
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const VOWELS = ["aa", "ih", "ou", "ee", "oh"];

export function visemeWeights(config, viseme, amount) {
  return Object.fromEntries(
    Object.entries(config.visemes[viseme]).map(([v, w]) => [v, w * amount]),
  );
}

export function createFace({ config, faces, random }) {
  const {
    blink: B,
    saccade: S,
    emotion: E,
    beats: BT,
    reactions: R,
    pulse: P,
    mockMouth: M,
  } = config;
  const between = ([lo, hi]) => lo + (hi - lo) * random();
  const beats = createBeats(config, (face) => face in faces);
  const VISEMES = Object.keys(config.visemes);
  let emotion = "neutral";
  let intensity = 1;
  let accent = null; // { face, until }
  let top = null; // the beat or accent showing, if any
  let blend = E.blendTime; // seconds the change under way fades over
  let speaking = false;
  const layers = new Map([["neutral", 1]]); // face name -> weight, each fading toward its target
  let shown = layers; // the same weights scaled to add to one, as she shows them

  let clock = 0;
  let nextBlink = between(B.intervalRange);
  const blinks = []; // { at, scale }
  const gaze = { yaw: 0, pitch: 0 };
  let holdLeft = between(S.cameraHold);
  let syllable = { viseme: null, at: 0, length: 1 / M.syllableRate, peak: 0 };

  function blinkNow() {
    blinks.push({ at: clock, scale: 1 });
    if (random() < B.doubleBlinkChance)
      blinks.push({ at: clock + B.doubleBlinkGap, scale: B.secondBlinkScale });
    nextBlink = clock + between(B.intervalRange);
  }

  function dart(towardCamera) {
    const before = { ...gaze };
    if (towardCamera) {
      gaze.yaw = 0;
      gaze.pitch = 0;
      holdLeft = between(S.cameraHold);
    } else {
      gaze.yaw = (random() * 2 - 1) * S.maxYaw;
      gaze.pitch = (random() * 2 - 1) * S.maxPitch;
      holdLeft = between(S.glanceHold);
    }
    const large =
      Math.abs(gaze.yaw - before.yaw) > S.maxYaw ||
      Math.abs(gaze.pitch - before.pitch) > S.maxPitch;
    if (large && random() < S.blinkOnLargeSaccade) blinkNow();
  }

  function showing() {
    if (accent && clock < accent.until) return accent.face;
    const b = beats.beat;
    return b && clock < b.end ? b.face : null;
  }

  function targets(face) {
    if (face && accent && face === accent.face) return { [face]: 1 };
    const shown = face ?? emotion;
    return shown === "neutral" ? { neutral: 1 } : { [shown]: intensity, neutral: 1 - intensity };
  }

  function blinkWeight() {
    // every face still showing counts, so a blink in a fade never pushes her lids past shut, and none lands while a
    // face with symbols over her eyes is over half on
    let shut = 0;
    for (const [name, w] of shown) {
      if (faces[name].symbol && w > 0.5) return 0;
      shut += w * faces[name].closure;
    }
    let w = 0;
    for (const b of blinks) {
      const t = (clock - b.at) / B.blinkDuration;
      if (t >= 0 && t <= 1) w = Math.max(w, b.scale * (1 - Math.abs(2 * t - 1)));
    }
    return w * (1 - Math.min(1, shut)); // a face that already closes her lids leaves the blink only what is left
  }

  function mouth(dt) {
    if (!speaking) return {};
    syllable.at += dt;
    if (syllable.at >= syllable.length) {
      syllable = {
        viseme: random() < M.pauseChance ? null : VISEMES[Math.floor(random() * VISEMES.length)],
        at: 0,
        length: 1 / M.syllableRate,
        peak: 0.5 + 0.5 * random(),
      };
    }
    if (!syllable.viseme) return {};
    return visemeWeights(
      config,
      syllable.viseme,
      syllable.peak * Math.sin((Math.PI * syllable.at) / syllable.length),
    );
  }

  return {
    setEmotion(name, amount = config.intensity) {
      if (faces[name]?.kind !== "emotion") throw new Error("no emotion " + name);
      intensity = Math.min(1, Math.max(0, amount));
      if (name === emotion) return;
      emotion = name;
      if (!beats.set(clock, name)) blend = E.blendTime;
    },
    /** A sound's reaction face for its length + reactions.after; false for a sound with none, or one still empty. */
    react(sound, seconds) {
      const face = R.faces[sound];
      if (!(face in faces)) return false;
      accent = { face, until: clock + Math.max(R.least, seconds) + R.after };
      return true;
    },
    /** A face over everything for `seconds`; false (nothing plays) for a face not in `faces`. */
    accent(face, seconds) {
      if (!(face in faces)) return false;
      accent = { face, until: clock + seconds };
      return true;
    },
    setSpeaking(on) {
      if (on && !speaking && random() < S.avertOnUtterance) dart(false);
      speaking = on;
    },
    step(dt) {
      clock += dt;
      const face = showing();
      if (face !== top) {
        if (face !== null || top !== null) blend = BT.blend; // a beat or accent comes or goes quickly
        top = face;
      }
      const want = targets(face);
      const rate = dt / blend;
      for (const name of new Set([...layers.keys(), ...Object.keys(want)])) {
        const goal = want[name] ?? 0;
        const w = layers.get(name) ?? 0;
        const next = w < goal ? Math.min(goal, w + rate) : Math.max(goal, w - rate);
        if (next === 0 && !(name in want)) layers.delete(name);
        else layers.set(name, next);
      }

      // every target adds to one, but layers fading at one rate over different distances don't on the way: scaled
      // back to one, her closed mouths stay closed through a fade between two intensities
      const total = [...layers.values()].reduce((a, b) => a + b, 0);
      shown = new Map([...layers].map(([name, w]) => [name, w / total]));

      if (clock >= nextBlink) blinkNow();
      while (blinks.length && clock - blinks[0].at > B.blinkDuration) blinks.shift();
      holdLeft -= dt;
      if (holdLeft <= 0) dart(random() < (speaking ? S.cameraBiasSpeaking : S.cameraBias));

      const lips = mouth(dt);
      const open = Math.min(
        1,
        VOWELS.reduce((s, v) => s + (lips[v] ?? 0), 0),
      );
      const weights = { blink: blinkWeight() };
      let mouths = 0;
      for (const [name, w] of shown) {
        weights[faces[name].upper] = w;
        if (!speaking) weights[faces[name].mouth] = w;
        else if (accent && name === accent.face)
          weights[faces[name].mouth] = w * (1 - P.damping * open);
        else weights[faces[name].mouth] = w * E.speakingMouth;
        mouths += weights[faces[name].mouth];
      }
      if (speaking) {
        // her lips meet between sounds: the neutral mouth fills what the vowels and an accent's mouth leave
        const others = mouths - (weights[faces.neutral.mouth] ?? 0);
        weights[faces.neutral.mouth] = Math.max(0, 1 - open - others);
      }
      Object.assign(weights, lips);
      return { weights, gaze: { ...gaze } };
    },
  };
}
