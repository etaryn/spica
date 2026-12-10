# Rin's beats for the Blender reels, the same rule as the player's beats.js: a new emotion takes the next face from its
# pool, round robin, for beats.hold seconds; the same emotion again changes nothing; any change ends a beat still
# showing; a face that can't play (a named face still empty) is left out of its pool. Its numbers are the player's, in
# o2/player/face.config.json.
#     import face_beats as fb; fb.schedule(fb.load_config(), [(0, "happy")])
import json
from pathlib import Path

PLAYER = Path(__file__).resolve().parents[3] / "o2" / "player"


def load_config():
    return json.loads((PLAYER / "face.config.json").read_text())


class Beats:
    def __init__(self, config, playable=lambda face: True):
        self.pools, self.hold, self.playable = config["beats"]["pools"], config["beats"]["hold"], playable
        self.turn, self.emotion, self.beat = {}, None, None

    def set(self, t, emotion):
        if emotion == self.emotion:
            return self.beat
        self.emotion = emotion
        pool = [f for f in self.pools.get(emotion, []) if self.playable(f)]
        if not pool:
            self.beat = None
            return None
        i = self.turn.get(emotion, 0)
        self.turn[emotion] = i + 1
        self.beat = {"face": pool[i % len(pool)], "start": t, "end": t + self.hold}
        return self.beat


def schedule(config, cues, playable=lambda face: True):
    """Every beat over a run of emotion cues [(t, emotion)], as [start, end, face]."""
    beats, out = Beats(config, playable), []
    for t, emotion in cues:
        before = beats.beat
        after = beats.set(t, emotion)
        if after is before:
            continue
        if out and out[-1][1] > t:
            out[-1][1] = t
        if after is not None:
            out.append([after["start"], after["end"], after["face"]])
    return [[round(s, 4), round(e, 4), f] for s, e, f in out]


def frame_weights(config, cues, accents, fps, frames, playable=lambda face: True, cuts=()):
    """Her face frame by frame, {face: weight}, as the player's alive layer blends it, without blinks, darts or a
    mouth: cues [(second, emotion, intensity)], accents [(second, face, seconds)]. Frame i is the player's state after
    i + 1 steps of 1 / fps, with the cues due by i / fps already given, as the player's tests step it. A face that
    can't play (a named face still empty) is skipped, as an accent or a beat. On a frame in cuts (a reel's shot
    starts) her face is that frame's at once: a fade carried over a cut reads as a glitch, so fades stay in a shot."""
    E, BT = config["emotion"]["blendTime"], config["beats"]["blend"]
    beats, cues, accents = Beats(config, playable), sorted(map(tuple, cues)), sorted(map(tuple, accents))
    layers, emotion, intensity, blend, top, accent = {"neutral": 1.0}, "neutral", 1.0, E, None, None
    out, dt = [], 1 / fps
    for i in range(frames):
        now = i / fps
        while cues and cues[0][0] <= now + 1e-9:
            _, name, amount = cues.pop(0)
            intensity = min(1.0, max(0.0, amount))
            if name != emotion:
                emotion = name
                if beats.set(now, name) is None:
                    blend = E
        while accents and accents[0][0] <= now + 1e-9:
            _, face, seconds = accents.pop(0)
            if playable(face):
                accent = (face, now + seconds)
        clock = now + dt  # the player's clock steps before it reads
        b = beats.beat
        face = accent[0] if accent and clock < accent[1] else (b["face"] if b and clock < b["end"] else None)
        if face != top:
            if face is not None or top is not None:
                blend = BT  # a beat or accent comes or goes quickly
            top = face
        if face is not None and accent and face == accent[0]:
            want = {face: 1.0}
        else:
            shown = face or emotion
            want = {"neutral": 1.0} if shown == "neutral" else {shown: intensity, "neutral": 1 - intensity}
        rate = 1.0 if i in cuts else dt / blend  # weights run 0 to 1, so a step of 1 reaches every goal
        for name in set(layers) | set(want):
            goal, w = want.get(name, 0.0), layers.get(name, 0.0)
            nxt = min(goal, w + rate) if w < goal else max(goal, w - rate)
            if nxt == 0 and name not in want:
                layers.pop(name, None)
            else:
                layers[name] = nxt
        # every target adds to one, but layers fading at one rate over different distances don't on the way: scaled
        # back to one, her closed mouths stay closed through a fade between two intensities
        total = sum(layers.values())
        out.append({name: w / total for name, w in layers.items()})
    return out
