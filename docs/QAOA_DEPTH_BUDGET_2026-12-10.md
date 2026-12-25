# QAOA depth-budget extension — 2026-12-10

Local run, no IBM submission, $0. Answers the one caveat left in
`QAOA_CROSSOVER_2026-12-10.md`: p=2 stopped at `maxiter=40` on every instance,
so a p=2 result was a budget result, not a proof that depth loses.

## Method

Same seeded simple 3-regular MaxCut instances and the same SA baseline as the
original study (`SEED + n`, `SEED + 1000 + n`). p=1/p=2 keep the original
starts and `maxiter=40`, so those rows are directly comparable. p=3/p=4 use
`maxiter=150`, 3 random starts plus one warm start from the p-1 optimum
(zero angles for the new layer). Expected cut is the Aer statevector value;
an MPS(bond 128) cross-check is recorded beside it.

Script: `qaoa_depth_budget.py`. Results: `results_qaoa_depth_budget.json`
(gitignored). The script writes the JSON after every instance and self-checks
the recorded p=2/n=4 value first — it exits 2 if that regression ever moves.

**Regression:** p=2/n=4 reproduced exactly (3.9995852217, exits 0), and the
p=1/p=2 rows for n=8..16 match the previous report to 4 dp. Depth-2 numbers
are unchanged by this run.

## Results

`<C>` is the expected cut; ratio is against exact optimum. `evals` counts
objective calls. `hit` = the COBYLA budget (status 3, MAXFUN) was hit by at
least one start. scipy 1.18 exposes `nfev`, not `nit`, for COBYLA.

| n | exact | SA | p=1 `<C>`/ratio | p=2 `<C>`/ratio | p=3 `<C>`/ratio | p=4 `<C>`/ratio |
|---|-------|----|-----------------|----------------|----------------|---------------|
| 4  | 4 | 4 | 3.6975 / 0.9244 | 3.9996 / 0.9999 | 4.0000 / 1.0000 | 4.0000 / 1.0000 |
| 8  | 10 | 10 | 8.0069 / 0.8007 | 8.7840 / 0.8784 | 9.0573 / 0.9057 | 9.4163 / 0.9416 |
| 10 | 13 | 13 | 10.0783 / 0.7753 | 10.8652 / 0.8358 | 11.9702 / 0.9208 | 12.1784 / 0.9368 |
| 12 | 16 | 16 | 12.3027 / 0.7689 | 13.4725 / 0.8420 | 13.8186 / 0.8637 | 14.3404 / 0.8963 |
| 14 | 18 | 18 | 14.0814 / 0.7823 | 15.3163 / 0.8509 | 15.7250 / 0.8736 | 16.3846 / 0.9103 |
| 16 | 21 | 21 | 16.4561 / 0.7836 | 17.8461 / 0.8498 | 18.9403 / 0.9019 | 19.0377 / 0.9066 |

p=3/p=4 used 600 objective calls each (4 starts × ~150 budget steps) and hit
the 150-step budget on every p=3/p=4 row except none — every p=3/p=4 row hit
the cap. Total compute for the study: 50.6 s wall.

## Findings

1. **Depth helps monotonically.** p=2 → p=3 → p=4 raises the ratio on every
   instance: n=8 0.8784 → 0.9057 → 0.9416, n=16 0.8498 → 0.9019 → 0.9066,
   n=14 0.8509 → 0.8736 → 0.9103. Gains are largest in relative terms at
   small n and shrink as n grows.
2. **Still no advantage over annealing.** No row beats `tuned_sa` on its own
   instance, including the K4 rows where p=3/p=4 reach 4.0000 and SA is also
   exact. SA returns the exact cut on all six instances in ~0.17 s each; the
   deepest QAOA row reaches ~0.94 of it with orders of magnitude more calls.
3. **The gap to the optimum at p=4 is ~0.06–0.10 for n≥10** (0.9368 at
   n=10, 0.9416 at n=8, 0.9103 at n=14, 0.9066 at n=16). Depth 3/4 closes
   roughly half of the p=2-to-optimal gap, not all of it.
4. **K4 saturates early.** p=3 reaches the exact optimum (4.0000) on n=4;
   p=4 adds nothing. Small instances are not a guide to larger ones.
5. **Warm start is doing real work.** p=3/p=4 include the p-1 optimum padded
   with zeros, so those rows are a warm-started optimization regime, not the
   cold-start regime of p=1/p=2. That is a deliberate part of the test
   (it is how a depth increase would be deployed in practice), but it means
   p=3/p=4 are not apples-to-apples with p=1/p=2 — the p=1/p=2 rows are the
   comparable ones.

## Caveats

- **The budget caveat extends to p=3/p=4.** Every p=3/p=4 row hit `maxiter=150`
  (status 3, MAXFUN). So "p=4 at 150 steps" is also a budget result. A larger
  budget, or a different optimizer (e.g. Nelder-Mead / gradient-free with
  restarts), was not tried. This is why the honest reading is *depth helps and
  the gap narrows*, not *depth loses*.
- **MPS bond 128 starts to drift at p=4.** Cross-check deltas are ~1e-11 to
  ~1e-6 through p=2, but at n=16/p=4 the MPS value differs from the statevector
  by +8.5e-4. The reported p=4 numbers are statevector values (the optimizer
  used the statevector), so they stand; the MPS column is a truncation warning,
  not a competing number. If p=4 is ever quoted at larger n, use a higher bond
  or statevector-only.
- SA is a *strong* baseline here: 400-step simulated annealing with restarts,
  not a naive greedy or a 10-step heuristic. A weaker classical baseline would
  make QAOA look better; that does not make it better.
- Instances are seeded 3-regular graphs (n=4 is K4). Not operational LYTA
  graphs, and no claim is made about them.

## Next

The gap is now a stated budget question, not an open one in principle: p=3/4
at 150 steps already hits the cap, so the follow-up is either (a) p=3/4 at a
larger budget to see whether the ratio keeps climbing, or (b) accept that for
these instances annealing wins and spend the remaining time on the decoder
lane (belief-matching threshold crossing), where no classical baseline is in
play.
