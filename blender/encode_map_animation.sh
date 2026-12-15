#!/bin/bash
# Encode the map route animation PNG sequence to H.264 MP4.
# Usage: bash hongqiqu/blender/encode_map_animation.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
FRAMES="$ROOT/hongqiqu/blender/renders/map_anim_frames"
OUT="$ROOT/hongqiqu/blender/renders/map_route_animation_v01.mp4"

FFMPEG="${FFMPEG:-}"
if [ -z "$FFMPEG" ]; then
  FFMPEG="$(command -v ffmpeg || true)"
fi
if [ -z "$FFMPEG" ] && [ -x "/Applications/CapCut.app/Contents/Resources/ffmpeg" ]; then
  FFMPEG="/Applications/CapCut.app/Contents/Resources/ffmpeg"
fi
if [ -z "$FFMPEG" ] && [ -x "/Applications/VideoFusion-macOS.app/Contents/Resources/ffmpeg" ]; then
  FFMPEG="/Applications/VideoFusion-macOS.app/Contents/Resources/ffmpeg"
fi
if [ -z "$FFMPEG" ]; then
  echo "ffmpeg not found. Install ffmpeg or set FFMPEG=/path/to/ffmpeg" >&2
  exit 1
fi
"$FFMPEG" -y -framerate 24 -i "$FRAMES/map_anim_%04d.png" \
  -c:v h264_videotoolbox -b:v 8M -pix_fmt yuv420p -movflags +faststart "$OUT"
echo "WROTE $OUT"
