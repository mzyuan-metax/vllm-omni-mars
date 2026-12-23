#!/usr/bin/env bash
# Reproducible MiniMax-H3 video generation benchmark (T2VA / first-frame / first+last-frame).
#
# Prerequisites: a running vllm-omni-mars MiniMax-H3 FL2VA server on API_URL
# (see mars/reports/minimax_h3_video_performance.md for launch flags).
# Usage:
#   OUT_DIR=/tmp/h3_bench bash mars/tests/minimax_h3_video/run_bench.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_URL="${API_URL:-http://127.0.0.1:8000/v1/videos/sync}"
OUT_DIR="${1:-${OUT_DIR:-/tmp/h3_bench}}"
STEPS="${NUM_INFERENCE_STEPS:-6}"
DURATION="${H3_DURATION:-4.0}"
WIDTH="${H3_WIDTH:-832}"
HEIGHT="${H3_HEIGHT:-480}"
mkdir -p "${OUT_DIR}"

# Deterministic 832x480 reference frames; PIL is available in the omni venv.
python3 - "${OUT_DIR}/first.png" "${OUT_DIR}/last.png" "${WIDTH}" "${HEIGHT}" <<'PY'
import sys
from PIL import Image, ImageDraw
first, last, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
for path, color in ((first, (51, 102, 153)), (last, (204, 102, 51))):
    im = Image.new("RGB", (w, h), color)
    ImageDraw.Draw(im).ellipse((w // 3, h // 4, 2 * w // 3, 3 * h // 4), fill=(255, 230, 180))
    im.save(path)
PY

run_case() {
    local name="$1"; shift
    local out="${OUT_DIR}/${name}.mp4"
    local hdr="${OUT_DIR}/${name}.headers"
    echo "=== ${name} ==="
    curl --fail-with-body -sS -X POST "${API_URL}" "$@" -o "${out}" -D "${hdr}"
    local t
    t="$(grep -i '^x-inference-time-s:' "${hdr}" | tr -d '\r' | awk '{print $2}')"
    printf '%s: PASS  size=%s bytes  inference=%ss\n' \
        "${name}" "$(stat -c %s "${out}")" "${t:-n/a}"
    if command -v ffprobe >/dev/null 2>&1; then
        ffprobe -v error -show_entries \
            stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,sample_rate,channels \
            -of compact "${out}"
    fi
}

COMMON=(
    -F "width=${WIDTH}"
    -F "height=${HEIGHT}"
    -F "aspect_ratio=16:9"
    -F fps=24
    -F "num_inference_steps=${STEPS}"
    -F flow_shift=12
)

run_case t2va \
    "${COMMON[@]}" \
    -F 'prompt=At night, three cats march into a bedroom playing tiny brass instruments, then abruptly file out, with synchronized room ambience.' \
    -F seed=1101 \
    -F "extra_params={\"task\":\"t2va\",\"duration\":${DURATION},\"audio_flow_shift\":3.0}"

run_case fl2va_first \
    "${COMMON[@]}" \
    -F 'prompt=A glowing orange sun rises slowly over a calm blue sea, warm light rippling on the water with gentle ocean ambience.' \
    -F seed=2101 \
    -F "extra_params={\"task\":\"fl2va\",\"duration\":${DURATION},\"audio_flow_shift\":3.0}" \
    -F "input_reference=@${OUT_DIR}/first.png;type=image/png"

run_case fl2va_first_last \
    "${COMMON[@]}" \
    -F 'prompt=The glowing sun moves smoothly across the sky from blue to warm orange, rippling water and gentle ocean ambience.' \
    -F seed=2102 \
    -F "extra_params={\"task\":\"fl2va\",\"duration\":${DURATION},\"frame_indices\":[0,-1],\"audio_flow_shift\":3.0}" \
    -F "input_references=@${OUT_DIR}/first.png;type=image/png" \
    -F "input_references=@${OUT_DIR}/last.png;type=image/png"

echo "ALLDONE ${OUT_DIR}"
