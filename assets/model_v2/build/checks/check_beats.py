# The reels' beat rule against the fixture the player's tests read, so a reel and the player play the same beats.
# No Blender: python -I assets/model_v2/build/checks/check_beats.py
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import face_beats

config = face_beats.load_config()
fixture = json.loads((face_beats.PLAYER / "beats.fixture.json").read_text())
assert face_beats.schedule(config, fixture["cues"]) == fixture["schedule"], face_beats.schedule(config, fixture["cues"])
b = face_beats.Beats(config)
first = b.set(0, "relaxed")
assert first["face"] == "nagomi_1" and b.set(1, "relaxed") is first
b.set(2, "sad")
assert b.beat is None and b.set(3, "relaxed")["face"] == "nagomi_2"
b = face_beats.Beats(config, lambda face: face != "smile_1")  # a face still empty is skipped
assert b.set(0, "happy")["face"] == "zito_joy"
b.set(1, "sad")
assert b.set(2, "happy")["face"] == "zito_joy"
assert face_beats.Beats(config, lambda face: False).set(0, "happy") is None
f = fixture["frames"]
out = face_beats.frame_weights(config, f["cues"], f["accents"], f["fps"], max(map(int, f["at"])) + 1)
for frame, want in f["at"].items():
    got = out[int(frame)]
    for name, w in want.items():
        assert abs(got.get(name, 0) - w) < 1e-6, (frame, name, got)
# a face still empty is skipped: no beat, no accent; she stays on her emotion
out = face_beats.frame_weights(config, [(0, "happy", 1)], [(1, "hau_joy", 1)], 30, 60, lambda face: False)
assert out[20] == {"happy": 1.0, "neutral": 0.0} or out[20] == {"happy": 1.0}, out[20]
assert out[45].get("hau_joy", 0) == 0 and out[45]["happy"] == 1.0, out[45]
# her lips stay closed through a fade between two intensities: the faces' weights add to one on every frame
for a_, b_ in ((("happy", 0.8), ("sad", 1.0)), (("sad", 0.3), ("angry", 0.9)), (("happy", 1.0), ("sad", 0.5))):
    out = face_beats.frame_weights(config, [(0, *a_), (2, *b_)], [], 24, 96, lambda face: False)
    for i, w in enumerate(out):
        assert abs(sum(w.values()) - 1) < 1e-9, (a_, b_, i, w)
# a cut is a new shot: on a cut frame her face is the new shot's at once, and between cuts it fades as the player's
smooth = face_beats.frame_weights(config, [(0, "happy", 0.5), (2, "relaxed", 1.0)], [], 24, 96, lambda face: False)
cut = face_beats.frame_weights(config, [(0, "happy", 0.5), (2, "relaxed", 1.0)], [], 24, 96, lambda face: False, cuts=(0, 48))
assert cut[0] == {"happy": 0.5, "neutral": 0.5}, cut[0]
assert smooth[0] != cut[0] and smooth[48].get("happy", 0) > 0, (smooth[0], smooth[48])
assert cut[48] == {"relaxed": 1.0, "neutral": 0.0} or cut[48] == {"relaxed": 1.0}, cut[48]
assert all(w.get("relaxed") == 1.0 for w in cut[48:]), "the new shot's face holds after the cut"
inside = face_beats.frame_weights(config, [(0, "happy", 0.5), (1, "relaxed", 1.0)], [], 24, 96, lambda face: False, cuts=(0,))
assert 0 < inside[24].get("happy", 0) and inside[24].get("relaxed", 0) < 1, "within a shot her face still fades"
print("BEATS passed")
