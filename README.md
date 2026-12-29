# VCP Reproduction Kit

Reproduction starter kit and SDK-independent verifier (both first-party) for
the VeritasChain Protocol (VCP) / Verifiable AI Provenance Framework (VAP).

**This is first-party material.** It was prepared by the VeritasChain
Standards Organization (VSO) side to make independent reproduction
possible. It is not itself independent reproduction, and it does not
certify conformance. We are seeking reproduction reports from people
outside the project — see [Reporting your results](#reporting-your-results).

"SDK-independent" describes the code only: the second verifier was written
without the vcp-sdk source. It does not mean organizationally independent.
The directory keeps its original name, `independent-verifier/`, so that
existing links and commands continue to work.

## 日本語要約

VCP v1.2 / VAP（LTEP-CA01）を第三者が再現するための入口と、SDKのソースを
使わず仕様から書いた検証器です。どちらも第一者（VSO側）が作成したもので、
第三者による独立検証ではありません。「SDK非依存」はコードの話であり、
組織としての独立を意味しません。まず [starter-kit/](starter-kit/) の
`./fetch.sh && ./run.sh` で固定コミットのSDKテストとLTEP-CA01検証を
実行し、次に [independent-verifier/](independent-verifier/) で
テストベクター全件との一致を確認できます。再現結果は
[報告フォーム](https://github.com/veritaschain/vcp-reproduction-kit/issues/new?template=reproduction-report.yml)
（項目は [starter-kit/REPORT_TEMPLATE.md](starter-kit/REPORT_TEMPLATE.md) と同じ）で
報告してください。

正直な現状: VCP v1.2は仕様GAですが、**外部実装はゼロ、実際の手続きで
受理されたEvidence Packもゼロ**です。独立した検証・再現の件数は、VSOは
公表していません（[2026年12月15日のメモ](https://github.com/veritaschain/vap-spec/blob/main/disclosures/2026-12-15-ca01-external-reviews.md)）。
このキットへの再現報告は、2026年12月29日時点で1件受け取っています
（[2026年12月24日UTCの報告](https://github.com/veritaschain/vcp-reproduction-kit/issues/2)）。独立した再現の件数には
数えていません。内容と理由は[受け取った報告](#reports-received)にあります。
添付ログ6点は2026年12月29日にVSOが報告と突き合わせ、差異は見つかりませんでした
（[ログ確認](#log-check-of-29-december-2026)。第一者による整合性の確認です）。
VAPはDraft 3、LTEPは正式採用前の提案です。テストベクターはfirst-party実装
から生成されたものです。

## Contents

| Directory | What it is |
|---|---|
| [starter-kit/](starter-kit/) | One-page entry point: fetch pinned sources and hash-locked dependencies, run the vcp-sdk test suite and the LTEP-CA01 offline checks, report results with a form. |
| [independent-verifier/](independent-verifier/) | The SDK-independent verifier (first-party): written from the VCP v1.2 specification, the SDK's published `INTERPRETATIONS.md` and public standards (RFC 8785 / 6962 / 9162 / 8032) without using the vcp-sdk source, plus a runner that checks it against every published test vector. |
| [conformance-checklist.md](conformance-checklist.md) | Self-assessment checklist (61 items): what a verifier or producer implementation must satisfy to call itself VCP v1.2-conformant, with a check method and specification basis per item. Conformance is not certification. |

## Quick start

Prerequisites: Python 3.10+ with `pip`, Node.js 24, `git`, and network
access for the fetch step only. Details in
[starter-kit/README.md](starter-kit/README.md).

```sh
cd starter-kit
./fetch.sh   # network: clone vcp-sdk and vap-spec at pinned commits,
             #          download the hash-locked dependency wheels
./run.sh     # offline: SDK tests + LTEP-CA01 checks, writes results/

cd ../independent-verifier
../starter-kit/.venv/bin/python run_vectors.py
```

## Results so far (first-party)

First verified on 16 December 2026 with Python 3.12.3 / Node v24.22.1 at the
pinned commits (vcp-sdk `adc72f0`, vap-spec `5f3ec28`), and rerun on
17 December 2026 with Python 3.13.18 / Node v22.23.5 and, on GitHub-hosted
runners, with Python 3.10, 3.12 and 3.13 / Node v24.22.3. Full records:
[starter-kit/VERIFICATION.md](starter-kit/VERIFICATION.md) and
[independent-verifier/RESULTS.md](independent-verifier/RESULTS.md).
A [workflow](.github/workflows/reproduce.yml) reruns the kit on GitHub-hosted
runners for every change and once a week; that is also first-party.

- **vcp-sdk test suite: 357 tests passed** (including test-vector,
  hostile-input, and interoperability-boundary suites), fully offline
  after the fetch step.
- **LTEP-CA01 synthetic case: verified.** 8 Ed25519 signatures and
  9 SHA-256 digest references matched; 58 control tests passed.
- **SDK-independent verifier (first-party): 5,366 / 5,366 test-vector
  cases matched** the SDK's expected results, with zero mismatches — JCS
  canonicalization, Merkle roots and inclusion/consistency proofs,
  Ed25519 acceptance/rejection, hostile inputs, and interoperability
  boundaries.

## Reports received

As of 29 December 2026, VSO had received one reproduction report for this kit.

| Report | What was run | Reported result |
|---|---|---|
| [Report by `b7n0de`](https://github.com/veritaschain/vcp-reproduction-kit/issues/2), filed 24 December 2026 (UTC) | Kit `c73edc9` with locked dependencies, run twice on 20 December 2026 (UTC). Ubuntu 22.04.5 x86_64, Python 3.10.12, Node.js v24.19.0 | Both runs gave the expected counts: 357 SDK tests, 8 signatures and 9 SHA-256 fields, 58 control tests, 5,366 / 5,366 vector cases. No mismatches |

The reporter states that:

- they did not build the SDK, the test vectors, LTEP-CA01 or this kit, but had
  run an earlier version of the kit on 16 December;
- an automated agent session carried out the runs on a server they own, and
  nobody from VeritasChain or VSO had access to it;
- they have no financial or contractual relationship with VeritasChain or VSO;
- nobody on the VSO side explained or adjusted anything.

These are the reporter's own statements. VSO did not observe the runs. It
compared the attached logs with the report on 29 December 2026
([log check](#log-check-of-29-december-2026)).

As reported, the first-party implementation reproduced its own vectors and the
LTEP-CA01 checks on a server outside VSO. The report says itself that this is
not an independent verification of the specification. VSO has not counted it as an
independent reproduction, because the
[proposed counting criteria](https://github.com/veritaschain/vap-spec/blob/main/disclosures/2026-10-24-counting-criteria.md)
have not been adopted. The report does not change the count of external
implementations, which is zero.

### Log check of 29 December 2026

VSO read the six files attached to the report and compared them with its text.
**It found no difference.** This is a first-party check of consistency, carried
out with AI assistance. Anyone can repeat it with the files on the report page.

| File | Bytes | SHA-256 | What it shows |
|---|---|---|---|
| `summary.json` | 676 | `591ee6adb54f67e9bea507fc5561c972f4d2f52b07675559d020d658f6446f75` | Both pinned commits, locked dependencies, Python 3.10.12, Node.js v24.19.0; four steps with exit code 0 |
| `sdk-tests.log` | 513 | `515aaae7cffee37f31b609c24fb3981eee574fc272e15c33b2b0236b2170559e` | 357 passed, 6 subtests passed |
| `ca01-verify.log` | 1,586 | `33ff312082c9654920577a2b41419663a6307ac23a4c408fdf32b688817a195f` | 8 signatures and 9 SHA-256 fields verified |
| `ca01-controls.log` | 5,326 | `d5e8fefa991dcd49dbd414da5f67ccc635e98bca2822447ffd9e998689858275` | 58 tests, 58 passed, 0 failed |
| `verifier.log` | 557 | `7a10c19887300c07c43643e9c039cf99a3e1c30ed2004ef2e310aeee90a39e6d` | 5,366 / 5,366, with the same 23 group totals as the report |
| `pip-freeze.txt` | 363 | `10d7dca846b985d0fb645ba5f777d94546ce7a09b85b89c9722af54548562684` | All 18 locked packages at the versions `requirements.lock` gives for Python 3.10; the other two entries are `pip` and the SDK |

For comparison, the same kit commit was run again on the VSO side with Python
3.13.18 and Node.js v22.24.0. The counts were the same, and `ca01-verify.log` and
`verifier.log` were byte-identical to the attached files.

The files leave some points open:

- They come from the first of the two runs. No logs of the second run are attached.
- They contain no date or host name. When, where and by whom the kit was run
  rests on the reporter's statement.
- `ca01-verify.log` and `verifier.log` come out the same for anyone who runs the
  kit, so those two do not show by themselves that this run took place.

## Honest limitations

- **First-party authorship.** Both the starter kit and the SDK-independent
  verifier were prepared on the VSO side, and the test vectors were
  generated by the first-party implementation. Matching results show
  that a separate implementation written from the specification plus
  the published interpretation notes reaches the same answers; they do
  not count as third-party reproduction or as an external
  implementation. External implementations remain at zero, and no
  Evidence Pack has been accepted in a real procedure.
- **No count of independent reproductions.** VSO reports no count of
  independent verifications or reproductions
  ([note of 15 December 2026](https://github.com/veritaschain/vap-spec/blob/main/disclosures/2026-12-15-ca01-external-reviews.md)).
  As of 29 December 2026 one report for this kit had been received; it is
  not counted ([details](#reports-received)).
- **Interpretation dependence.** The verifier follows the choices
  declared in vcp-sdk's `INTERPRETATIONS.md` (I-1 to I-7). Where the
  specification text and the SDK diverge — for example the illustrative
  Merkle code vs. RFC 6962 (I-1), and integer hashing vs. RFC 8785
  binary64 (I-4) — an implementation written from the specification
  alone will not match the vectors. Read `INTERPRETATIONS.md` before
  writing your own implementation, and treat mismatches there as spec
  ambiguity worth reporting, not necessarily as bugs.
- **No VALID without an anchor.** Verification is three-valued
  (VALID / INVALID / INDETERMINATE). An external anchor proof is a
  required part of the design but outside the SDK's scope, so
  well-formed records verify as INDETERMINATE until an anchor is
  supplied. That is by design, not a failure.
- **Conformance checklist is self-assessment only.**
  [conformance-checklist.md](conformance-checklist.md) states the
  criteria an implementation should meet, but there is no certification
  programme; a green run shows self-consistency at the pinned commits,
  nothing more.
- VAP is Draft 3 and LTEP is a pre-adoption proposal; neither should
  be read as an adopted standard.

## Reporting your results

If you run the kit — especially if you write your own implementation —
please report what you found, including failures and mismatches. Open a
[reproduction report](https://github.com/veritaschain/vcp-reproduction-kit/issues/new?template=reproduction-report.yml)
on this repository; the form asks for the fields in
[starter-kit/REPORT_TEMPLATE.md](starter-kit/REPORT_TEMPLATE.md). Reports
from outside the project are exactly what this kit exists to collect;
a mismatch report is as valuable as a matching one.

The form includes four questions about your relationship to the project.
VSO's [proposed counting criteria](https://github.com/veritaschain/vap-spec/blob/main/disclosures/2026-10-24-counting-criteria.md)
(§2, not yet adopted) require those disclosures before a report can be
counted as independent verification or reproduction. A report without them
is still welcome; it will not be counted.

## Related repositories

- Specification: https://github.com/veritaschain/vcp-spec (VCP v1.2, tag `v1.2.0`)
- Reference implementation: https://github.com/veritaschain/vcp-sdk
- VAP framework and LTEP-CA01: https://github.com/veritaschain/vap-spec
- Announcement of 16 December 2026: https://veritaschain.org/vso/announcements/2026-12-16-vcp-reproduction-kit/

This kit is separate from the
[research reproduction kit of 24 October 2026](https://github.com/veritaschain/vap-spec/tree/main/research-distribution/2026-10-24),
which covers an experimental VAP research implementation.

## License

Apache License 2.0 — see [LICENSE](LICENSE). This matches the license
of vcp-sdk, the code this kit exercises. (Specification documents in
vcp-spec / vap-spec are published under CC BY 4.0.)
