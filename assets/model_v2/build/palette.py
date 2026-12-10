# Every colour on v2, taken from the character brief's midnight-noir table, as sRGB hex.
SKIN = "F8E5DC"
SKIN_SHADE = "EBC6BD"
# Her painted lip line, Rin's colours: a faint rose middle darkening to maroon corners (Ethan's pick A, 2026-12-10).
LIP_LINE = "B97B7C"
LIP_CORNER = "643A37"
LIP_HIGHLIGHT = "FFF8F5"
# Inside her open mouth, Rin's colours sampled top to bottom: dark maroon under the upper lip, coral red, a light
# coral tongue; teeth white where a face shows them (mouth_paint.py).
MOUTH_DEEP = "3E1A1A"
MOUTH_INSIDE = "D16058"
MOUTH_TONGUE = "DC9788"
MOUTH_TEETH = "FFFFFF"
LASH_SHADOW = "B9B6D3"  # the shadow her upper lashes throw on her eye whites: a cool lavender grey
BLUSH = "F59AA0"  # her cheeks and nose
OUTLINE = "02051A"
HAIR = "DCE7FF"
HAIR_SHADE = "8EA6E8"
HAIR_TIP = "BFD0F8"
HAIR_DEEP = "6B82D6"
HAIR_HIGHLIGHT = "F7FBFF"
HAIR_PONY = "AFC3F4"
HAIR_PONY_END = "10185A"
HAIR_LINE = "2F3E96"
HAIR_STRIP = "18D8F2"
HAIR_STRIP_DEEP = "0A8CBE"
IRIS_RIM = "020626"
IRIS_MID = "1A78E6"
IRIS_GLOW = "6CF2FF"
IRIS_HIGHLIGHT = "E0FCFF"
BROW = "16288A"
HOODIE = "F7F1E5"
HOODIE_SHADE = "E9DEC9"
HOODIE_CREASE = "D6C8AC"
LINING = "5766A8"
LINING_SHADE = "47558F"
SHORTS = "9FB1DC"
SHORTS_SHADE = "8496C6"
SOCK = "5766A8"
SOCK_SHADE = "47558F"
SOCK_END = "070D3C"
SOCK_END_SHADE = "040829"
SHOE = "E9ECF7"
SHOE_SHADE = "C9CFE4"
SOLE = "E8B84C"
SOLE_SHADE = "B88E32"
ZIP = "EBCB8A"
ZIP_DARK = "8C7240"
TOP = "232C6E"  # O2 outfit (docs/orbit/o2-outfit.md): the sleeveless top
TOP_SHADE = "161D4F"
EDGE = "8E9BE0"  # the top's edging, the briefs' waistband
EDGE_SHADE = "7280C8"
BELT = "20243F"
BELT_SHADE = "14172B"
SKIRT = "E4E8F5"
SKIRT_SHADE = "C3CBE3"
PLEAT = "B4BEDE"  # the narrow band along each pleat's fold: a deeper ice blue, so the pleats read as folds, not drawn lines
PLEAT_SHADE = "9AA5CC"
# The bought parka and shorts (docs/orbit/o2-parka.md) keep their painted colour maps; these tint them, as her other
# cloth's shadow and lining tones relate to its lit tone.
PAINTED_LIT = "FFFFFF"
PAINTED_SHADE = "A1A8B8"
PAINTED_LINING = "8088A0"
PAINTED_LINING_SHADE = "5C6478"
PARKA = "F2F7FD"  # the white parka tinted to the palest blue
PARKA_SHADE = "C7D3E4"  # a light, cool shadow, so the folds stay soft on so pale a cloth
DENIM_SHADE = "121315"  # the black denim in shadow, for its line: its map's median where its mask shows, times PAINTED_SHADE (re-measure if the map changes)
PARKA_CORD = "C98196"  # its drawstrings, dusty pink, so they stand apart from so pale a cloth
BRIEFS = "232C6E"
BRIEFS_SHADE = "161D4F"
STAR = "FFF1A6"
STOCKING_STAR = "FFF3B8"
TATTOO = "14248C"  # a saturated navy (Ethan, 2026-11-10)
TATTOO_RIM = "14248C"
ORB_CYAN = "E8FEFF"
ORB_CYAN_GLOW = "36DCF6"
ORB_GOLD = "FFF6D2"
ORB_GOLD_GLOW = "FFC24E"


def linear(hex_colour):
    """sRGB hex to linear RGBA, which is what Blender's colour sockets take."""
    out = []
    for i in (0, 2, 4):
        c = int(hex_colour[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)
EYE_SYMBOL_LINE = "2B2140"  # the > < and the swirl over her eyes, a deep plum like her lash line; starting value, Ethan picks at the face sheets
EYE_SYMBOL_LIGHT = "FFFFFF"  # the sparkles in her eyes and the swirl's ground
