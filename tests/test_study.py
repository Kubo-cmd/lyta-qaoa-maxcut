"""Deterministic tests for the study runner, budget paths, and final record."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from lyta_qaoa_maxcut.study import budget_main, summarize

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "results" / "results_qaoa_budget_p34_loop_final.json"
SHARDS = [
    ROOT / "results" / "shards" / "shard_4_8_10_s3.json",
    ROOT / "results" / "shards" / "shard_12_14_s3.json",
    ROOT / "results" / "shards" / "shard_16_s3.json",
    ROOT / "results" / "shards" / "shard_10_s5.json",
]
PREV = ROOT / "results" / "results_qaoa_budget_p34_800.json"


def _result(n: int, repeat: int, exact: int, ratios: list[float]) -> dict:
    return {
        "n": n,
        "repeat": repeat,
        "exact_cut": exact,
        "sa": {"best_cut": exact},
        "sa_found_exact": True,
        "qaoa": [
            {
                "p": p,
                "expected_cut": ratio * exact,
                "approx_ratio": ratio,
                "hit_maxiter_any": False,
                "warm_start_used": False,
            }
            for p, ratio in enumerate(ratios, start=1)
        ],
    }


def test_summarize_counts_and_mean():
    rows = [
        _result(4, 0, 4, [0.8]),
        _result(4, 1, 4, [0.9]),
    ]
    summary = summarize(rows)
    agg = summary["n=4/p=1"]
    assert agg["count"] == 2
    assert agg["mean_ratio"] == pytest.approx(0.85, abs=1e-9)
    assert agg["min_ratio"] == pytest.approx(0.8, abs=1e-9)
    assert agg["max_ratio"] == pytest.approx(0.9, abs=1e-9)


def test_budget_p_only_runs_one_depth(tmp_path):
    out = tmp_path / "p2.json"
    budget_main(
        [
            "--only",
            "4",
            "--repeats",
            "1",
            "--maxiter",
            "20",
            "--p-only",
            "2",
            "--budget-s",
            "300",
            "--out",
            str(out),
            "--date",
            "2026-12-11",
        ]
    )
    data = json.loads(out.read_text())
    assert data["results_complete"] is True
    assert data["budget_exhausted"] is False
    assert len(data["results"]) == 1
    assert [q["p"] for q in data["results"][0]["qaoa"]] == [2]
    assert set(data["summary"]) == {"n=4/p=2"}


def test_budget_complete_small_run(tmp_path):
    out = tmp_path / "complete.json"
    budget_main(
        [
            "--only",
            "4",
            "--repeats",
            "1",
            "--maxiter",
            "20",
            "--budget-s",
            "300",
            "--out",
            str(out),
            "--date",
            "2026-12-11",
        ]
    )
    data = json.loads(out.read_text())
    assert data["results_complete"] is True
    assert data["budget_exhausted"] is False
    assert len(data["results"]) == 1
    assert [q["p"] for q in data["results"][0]["qaoa"]] == [1, 2, 3, 4]


def test_final_results_contract():
    data = json.loads(FINAL.read_text())
    assert data["results_complete"] is True
    assert data["budget_exhausted"] is False
    assert data["budget_s"] == 900
    assert len(data["results"]) == 20
    assert sum(1 for r in data["results"] if r["n"] == 10) == 5
    assert all(r["sa_found_exact"] for r in data["results"])
    assert all(
        [q["p"] for q in r["qaoa"]] == [1, 2, 3, 4]
        for r in data["results"]
    )
    assert not any(q["beats_sa"] for r in data["results"] for q in r["qaoa"])
    for key, agg in data["summary"].items():
        n, p = key.split("/")
        assert agg["count"] in (3, 5)
        assert int(p[2:]) in (1, 2, 3, 4)
        assert agg["count"] == (5 if int(n[2:]) == 10 else 3)


def test_merge_shards_is_complete(tmp_path):
    out = tmp_path / "merged.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "merge_qaoa_loop.py"),
            *[str(p) for p in SHARDS],
            "--out",
            str(out),
            "--prev-file",
            str(PREV),
        ],
        check=True,
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    data = json.loads(out.read_text())
    assert data["results_complete"] is True
    assert data["budget_s"] == 900
    assert len(data["results"]) == 20
    assert sum(1 for r in data["results"] if r["n"] == 10) == 5


def test_playground_smoke():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "playground.py"), "--n", "4", "--maxiter", "20"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert "p=1" in proc.stdout
    assert "p=2" in proc.stdout
    assert "Honest note" in proc.stdout
    assert "no hardware" in proc.stdout