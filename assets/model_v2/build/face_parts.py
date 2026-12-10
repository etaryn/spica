# What each of her shape keys is, in the regions Kyndred's player sorts avatar morphs into: mouth, eyes, brows,
# cheeks, symbols. VRoid's prefixes (Fcl_MTH_, Fcl_EYE_, Fcl_BRW_, Fcl_HA_), ARKit names and the pack's names map in.
import re

RULES = [
    (r"^(Fcl_ALL_|Expression_)", "whole"),
    (r"^(Fcl_MTH_|Fcl_HA_|Mouth_|mouth|jaw|tongue|Teeth_)", "mouth"),
    (r"^(Fcl_BRW_|Brow_|brow)", "brows"),
    (r"^(cheek|nose)", "cheeks"),
    (r"^(Fcl_EYE_|Eye_|eye|Gaze_|Highlight_)", "eyes"),
    (r"^earsHide$", "symbol"),
]
# How far each key at 100 closes her eyes (Kyndred's table for the shapes it names; VRoid's Fcl_EYE_ the same way).
CLOSURE = {
    "Fcl_EYE_Close": 1.0, "eyeBlink": 1.0, "Fcl_EYE_Close_L": 0.5, "Fcl_EYE_Close_R": 0.5,
    "eyeBlinkLeft": 0.5, "eyeBlinkRight": 0.5, "Eye_Joy": 0.9, "Fcl_EYE_Joy": 0.9, "Fcl_EYE_Joy_L": 0.5,
    "Fcl_EYE_Joy_R": 0.5, "Eye_Fun": 0.5, "Fcl_EYE_Fun": 0.5, "Fcl_EYE_Natural": 0.35, "Eye_Natural": 0.35,
    "Eye_Sorrow": 0.4, "Fcl_EYE_Sorrow": 0.4, "Eye_Angry": 0.35, "Fcl_EYE_Angry": 0.35,
    "eyeSquintLeft": 0.15, "eyeSquintRight": 0.15,
}
SYMBOLS = {"blush", "blush_light", "flush", "hau", "kirakira", "guruguru"}  # objects, not keys
EYE_SYMBOLS = {"hau", "kirakira", "guruguru"}  # drawn over her eyes: a face showing one never blinks
OPENS = {"Fcl_MTH_A", "Fcl_MTH_I", "Fcl_MTH_U", "Fcl_MTH_E", "Fcl_MTH_O", "Mouth_A", "Mouth_I", "Mouth_U", "Mouth_E",
         "Mouth_O", "Mouth_Joy", "Mouth_Surprised", "Mouth_Large", "jawOpen", "tongueOut", "Fcl_MTH_Large",
         "Fcl_MTH_Joy"}


def region(key):
    for pattern, name in RULES:
        if re.match(pattern, key):
            return name
    raise KeyError("no region for " + key)
