# Every key on her face has a region; whole-face keys are only the VRoid/pack presets nothing uses any more.
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import face_parts as fp

keys = [k.name for k in bpy.data.objects["Face"].data.shape_keys.key_blocks][1:]
regions = {k: fp.region(k) for k in keys}
assert set(regions.values()) <= {"mouth", "eyes", "brows", "cheeks", "symbol", "whole"}, regions
whole = sorted(k for k, r in regions.items() if r == "whole")
assert all(k.startswith(("Fcl_ALL_", "Expression_")) for k in whole), whole
assert fp.CLOSURE["Fcl_EYE_Close"] == 1.0 and fp.CLOSURE["Eye_Joy"] == 0.9 and fp.CLOSURE["eyeBlink"] == 1.0
assert all(region == "mouth" for k, region in regions.items() if k in fp.OPENS)
print("PARTS passed", len(keys), "keys,", len(whole), "whole-face")
