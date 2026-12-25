# ✨ lyta-qaoa-maxcut 🌟

A small local playground for QAOA versus simulated annealing on MaxCut, using
seeded simple 3-regular graphs. Everything runs on your machine with Qiskit/Aer:
no IBM account, no hardware submission, and no operational LYTA graph.

> **Scope & interpretation.** This is a small, deterministic, fully local research
> benchmark — not a claim of quantum advantage, hardware performance, or production
> readiness. It uses seeded 3-regular MaxCut instances where tuned simulated
> annealing is a strong classical baseline: SA matched the exact optimum on every
> final row. QAOA p=1..4 at the shared 800-iteration budget gets close but does not
> beat SA; p=4 is closest (1.0 on n=4, 0.97 at n=8, and 0.92–0.94 for larger n).
> That negative result is part of the finding: it shows how much a well-tuned
> classical baseline can achieve on these instances. The engineering contribution
> is reproducibility — exact scoring, warm starts, MPS/statevector cross-checks,
> deterministic shards, and budget accounting. The final record contains 20
> instance rows and 24 n/p summaries, with `SA exact all = true` and zero QAOA
> rows beating SA.

## Quick start

Requires Python 3.11+ and a working Qiskit/Aer installation.

```bash
python -m pip install -e ".[test]"

# reproduce the historical p=2/n=4 reference value
lyta-qaoa-maxcut self-check

# a small complete budget run: n=4 only, one repeat, p=1..4
lyta-qaoa-maxcut budget --only 4 --repeats 1 --maxiter 20 \
  --out /tmp/lyta-n4-smoke.json

# p-only is intentionally supported: this runs just p=2
lyta-qaoa-maxcut budget --only 4 --repeats 1 --maxiter 20 --p-only 2 \
  --out /tmp/lyta-n4-p2.json

# small interactive-ish playground: exact MaxCut, tuned SA, QAOA p=1/p=2
python playground.py --n 4,8,10 --maxiter 40

# run the test suite
python -m pytest -q
```

`playground.py` prints a cute table with the exact cut, the SA cut, and QAOA
p=1/p=2 expectations. It is a smoke test of the whole path, not a benchmark
claim.

## How the benchmark works

- **Instances.** Simple 3-regular graphs with `n` even and `n >= 4`; `n=4` is
  K4. The seed rule is `SEED + n + 100000*repeat`, with `SEED = 7`. Repeat 0 is
  the original graph; later repeats use fresh seeds. The generator rejects
  loops and multi-edges.
- **Exact optimum.** Brute force over the `2^(n-1)` flip-symmetric cuts for
  `n <= 16`, fixing vertex 0 in one partition.
- **Tuned SA.** Three schedules — `(400 steps, 8 restarts)`, `(2000, 16)`,
  `(8000, 8)` — run in order; the runner stops at the smallest schedule that
  reaches the running-best cut, then checks the heavier schedule. It reports the
  best cut, the schedule that set it, and elapsed seconds.
- **QAOA.** p=1..4, COBYLA, with starts per depth `(6, 4, 3, 3)` and a shared
  800-iteration budget. p>=3 warm-starts from the previous depth's parameters.
  Each objective is a `SparsePauliOp` expectation; p=2/n=4 has a recorded
  reference value of `3.9995852217` at maxiter=40 and 4 starts.
- **No hardware.** QAOA values are noiseless statevector/MPS expectations, not
  shots or hardware results. Statevector is capped at 16 qubits; timing probes
  use MPS with bond 32/64/128 above that cap. The MPS cross-check is at bond
  128, and `mps_minus_sv` should be essentially zero for the quality rows.
- **Budget accounting.** The budget runner charges 60 seconds of budget per
  completed row. The final record is assembled from shards: n=10 has 5 seeds
  from a 900 s shard; the other n values have 3 seeds from 600 s shards.
  `budget_exhausted` is false and `results_complete` is true.

## Final results

20 instance rows: n=4/8/12/14/16 with 3 seeds each, and n=10 with 5 seeds.
Each row has p=1..4; the table below is the 24 n/p summaries. `SA exact all =
true`; `beats_sa` count = 0.

| n/p | seeds | mean ratio | min | max | Δ vs single-seed prev |
| --- | ---: | ---: | ---: | ---: | ---: |
| n=4/p=1 | 3 | 0.9244 | 0.9244 | 0.9244 | +0.0000 |
| n=4/p=2 | 3 | 1.0000 | 1.0000 | 1.0000 | +0.0000 |
| n=4/p=3 | 3 | 1.0000 | 1.0000 | 1.0000 | +0.0000 |
| n=4/p=4 | 3 | 1.0000 | 1.0000 | 1.0000 | +0.0000 |
| n=8/p=1 | 3 | 0.8156 | 0.8007 | 0.8309 | +0.0149 |
| n=8/p=2 | 3 | 0.8981 | 0.8784 | 0.9248 | +0.0197 |
| n=8/p=3 | 3 | 0.9501 | 0.9361 | 0.9658 | +0.0140 |
| n=8/p=4 | 3 | 0.9716 | 0.9621 | 0.9820 | +0.0095 |
| n=10/p=1 | 5 | 0.7674 | 0.6925 | 0.8180 | -0.0078 |
| n=10/p=2 | 5 | 0.8582 | 0.8080 | 0.8847 | -0.0249 |
| n=10/p=3 | 5 | 0.9131 | 0.8820 | 0.9448 | -0.0317 |
| n=10/p=4 | 5 | 0.9380 | 0.9068 | 0.9684 | -0.0304 |
| n=12/p=1 | 3 | 0.7764 | 0.7595 | 0.8007 | +0.0074 |
| n=12/p=2 | 3 | 0.8466 | 0.8342 | 0.8636 | +0.0045 |
| n=12/p=3 | 3 | 0.9027 | 0.8893 | 0.9254 | +0.0134 |
| n=12/p=4 | 3 | 0.9273 | 0.9209 | 0.9391 | +0.0054 |
| n=14/p=1 | 3 | 0.7850 | 0.7823 | 0.7903 | +0.0027 |
| n=14/p=2 | 3 | 0.8514 | 0.8504 | 0.8523 | -0.0001 |
| n=14/p=3 | 3 | 0.8963 | 0.8914 | 0.9041 | +0.0030 |
| n=14/p=4 | 3 | 0.9167 | 0.9098 | 0.9227 | -0.0060 |
| n=16/p=1 | 3 | 0.7812 | 0.7762 | 0.7836 | -0.0025 |
| n=16/p=2 | 3 | 0.8619 | 0.8590 | 0.8645 | -0.0003 |
| n=16/p=3 | 3 | 0.9016 | 0.8916 | 0.9097 | -0.0020 |
| n=16/p=4 | 3 | 0.9290 | 0.9193 | 0.9373 | -0.0014 |

The JSON is the source of truth: exact cuts, edges, SA details, QAOA parameters,
evals, MPS values, and the per-(n,p) summary are included. See
`results/results_qaoa_budget_p34_loop_final.json` and the shard files under
`results/shards/`.

## Reproduce and merge

```bash
# re-run the final shard inputs (example; actual logs are not included)
lyta-qaoa-maxcut budget --only 4,8,10 --repeats 3 --maxiter 800 \
  --budget-s 600 --out /tmp/shard-4_8_10.json
lyta-qaoa-maxcut budget --only 12,14 --repeats 3 --maxiter 800 \
  --budget-s 600 --out /tmp/shard-12_14.json
lyta-qaoa-maxcut budget --only 16 --repeats 3 --maxiter 800 \
  --budget-s 600 --out /tmp/shard-16.json
lyta-qaoa-maxcut budget --only 10 --repeats 5 --maxiter 800 \
  --budget-s 900 --out /tmp/shard-10-s5.json

# merge with the deterministic (n, repeat) dedup and completeness check
python scripts/merge_qaoa_loop.py /tmp/shard-4_8_10.json /tmp/shard-12_14.json \
  /tmp/shard-16.json /tmp/shard-10-s5.json \
  --out results/results_qaoa_budget_p34_loop_final.json
```

The merge script exits nonzero if a row is missing a repeat, a depth is missing,
or a row was budget-exhausted before all p values. `--prev-file` defaults to
`results/results_qaoa_budget_p34_800.json` for the single-seed comparison.

## Tests and verification

```bash
python -m pytest -q
```

The suite enforces a 90% line-coverage floor via `pytest-cov` and the current
local run is at 100%. The suite covers exact MaxCut on K4/triangle, deterministic 3-regular
generation, SA sanity, warm-start shape, MPS/statevector agreement, the recorded
p=2/n=4 reference, `summarize`, the budget p-only path, a small complete budget
run, and the final JSON contract. The p-only regression test is specifically
there so `--p-only 2` cannot silently fall back to all depths.

## Layout

```text
src/lyta_qaoa_maxcut/   core algorithms, study runner, CLI
scripts/merge_qaoa_loop.py
tests/                  deterministic pytest suite
playground.py           small local QAOA-vs-SA table
results/                sanitized final JSON, shard JSONs, crossover JSON
docs/                   study notes
```

## Security and privacy

- All graphs are synthetic and seeded; there are no operational LYTA graphs or
  customer data in this repo.
- No credentials, API tokens, IBM account details, or private keys are included.
  If you add data, run a secret scan before publishing.
- Results are local research artifacts. Do not present these results as hardware
  results or as a quantum-advantage claim.

## License

MIT. See `LICENSE`.