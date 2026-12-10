# Her faces as Kyndred builds Rin's: nine emotions (neutral and eight more), each shown at an intensity over neutral,
# and sixteen named faces that play as beats within an emotion or as reactions. Each is an upper half (eyes, brows,
# cheeks) and a mouth half, shape key -> percent, plus the symbols shown with it and her iris brightness. Every mouth
# that does not open carries Fcl_MTH_Close, so her lips meet; the mouths are MOUTHS and VISEMES, fitted to Rin.
# Starting values, matched by eye to Rin's captures; Ethan picks at the face sheets.
#     import face_recipes as fr; fr.EMOTIONS["happy"]
import face_parts

VISEMES = {
    "aa": {"Fcl_MTH_A": 34, "Fcl_MTH_Up": 3, "Fcl_MTH_Joy": 39, "Fcl_MTH_Surprised": 21, "Teeth_Hide": 100},
    "ih": {"Fcl_MTH_O": 12, "Fcl_MTH_U": 3, "Teeth_Hide": 100},
    "ou": {"Fcl_MTH_A": 11, "Fcl_MTH_U": 64, "Fcl_MTH_O": 15, "Teeth_Hide": 100},
    "ee": {"Fcl_MTH_O": 25, "Fcl_MTH_Joy": 26, "Teeth_Hide": 100},
    "oh": {"Fcl_MTH_A": 23, "Fcl_MTH_U": 41, "Fcl_MTH_O": 32, "Teeth_Hide": 100},
}

# Her closed mouths for the faces to build on, fitted the same way (lips kept together, teeth hidden) and picked by
# Ethan: the smile follows the curve of Rin's captured closed mouth, the pout is a small ^ at 80% of her width. No key
# mix makes an ω cat mouth, so she has none.
MOUTHS = {
    "rest": {"Fcl_MTH_Close": 100},
    "smile": {"Fcl_MTH_Close": 100, "mouthSmile": 34, "mouthLowerDownLeft": 8, "mouthLowerDownRight": 8, "mouthFunnel": 3,
              "Teeth_Hide": 100},
    "pout": {"Fcl_MTH_Close": 100, "Fcl_MTH_Small": 32, "mouthFrown": 71, "mouthLowerDownLeft": 4, "mouthLowerDownRight": 4,
             "Teeth_Hide": 100},
}

T = {"Teeth_Hide": 100}  # her teeth stay hidden in every open mouth, as Rin's
OPEN_SMILE = VISEMES["aa"]
SMALL_O = {"Fcl_MTH_A": 12, "Fcl_MTH_U": 30, "Fcl_MTH_O": 24, **T}

EMOTIONS = {
    "neutral": {"upper": {"Fcl_EYE_Close": 20}, "mouth": MOUTHS["rest"]},
    "happy": {"upper": {"Eye_Spread": 22, "Eye_Fun": 16, "eyeSquint+LowerUp_L": 16, "eyeSquint+LowerUp_R": 16, "Highlight_Big": 55, "Brow_Joy": 22}, "mouth": MOUTHS["smile"]},
    "sad": {"upper": {"Brow_Sorrow": 70, "Fcl_EYE_Close": 30, "Gaze_Down": 30}, "mouth": MOUTHS["pout"]},
    "angry": {"upper": {"Fcl_EYE_Close": 14, "Eye_Angry": 130, "browDownLeft": 72, "browDownRight": 72, "Brow_Tilt": 46}, "mouth": MOUTHS["pout"]},
    "relaxed": {"upper": {"Fcl_EYE_Close": 45, "Brow_Joy": 20, "browInnerUp": 10}, "mouth": MOUTHS["smile"]},
    "surprised": {"upper": {"Eye_Spread": 78, "Eye_Surprised": 36, "Brow_Surprised": 60}, "mouth": SMALL_O},
    "excited": {"upper": {"Eye_Spread": 40, "Highlight_Big": 100, "Brow_Joy": 30, "browInnerUp": 20}, "mouth": OPEN_SMILE},
    "concerned": {"upper": {"Brow_Sorrow": 55, "browInnerUp": 40, "Fcl_EYE_Close": 15}, "mouth": {"Fcl_MTH_Close": 100, "mouthFrown": 30, "Fcl_MTH_Small": 25, **T}},
    "flustered": {"upper": {"Eye_Spread": 26, "Eye_Sorrow": 46, "Gaze_Down": 20, "browInnerUp": 46}, "mouth": MOUTHS["pout"], "symbols": ["blush"]},
}

NAMED = {
    "smile_1": {"upper": {"Eye_Joy": 100, "Brow_Joy": 26}, "mouth": MOUTHS["smile"]},
    "zito_joy": {"upper": {"Fcl_EYE_Close": 50, "Eye_UpperLid_In_L": 60, "Eye_UpperLid_In_R": 60, "Brow_Joy": 15}, "mouth": MOUTHS["smile"]},
    "kirakira": {"upper": {"Eye_Spread": 40, "Brow_Joy": 30}, "mouth": OPEN_SMILE, "symbols": ["kirakira"]},
    "surprised_1": {"upper": {"Eye_Surprised": 128, "Eye_Iris_Size": 24, "Brow_Surprised": 82}, "mouth": SMALL_O},
    "kyoton": {"upper": {"Eye_Spread": 50, "Eye_Iris_Size": -14, "browOuterUpLeft": 30}, "mouth": {"Fcl_MTH_Close": 100, "Fcl_MTH_Small": 40, **T}},
    "cheeks": {"upper": {"cheekPuff": 80, "Fcl_EYE_Close": 20, "browInnerUp": 26}, "mouth": MOUTHS["pout"], "symbols": ["blush"]},
    "shy_3": {"upper": {"Fcl_EYE_Close": 28, "Gaze_Down": 60, "Gaze_R": 30, "Brow_Sorrow": 28}, "mouth": MOUTHS["smile"], "symbols": ["blush_light"]},
    "nagomi_1": {"upper": {"eyeBlink": 100, "browInnerUp": 20}, "mouth": MOUTHS["smile"]},
    "nagomi_2": {"upper": {"Fcl_EYE_Close": 60, "Brow_Joy": 15}, "mouth": {"Fcl_MTH_Close": 100, "mouthSmile": 20, **T}},
    "boo": {"upper": {"cheekPuff": 120, "browDownLeft": 30, "browDownRight": 30, "Fcl_EYE_Close": 16}, "mouth": MOUTHS["pout"]},
    "hau_joy": {"upper": {"eyeBlink": 100, "Brow_Joy": 30}, "mouth": OPEN_SMILE, "symbols": ["hau"]},
    "hau_sad": {"upper": {"eyeBlink": 100, "Brow_Sorrow": 60}, "mouth": {**VISEMES["ih"], "mouthFrown": 50}, "symbols": ["hau"]},
    "doya_1": {"upper": {"Fcl_EYE_Close": 40, "browOuterUpLeft": 38, "browOuterUpRight": 38}, "mouth": {"Fcl_MTH_Close": 100, "mouthSmile": 34, "mouthSmileLeft": 40, **T}},
    "guruguru": {"upper": {"Eye_Spread": 30, "Eye_Highlight_Hide": 100, "Brow_Sorrow": 40}, "mouth": {"Fcl_MTH_A": 15, "Fcl_MTH_U": 30, "mouthFrown": 40, **T}, "symbols": ["guruguru"]},
    "wink_2": {"upper": {"Fcl_EYE_Close_L": 100, "Brow_Joy": 20}, "mouth": MOUTHS["smile"], "blink": False},
    "smile_3": {"upper": {"Eye_Joy": 100, "Brow_Joy": 30}, "mouth": OPEN_SMILE},
}

PRESETS = {name: EMOTIONS[name] for name in ("happy", "angry", "sad", "relaxed", "surprised")}  # the VRM presets, for viewers that only read those


def recipe(name):
    return EMOTIONS.get(name) or NAMED.get(name) or PRESETS[name]


def closure(name):
    """How far a face closes her eyes, 0 open to 1 shut: Kyndred scales a blink by what is left."""
    upper = recipe(name)["upper"]
    return round(min(1.0, sum(face_parts.CLOSURE.get(k, 0) * w / 100 for k, w in upper.items())), 4)


def is_symbol_face(name):
    """A face that must not blink: one with symbols over her eyes, or one that holds an eye shut on its own (a wink)."""
    r = recipe(name)
    return bool(face_parts.EYE_SYMBOLS & set(r.get("symbols", []))) or r.get("blink", True) is False
