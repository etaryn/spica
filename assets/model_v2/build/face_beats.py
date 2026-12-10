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
