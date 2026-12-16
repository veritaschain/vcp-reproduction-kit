#!/usr/bin/env bash
# Offline reproduction: vcp-sdk Python tests (incl. test vectors) + LTEP-CA01 checks.
# Run ./fetch.sh first (network: pinned sources + dependency wheels).
# This script is fully offline: pip installs only from vendor/wheels
# (--no-index), and the SDK is built with --no-build-isolation using the
# vendored setuptools.
set -uo pipefail
cd "$(dirname "$0")"

PART="${1:-all}"
mkdir -p results
SUMMARY="results/summary.json"
START_TS="$(date +%s)"

declare -A STATUS DURATION

run_step() {
  local name="$1"; shift
  local t0 t1 rc
  t0="$(date +%s)"
  echo "=== $name ==="
  "$@" > "results/$name.log" 2>&1
  rc=$?
  t1="$(date +%s)"
  STATUS["$name"]=$rc
  DURATION["$name"]=$((t1 - t0))
  tail -n 5 "results/$name.log" || true
  echo "--- $name exit=$rc duration=${DURATION[$name]}s (log: results/$name.log)"
}

if [ ! -d src/vcp-sdk ] || [ ! -d src/vap-spec ]; then
  echo "Sources missing. Run ./fetch.sh first." >&2
  exit 2
fi

if [ "$PART" = "all" ] || [ "$PART" = "sdk" ]; then
  if [ ! -d vendor/wheels ]; then
    echo "vendor/wheels missing. Run ./fetch.sh first." >&2
    exit 2
  fi
  if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
  fi
  # No fallback: any install failure must surface as a nonzero exit code.
  # In locked mode every wheel is checked against requirements.lock again
  # at install time. The installed versions are written to
  # results/pip-freeze.txt so a report can state exactly what ran.
  run_step sdk-install bash -ec '
    if [ "$(cat vendor/dependency-mode 2>/dev/null)" = "locked" ]; then
      .venv/bin/python -m pip install --quiet --no-index --find-links vendor/wheels \
        --require-hashes -r requirements.lock
    else
      .venv/bin/python -m pip install --quiet --no-index --find-links vendor/wheels \
        -r requirements.in
    fi
    .venv/bin/python -m pip install --quiet --no-index --no-build-isolation --no-deps \
      -e src/vcp-sdk/python
    .venv/bin/python -m pip list --format=freeze > results/pip-freeze.txt
  '
  run_step sdk-tests .venv/bin/python -m pytest src/vcp-sdk/python/tests -q
fi

if [ "$PART" = "all" ] || [ "$PART" = "ca01" ]; then
  run_step ca01-verify node src/vap-spec/experiments/ltep/ca01/verify.mjs
  run_step ca01-controls node --test \
    src/vap-spec/experiments/ltep/ca01/receipt-controls.test.mjs \
    src/vap-spec/experiments/ltep/ca01/deployment-controls.test.mjs \
    src/vap-spec/experiments/ltep/ca01/attempt-coverage.test.mjs \
    src/vap-spec/experiments/ltep/ca01/execution-evidence.test.mjs \
    src/vap-spec/experiments/ltep/ca01/authority-lookup.test.mjs \
    src/vap-spec/experiments/ltep/ca01/approval-scope.test.mjs \
    src/vap-spec/experiments/ltep/ca01/retry-evidence.test.mjs
fi

END_TS="$(date +%s)"
{
  echo '{'
  echo "  \"kit\": \"vcp-vap-reproduction-starter-kit\","
  echo "  \"sdk_commit\": \"$(git -C src/vcp-sdk rev-parse HEAD 2>/dev/null || echo unknown)\","
  echo "  \"vap_commit\": \"$(git -C src/vap-spec rev-parse HEAD 2>/dev/null || echo unknown)\","
  echo "  \"dependency_mode\": \"$(cat vendor/dependency-mode 2>/dev/null || echo unrecorded)\","
  echo "  \"python\": \"$(python3 --version 2>&1)\","
  echo "  \"node\": \"$(node --version 2>&1)\","
  echo "  \"total_duration_seconds\": $((END_TS - START_TS)),"
  echo '  "steps": {'
  first=1
  for k in "${!STATUS[@]}"; do
    [ $first -eq 1 ] || echo ','
    first=0
    printf '    "%s": {"exit_code": %s, "duration_seconds": %s, "log": "results/%s.log"}' \
      "$k" "${STATUS[$k]}" "${DURATION[$k]}" "$k"
  done
  echo ''
  echo '  }'
  echo '}'
} > "$SUMMARY"

echo "Summary written to $SUMMARY"
overall=0
for k in "${!STATUS[@]}"; do [ "${STATUS[$k]}" -eq 0 ] || overall=1; done
exit $overall
