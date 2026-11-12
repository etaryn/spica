#!/bin/sh
# Builds a room reel: checks, her motion, the room, the panel pass, her in the room with the panel on the hologram, the sound, and the result's checks.
# Usage: sh assets/model_v2/build/run_room.sh reels/<name> [preview]. Output: renders/reels/<name>/ (git-ignored): panel/, room/, preview.mp4 or reel.mp4.
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
[ -x "$B" ] || { echo "no Blender at $B"; exit 1; }
M="$(cd "$(dirname "$0")/.." && pwd -W)"  # assets/model_v2
DIR="$M/${1%/}"
NAME="$(basename "$DIR")"
MODE="${2:-}"
case "$MODE" in ""|preview) ;; *) echo "the mode is 'preview' or nothing, not '$MODE'"; exit 1;; esac
F="$M/spica-v2-clips.blend"
OUT="$M/renders/reels/$NAME"
MP4="$OUT/$([ "$MODE" = preview ] && echo preview || echo reel).mp4"
CHECK="$M/build/checks/check_reel.py"
SHOW="Error|Traceback|PROBLEM|checked|passed|ROOM|PANEL|REEL|BUILT|CLIP |ok$"
set -e -o pipefail  # a failing Blender run stops the script even through grep
python "$M/build/checks/test_reel_edit.py"
python -c "import json, sys; sys.path.insert(0, sys.argv[1]); import reel_edit as r; r.validate_room(r.load(sys.argv[2]), json.load(open(sys.argv[3]))['faces']); print('EDIT LIST ok')" "$M/build" "$DIR/reel.json" "$M/clips.json"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/room.py" 2>&1 | grep -E "$SHOW"
"$B" -b "$M/spica-room.blend" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- room 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/checks/check_room.py" -- her 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/clips.py" -- "reel:$NAME" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/checks/check_clips.py" -- clip "$NAME" 2>&1 | grep -E "$SHOW"
# "$B" -b "$F" --python-exit-code 1 -P "$CHECK" -- room_motion "$DIR" 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$CHECK" -- panel "$OUT/panelcheck" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$CHECK" -- roomfirst "$OUT/roomfirst" 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/reel_review.py" -- panel "$DIR" "$OUT/panel" 2>&1 | grep -E "$SHOW"
"$B" -b "$F" --python-exit-code 1 -P "$M/build/reel.py" -- room "$DIR" "$OUT" $MODE 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$M/build/reel_review.py" -- room "$DIR" "$OUT/room" "$MP4" $MODE 2>&1 | grep -E "$SHOW"
"$B" -b --factory-startup --python-exit-code 1 -P "$CHECK" -- scroll_review "$MP4" "$DIR" $MODE 2>&1 | grep -E "$SHOW"
echo "REEL done: $MP4"
