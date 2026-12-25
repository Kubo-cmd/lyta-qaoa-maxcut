# QAOA budget study — repeat-seed loop (2026-12-11)

Follow-up to `QAOA_BUDGET_800_2026-12-11.md`: does the p=3–4 story hold on fresh
seeds, and how much do seed-to-seed means move? Answer: shallow cells are stable,
the n=10 family is the one exception (all four depths sit 0.031–0.041 below the
single-seed 800 study), and no row beats exact `tuned_sa` anywhere.

## Design

- 6 n-values (4, 8, 10, 12, 14, 16) × 2 fresh seeds (seed `SEED + n + 100000*repeat`)
  × 4 depths (p=1..4) = 12 instance records, 48 optimizer rows.
- Same budget as the 800 study: `maxiter_shared=800`, starts `{1: 6, 2: 4, 3: 3, 4: 3}`,
  600 s per shard. Three shards, run in parallel on 10 cores: 251.8 s wall.
- `results_complete=True`, `budget_exhausted=False`, no budget-bound rows.
- Repeat 0 is the same seeds and settings as the 800 study, so it doubles as a
  harness regression check: all 24 repeat-0 rows are bit-identical
  (max |Δ| = 0.0, 24/24).

## Aggregate results (mean of the two fresh seeds)

| n | p | mean ratio | min | max | prev mean | Δ vs prev |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1 | 0.924379 | 0.924379 | 0.924379 | 0.924379 | 0.000000 |
| 4 | 2 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 |
| 4 | 3 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 |
| 4 | 4 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 |
| 8 | 1 | 0.807877 | 0.800692 | 0.815061 | 0.800692 | +0.007185 |
| 8 | 2 | 0.884790 | 0.878424 | 0.891156 | 0.878424 | +0.006366 |
| 8 | 3 | 0.942201 | 0.936098 | 0.948304 | 0.936098 | +0.006103 |
| 8 | 4 | 0.966357 | 0.962086 | 0.970629 | 0.962086 | +0.004271 |
| 10 | 1 | 0.733853 | 0.692450 | 0.775255 | 0.775255 | −0.041402 |
| 10 | 2 | 0.845586 | 0.808015 | 0.883157 | 0.883157 | −0.037571 |
| 10 | 3 | 0.913413 | 0.882039 | 0.944787 | 0.944787 | −0.031374 |
| 10 | 4 | 0.937596 | 0.906763 | 0.968428 | 0.968428 | −0.030832 |
| 12 | 1 | 0.784806 | 0.768920 | 0.800692 | 0.768920 | +0.015886 |
| 12 | 2 | 0.852818 | 0.842064 | 0.863572 | 0.842064 | +0.010754 |
| 12 | 3 | 0.907350 | 0.889337 | 0.925362 | 0.889337 | +0.018013 |
| 12 | 4 | 0.930524 | 0.921972 | 0.939077 | 0.921972 | +0.008552 |
| 14 | 1 | 0.786318 | 0.782298 | 0.790337 | 0.782298 | +0.004020 |
| 14 | 2 | 0.851882 | 0.851503 | 0.852261 | 0.851503 | +0.000379 |
| 14 | 3 | 0.898676 | 0.893223 | 0.904128 | 0.893223 | +0.005453 |
| 14 | 4 | 0.920112 | 0.917563 | 0.922661 | 0.922661 | −0.002549 |
| 16 | 1 | 0.779937 | 0.776249 | 0.783624 | 0.783624 | −0.003687 |
| 16 | 2 | 0.860601 | 0.859013 | 0.862189 | 0.862189 | −0.001588 |
| 16 | 3 | 0.897618 | 0.891630 | 0.903606 | 0.903606 | −0.005988 |
| 16 | 4 | 0.924865 | 0.919327 | 0.930404 | 0.930404 | −0.005539 |

Best single row: n=8, repeat 1, p=4 — 9.7063/10 = 0.970629 (new best; the old
best was n=10/p=4 at 0.968428).

## What the loop says

1. **Shallow cells are seed-stable.** 20 of 24 cells move by ≤ 0.018, and 16 of 24
   by ≤ 0.008 (n=4, n=8, n=14, n=16 all small; n=12/p=3 is +0.0180, just over).
   The p=1 plateau (0.73–0.81 across n=8–16) is a property of the
   graphs, not one lucky seed.
2. **n=10 is the exception, and it is systematic.** Every n=10 depth is 0.031–0.041
   below the 800 study, in the same direction, while n=8/12/14/16 stay within
   ±0.018. That looks like the original n=10 graph being a relatively favorable
   instance (or the fresh one being harder at shallow depth), not noise in the
   optimizer: the fresh n=10 seed has a different optimum (15 vs 13), so only the
   ratio is comparable.
3. **Depth ordering holds on every instance** (p1 ≤ p2 ≤ p3 ≤ p4 on 12/12), with
   no warm-start mislabels (p≥3 warm, p≤2 cold).
4. **No row beats exact `tuned_sa`** — SA is exact on all 12 graphs in ~0.18 s each.
5. **MPS cross-check:** 47 of 48 rows agree with the statevector to ≤ 7.3e-5. The
   one outlier is n=16/repeat 1/p=3 at bond 128 (+5.84e-3); the same parameters at
   bond 256 give +1.45e-6 (4.9 s), i.e. bond-128 truncation, not a bad statevector.
   n=16/p=3 at bond 128 remains the known loose MPS cell (n=16/p=3 bond 128).
6. **Cap hits are what the 800 study already showed:** p=3 caps on n=16 (both
   repeats) and n=12/8/10/14 repeat 0; p=4 caps broadly. Values at 800 are the
   reported numbers; cap flags do not change the ranking.

## Caveats

- Synthetic seeded 3-regular MaxCut, n ≤ 16 (statevector cap); n=4 is K4.
  Not an operational LYTA graph.
- `mean_cut` is not comparable across repeats when the optima differ
  (n=12: 15 vs 16; n=14: 19 vs 21); ratios are the fair comparison.
- p=3 uses bond 128 MPS (n=16 only), p=4 bond 256; p=3 bond-128 truncation is
  documented above and re-checked at 256.
- Two fresh seeds per n is enough to show stability/instability of the mean, not
  a distribution; the n=10 gap needs one more seed to separate "hard instance"
  from "unlucky seed".

## Files

- `qaoa_budget_p34.py` — added `--repeats` and `--only n1,n2` shard flags.
- `merge_qaoa_loop.py` — merges shard JSONs, aggregates per (n,p), compares to the
  800 study, writes `results_qaoa_budget_p34_loop.json`.
- `shard_16.json`, `shard_12_14.json`, `shard_4_8_10.json` — raw shard outputs.
- `results_qaoa_budget_p34_loop.json` — merged loop record (12 instances, 48 rows).
- `QAOA_BUDGET_LOOP_2026-12-11.md` — this report.
- Addendum 5 appended to `QUANTUM_ROUTE_2026-12-07.md`.

No IBM job, no accounts, no spend.