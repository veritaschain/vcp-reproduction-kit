# VCP/VAP Reproduction Starter Kit

## 日本語要約

VCP v1.2 / VAP（LTEP-CA01）を第三者が再現するための入口です。`./fetch.sh` で固定コミットのソースを取得し（ネットワーク必要）、`./run.sh` でオフライン検証を実行します。結果は [REPORT_TEMPLATE.md](REPORT_TEMPLATE.md) で報告してください。

VCP v1.2は仕様GA、VAPはDraft 3、LTEPは正式採用前の提案です。テストベクターはfirst-party実装から生成されたもので、仕様から独立に導かれたものではありません。仕様とSDKの解釈差（INTERPRETATIONS.md I-1〜I-7、例: Merkle例示コードとRFC 6962の不一致、整数ハッシュのRFC 8785逸脱）により、仕様だけ読んで実装するとSDKと一致しない箇所があります。外部アンカーは必須要件ですがSDK範囲外のため、アンカー証明なしでは検証はINDETERMINATE止まりで、VALIDには到達しません。

## What this is

A one-page entry point for independently reproducing:

1. **vcp-sdk** (first-party reference implementation of VCP v1.2): its Python test suite, which includes test-vector verification (`vectors.json`, `hostile.json`, `interoperability-boundaries.json`).
2. **LTEP-CA01** (synthetic case in vap-spec): the offline byte/signature/digest checker and its control tests.

This kit does not certify conformance. The [self-assessment checklist](../conformance-checklist.md) is first-party and has not been adopted through VCP change control, and a passing run shows only that the first-party code reproduces its own vectors and the synthetic case checks.

## Pinned sources

| Repository | Pinned commit | Notes |
|---|---|---|
| https://github.com/veritaschain/vcp-sdk | `adc72f0eadd3fb30e462b7d4ed51ec225e178c81` | Package version 0.1.0, not on PyPI/npm. Always report the commit, not just the version. |
| https://github.com/veritaschain/vap-spec | `5f3ec284e3b94f598b92cf90079c79eabec0d661` | VAP v1.2.0 Draft 3; LTEP-CA01 under `experiments/ltep/ca01/` |

Specification: VCP v1.2 (tag `v1.2.0` in vcp-spec). Known spec/SDK divergences are documented in vcp-sdk `INTERPRETATIONS.md` (I-1 to I-7) and vcp-spec errata issue #51. Read those before writing your own implementation; in particular:

- I-1: the spec's illustrative Merkle code duplicates odd nodes; the SDK follows RFC 6962. Roots differ for non-power-of-two trees.
- I-4: integers are hashed as exact decimal strings, not RFC 8785 binary64. Hashes differ for integers above 2^53.
- I-6: the AnchorRecord signature covers only the root; metadata such as EventCount is not signature-protected.

## Prerequisites

- Python 3.10+ (3.12 recommended) with `pip`. Dependencies (from the SDK's `pyproject.toml`): build `setuptools>=77`, runtime `cryptography>=41`, test extra `pytest>=7`, `rfc8785>=0.1.4`, `jsonschema>=4.18`; these lower bounds are in [requirements.in](requirements.in). `fetch.sh` downloads them as wheels into `vendor/wheels/`; wheels are platform/Python specific, so fetch on the same machine you run on.
- By default the kit installs the exact versions in [requirements.lock](requirements.lock) (cryptography 51.0.1, pytest 9.2.0, setuptools 84.2.1, rfc8785 0.1.4, jsonschema 4.26.0 and their transitive dependencies), each checked against a SHA-256 hash at download and again at install. Results from two dates are then comparable. `./fetch.sh --latest` ignores the lock and takes the newest versions that satisfy `requirements.in`; `results/summary.json` records which mode was used and `results/pip-freeze.txt` the installed versions.
- Node.js 24 (LTEP-CA01 checker uses built-in modules only).
- `git`, and network access for the fetch step only.

## Run

```sh
./fetch.sh   # network: clone both repos at the pinned commits into ./src/,
             #          download the locked dependency wheels into ./vendor/wheels/
./run.sh     # offline: run SDK tests + LTEP-CA01 checks, write results/ summary
```

`./fetch.sh --latest` downloads the newest dependency versions instead of the locked ones.

`run.sh` is fully offline. It creates a local virtualenv under `.venv/`, installs dependencies only from `vendor/wheels/` (`pip --no-index`), builds the SDK from the pinned local checkout with `--no-build-isolation`, runs the Python tests, then runs the LTEP-CA01 checker and control tests with Node. It writes a machine-readable summary to `results/summary.json` and full logs to `results/`. A failed install step is reported as a failure; there is no silent fallback.

To run only one part: `./run.sh sdk` or `./run.sh ca01`. `run.sh` accepts no other argument. An unknown one stops it with exit code 2 before anything is run or written.

Both scripts also stop with exit code 2 if a file under `src/` has been changed or added since the checkout, and they list the files. Files that git ignores, such as caches from an earlier run, do not count. `./check-guards.sh` tests these refusals after a fetch. It does not run the SDK tests or the LTEP-CA01 checks.

## Expected output

- SDK: pytest reports all tests passed (357 tests collected at the pinned commit, verified 2026-12-16 — see VERIFICATION.md; record what you see).
- LTEP-CA01: the checker prints the input file digest (SHA-256 `e5bf5018d58be8800b1564e7c509ff5e79598ef9c4b42e0ca6e85c7d9d12de5d`, 6,201 bytes), then per-record signature and digest results; exit status 0 on match, nonzero on mismatch. First-party reports: 8 Ed25519 signatures verified, 9 SHA-256 references matched.
- `results/summary.json` with per-step exit codes and durations.

## Reading the results

- A green run means the first-party implementation is self-consistent at the pinned commits. It is **not** independent verification of the specification, because the vectors were generated by the same implementation.
- Verification results are three-valued: VALID / INVALID / INDETERMINATE. Without an external anchor proof, expect INDETERMINATE even for well-formed records; that is by design, not a failure.
- If a step fails, record the failing test names and the first divergence. A mismatch between your own implementation and the vectors may indicate a spec ambiguity (see INTERPRETATIONS.md) rather than a bug in either side — report it as such.

## Report your run

Open a [reproduction report](https://github.com/veritaschain/vcp-reproduction-kit/issues/new?template=reproduction-report.yml) on this repository; the form asks for the same fields as [REPORT_TEMPLATE.md](REPORT_TEMPLATE.md) (environment, commits, commands, outputs, match/mismatch, duration). Attach `results/summary.json` and `results/pip-freeze.txt`. Negative results are as valuable as positive ones.

The form also asks four questions about your relationship to the project. VSO's [proposed counting criteria](https://github.com/veritaschain/vap-spec/blob/main/disclosures/2026-10-24-counting-criteria.md) (§2, not yet adopted) require those disclosures before a report can be counted as independent verification or reproduction. A report without them is still welcome; it will not be counted.

## Status and limits

- VAP v1.2.0 is Draft 3; LTEP is a pre-adoption proposal. No IETF/ISO adoption.
- VSO reports no count of independent verifications or reproductions ([note of 15 December 2026](https://github.com/veritaschain/vap-spec/blob/main/disclosures/2026-12-15-ca01-external-reviews.md)). As of 2 January 2027 two reports for this kit had been received; neither is counted ([details](../README.md#reports-received)).
- A [self-assessment checklist](../conformance-checklist.md) was added on 17 December 2026. It is first-party and has not been adopted through VCP change control; "passing this kit" is not a conformance claim.
- This kit was published on 16 December 2026 (commit `f96e73e`). See [VERIFICATION.md](VERIFICATION.md) for what was and was not executed before and after publication.
