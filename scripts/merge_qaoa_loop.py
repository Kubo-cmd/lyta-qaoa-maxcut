#!/usr/bin/env python3
"""Merge QAOA budget-loop shard JSONs into one public results record.

Shards may use different repeat counts (the n=10 five-seed shard supersedes
the three-seed n=10 rows). Rows are deduplicated by ``(n, repeat)`` with the
last shard winning, completeness is checked per n, and the per-(n, p) summary
is aggregated with the package's ``summarize``/``compare_to_prev`` helpers.
"""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

from lyta_qaoa_maxcut.study import compare_to_prev, summarize

EXPECTED_P = (1, 2, 3, 4)


def load_shards(paths: list[str]) -> list[dict]:
    loaded = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["_file"] = path
        loaded.append(data)
    return loaded


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "shards", nargs="+", help="shard JSONs, last one wins duplicates"
    )
    parser.add_argument("--out", required=True, help="merged JSON path")
    parser.add_argument(
        "--prev-file",
        default="results/results_qaoa_budget_p34_800.json",
        help="earlier single-seed study for delta columns",
    )
    args = parser.parse_args()

    loaded = load_shards(args.shards)
    results: list[dict] = []
    seen: set[tuple[int, int]] = set()
    shards = []
    for data in loaded:
        rows = data.get("results", [])
        shards.append(
            {
                "file": data.get("_file", "?"),
                "n_list": data.get("n_list"),
                "repeats": data.get("repeats"),
                "budget_s": data.get("budget_s"),
                "budget_exhausted": data.get("budget_exhausted"),
                "results_complete": data.get("results_complete"),
                "rows": len(rows),
            }
        )
        for row in rows:
            key = (row["n"], row.get("repeat", 0))
            if key in seen:
                print(
                    f"WARN duplicate (n={key[0]}, repeat={key[1]}) superseded",
                    flush=True,
                )
                continue
            seen.add(key)
            results.append(row)

    results.sort(key=lambda r: (r["n"], r.get("repeat", 0), r["n_edges"]))
    n_list = sorted({r["n"] for r in results})
    repeats_by_n = {
        n: max(r.get("repeat", 0) for r in results if r["n"] == n) + 1 for n in n_list
    }
    complete = bool(results)
    for n in n_list:
        n_rows = [r for r in results if r["n"] == n]
        if len(n_rows) != repeats_by_n[n]:
            complete = False
            continue
        for row in n_rows:
            depths = [q["p"] for q in row.get("qaoa", [])]
            if depths != list(EXPECTED_P):
                complete = False
            if row.get("budget_exhausted_before_p") is not None:
                complete = False

    summary = summarize(results)
    prev = None
    try:
        with open(args.prev_file, encoding="utf-8") as f:
            prev = json.load(f)
    except OSError:
        prev = None
    summary = compare_to_prev(prev, summary)

    out = {
        "study": "qaoa_budget_p34_loop",
        "date": datetime.date.today().isoformat(),
        "seed": 7,
        "n_list": n_list,
        "repeats_by_n": repeats_by_n,
        "maxiter_shared": next(
            (d.get("maxiter_shared") for d in loaded if d.get("maxiter_shared")), 800
        ),
        "starts": loaded[0].get("starts") if loaded else None,
        "instance_class": "seeded simple 3-regular MaxCut; n=4 is K4",
        "instance_seed_rule": "SEED + n + 100000*repeat",
        "not_an_operational_lyta_graph": True,
        "sv_cap_qubits": 16,
        "shards": shards,
        "budget_s": max((s.get("budget_s") or 0.0) for s in shards),
        "budget_exhausted": any(s.get("budget_exhausted") for s in shards),
        "results_complete": complete,
        "prev_file": args.prev_file,
        "summary": summary,
        "results": results,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"merged {len(results)} rows from {len(shards)} shard(s) -> {out_path}")
    print(f"complete={complete} n_list={n_list} repeats_by_n={repeats_by_n}")
    print(
        f"{'n/p':>10} {'cnt':>3} {'mean':>8} {'min':>8} {'max':>8} {'prev':>8} {'delta':>8}"
    )
    for key, agg in summary.items():
        print(
            f"{key:>10} {agg['count']:>3} {agg['mean_ratio']:>8.4f} "
            f"{agg['min_ratio']:>8.4f} {agg['max_ratio']:>8.4f} "
            f"{agg.get('prev_mean_ratio', float('nan')):>8.4f} "
            f"{agg.get('delta_vs_prev', float('nan')):>+8.4f}",
            flush=True,
        )
    if not complete:
        print(
            "INCOMPLETE: missing n/repeat/depths or budget-exhausted rows", flush=True
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
