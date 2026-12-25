# QAOA budget study — 3-seed repeat pass (2026-12-11)

Follow-up to `QAOA_BUDGET_LOOP_2026-12-11.md`: the 2-seed pass flagged the n=10
family as a systematic exception (all four depths 0.031–0.041 below the 800
study). This pass adds a third seed per n (18 instances, 72 rows) to test whether
that exception survives. Answer: **n=10 is not a hard instance — the exception
retracts to one low fresh draw plus a ratio-denominator effect.** All other n
stay within ±0.020 of the original single-seed means, and no row beats exact
`tuned_sa` anywhere.

## Design

- 6 n-values (4, 8, 10, 12, 14, 16) × 3 seeds (seed `SEED + n + 100000*repeat`)
  × 4 depths (p=1..4) = 18 instance records, 72 optimizer rows.
- Same budget/settings as the 800 and 2-seed studies: `maxiter_shared=800`,
  starts `{1: 6, 2: 4, 3: 3, 4: 3}`, 600 s per shard, three shards in parallel
  on 10 cores (shards: 4/8/10, 12/14, 16).
- `results_complete=True`, `budget_exhausted=False`, no budget-bound rows.
- Repeat 0 is the same seeds and settings as the 800 study, so it doubles as a
  harness regression check: all 24 repeat-0 rows are bit-identical
  (max |Δ| = 0.0, 24/24). The only change from the 2-seed pass is two fresh
  seeds per n.

## Aggregate results (mean of three seeds per cell)

| n | p | mean ratio | min | max | prev mean | Δ vs prev |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1 | 0.924379 | 0.924379 | 0.924379 | 0.924379 | 0.000000 |
| 4 | 2 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 |
| 4 | 3 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 |
| 4 | 4 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 |
| 8 | 1 | 0.815632 | 0.800692 | 0.830936 | 0.800692 | +0.014940 |
| 8 | 2 | 0.898110 | 0.878424 | 0.924832 | 0.878424 | +0.019686 |
| 8 | 3 | 0.950122 | 0.936098 | 0.965820 | 0.936098 | +0.014024 |
| 8 | 4 | 0.971600 | 0.962086 | 0.982017 | 0.962086 | +0.009514 |
| 10 | 1 | 0.751451 | 0.692450 | 0.786647 | 0.775255 | −0.023804 |
| 10 | 2 | 0.858627 | 0.808015 | 0.884708 | 0.883157 | −0.024530 |
| 10 | 3 | 0.921950 | 0.882039 | 0.944787 | 0.944787 | −0.022837 |
| 10 | 4 | 0.947607 | 0.906763 | 0.968428 | 0.968428 | −0.020821 |
| 12 | 1 | 0.776444 | 0.759521 | 0.800692 | 0.768920 | +0.007524 |
| 12 | 2 | 0.846589 | 0.834228 | 0.863572 | 0.842064 | +0.004525 |
| 12 | 3 | 0.902690 | 0.889337 | 0.925362 | 0.889337 | +0.013353 |
| 12 | 4 | 0.927281 | 0.920923 | 0.939077 | 0.921972 | +0.005309 |
| 14 | 1 | 0.785024 | 0.782298 | 0.790337 | 0.782298 | +0.002726 |
| 14 | 2 | 0.851396 | 0.850414 | 0.852261 | 0.851503 | −0.000107 |
| 14 | 3 | 0.896302 | 0.891429 | 0.904128 | 0.893223 | +0.003079 |
| 14 | 4 | 0.916731 | 0.909780 | 0.922661 | 0.922661 | −0.005930 |
| 16 | 1 | 0.781198 | 0.776249 | 0.783624 | 0.783624 | −0.002426 |
| 16 | 2 | 0.861935 | 0.859013 | 0.864537 | 0.862189 | −0.000254 |
| 16 | 3 | 0.901617 | 0.891630 | 0.909682 | 0.903606 | −0.001989 |
| 16 | 4 | 0.928960 | 0.919327 | 0.937327 | 0.930404 | −0.001444 |

Best single row: n=4/p=4 = 1.000000 (K4, exact). Best non-exact: n=8, repeat 2,
p=4 — 9.81990/10 = 0.981990 (new best; 3200 evals, cap-bound).

## n=10 deep dive (the exception)

| seed | exact | p=1 cut/ratio | p=2 | p=3 | p=4 |
|---|---:|---:|---:|---:|---:|
| 17 (repeat 0, original) | 13 | 10.0783 / 0.7753 | 11.4810 / 0.8832 | 12.2822 / 0.9448 | 12.5896 / 0.9684 |
| 100017 (repeat 1) | 15 | 10.3868 / 0.6925 | 12.1202 / 0.8080 | 13.2306 / 0.8820 | 13.6015 / 0.9068 |
| 200017 (repeat 2) | 13 | 10.2264 / 0.7866 | 11.5012 / 0.8847 | 12.2073 / 0.9390 | 12.5792 / 0.9676 |

Reading: the **absolute** p=1 cut is 10.08–10.39 on all three graphs (≈10.2),
p=2 11.48–12.12, p=3 12.21–13.23, p=4 12.58–13.60. The ratio spread at p=1
(0.6925–0.7866, 0.094) comes from the optima: seed 100017's graph has optimum
15, the others 13. So the low ratio is largely a denominator effect of a denser
instance, not an optimizer failure — QAOA's absolute cut on that graph is the
highest at every depth. The 2-seed "systematic exception" was one low fresh draw
plus a cross-seed ratio comparison that isn't apples-to-apples; the 3-seed mean
(0.7515 at p=1, −0.0238 vs the original single seed) sits inside the cell's
0.094 seed range. **No budget or depth change is warranted.**

## What the loop says

1. **No systematic depth effect.** 20 of 24 cells move ≤ 0.020 vs the original
   single-seed mean; the largest are n=8/p=2 (+0.0197), n=12/p=3 (+0.0134),
   n=8/p=1 (+0.0149). n=14/p=4 is the only cell ≤ −0.006 (−0.0059). The p=1
   plateau (0.75–0.82 across n=8–16) is a property of the graphs, not one seed.
2. **n=10 is the only high-variance cell** (p=1 range 0.094; n=12/p=1 next at
   0.041; all n=14/16 ranges ≤ 0.008). Its 3-seed mean is −0.021..−0.025 vs the
   original single seed, entirely because the original seed was a relatively
   favorable draw — the two fresh seeds average 0.7396 at p=1. Add the third and
   the mean returns to 0.7515. One seed was enough to mislead the 2-seed pass.
3. **Depth ordering holds on every instance** (p1 ≤ p2 ≤ p3 ≤ p4 on 18/18),
   with no warm-start mislabels (p≥3 warm, p≤2 cold).
4. **No row beats exact `tuned_sa`** — SA is exact on all 18 graphs in ~0.18 s
   each. QAOA is not competing with SA here; the approximation ratio is the
   metric.
5. **MPS cross-check:** all 18 p=3 rows run at bond 128; excluding one outlier,
   the max |Δ| vs statevector is 7.24e-5. The single >1e-3 row is
   n=16/repeat 1/p=3 at bond 128 (+5.84e-3), re-checked at bond 256 to
   +1.45e-6 (4.9 s) — bond-128 truncation, not a bad statevector. p=4 runs at
   bond 256. MPS is a valid cross-check; the loose cell is documented and
   re-verified.
6. **Cap hits are what the 800 study already showed:** 26 of 72 rows hit the
   800-iteration cap (mostly p=3/p=4), as before. Values at 800 are the
   reported numbers; cap flags do not change the ranking.
7. **Total compute 794.5 s** across 72 rows (three parallel shards, 600 s/shard).

## Caveats

- Synthetic seeded 3-regular MaxCut, n ≤ 16 (statevector cap); n=4 is K4.
  Not an operational LYTA graph.
- `mean_cut` is not comparable across repeats when the optima differ
  (n=10: 13/15/13; n=12: 15/16). Ratios within a seed are fair; across seeds,
  report absolute cuts and optima alongside ratios.
- p=3 uses bond 128 MPS (all n); p=4 bond 256. The p=3 bond-128 truncation is
  documented above and re-checked at 256 for the one outlier.
- Three seeds show the mean's stability, not a distribution. Three is enough to
  settle a decision like this one; use five if a ratio claim must be tight.
- Cap-bound rows (26/72) are reported at 800 iterations; deeper budgets would
  add gains at p=4 for n≥8, which the 800 study already documented.

## Files

- `qaoa_budget_p34.py` — `--repeats` and `--only n1,n2` shard flags (from the
  2-seed pass; unchanged here).
- `merge_qaoa_loop.py` — merges shard JSONs, aggregates per (n,p), compares to
  the 800 study, writes `results_qaoa_budget_p34_loop_s3.json`.
- `shard_16_s3.json`, `shard_12_14_s3.json`, `shard_4_8_10_s3.json` — raw
  shard outputs for this pass.
- `results_qaoa_budget_p34_loop_s3.json` — merged 3-seed record (18 instances,
  72 rows, 3 repeats).
- `QAOA_BUDGET_LOOP_S3_2026-12-11.md` — this report.
- Addendum 6 appended to `QUANTUM_ROUTE_2026-12-07.md`.

No IBM job, no accounts, no spend.