# Contributing

Contributions are welcome for tests, documentation, and reproducible local
benchmark improvements.

## Ground rules

- Keep the benchmark synthetic and deterministic for a given seed.
- Do not add credentials, account details, or operational LYTA graphs.
- Do not present these results as hardware results or as a quantum-advantage claim.
- Update docs when result interpretation changes.
- Keep the public JSON sanitized: no private data, no secrets.

## Checks

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python playground.py --n 4 --maxiter 20
python -m compileall -q src scripts playground.py
```

When changing the runner, add or update a test for the specific behavior, especially
`--p-only`, completeness checks, and budget accounting. Run the full suite before
opening a change.

## Results

If you regenerate result JSONs, keep the schema and the honest interpretation.
Do not overwrite the recorded final record unless the change is intentional and
documented; the merge script checks for completeness and duplicate `(n, repeat)`
rows.