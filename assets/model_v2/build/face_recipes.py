# Her 32 faces and the five VRM presets as Kyndred builds a face: an upper half (eyes, brows, cheeks) and a mouth half,
# each shape key -> percent, plus the symbols shown over her face (blush, tears, paleness) and her iris brightness.
# Kyndred's face.json keeps each emotion as {upper, mouth} so a talking face can duck the mouth alone; MMD and VRoid
# models carry the same split in their morph regions. Every mouth that does not open carries Fcl_MTH_Close, so her
# lips meet and the painted lip line does not split around her teeth. The faces that were drawn ink lines are now
# sculpted keys over that closed mouth, matching the drawn shape (her left is the side of her star).
#     import face_recipes as fr; fr.RECIPES["smirk"]
import face_parts

REST = {"upper": {"Fcl_EYE_Close": 20}, "mouth": {"Fcl_MTH_Close": 100}}  # her resting lid and closed mouth

RECIPES = {
    'observing': {'upper': {'Fcl_EYE_Close': 20, 'Gaze_L': 70, 'Gaze_Down': 8}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 30}},
    'deadpan': {'upper': {'Fcl_EYE_Close': 38, 'Eye_UpperLid_In_L': 100, 'Eye_UpperLid_In_R': 100, 'browDownLeft': 22, 'browDownRight': 22}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 30}},
    'side_eye': {'upper': {'Fcl_EYE_Close': 32, 'Gaze_L': 135, 'browDownLeft': 40, 'browOuterUpRight': 22}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 20, 'mouthSmileLeft': 40}},
    'eye_roll': {'upper': {'Fcl_EYE_Close': 28, 'Gaze_Up': 105, 'Gaze_R': 25, 'browOuterUpRight': 20, 'browDownLeft': 10}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 50}},
    'skeptical': {'upper': {'Fcl_EYE_Close': 20, 'browOuterUpLeft': 55, 'Brow_Tilt_L': 25, 'browDownRight': 45, 'eyeSquintRight': 45, 'Gaze_R': 10}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 30, 'mouthSmileLeft': 35}},
    'smirk': {'upper': {'Fcl_EYE_Close': 34, 'browOuterUpLeft': 38, 'browDownRight': 26, 'eyeSquintLeft': 14}, 'mouth': {'Fcl_MTH_Close': 100, 'Fcl_MTH_Angry': 60, 'mouthSmileLeft': 70}},
    'amused': {'upper': {'Fcl_EYE_Close': 14, 'eyeSquint+LowerUp_L': 50, 'eyeSquint+LowerUp_R': 50, 'cheekSquintLeft': 40, 'cheekSquintRight': 40, 'Brow_Joy': 18, 'browOuterUpLeft': 18}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthSmile': 50, 'mouthSmileLeft': 30}},
    'curious': {'upper': {'Fcl_EYE_Close': 4, 'Eye_Spread': 38, 'Eye_Iris_Size': -14, 'Highlight_Big': 40, 'Gaze_L': 46, 'Gaze_Up': 18, 'browOuterUpLeft': 36, 'browInnerUp_L': 12}, 'mouth': {'Mouth_O': 20, 'Mouth_A': 10, 'Mouth_Small': 40}},
    'thinking': {'upper': {'Fcl_EYE_Close': 20, 'Gaze_Up': 52, 'Gaze_R': 72, 'Brow_Tilt_R': -32, 'browDownLeft': 24, 'eyeSquintLeft': 18}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthRight': 60, 'mouthFrownRight': 40}},
    'realizing': {'upper': {'Eye_Spread': 78, 'Eye_Surprised': 36, 'Eye_Iris_Size': 6, 'Brow_Surprised': 46}, 'mouth': {'Mouth_O': 40, 'Mouth_Surprised': 20, 'Mouth_Small': 20}},
    'wonder': {'upper': {'Eye_Spread': 70, 'Eye_Iris_Size': -16, 'Highlight_Big': 80, 'Gaze_Up': 48, 'Gaze_L': 18, 'browInnerUp': 30, 'Brow_Surprised': 28}, 'mouth': {'Mouth_A': 22, 'Mouth_Small': 30}},
    'soft_smile': {'upper': {'Eye_Spread': 22, 'Eye_Fun': 16, 'eyeSquint+LowerUp_L': 16, 'eyeSquint+LowerUp_R': 16, 'Highlight_Big': 55, 'Brow_Joy': 22}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthSmile': 55}},
    'fond': {'upper': {'Eye_Joy': 100, 'Brow_Joy': 26, 'browInnerUp': 26}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthSmile': 50}},
    'laugh': {'upper': {'Eye_Joy': 100, 'Brow_Sorrow': 20, 'Brow_Joy': 30}, 'mouth': {'Mouth_Joy': 100, 'jawOpen': 18, 'mouthSmileLeft': 40, 'Teeth_Vampire_Up': 70}},
    'flustered': {'upper': {'Eye_Spread': 26, 'Eye_Sorrow': 46, 'Gaze_R': 100, 'Gaze_Down': 34, 'browInnerUp': 46, 'browDownLeft': 12, 'browDownRight': 12}, 'mouth': {'Fcl_MTH_Close': 100, 'Mouth_Small': 50, 'mouthFrown': 40}, 'symbols': ['blush']},
    'shy': {'upper': {'Fcl_EYE_Close': 28, 'Gaze_Down': 78, 'Gaze_R': 34, 'Brow_Sorrow': 28}, 'mouth': {'Fcl_MTH_Close': 100, 'Mouth_Small': 60, 'mouthSmile': 30}, 'symbols': ['blush_light']},
    'startled': {'upper': {'Eye_Surprised': 128, 'Eye_Iris_Size': 24, 'Brow_Surprised': 82}, 'mouth': {'Mouth_Surprised': 62, 'Teeth_Hide_Low': 40}},
    'quiet_hurt': {'upper': {'Fcl_EYE_Close': 40, 'Gaze_Down': 86, 'Gaze_R': 70, 'Eye_Highlight_Hide': 100, 'browInnerUp': 30, 'browDownLeft': 16, 'browDownRight': 16}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 60, 'Mouth_Small': 20}, 'iris': 0.42},
    'teary': {'upper': {'Eye_Sorrow': 50, 'Fcl_EYE_Close': 6, 'Highlight_Big': 100, 'Gaze_Down': 12, 'browInnerUp': 66, 'browDownLeft': 16, 'browDownRight': 16, 'eyeSquint+LowerUp_L': 12, 'eyeSquint+LowerUp_R': 12}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 55, 'Mouth_Small': 30}, 'symbols': ['flush', 'tears_teary']},
    'weeping': {'upper': {'Eye_Sorrow': 62, 'Fcl_EYE_Close': 14, 'Highlight_Big': 100, 'Gaze_Down': 14, 'browInnerUp': 78, 'browDownLeft': 18, 'browDownRight': 18, 'eyeSquint+LowerUp_L': 14, 'eyeSquint+LowerUp_R': 14}, 'mouth': {'Mouth_A': 24, 'mouthFrown': 100, 'Mouth_Small': 30}, 'symbols': ['flush', 'tears_weeping']},
    'sorry': {'upper': {'Brow_Sorrow': 70, 'Fcl_EYE_Close': 30, 'Gaze_Down': 48, 'Gaze_R': 10}, 'mouth': {'Fcl_MTH_Close': 100, 'Mouth_Small': 40, 'mouthFrown': 40, 'mouthFrownLeft': 40}},
    'annoyed': {'upper': {'Fcl_EYE_Close': 14, 'Eye_Angry': 130, 'browDownLeft': 72, 'browDownRight': 72, 'Brow_Tilt': 46, 'Gaze_R': 24}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 50, 'mouthFrownLeft': 50}},
    'opinion': {'upper': {'Fcl_EYE_Close': 16, 'browOuterUpLeft': 30, 'browDownRight': 22}, 'mouth': {'Mouth_A': 44, 'Mouth_E': 30, 'Mouth_Small': 14}},
    'sigh': {'upper': {'eyeBlink': 100, 'Brow_Sorrow': 44}, 'mouth': {'mouthFunnel': 46, 'Mouth_A': 14}},
    'drowsy': {'upper': {'Fcl_EYE_Close': 68, 'Gaze_Down': 40, 'Brow_Tilt': -24, 'browDownLeft': 8, 'browDownRight': 8}, 'mouth': {'Fcl_MTH_Close': 100, 'Mouth_Small': 60, 'mouthFrown': 30}},
    'pout': {'upper': {'cheekPuff': 120, 'Fcl_EYE_Close': 16, 'Gaze_R': 92, 'Gaze_Down': 10, 'browInnerUp': 26, 'browDownLeft': 30, 'browDownRight': 30}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFunnel': 40, 'mouthFrown': 60}, 'symbols': ['blush_light']},
    'angry': {'upper': {'Eye_Angry': 220, 'Eye_Iris_Size': 12, 'Brow_Tilt': 85, 'browDownLeft': 85, 'browDownRight': 85}, 'mouth': {'Mouth_A': 70, 'mouthStretchLeft': 100, 'mouthStretchRight': 100, 'mouthUpperUpLeft': 90, 'mouthUpperUpRight': 90, 'mouthFrown': 60, 'jawOpen': 6, 'Teeth_Vampire': 100}},
    'frightened': {'upper': {'Eye_Spread': 150, 'Eye_Surprised': 40, 'Eye_Iris_Size': 55, 'browInnerUp': 90, 'browDownLeft': 20, 'browDownRight': 20}, 'mouth': {'Mouth_E': 100, 'mouthStretchLeft': 100, 'mouthStretchRight': 100, 'mouthFrown': 60, 'Teeth_Hide_Up': -50, 'Teeth_Hide_Low': -50}, 'symbols': ['pale']},
    'cry': {'upper': {'eyeBlink': 100, 'Brow_Sorrow': 100, 'browInnerUp': 60}, 'mouth': {'Mouth_A': 100, 'mouthFrown': 100, 'mouthStretchLeft': 80, 'mouthStretchRight': 80, 'jawOpen': 15}, 'symbols': ['tears_cry']},
    'tongue_focus': {'upper': {'Fcl_EYE_Close': 16, 'eyeSquintLeft': 22, 'eyeSquintRight': 22, 'Eye_Iris_Size': 8, 'Gaze_Down': 24, 'browDownLeft': 46, 'browDownRight': 46, 'Brow_Tilt': 24}, 'mouth': {'Fcl_MTH_Close': 100, 'mouthFrown': 30}},
    'tongue_mischief': {'upper': {'Fcl_EYE_Close': 30, 'Gaze_Down': 55, 'Gaze_L': 30, 'browDownLeft': 40, 'browDownRight': 40, 'Brow_Tilt': 18}, 'mouth': {'mouthLeft': 55, 'Mouth_A': 22, 'tongueOut': 55, 'Mouth_Small': 30, 'Teeth_Hide': 100}},
    'practising_smile': {'upper': {'Fcl_EYE_Close': 20}, 'mouth': {'Mouth_I': 70, 'Mouth_E': 60, 'Mouth_O': 15, 'mouthSmile2_L': 60, 'mouthSmile2_R': 30}},
}

# Her talking mouths, the VRM vowels the player lip-syncs with: each a mix of her VRoid mouth keys fitted to the
# outline of Kyndred's Rin's mouth on a close capture (widths relative to each one's closed line, heights in nose-to-chin
# units), teeth hidden as Rin shows none. Rin's "u" was not captured: it is her "o" shrunk to 0.7.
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

PRESETS = {  # the VRM presets, for viewers that only read those
    "happy": {"upper": RECIPES["soft_smile"]["upper"], "mouth": {"Fcl_MTH_Joy": 100}},
    "angry": RECIPES["annoyed"],
    "sad": RECIPES["sorry"],
    "relaxed": RECIPES["fond"],
    "surprised": RECIPES["startled"],
}
EYE_SYMBOLS = {"tears_teary", "tears_weeping"}  # drawn to fit her open lids, so a blink would slide her lids under them


def recipe(name):
    return REST if name == "rest" else RECIPES.get(name) or PRESETS[name]


def closure(name):
    """How far a face closes her eyes, 0 open to 1 shut: Kyndred scales a blink by what is left."""
    upper = recipe(name)["upper"]
    return round(min(1.0, sum(face_parts.CLOSURE.get(k, 0) * w / 100 for k, w in upper.items())), 4)


def is_symbol_face(name):
    """A face whose symbols sit on her eyes: Kyndred's overrideBlink, it does not blink."""
    return bool(EYE_SYMBOLS & set(recipe(name).get("symbols", [])))
