#!/usr/bin/env bash
# Checks that run.sh and fetch.sh refuse an unknown argument and a modified
# source tree. Run it after ./fetch.sh, from a clean state.
#
# It changes one file under src/vcp-sdk, adds one file under src/vap-spec and
# puts both back. It does not run the tests and writes nothing under results/.
set -uo pipefail
cd "$(dirname "$0")"

MARKED="src/vcp-sdk/README.md"
ADDED="src/vap-spec/check-guards-untracked.tmp"
failed=0

state() { git -C "$1" status --porcelain 2>&1; }

if [ ! -d src/vcp-sdk/.git ] || [ ! -d src/vap-spec/.git ]; then
  echo "Sources missing. Run ./fetch.sh first." >&2
  exit 2
fi
if [ -n "$(state src/vcp-sdk)" ] || [ -n "$(state src/vap-spec)" ]; then
  echo "src/ is not clean, so this check would overwrite your changes. Nothing was done." >&2
  exit 2
fi

restore() {
  git -C src/vcp-sdk checkout --quiet -- README.md
  rm -f "$ADDED"
}
trap restore EXIT

summary_before="$(cksum results/summary.json 2>/dev/null || echo absent)"

# expect <exit code> <description> <command...>
expect() {
  local want="$1" what="$2" got
  shift 2
  "$@" > /dev/null 2>&1
  got=$?
  if [ "$got" -eq "$want" ]; then
    echo "ok    $what (exit $got)"
  else
    echo "FAIL  $what: exit $got, expected $want"
    failed=1
  fi
}

expect 2 "run.sh refuses an unknown argument" ./run.sh sdks
expect 2 "run.sh refuses a second argument" ./run.sh sdk ca01

printf '\ncheck-guards marker\n' >> "$MARKED"
expect 2 "run.sh refuses a changed file under src/" ./run.sh ca01
expect 2 "fetch.sh refuses a changed file under src/" ./fetch.sh
git -C src/vcp-sdk checkout --quiet -- README.md

: > "$ADDED"
expect 2 "run.sh refuses an added file under src/" ./run.sh ca01
expect 2 "fetch.sh refuses an added file under src/" ./fetch.sh
rm -f "$ADDED"

if [ -n "$(state src/vcp-sdk)" ] || [ -n "$(state src/vap-spec)" ]; then
  echo "FAIL  src/ was not put back"
  failed=1
else
  echo "ok    src/ is back at the pinned commits"
fi

summary_after="$(cksum results/summary.json 2>/dev/null || echo absent)"
if [ "$summary_before" = "$summary_after" ]; then
  echo "ok    results/summary.json was not touched"
else
  echo "FAIL  results/summary.json changed"
  failed=1
fi

exit "$failed"
