#!/usr/bin/env bash
# Fetch pinned sources. This is the ONLY step that needs the network.
set -euo pipefail
cd "$(dirname "$0")"

SDK_COMMIT="adc72f0eadd3fb30e462b7d4ed51ec225e178c81"
VAP_COMMIT="5f3ec284e3b94f598b92cf90079c79eabec0d661"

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
  echo "$dir pinned at $actual"
}

fetch https://github.com/veritaschain/vcp-sdk.git vcp-sdk "$SDK_COMMIT"
fetch https://github.com/veritaschain/vap-spec.git vap-spec "$VAP_COMMIT"

# Python dependencies, downloaded as wheels so run.sh needs no network.
# Versions follow src/vcp-sdk/python/pyproject.toml at the pinned commit:
# build: setuptools>=77; runtime: cryptography>=41;
# test extra: pytest>=7, rfc8785>=0.1.4, jsonschema>=4.18.
# Wheels are platform/Python specific: fetch on the same machine you run on.
echo "Downloading Python dependency wheels into vendor/wheels/"
mkdir -p vendor/wheels
python3 -m pip download --quiet --dest vendor/wheels \
  "setuptools>=77" "cryptography>=41" "pytest>=7" "rfc8785>=0.1.4" "jsonschema>=4.18"
ls vendor/wheels

echo "Fetch complete. From here on, ./run.sh works offline."
