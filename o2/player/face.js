// Keeps her face alive between and under her faces, the way Kyndred's player does: blinks every 2.2-5.5 s (some
// doubled), eye darts between the camera and short glances, faces fading into each other, and while she talks her
// mouth half ducked under a mock mouth. Pure: no three.js; step(dt) returns expression weights and a gaze in degrees.
// Its numbers are Kyndred's defaults, in face.config.json.
//   const f = createFace({ config, faces, random: seeded(1) }); f.setFace("fond"); f.step(1 / 30)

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

export function createFace({ config, faces, random }) {
  const { blink: B, saccade: S, emotion: E, mockMouth: M } = config;
  const between = ([lo, hi]) => lo + (hi - lo) * random();
  let current = null;
  let speaking = false;
  let duck = 1; // the mouth half's level: 1 silent, speakingDuck while talking
  const layers = new Map(); // face name -> weight, fading toward 1 for the current face and 0 for the rest

  let clock = 0;
  let nextBlink = between(B.intervalRange);
  const blinks = []; // { at, scale }

  const gaze = { yaw: 0, pitch: 0 };
  let holdLeft = between(S.cameraHold);

  let syllable = { vowel: null, at: 0, length: 1 / M.syllableRate, peak: 0 };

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

  function blinkWeight() {
    // every face still showing counts, so a blink in a fade never pushes her lids past shut, and none lands while a
    // face whose tears are drawn to its open lids is over half on (when its water shows)
    let shut = 0;
    for (const [name, w] of layers) {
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
        vowel: random() < M.pauseChance ? null : VOWELS[Math.floor(random() * VOWELS.length)],
        at: 0,
        length: 1 / M.syllableRate,
        peak: 0.5 + 0.5 * random(),
      };
    }
    if (!syllable.vowel) return {};
    return {
      [syllable.vowel]: syllable.peak * Math.sin((Math.PI * syllable.at) / syllable.length),
    };
  }

  return {
    setFace(name) {
      if (!(name in faces)) throw new Error("no face " + name);
      current = name;
      if (!layers.has(name)) layers.set(name, 0);
    },
    setSpeaking(on) {
      if (on && !speaking && random() < S.avertOnUtterance) dart(false);
      speaking = on;
    },
    step(dt) {
      clock += dt;
      const rate = dt / E.blendTime;
      for (const [name, w] of layers) {
        const next = name === current ? Math.min(1, w + rate) : Math.max(0, w - rate);
        if (next === 0 && name !== current) layers.delete(name);
        else layers.set(name, next);
      }
      const goal = speaking ? E.speakingDuck : 1;
      duck = duck < goal ? Math.min(goal, duck + rate) : Math.max(goal, duck - rate);

      if (clock >= nextBlink) blinkNow();
      while (blinks.length && clock - blinks[0].at > B.blinkDuration) blinks.shift();
      holdLeft -= dt;
      if (holdLeft <= 0) dart(random() < (speaking ? S.cameraBiasSpeaking : S.cameraBias));

      const weights = { blink: blinkWeight() };
      for (const [name, w] of layers) {
        weights[faces[name].upper] = w;
        weights[faces[name].mouth] = w * duck;
      }
      Object.assign(weights, mouth(dt));
      return { weights, gaze: { ...gaze } };
    },
  };
}
