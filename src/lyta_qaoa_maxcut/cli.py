"""Command-line entry point."""

from __future__ import annotations

import argparse
import datetime
import sys

from .core import self_check as core_self_check
from .study import budget_main, crossover_main


def main(argv=None):
    parser = argparse.ArgumentParser(prog="lyta-qaoa-maxcut")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("self-check", help="reproduce the recorded p=2/n=4 value")

    budget = sub.add_parser("budget", help="shared-budget p=1..4 study")
    budget.add_argument("--maxiter", type=int, default=800)
    budget.add_argument("--out", default="results_qaoa_budget_p34.json")
    budget.add_argument("--budget-s", type=float, default=900.0)
    budget.add_argument("--prev", default=None)
    budget.add_argument("--repeats", type=int, default=1)
    budget.add_argument("--only", default="", help="comma-separated n shard")
    budget.add_argument("--p-only", type=int, default=None)
    budget.add_argument("--date", default=None)

    sub.add_parser("crossover", help="p=1/p=2 quality and SV/MPS timing")

    args = parser.parse_args(argv)
    if args.command == "self-check":
        core_self_check()
        return 0
    if args.command == "budget":
        return budget_main(
            [
                "--maxiter",
                str(args.maxiter),
                "--out",
                args.out,
                "--budget-s",
                str(args.budget_s),
                "--repeats",
                str(args.repeats),
                "--only",
                args.only,
                "--date",
                args.date or datetime.date.today().isoformat(),
            ]
            + (["--p-only", str(args.p_only)] if args.p_only is not None else [])
            + (["--prev", args.prev] if args.prev else [])
        )
    if args.command == "crossover":
        return crossover_main([])
    return 2


if __name__ == "__main__":
    sys.exit(main())
