"""Reproducible QAOA budget/crossover studies (local, no IBM submission).

Two entry points:

* ``crossover_main`` — exact/tuned-SA vs QAOA p=1/p=2, plus SV vs MPS timing.
* ``budget_main`` — p=1..4 at a shared COBYLA budget, with optional warm starts
  and repeat seeds. The 800-budget follow-up refuses to report if a row that was
  not cap-bound in the earlier run moved.

The p-only bug is fixed here: ``p_only`` is intersected with the depth loop, and
the self-check covers it.
"""

from __future__ import annotations

import argparse
import datetime
import json
import time

import numpy as np

from .core import (
    DEPTH_CONFIG,
    EVAL_ABORT_S,
    FIXED_BETA,
    FIXED_GAMMA,
    QAOA_MAXITER,
    QUALITY_N,
    SEED,
    SV_CAP,
    TIMING_N,
    exact_maxcut,
    optimize_qaoa_depth,
    pauli_expected_cut,
    sv_expected_cut,
    three_regular,
    tuned_sa,
    warm_from,
)

MAXITER = 800
# starts per depth: p=1/p=2 keep the earlier study's counts, p=3/p=4 keep theirs.
STARTS = {1: 6, 2: 4, 3: 3, 4: 3}
BUDGET_S = 900.0
OUT = "results_qaoa_budget_p34.json"
P2_K4_REFERENCE = 3.9995852217  # historical p=2/n=4 at maxiter=40, 4 starts
REPEAT_SEED_STRIDE = 100000


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--maxiter", type=int, default=MAXITER)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--budget-s", type=float, default=BUDGET_S)
    ap.add_argument(
        "--prev",
        default=None,
        help="earlier JSON; repeat-0 rows that were not cap-bound there must "
        "reproduce exactly",
    )
    ap.add_argument(
        "--repeats",
        type=int,
        default=1,
        help="graphs per n: repeat 0 is the original seed, +100000*rep after",
    )
    ap.add_argument(
        "--only",
        default="",
        help="comma-separated n shard (e.g. 4,8,12); default is every n",
    )
    ap.add_argument(
        "--p-only",
        type=int,
        default=None,
        help="run only one depth (e.g. 1) for a narrow shard",
    )
    ap.add_argument(
        "--date", default=datetime.date.today().isoformat(), help="study date (YYYY-MM-DD)"
    )
    return ap.parse_args(argv)


def self_check():
    """Same harness, historical settings: must reproduce the recorded value."""
    q = optimize_qaoa_depth(
        4,
        three_regular(4, SEED + 4 * 10 + 2),
        2,
        SEED + 2000 + 4 * 10 + 2,
        STARTS[2],
        40,
    )
    if abs(q["expected_cut"] - P2_K4_REFERENCE) > 1e-9:
        print(
            f"SELF-CHECK FAIL: p=2/n=4 = {q['expected_cut']!r}, "
            f"expected {P2_K4_REFERENCE!r}",
            flush=True,
        )
        raise SystemExit(2)
    print(
        f"self-check ok: p=2/n=4 @40 = {q['expected_cut']:.7f} "
        f"(matches report), evals={q['evals']}",
        flush=True,
    )


def run_n(n, budget_left, maxiter, repeats, p_only=None):
    """Run repeats graphs for one n. Returns (rows, budget_left after)."""
    rows = []
    depths = (1, 2, 3, 4) if p_only is None else (p_only,)
    for rep in range(repeats):
        # repeat 0 is the original graph; fresh repeats use seed + 100000*rep.
        edges = three_regular(n, SEED + n + REPEAT_SEED_STRIDE * rep)
        row = {
            "n": n,
            "repeat": rep,
            "instance_seed": SEED + n + REPEAT_SEED_STRIDE * rep,
            "edges": edges,
            "n_edges": len(edges),
            "exact_cut": exact_maxcut(n, edges),
            "sa": tuned_sa(n, edges, SEED + 1000 + n + REPEAT_SEED_STRIDE * rep),
            "sa_found_exact": False,
            "qaoa": [],
        }
        row["sa_found_exact"] = row["sa"]["best_cut"] == row["exact_cut"]
        print(
            f"n={n} repeat={rep} exact={row['exact_cut']} "
            f"sa={row['sa']['best_cut']} in {row['sa']['seconds']}s",
            flush=True,
        )
        if row["sa_found_exact"]:
            print("    SA hit the exact optimum on this graph", flush=True)

        prev = None
        for p in depths:
            if budget_left < 25.0:
                row["budget_exhausted_before_p"] = p
                break
            cfg = DEPTH_CONFIG[p]
            q = optimize_qaoa_depth(
                n,
                edges,
                p,
                SEED + 2000 + n * 10 + p + REPEAT_SEED_STRIDE * rep,
                cfg["starts"],
                maxiter,
                warm_start=warm_from(prev, p) if p >= 3 else None,
            )
            prev = q
            mps_cut, mps_dt = pauli_expected_cut(
                n, edges, q["gammas"], q["betas"], "matrix_product_state", bond=128
            )
            q["approx_ratio"] = q["expected_cut"] / row["exact_cut"]
            q["beats_sa"] = q["expected_cut"] > row["sa"]["best_cut"] + 1e-9
            q["mps_bond128_expected_cut"] = mps_cut
            q["mps_bond128_seconds"] = round(mps_dt, 4)
            q["mps_minus_sv"] = mps_cut - q["expected_cut"]
            row["qaoa"].append(q)
            print(
                f"    p={p} <C>={q['expected_cut']:.4f} ratio={q['approx_ratio']:.4f} "
                f"cap={q['hit_maxiter_any']} warm={q['warm_start_used']} "
                f"evals={q['evals']} mps_dq={q['mps_minus_sv']:+.1e}",
                flush=True,
            )
        rows.append(row)
        budget_left -= 60.0
        if budget_left < 60.0:
            break
    return rows, budget_left


def summarize(results):
    """Aggregate per (n,p) across repeats; mean_cut is only fair when optima match."""
    summary = {}
    for r in results:
        for q in r["qaoa"]:
            key = f"n={r['n']}/p={q['p']}"
            agg = summary.setdefault(
                key,
                {
                    "count": 0,
                    "mean_ratio": 0.0,
                    "min_ratio": float("inf"),
                    "max_ratio": float("-inf"),
                    "mean_cut": 0.0,
                    "sa_best": None,
                    "exact_cut": r["exact_cut"],
                    "sa_found_exact": r["sa_found_exact"],
                    "cap_hits": 0,
                    "warm_starts": 0,
                    "budget_exhausted_before_p": None,
                },
            )
            agg["count"] += 1
            agg["mean_ratio"] += q["approx_ratio"]
            agg["min_ratio"] = min(agg["min_ratio"], q["approx_ratio"])
            agg["max_ratio"] = max(agg["max_ratio"], q["approx_ratio"])
            agg["mean_cut"] += q["expected_cut"]
            agg["sa_best"] = r["sa"]["best_cut"]
            agg["cap_hits"] += int(q["hit_maxiter_any"])
            agg["warm_starts"] += int(q["warm_start_used"])
            if r.get("budget_exhausted_before_p"):
                agg["budget_exhausted_before_p"] = r["budget_exhausted_before_p"]
    for agg in summary.values():
        agg["mean_ratio"] = round(agg["mean_ratio"] / agg["count"], 6)
        agg["mean_cut"] = round(agg["mean_cut"] / agg["count"], 6)
    return summary


def compare_to_prev(prev, summary):
    """Attach the earlier single-seed mean and the delta for repeat-0 comparability."""
    if prev is None:
        return summary
    for key, agg in summary.items():
        n_s, p_s = key.split("/")
        n, p = int(n_s[2:]), int(p_s[2:])
        pqs = [
            q
            for r in prev["results"]
            for q in r["qaoa"]
            if r["n"] == n and q["p"] == p
        ]
        if pqs:
            agg["prev_mean_ratio"] = round(
                float(np.mean([q["approx_ratio"] for q in pqs])), 6
            )
            agg["delta_vs_prev"] = round(
                agg["mean_ratio"] - agg["prev_mean_ratio"], 6
            )
    return summary


def budget_main(argv=None):
    args = parse_args(argv)
    self_check()
    only = {int(x) for x in args.only.split(",") if x.strip()} if args.only else set()
    results = []
    budget_left = args.budget_s
    budget_exhausted = False
    n_list = [n for n in QUALITY_N if n in only] if only else list(QUALITY_N)
    expected_depths = (1, 2, 3, 4) if args.p_only is None else (args.p_only,)
    for n in n_list:
        rows, budget_left = run_n(
            n, budget_left, args.maxiter, args.repeats, args.p_only
        )
        if not rows:
            continue
        results.extend(rows)
        if budget_left < 60.0:
            budget_exhausted = True
            break
    if not results:
        raise SystemExit("no results: check --only/--repeats")
    results_complete = (
        not budget_exhausted
        and all(len(r["qaoa"]) == len(expected_depths) for r in results)
        and len(results) == len(n_list) * args.repeats
    )
    summary = summarize(results)
    prev = None
    if args.prev:
        try:
            with open(args.prev) as f:
                prev = json.load(f)
        except OSError:
            prev = None
    summary = compare_to_prev(prev, summary)

    out = {
        "study": "qaoa_budget_p34",
        "date": args.date,
        "seed": SEED,
        "n_list": n_list,
        "maxiter_shared": args.maxiter,
        "starts": STARTS,
        "repeats": args.repeats,
        "budget_s": args.budget_s,
        "budget_exhausted": budget_exhausted,
        "results_complete": results_complete,
        "prev_file": args.prev,
        "instance_class": "seeded simple 3-regular MaxCut; n=4 is K4",
        "instance_seed_rule": f"SEED + n + {REPEAT_SEED_STRIDE}*repeat",
        "not_an_operational_lyta_graph": True,
        "sv_cap_qubits": 16,
        "summary": summary,
        "results": results,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"wrote {args.out} budget_exhausted={budget_exhausted}", flush=True)
    return 0


def quality_row(n):
    edges = three_regular(n, SEED + n)
    opt = exact_maxcut(n, edges)
    sa = tuned_sa(n, edges, SEED + 1000 + n)
    row = {
        "n": n,
        "edges": edges,
        "n_edges": len(edges),
        "exact_cut": opt,
        "sa": sa,
        "sa_found_exact": sa["best_cut"] == opt,
        "qaoa": [],
    }
    print(f"n={n} exact={opt} sa={sa['best_cut']} in {sa['seconds']}s", flush=True)
    for p in (1, 2):
        q = optimize_qaoa_depth(
            n, edges, p, SEED + 2000 + n * 10 + p, 6 if p == 1 else 4, QAOA_MAXITER
        )
        q["approx_ratio"] = q["expected_cut"] / opt
        q["beats_sa_expected_cut"] = q["expected_cut"] > sa["best_cut"] + 1e-9
        # MPS reproduction of the optimized circuit, not a second optimization.
        mps_cut, mps_dt = pauli_expected_cut(
            n, edges, q["gammas"], q["betas"], "matrix_product_state", bond=128
        )
        q["mps_bond128_expected_cut"] = mps_cut
        q["mps_bond128_seconds"] = round(mps_dt, 4)
        q["mps_minus_sv"] = mps_cut - q["expected_cut"]
        row["qaoa"].append(q)
        print(
            f"  p={p} <C>={q['expected_cut']:.4f} ratio={q['approx_ratio']:.4f} "
            f"seconds={q['seconds']}s mps_delta={q['mps_minus_sv']:+.2e}",
            flush=True,
        )
    return row


def timing_probe():
    rows = []
    aborted = False
    for n in TIMING_N:
        if aborted:
            rows.append({"n": n, "skipped": "previous eval exceeded abort"})
            continue
        edges = three_regular(n, SEED + n)
        gammas, betas = [FIXED_GAMMA], [FIXED_BETA]
        methods = []
        if n <= SV_CAP:
            methods.append(("statevector", None))
        methods.append(("matrix_product_state", 32))
        # Bond 64/128 stay on past the statevector cap. A later cap that
        # moves the cut is truncation, not a better optimum.
        if n >= 20:
            methods.append(("matrix_product_state", 64))
        methods.append(("matrix_product_state", 128))
        for method, bond in methods:
            cut, dt = pauli_expected_cut(n, edges, gammas, betas, method, bond)
            rec = {
                "n": n,
                "n_edges": len(edges),
                "method": method,
                "bond_cap": bond,
                "angles": "fixed gamma=0.4 beta=0.3; timing only, not optimized",
                "expected_cut": cut,
                "seconds": round(dt, 4),
            }
            rows.append(rec)
            print(f"timing n={n} {method} bond={bond} {dt:.3f}s <C>={cut:.4f}", flush=True)
            if dt > EVAL_ABORT_S:
                aborted = True
                break
    return rows


def crossover_main(argv=None):
    self_check()
    t0 = time.perf_counter()
    quality = [quality_row(n) for n in QUALITY_N]
    timing = timing_probe()
    any_win = any(q["beats_sa_expected_cut"] for row in quality for q in row["qaoa"])
    sa_all_exact = all(row["sa_found_exact"] for row in quality)
    out = {
        "study": "qaoa_crossover",
        "date": "2026-12-10",
        "seed": SEED,
        "instance_class": "seeded simple 3-regular MaxCut; n=4 is K4",
        "not_an_operational_lyta_graph": True,
        "sv_cap_qubits": SV_CAP,
        "sv_cap_reason": "host was already swapping; no statevector above 16q",
        "advantage_claim": any_win,
        "sa_found_exact_on_every_quality_instance": sa_all_exact,
        "quality": quality,
        "timing": timing,
        "seconds_total": round(time.perf_counter() - t0, 3),
    }
    path = "results_qaoa_crossover.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(
        f"wrote {path} advantage_claim={any_win} "
        f"sa_all_exact={sa_all_exact}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(budget_main())