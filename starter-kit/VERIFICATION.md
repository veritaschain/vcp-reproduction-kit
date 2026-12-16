# Verification record

## Run 2 — 2026-12-16 22:43 JST (after fixes, user-approved execution)

Environment: Python 3.12.3, Node.js v24.22.1, Linux x86_64.
Pinned commits: vcp-sdk `adc72f0eadd3fb30e462b7d4ed51ec225e178c81`,
vap-spec `5f3ec284e3b94f598b92cf90079c79eabec0d661`.

Commands (from a clean state: `.venv/`, `results/`, `vendor/` removed first):

```sh
./fetch.sh          # sources + dependency wheels (network)
PIP_NO_INDEX=1 ./run.sh
```

Result: **all steps passed, overall exit 0, total 14 s** (`results/summary.json`).

| Step | Exit | Duration | Detail |
|---|---|---|---|
| sdk-install | 0 | 6 s | Dependencies installed offline from `vendor/wheels/`; SDK editable install with `--no-build-isolation` |
| sdk-tests | 0 | 3 s | **357 passed, 6 subtests passed** (pytest; includes test-vector, hostile-input and interoperability-boundary suites). Note: 357 is the collected test count at the pinned commit; the "68" figure from the earlier survey was test functions before parametrization. |
| ca01-verify | 0 | <1 s | **8 Ed25519 signatures and 9 SHA-256 fields (5 distinct digest values) verified** |
| ca01-controls | 0 | 1 s | Node test runner: **58 tests, 58 pass, 0 fail** (7 control suites) |

Wheel versions fetched: setuptools 84.2.1, cryptography 51.0.1, pytest 9.2.0,
rfc8785 0.1.4, jsonschema 4.26.0 (plus transitive dependencies).

Caveat unchanged: this shows the first-party implementation is self-consistent
at the pinned commits. The vectors are first-party-generated, external
implementations remain zero, and without an external anchor proof verification
stays INDETERMINATE by design.

## Run 1 — 2026-12-16 22:42 JST (first execution, before fixes)

- fetch.sh: OK (both repos pinned).
- ca01-verify: OK (8 signatures, 9 digests). ca01-controls: OK (fail 0).
- sdk-install: **failed but reported exit 0**. The venv had no setuptools, so
  the `--no-build-isolation` editable install failed; the script's
  `|| fallback` (regular install with build isolation, which silently used
  the network) masked the failure.
- sdk-tests: failed at collection — `rfc8785` module missing (test extra was
  never installed).

Fixes applied after Run 1:

1. Dependency acquisition moved to the network step: `fetch.sh` now downloads
   wheels (`setuptools>=77`, `cryptography>=41`, `pytest>=7`, `rfc8785>=0.1.4`,
   `jsonschema>=4.18`, per the SDK's `pyproject.toml`) into `vendor/wheels/`.
   `run.sh` installs only from there (`pip --no-index --find-links`), so it is
   genuinely offline. README updated to match, including the caveat that
   wheels are platform/Python specific.
2. Removed the install fallback; the install step runs under `bash -ec`, so
   any failure surfaces as a nonzero exit code in `results/summary.json`.

## Preparation — 2026-12-16 (before any execution)

- Read a prior internal survey of the repositories (code was not executed there).
- Cloned both public repositories to record the HEAD commits used as pins.
- Inspected directory listings and READMEs as plain text to confirm paths exist.
- Wrote README.md, fetch.sh, run.sh, REPORT_TEMPLATE.md.
- Execution was initially blocked pending explicit user approval to run the
  cloned code; approval was given on 2026-12-16, after which Runs 1–2 above
  were performed. Nothing was pushed or published.
