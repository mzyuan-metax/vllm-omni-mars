#!/usr/bin/env bash
# Reproducible MiniMax-H3 video-generation matrix runner.
#
# Prereq: a vllm-omni-mars MiniMax-H3 server is already serving on API_URL
# (see TEST_REPORT.md §1 for launch flags; --task-type fl2va for single/dual,
#  --task-type ref2va for the Ref2VA partition).
#
# Usage:
#   BENCH_MODE=single API_URL=http://127.0.0.1:8000/v1/videos/sync \
#     bash run_matrix.sh cases_single.json
#   BENCH_MODE=dual   bash run_matrix.sh cases_dual.json
#   BENCH_MODE=ref2va bash run_matrix.sh cases_ref2va.json
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CASES="${1:-${HERE}/cases_single.json}"
export BENCH_MODE="${BENCH_MODE:-single}"
export BENCH_CASES="$(cat "${CASES}")"
export API_URL="${API_URL:-http://127.0.0.1:8000/v1/videos/sync}"
export BENCH_OUT="${BENCH_OUT:-/tmp/h3_matrix}"
exec "${PYTHON:-python3}" "${HERE}/run_matrix.py"
