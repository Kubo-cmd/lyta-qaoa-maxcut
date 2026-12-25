# Route: narrow public benchmark

Chosen route: a small, reproducible, zero-account QAOA-vs-SA MaxCut benchmark
plus a small local playground.

Included:

- Seeded synthetic 3-regular graphs and exact/tuned-SA baselines.
- QAOA p=1..4 with COBYLA, warm starts, and MPS/statevector cross-checks.
- A merged final result record with completeness and budget metadata.
- Deterministic tests, a p-only regression path, and a small playground.
- README, SECURITY, CONTRIBUTING, CI, MIT license, and a clean-install check.

Excluded:

- IBM/cloud accounts, hardware submissions, and real quantum-computing credentials.
- Operational LYTA graphs or any private/personal data.
- Claims of quantum advantage. This is a small local benchmark: tuned SA matched
  the exact optimum on every final row, and no QAOA result beat SA. The comparison
  is a reproducible negative result, not a hardware or advantage claim.

Why this route: it is verifiable locally, safe to publish after a secret scan,
and directly answers the request for a reproducible public benchmark without
requiring external accounts or infrastructure.

## Status

- Scaffold, deterministic tests, small playground, and CI are in place.
- Verified on Python 3.11/3.12 with clean installs: 12 tests pass, the
  p=2/n=4 self-check matches the recorded reference, the wheel installs and
  runs the CLI, and the p-only path emits only p=2.
- Result JSON is sanitized: 9 JSON files, no private paths, credentials, or
  operational LYTA data found by the scans.
- Publish: not pushed. Waiting for explicit go-ahead before any git init,
  commit, or remote publication.