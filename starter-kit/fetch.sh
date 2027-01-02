#!/usr/bin/env bash
# Fetch pinned sources. This is the ONLY step that needs the network.
set -euo pipefail
cd "$(dirname "$0")"

SDK_COMMIT="adc72f0eadd3fb30e462b7d4ed51ec225e178c81"
VAP_COMMIT="5f3ec284e3b94f598b92cf90079c79eabec0d661"

# Dependency mode. Default: the exact versions in requirements.lock, each
# checked against its SHA-256 hash. "--latest" ignores the lock and takes the
# newest versions that satisfy requirements.in; say so in your report.
case "${1:-}" in
  "")       DEP_MODE="locked" ;;
  --latest) DEP_MODE="latest" ;;
  *) echo "usage: ./fetch.sh [--latest]" >&2; exit 2 ;;
esac

fetch() {
  local url="$1" dir="$2" commit="$3"
  if [ -d "src/$dir/.git" ]; then
    echo "src/$dir already present; verifying commit"
  else
    mkdir -p src
    git clone "$url" "src/$dir"
  fi
  git -C "src/$dir" checkout --quiet "$commit"
  local actual
  actual="$(git -C "src/$dir" rev-parse HEAD)"
  if [ "$actual" != "$commit" ]; then
    echo "ERROR: $dir at $actual, expected $commit" >&2
    exit 1
  fi
  # The commit alone does not show that the files are the pinned ones: a local
  # change under src/ survives "git checkout <commit>". Files that git ignores
  # do not count.
  local changed
  changed="$(git -C "src/$dir" status --porcelain)"
  if [ -n "$changed" ]; then
    echo "ERROR: src/$dir differs from $commit:" >&2
    printf '%s\n' "$changed" | head -n 20 >&2
    echo "Restore these files or start from a clean copy, then run ./fetch.sh again." >&2
    exit 2
  fi
  echo "$dir pinned at $actual"
}

fetch https://github.com/veritaschain/vcp-sdk.git vcp-sdk "$SDK_COMMIT"
fetch https://github.com/veritaschain/vap-spec.git vap-spec "$VAP_COMMIT"

# Python dependencies, downloaded as wheels so run.sh needs no network.
# requirements.in follows src/vcp-sdk/python/pyproject.toml at the pinned
# commit (build: setuptools>=77; runtime: cryptography>=41;
# test extra: pytest>=7, rfc8785>=0.1.4, jsonschema>=4.18).
# requirements.lock pins every package, including transitive ones, to one
# version with SHA-256 hashes; pip refuses a file whose hash differs.
# Wheels are platform/Python specific: fetch on the same machine you run on.
# vendor/wheels is emptied first so that two modes never mix.
echo "Downloading Python dependency wheels into vendor/wheels/ (mode: $DEP_MODE)"
rm -rf vendor/wheels
mkdir -p vendor/wheels
if [ "$DEP_MODE" = "locked" ]; then
  python3 -m pip download --quiet --dest vendor/wheels \
    --require-hashes -r requirements.lock
else
  python3 -m pip download --quiet --dest vendor/wheels -r requirements.in
fi
echo "$DEP_MODE" > vendor/dependency-mode
ls vendor/wheels

echo "Fetch complete. From here on, ./run.sh works offline."
