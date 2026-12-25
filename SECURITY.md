# Security

This repository contains a synthetic, local research benchmark. It does not
include credentials, API tokens, private keys, IBM account details, or
operational LYTA graphs.

## What is safe to share

- Source code under `src/`, `scripts/`, and `playground.py`.
- The seeded synthetic result JSONs under `results/`.
- Documentation and tests.

## Before adding or publishing data

- Run a secret scan over the full tree, including new result files and docs.
- Keep real credentials out of commits; use environment variables or a secret
  manager, not source files.
- Do not commit private graphs, customer data, hardware job IDs with account
  context, or personal information.
- If a token is accidentally committed, rotate it immediately; deleting the
  file is not enough.

## Reporting a concern

There is no hosted service in this repository. For a local issue, open a
private vulnerability report if the platform supports one, or contact the
repository maintainers directly. Do not post secrets in public issues.