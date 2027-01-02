# Verification record

Every run below is first-party. None is an independent reproduction, and none
counts toward VSO's published figures (external implementations: zero;
Evidence Packs accepted in a proceeding: zero; no count reported for
independent verification or reproduction).

Who ran what:

- **Preparation, Run 1 and Run 2 (16 December 2026, before publication):**
  the preparer of this kit, acting at the request of the VSO side.
- **Run 3 and Run 4 (17 December 2026, after publication):** an AI assistant
  (Claude, Anthropic) working at VSO's request in a cloud workspace.
- **Run 5 (17 December 2026):** the repository's own workflow on
  GitHub-hosted runners.
- **Run 6 (2 January 2027):** an AI assistant (Claude, Anthropic) working at
  VSO's request in a cloud workspace.

## Run 6 — 2027-01-02 18:35 JST (argument and source-tree checks)

A [reproduction report](https://github.com/veritaschain/vcp-reproduction-kit/issues/6)
of 1 January 2027 showed two defects in the scripts. Both were reproduced at
kit `303099e` before the change:

- `./run.sh sdks` ran no step, wrote a summary with an empty `steps` object
  and exited 0.
- After one line was appended to `src/vcp-sdk/README.md`, `./fetch.sh` exited 0
  with "Fetch complete", and the change was still in place.

`run.sh` now refuses any argument other than `all`, `sdk` or `ca01`. Both
scripts now refuse a changed or added file under `src/`. `check-guards.sh`
tests these refusals.

Environment: Python 3.13.18, Node.js v22.24.0, Linux x86_64. Node.js 24 is the
documented prerequisite; this run used 22. The pinned commits are unchanged.

| Check, with the changed scripts | Result |
|---|---|
| `./check-guards.sh` after `./fetch.sh`, before any run | All 8 lines `ok`. `run.sh` refused an unknown argument, a second argument, a changed file and an added file, each with exit code 2. `fetch.sh` refused the changed file and the added file with exit code 2. `src/` was put back and no `results/` directory was created |
| `PIP_NO_INDEX=1 ./run.sh` | Exit 0. 357 passed, 6 subtests passed; 8 signatures and 9 SHA-256 fields verified; 58 control tests, 58 passed, 0 failed |
| `./check-guards.sh` again | All 8 lines `ok`; `results/summary.json` unchanged |
| `./run.sh sdk`, `./run.sh ca01`, `./run.sh all` | Exit 0 each |
| `./fetch.sh` on the clean tree | Exit 0 |
| SDK-independent verifier, `python -I run_vectors.py` | 5,366 / 5,366 |
| `./check-guards.sh` with the `run.sh` and `fetch.sh` of `303099e` put back | Exit 1. All six refusal checks failed and `results/summary.json` was overwritten, as expected against the old scripts |

Not tested in this run: Node.js 24, Python 3.10 and 3.12, macOS, Windows,
`./fetch.sh --latest`. The repository workflow runs `check-guards.sh` on
GitHub-hosted runners with Node.js 24 and Python 3.10, 3.12 and 3.13.

The report's other point about `run.sh`, that a failed install step does not
stop the test step, was confirmed by reading and is unchanged. The overall
exit code is nonzero in that case.

## Run 5 — 2026-12-17 01:44 JST (GitHub-hosted runners, Node.js 24)

[Workflow run 49849994560](https://github.com/veritaschain/vcp-reproduction-kit/actions/runs/49849994560)
at commit `84f6c91`, on `ubuntu-26.04` with Node.js v24.22.3 and three Python
versions. Each job ran `./fetch.sh` (locked dependencies), `./run.sh` with
`PIP_NO_INDEX=1`, and the SDK-independent verifier.

| Python | sdk-tests | ca01-verify | ca01-controls | Verifier |
|---|---|---|---|---|
| 3.10.22 | 357 passed, 6 subtests passed | 8 signatures, 9 SHA-256 fields | 58 of 58 | 5,366 / 5,366 |
| 3.12.16 | 357 passed, 6 subtests passed | 8 signatures, 9 SHA-256 fields | 58 of 58 | 5,366 / 5,366 |
| 3.13.18 | 357 passed, 6 subtests passed | 8 signatures, 9 SHA-256 fields | 58 of 58 | 5,366 / 5,366 |

This is the first recorded run of the locked flow on Node.js 24 and on
Python 3.10 and 3.12. macOS and Windows remain untested. The workflow's first
attempt (run 49848565690) passed fetch and run and then failed in its own
comparison step, which expected the Node.js 22 summary format; the kit's
scripts were not at fault.

## Run 4 — 2026-12-17 01:33 JST (locked dependencies)

This run exercises the hash-pinned dependency flow added on 17 December 2026
(`requirements.lock`, `fetch.sh` default mode).

Environment: Python 3.13.18, Node.js v22.23.5, Linux x86_64. Node.js 24 is
the documented prerequisite; this run used 22, so it does not replace a run
on 24.
Pinned commits: vcp-sdk `adc72f0eadd3fb30e462b7d4ed51ec225e178c81`,
vap-spec `5f3ec284e3b94f598b92cf90079c79eabec0d661`.

Commands (from a clean copy of `starter-kit/` and `independent-verifier/`):

```sh
./fetch.sh          # sources + locked dependency wheels (network)
PIP_NO_INDEX=1 ./run.sh
cd ../independent-verifier && ../starter-kit/.venv/bin/python -I run_vectors.py
```

Result: **all steps passed, overall exit 0, total 8 s**; `dependency_mode`
recorded as `locked`.

| Step | Exit | Detail |
|---|---|---|
| sdk-install | 0 | Every wheel matched its hash in `requirements.lock` at download and at install |
| sdk-tests | 0 | **357 passed, 6 subtests passed** |
| ca01-verify | 0 | **8 Ed25519 signatures and 9 SHA-256 fields (5 distinct digest values) verified** |
| ca01-controls | 0 | **58 tests, 58 pass, 0 fail** |
| SDK-independent verifier | 0 | **5,366 / 5,366** vector cases matched |

Installed versions (`results/pip-freeze.txt`): attrs 26.1.0, cffi 2.1.1,
cryptography 51.0.1, iniconfig 2.3.1, jsonschema 4.26.0,
jsonschema-specifications 2025.9.1, packaging 26.4, pluggy 1.7.0,
pycparser 3.12, Pygments 2.21.0, pytest 9.2.0, referencing 0.37.0,
rfc8785 0.1.4, rpds-py 2026.9.1, setuptools 84.2.1.

`./fetch.sh --latest` was also run once; it completed and recorded the mode
as `latest`. The tests were not rerun in that mode.

Not tested in this run: Python 3.10 to 3.12, macOS, Windows, Node.js 24.
The lock file was resolved for Python 3.10 and later on all three platforms,
but only the Python 3.13 / Linux lines were exercised here. Run 5 covers
Python 3.10 and 3.12 and Node.js 24 on Linux.

## Run 3 — 2026-12-17 01:17 JST (kit as published)

The kit exactly as published at commit `f96e73e`, in the same environment as
Run 4 (Python 3.13.18, Node.js v22.23.5, Linux x86_64), from a clean copy.
Dependencies were taken from the lower bounds, as the published `fetch.sh`
did; pip selected the same versions as in Run 2.

Result: **all steps passed, overall exit 0, total 7 s.** 357 passed, 6
subtests passed; 8 signatures and 9 SHA-256 fields verified; 58 control tests
passed; the SDK-independent verifier matched 5,366 / 5,366 cases.

## Run 2 — 2026-12-16 22:43 JST (after fixes)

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
| sdk-tests | 0 | 3 s | **357 passed, 6 subtests passed** (pytest; includes test-vector, hostile-input and interoperability-boundary suites). 357 is the number of tests collected at the pinned commit. An earlier first-party survey of the repository counted 68 test functions; that was the count before parametrization. |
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

- Read an earlier first-party survey of the two repositories. That survey
  did not execute any code.
- Cloned both public repositories to record the HEAD commits used as pins.
- Inspected directory listings and READMEs as plain text to confirm paths exist.
- Wrote README.md, fetch.sh, run.sh, REPORT_TEMPLATE.md.
- The preparer did not execute the cloned code until the requester approved
  execution on 16 December 2026. Runs 1 and 2 followed. Nothing had been
  pushed or published at that point; the kit was published later the same
  day, at 22:55 JST (commit `f96e73e`).
