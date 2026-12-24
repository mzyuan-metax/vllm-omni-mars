#!/usr/bin/env bash
# MiniMax-Music3 demo: lyrics + caption -> song via /v1/audio/speech (wav).
# Prereq: server up with --deploy-config minimax_music3_2gpu.yaml (mars/QUICK_START.md §3).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API="${API_URL:-http://127.0.0.1:8000/v1/audio/speech}"
MODEL="${MUSIC_MODEL:-/mnt/data1/models/MiniMax-Music3}"
OUT="${OUT:-$HERE/out}"
mkdir -p "$OUT"

curl --fail-with-body -sS -X POST "$API" \
  -H 'Content-Type: application/json' \
  -d "{
    \"model\": \"$MODEL\",
    \"input\": \"夜色渐深 城市灯光次第亮起\n我把心事写成歌 唱给风听\n[chorus]\n啦 啦啦 啦 夜色温柔\",
    \"instructions\": \"一首温柔的中文流行歌曲，女声，钢琴与弦乐，节奏舒缓，夜晚氛围\",
    \"response_format\": \"wav\",
    \"max_new_tokens\": 200
  }" \
  -o "$OUT/song.wav" -D "$OUT/song.headers"

echo "DONE: $OUT/song.wav"
