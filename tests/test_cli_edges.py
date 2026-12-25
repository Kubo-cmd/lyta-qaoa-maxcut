"""CLI, entry-point, and error-path tests for the study runner.

These tests exercise the surfaces that are normally driven from the shell but
are otherwise untested: ``python -m``, the CLI subcommands, budget exhaustion,
missing/--prev bookkeeping, and the study-only helpers.
"""

from __future__ import annotations

import json
import runpy
import sys
import warnings

import pytest

from lyta_qaoa_maxcut import cli, core, study
from lyta_qaoa_maxcut.study import budget_main, summarize

K4_EDGES = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]


def test_cli_self_check_in_process(capsys):
    assert cli.main(["self-check"]) == 0
    assert "self-check ok" in capsys.readouterr().out


def test_dunder_main_entry(monkeypatch):
    monkeypatch.setattr(cli, "main", lambda argv=None: 0)
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("lyta_qaoa_maxcut.__main__", run_name="__main__")
    assert exc.value.code == 0


def test_cli_budget_smoke(tmp_path):
    out = tmp_path / "cli.json"
    rc = cli.main(
        [
            "budget",
            "--only",
            "4",
            "--p-only",
            "1",
            "--repeats",
            "1",
            "--maxiter",
            "20",
            "--budget-s",
            "300",
            "--out",
            str(out),
            "--date",
            "2026-12-12",
        ]
    )
    assert rc == 0
    data = json.loads(out.read_text())
    assert data["results_complete"] is True
    assert [q["p"] for q in data["results"][0]["qaoa"]] == [1]


def test_cli_budget_exhausted_writes_partial(tmp_path):
    out = tmp_path / "partial.json"
    rc = cli.main(
        [
            "budget",
            "--only",
            "4",
            "--p-only",
            "1",
            "--repeats",
            "1",
            "--maxiter",
            "20",
            "--budget-s",
            "10",
            "--out",
            str(out),
            "--date",
            "2026-12-12",
        ]
    )
    assert rc == 0
    data = json.loads(out.read_text())
    assert data["budget_exhausted"] is True
    assert data["results_complete"] is False
    assert data["results"][0]["qaoa"] == []
    assert data["results"][0]["budget_exhausted_before_p"] == 1


def test_cli_module_dunder(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["lyta-qaoa-maxcut", "self-check"])
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=".*found in sys.modules.*", category=RuntimeWarning
        )
        with pytest.raises(SystemExit) as exc:
            runpy.run_module("lyta_qaoa_maxcut.cli", run_name="__main__")
    assert exc.value.code == 0


def test_cli_unknown_command_returns_two(monkeypatch):
    class Args:
        command = "bogus"

    monkeypatch.setattr(
        cli.argparse.ArgumentParser, "parse_args", lambda self, argv=None: Args()
    )
    assert cli.main([]) == 2


def test_cli_crossover_delegates(monkeypatch):
    seen = []

    def fake(argv=None):
        seen.append(argv)
        return 0

    monkeypatch.setattr(cli, "crossover_main", fake)
    assert cli.main(["crossover"]) == 0
    assert seen == [[]]


def test_budget_no_results_exits(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "self_check", lambda: None)
    out = tmp_path / "none.json"
    with pytest.raises(SystemExit) as exc:
        budget_main(
            [
                "--only",
                "4",
                "--repeats",
                "0",
                "--maxiter",
                "20",
                "--budget-s",
                "300",
                "--out",
                str(out),
            ]
        )
    assert "no results" in str(exc.value.code)


def test_budget_stops_repeats_on_low_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "self_check", lambda: None)
    out = tmp_path / "low.json"
    budget_main(
        [
            "--only",
            "4",
            "--p-only",
            "1",
            "--repeats",
            "2",
            "--maxiter",
            "20",
            "--budget-s",
            "100",
            "--out",
            str(out),
        ]
    )
    data = json.loads(out.read_text())
    assert len(data["results"]) == 1
    assert data["budget_exhausted"] is True


def test_budget_prev_missing_and_present(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "self_check", lambda: None)
    missing = tmp_path / "nope.json"
    out_missing = tmp_path / "missing.json"
    budget_main(
        [
            "--only",
            "4",
            "--p-only",
            "1",
            "--repeats",
            "1",
            "--maxiter",
            "20",
            "--budget-s",
            "300",
            "--out",
            str(out_missing),
            "--prev",
            str(missing),
        ]
    )
    data = json.loads(out_missing.read_text())
    assert data["prev_file"] == str(missing)
    assert "prev_mean_ratio" not in data["summary"]["n=4/p=1"]

    prev = tmp_path / "prev.json"
    prev.write_text(
        json.dumps({"results": [{"n": 4, "qaoa": [{"p": 1, "approx_ratio": 0.5}]}]})
    )
    out_with = tmp_path / "with.json"
    budget_main(
        [
            "--only",
            "4",
            "--p-only",
            "1",
            "--repeats",
            "1",
            "--maxiter",
            "20",
            "--budget-s",
            "300",
            "--out",
            str(out_with),
            "--prev",
            str(prev),
        ]
    )
    data2 = json.loads(out_with.read_text())
    assert data2["summary"]["n=4/p=1"]["prev_mean_ratio"] == pytest.approx(0.5)
    assert "delta_vs_prev" in data2["summary"]["n=4/p=1"]


def test_summarize_budget_exhausted_flag():
    rows = [
        {
            "n": 4,
            "exact_cut": 4,
            "sa_found_exact": True,
            "sa": {"best_cut": 4},
            "budget_exhausted_before_p": 2,
            "qaoa": [
                {
                    "p": 1,
                    "approx_ratio": 0.9,
                    "expected_cut": 3.6,
                    "seconds": 0.1,
                    "hit_maxiter_any": False,
                    "warm_start_used": False,
                }
            ],
        }
    ]
    agg = summarize(rows)["n=4/p=1"]
    assert agg["budget_exhausted_before_p"] == 2


def test_quality_row_monkeypatched(monkeypatch):
    monkeypatch.setattr(study, "exact_maxcut", lambda n, edges: 4)
    monkeypatch.setattr(
        study, "tuned_sa", lambda n, edges, seed: {"best_cut": 3, "seconds": 0.1}
    )

    def fake_opt(n, edges, p, seed, starts, maxiter, **kwargs):
        return {
            "p": p,
            "gammas": [0.1] * p,
            "betas": [0.2] * p,
            "expected_cut": 3.5,
            "evals": 1,
            "starts": starts,
            "maxiter": maxiter,
            "seconds": 0.1,
        }

    monkeypatch.setattr(study, "optimize_qaoa_depth", fake_opt)
    monkeypatch.setattr(
        study,
        "pauli_expected_cut",
        lambda n, edges, gammas, betas, method, bond=None: (3.49, 0.2),
    )
    row = study.quality_row(4)
    assert row["exact_cut"] == 4
    assert row["sa_found_exact"] is False
    assert len(row["qaoa"]) == 2
    first = row["qaoa"][0]
    assert first["p"] == 1
    assert first["approx_ratio"] == pytest.approx(3.5 / 4)
    assert first["beats_sa_expected_cut"] is True
    assert first["mps_minus_sv"] == pytest.approx(-0.01)


def test_timing_probe_methods_and_abort(monkeypatch):
    monkeypatch.setattr(study, "TIMING_N", [4, 20, 24])
    monkeypatch.setattr(study, "SV_CAP", 16)
    monkeypatch.setattr(study, "three_regular", lambda n, seed: [(0, 1)])

    calls = []

    def fake_pauli(n, edges, gammas, betas, method, bond=None):
        calls.append((n, method, bond))
        return 3.0, 0.01

    monkeypatch.setattr(study, "pauli_expected_cut", fake_pauli)
    rows = study.timing_probe()
    assert len(rows) == 9
    assert (4, "statevector", None) in calls
    assert (20, "matrix_product_state", 64) in calls

    monkeypatch.setattr(
        study, "pauli_expected_cut", lambda *args, **kwargs: (3.0, 999.0)
    )
    rows2 = study.timing_probe()
    assert len(rows2) == 3
    assert rows2[0]["n"] == 4
    assert rows2[1]["skipped"] == "previous eval exceeded abort"
    assert rows2[2]["n"] == 24


def test_crossover_main_monkeypatched(monkeypatch, tmp_path):
    monkeypatch.setattr(study, "self_check", lambda: None)
    monkeypatch.setattr(
        study,
        "quality_row",
        lambda n: {
            "n": n,
            "qaoa": [{"beats_sa_expected_cut": True}],
            "sa_found_exact": True,
        },
    )
    monkeypatch.setattr(
        study,
        "timing_probe",
        lambda: [{"n": 4, "method": "statevector", "expected_cut": 3.0}],
    )
    monkeypatch.chdir(tmp_path)
    assert study.crossover_main() == 0
    data = json.loads((tmp_path / "results_qaoa_crossover.json").read_text())
    assert data["advantage_claim"] is True
    assert data["sa_found_exact_on_every_quality_instance"] is True
    assert data["quality"][0]["qaoa"][0]["beats_sa_expected_cut"] is True
    assert data["timing"] == [{"n": 4, "method": "statevector", "expected_cut": 3.0}]


def test_study_self_check_failure_exits(monkeypatch):
    monkeypatch.setattr(
        study, "optimize_qaoa_depth", lambda *args, **kwargs: {"expected_cut": 999.0}
    )
    with pytest.raises(SystemExit) as exc:
        study.self_check()
    assert exc.value.code == 2


def test_optimize_qaoa_original_path(monkeypatch):
    monkeypatch.setattr(core, "QAOA_MAXITER", 10)
    monkeypatch.setattr(core, "QAOA_STARTS", {1: 1})
    q = core.optimize_qaoa(4, K4_EDGES, 1, 123)
    assert q["p"] == 1
    assert len(q["gammas"]) == 1
    assert q["expected_cut"] <= 4


def test_optimize_qaoa_original_no_starts(monkeypatch):
    monkeypatch.setattr(core, "QAOA_MAXITER", 10)
    monkeypatch.setattr(core, "QAOA_STARTS", {1: 0})
    with pytest.raises(RuntimeError, match="QAOA optimizer produced no start"):
        core.optimize_qaoa(4, K4_EDGES, 1, 123)


def test_core_self_check_failure_exits(monkeypatch):
    monkeypatch.setattr(
        core,
        "optimize_qaoa_depth",
        lambda *args, **kwargs: {
            "expected_cut": 999.0,
            "evals": 0,
            "hit_maxiter_any": False,
        },
    )
    with pytest.raises(SystemExit) as exc:
        core.self_check()
    assert exc.value.code == 2


def test_optimize_qaoa_depth_no_starts():
    with pytest.raises(RuntimeError, match="no start produced"):
        core.optimize_qaoa_depth(4, K4_EDGES, 1, 123, 0, 20)


def test_study_module_dunder(monkeypatch, tmp_path):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "study",
            "--only",
            "4",
            "--p-only",
            "1",
            "--repeats",
            "1",
            "--maxiter",
            "5",
            "--budget-s",
            "300",
            "--out",
            str(tmp_path / "tiny.json"),
        ],
    )
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=".*found in sys.modules.*", category=RuntimeWarning
        )
        with pytest.raises(SystemExit) as exc:
            runpy.run_module("lyta_qaoa_maxcut.study", run_name="__main__")
    assert exc.value.code == 0
    assert (tmp_path / "tiny.json").exists()


def test_three_regular_runtime_error(monkeypatch):
    class NoShuffle:
        def shuffle(self, stubs):
            return None

    monkeypatch.setattr(core.np.random, "default_rng", lambda seed: NoShuffle())
    with pytest.raises(RuntimeError, match="no simple 3-regular graph"):
        core.three_regular(8, 1)
