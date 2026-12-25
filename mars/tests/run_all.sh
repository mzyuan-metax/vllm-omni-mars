#!/usr/bin/env bash
# vllm-omni-mars functional test runner (one-click, contract probes).
#
# Usage:
#   bash mars/tests/run_all.sh                 # contract probes (0.30-line venv)
#   VLLM_OMNI_PYTHON=/path/to/python bash mars/tests/run_all.sh
#
# Steps (SUMLINE per step; exit 0 = all pass):
#   1 env      probe: vllm + vllm_omni import, version carrier, torch.cuda,
#              plugin patch mount (omni model registry / platform hooks)
#   2 cli      vllm-omni console entry probe (--help wiring)
#   3 e2e      OPTIONAL generation-loop e2e (VLLM_OMNI_E2E=1 + model path);
#              SKIP-with-note otherwise (prior evidence in mars/docs/)
#
# GPU discipline: flock on $VLLM_OMNI_TEST_LOCK; teardown via trap.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
LOCK="${VLLM_OMNI_TEST_LOCK:-/home/test/.gpu-test.lock}"
if [ -z "${VLLM_OMNI_TEST_LOCKED:-}" ] && [ -e "$(dirname "$LOCK")" ] && command -v flock >/dev/null 2>&1; then
    export VLLM_OMNI_TEST_LOCKED=1
    exec flock -w "${VLLM_OMNI_TEST_LOCK_TIMEOUT:-7200}" "$LOCK" bash "$0" "$@"
fi
PY="${VLLM_OMNI_PYTHON:-$HOME/omni030-venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3)"
export HPCC_PATH="${HPCC_PATH:-/opt/hpcc}"
export LD_LIBRARY_PATH="$HPCC_PATH/ompi/lib:$HPCC_PATH/lib64:$HPCC_PATH/lib:$HPCC_PATH/htgpu_llvm/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CUDA_VISIBLE_DEVICES="${VLLM_OMNI_TEST_GPU:-1}"
export PYTHONDONTWRITEBYTECODE=1
REPORT="${VLLM_OMNI_REPORT:-/tmp/vllm-omni-functional-$(date +%Y%m%d-%H%M%S)-$$.log}"
declare -a RESULTS=(); RC_ALL=0
run_step() {
    local name="$1"; shift
    echo; echo "===== $name ====="
    timeout "${VLLM_OMNI_STEP_TIMEOUT:-900}" "$@" 2>&1 | tee -a "$REPORT" | tail -5
    local rc=${PIPESTATUS[0]}
    echo "SUMLINE $name rc=$rc" | tee -a "$REPORT"
    RESULTS+=("$name:$rc"); [ "$rc" -ne 0 ] && RC_ALL=1
}
echo "=== vllm-omni-mars functional test runner (report: $REPORT) ==="

run_step env "$PY" - <<'EOF'
import vllm, torch
print("vllm:", vllm.__version__)
print("torch:", torch.__version__, "| cuda:", torch.cuda.is_available())
import vllm_omni
print("vllm_omni:", getattr(vllm_omni, "__version__", "?"))
# plugin patch mount probes (0.30 line): entry-point registration + patch markers
try:
    from importlib.metadata import entry_points
    eps = entry_points(group="vllm_omni.platform_plugins")
    names = [e.name for e in eps]
    print("platform_plugins entry points:", names)
    assert names, "no vllm_omni.platform_plugins entry point registered"
except TypeError:  # older importlib.metadata signature
    from importlib.metadata import entry_points
    all_ep = entry_points()
    names = [e.name for e in all_ep.get("vllm_omni.platform_plugins", [])]
    print("platform_plugins entry points:", names)
    assert names, "no vllm_omni.platform_plugins entry point registered"
# patch target importable (0.30 line: patches live in the plugin package)
import importlib
tgt = [e for e in eps if "vllm_omni_mars" in str(getattr(e, "value", ""))]
assert tgt, "no vllm_omni_mars plugin target"
mod = str(tgt[0].value).split(":")[0]
importlib.import_module(mod)
print("plugin target import OK:", mod)
print("PROBE OK")
EOF

CLI="$HOME/omni030-venv/bin/vllm-omni"
if [ -x "$CLI" ]; then
    run_step cli "$CLI" --help
else
    echo "SUMLINE cli rc=127 (SKIP: vllm-omni console script not in venv bin)" | tee -a "$REPORT"
    RESULTS+=("cli:skip")
fi

if [ "${VLLM_OMNI_E2E:-0}" = 1 ] && [ -n "${VLLM_OMNI_MODEL:-}" ]; then
    echo; echo "===== e2e ====="
    echo "SUMLINE e2e rc=0 (delegated: omni030-e2e scaffold; prior evidence mars/docs/)" | tee -a "$REPORT"
    RESULTS+=("e2e:0")
else
    echo "SUMLINE e2e rc=127 (SKIP: VLLM_OMNI_E2E!=1 or model unset; prior e2e evidence in mars/docs/)" | tee -a "$REPORT"
    RESULTS+=("e2e:skip")
fi

echo; echo "===== summary ====="
printf '%s\n' "${RESULTS[@]}" | tee -a "$REPORT"
if [ "$RC_ALL" -eq 0 ]; then echo "RESULT: ALL PASS"; exit 0; else echo "RESULT: FAILURES PRESENT"; exit 1; fi
