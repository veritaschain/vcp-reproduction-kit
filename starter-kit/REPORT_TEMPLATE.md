# Reproduction Report — VCP/VAP Starter Kit

Copy this file, fill in every field, and attach `results/summary.json` plus the step logs.
Negative or partial results are welcome; do not omit failures.

## Reporter

- Name / affiliation (or "anonymous"):
- Date of run (with timezone):
- Ran it myself / reported by someone else:
- Independence: any relationship to VeritasChain Co., Ltd. / VSO? (none / describe)

## Environment

- OS and version:
- CPU architecture:
- Python version (`python3 --version`):
- Node.js version (`node --version`):
- cryptography / pytest versions (if known):
- Network during run: fetch only / fully offline / other

## Sources (pinned commits)

- vcp-sdk commit (`git -C src/vcp-sdk rev-parse HEAD`):
- vap-spec commit (`git -C src/vap-spec rev-parse HEAD`):
- Any local modifications to the sources? (none / describe + diff)
- LTEP-CA01 input: byte count and SHA-256 as received
  (expected: 6,201 bytes, `e5bf5018d58be8800b1564e7c509ff5e79598ef9c4b42e0ca6e85c7d9d12de5d`):

## Commands

```sh
# paste the exact commands you ran, e.g.
./fetch.sh
./run.sh
```

## Results

| Step | Exit code | Duration | Result |
|---|---|---|---|
| sdk-install | | | |
| sdk-tests (incl. test vectors) | | | passed / failed: ___ of ___ |
| ca01-verify | | | signatures ___/8, digest refs ___/9 |
| ca01-controls | | | passed / failed: ___ of ___ |

- Total wall-clock duration:
- Attach: `results/summary.json`, `results/*.log`

## Match / mismatch detail

- Test vectors: all matched / mismatches listed below
- LTEP-CA01 signatures: verified / failed / untested (per record if partial)
- LTEP-CA01 digest references: matched / mismatched / untested
- First divergence (test name, expected vs actual), if any:

## Interpretation

- Did anything surprise you or contradict the README/INTERPRETATIONS.md?
- If you implemented from the spec alone: where did your implementation diverge from the SDK?
- Claims you consider supported / unresolved after this run:

## Untested

- Parts you did not run and why:
