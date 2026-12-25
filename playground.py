#!/usr/bin/env python3
"""Small local QAOA-vs-SA playground for small synthetic MaxCut.

This is a smoke test of the whole path, not a benchmark claim. It prints an
honest table: exact optimum, tuned SA result, and QAOA p=1/p=2 expectations.
No hardware, no shots, no accounts.
"""

from __future__ import annotations

import argparse

from lyta_qaoa_maxcut.core import (
    SEED,
    exact_maxcut,
    optimize_qaoa_depth,
    three_regular,
    tuned_sa,
)

QAOA_STARTS = {1: 6, 2: 4}


def playground_row(n: int, maxiter: int) -> dict:
    """Compute one graph's exact/SA/QAOA p=1/p=2 values."""
    edges = three_regular(n, SEED + n)
    exact = exact_maxcut(n, edges)
    sa = tuned_sa(n, edges, SEED + 1000 + n)
    row = {
        "n": n,
        "exact_cut": exact,
        "sa_cut": sa["best_cut"],
        "sa_found_exact": sa["best_cut"] == exact,
        "qaoa": [],
    }
    for p, starts in ((1, QAOA_STARTS[1]), (2, QAOA_STARTS[2])):
        q = optimize_qaoa_depth(n, edges, p, SEED + 2000 + n * 10 + p, starts, maxiter)
        q["approx_ratio"] = q["expected_cut"] / exact
        q["beats_sa_cut"] = q["expected_cut"] > sa["best_cut"] + 1e-9
        row["qaoa"].append(q)
    return row


def format_row(row: dict) -> str:
    sa_state = "exact" if row["sa_found_exact"] else "not exact"
    parts = []
    for q in row["qaoa"]:
        parts.append(
            f"p={q['p']} <C>={q['expected_cut']:.4f} ratio={q['approx_ratio']:.4f}"
        )
    return (
        f"n={row['n']:<2} exact={row['exact_cut']:<2} "
        f"SA={row['sa_cut']:<2} ({sa_state})  " + "  ".join(parts)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--n",
        default="4,8,10",
        help="comma-separated even n >= 4 (default: 4,8,10)",
    )
    parser.add_argument(
        "--maxiter",
        type=int,
        default=40,
        help="COBYLA max iterations per QAOA start (default: 40)",
    )
    args = parser.parse_args(argv)
    if args.maxiter <= 0:
        parser.error("--maxiter must be positive")
    ns = []
    for token in args.n.split(","):
        n = int(token)
        if n < 4 or n % 2:
            parser.error("n must be even and >= 4")
        ns.append(n)

    print(
        "✨ small playground — small synthetic MaxCut, no hardware, no accounts (◕‿◕)"
    )
    print("QAOA is noiseless statevector; SA is the tuned local baseline.\n")
    rows = [playground_row(n, args.maxiter) for n in ns]
    for row in rows:
        print(format_row(row))
    all_sa_exact = all(row["sa_found_exact"] for row in rows)
    print(
        "\nHonest note: small synthetic graphs, not a quantum-advantage or "
        "hardware claim. "
        + (
            "SA hit the exact optimum on every graph here. "
            if all_sa_exact
            else "SA did not hit the exact optimum on every graph here. "
        )
        + "QAOA p=1/p=2 are expectations, not shots or hardware results."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
