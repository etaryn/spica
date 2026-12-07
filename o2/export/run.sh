# O2 stage 0 from nothing: export her VRM, check it, and render the player beside Blender at each view for review.
#   sh o2/export/run.sh [view ...]     (default views: chest face faceq)
# Needs assets/model_v2/spica-v2.blend and `npm install` in o2/. Output: o2/model/, o2/renders/<view>_vs.png (player left, Blender right).
set -e
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
VIEWS="${*:-chest face faceq}"
rm -rf o2/model
"$BLENDER" -b assets/model_v2/spica-v2.blend --python-exit-code 1 -P o2/export/export_vrm.py -- "$(pwd)/o2/model" > o2/export.log 2>&1 || { tail -30 o2/export.log; exit 1; }
python o2/export/check_vrm.py o2/model
mkdir -p o2/renders
for v in $VIEWS; do
  (cd o2 && node record.js still "$v")
  "$BLENDER" -b assets/model_v2/spica-v2.blend -P o2/export/blender_still.py -- "$v" "$(pwd)/o2/renders/${v}_blender.png" > /dev/null 2>&1
  python -c "
from PIL import Image
a, b = Image.open('o2/renders/$v.png').convert('RGB'), Image.open('o2/renders/${v}_blender.png').convert('RGB')
s = Image.new('RGB', (a.width * 2 + 10, a.height), 'white'); s.paste(a, (0, 0)); s.paste(b, (a.width + 10, 0)); s.save('o2/renders/${v}_vs.png')"
  echo "wrote o2/renders/${v}_vs.png"
done
