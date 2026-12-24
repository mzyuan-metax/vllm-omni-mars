#!/usr/bin/env bash
# MiniMax-H3 demo: text-to-video + first-frame image-to-video via /v1/videos/sync.
# Prereq: server up (see mars/QUICK_START.md §3); OUT dir for artifacts.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API="${API_URL:-http://127.0.0.1:8000/v1/videos/sync}"
OUT="${OUT:-$HERE/out}"
mkdir -p "$OUT"

# Case 1: text-to-video (t2va), 5s @ 832x480 16:9
curl --fail-with-body -sS -X POST "$API" \
  -F 'prompt=At night, three cats march into a bedroom playing tiny brass instruments, then abruptly file out, with synchronized room ambience.' \
  -F width=832 -F height=480 -F aspect_ratio=16:9 -F fps=24 \
  -F num_inference_steps=6 -F flow_shift=12 -F seed=1101 \
  -F 'extra_params={"task":"t2va","duration":5.0,"audio_flow_shift":3.0}' \
  -o "$OUT/t2va.mp4" -D "$OUT/t2va.headers"

# Case 2: first-frame image-to-video (fl2va), 5s
python3 - "$OUT/first.png" <<'PY'
import sys
from PIL import Image, ImageDraw
im = Image.new("RGB", (832, 480), (51, 102, 153))
ImageDraw.Draw(im).ellipse((277, 120, 554, 360), fill=(255, 230, 180))
im.save(sys.argv[1])
PY
curl --fail-with-body -sS -X POST "$API" \
  -F 'prompt=A glowing orange sun rises slowly over a calm blue sea, warm light rippling on the water with gentle ocean ambience.' \
  -F width=832 -F height=480 -F aspect_ratio=16:9 -F fps=24 \
  -F num_inference_steps=6 -F flow_shift=12 -F seed=2101 \
  -F 'extra_params={"task":"fl2va","duration":5.0,"audio_flow_shift":3.0}' \
  -F "input_reference=@$OUT/first.png;type=image/png" \
  -o "$OUT/fl2va_first.mp4" -D "$OUT/fl2va_first.headers"

echo "DONE: $OUT/t2va.mp4 $OUT/fl2va_first.mp4"
