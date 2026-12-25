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
- CI is green on Python 3.11/3.12: install, compile, self-check, pytest,
  playground smoke, and `pip check`.
- Published as a public GitHub repo: `Kubo-cmd/lyta-qaoa-maxcut` (branch `main`),
  committed and pushed.
- Result JSON is sanitized: 9 JSON files, no private paths, credentials, or
  operational LYTA data found by the scans.