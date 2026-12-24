#!/usr/bin/env bash
# Offline-aware install of vllm-omni-mars runtime dependencies.
#
# On an air-gapped real-card host, pre-populate a wheelhouse and run with:
#   WHEELHOUSE=/path/to/wheels bash mars/scripts/install_deps.sh
# On a networked host, plain:
#   bash mars/scripts/install_deps.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REQ="${HERE}/../requirements.txt"
WHEELHOUSE="${WHEELHOUSE:-}"

if [[ -n "${WHEELHOUSE}" ]]; then
  pip install --no-index --find-links "${WHEELHOUSE}" -r "${REQ}"
else
  pip install -r "${REQ}"
fi
