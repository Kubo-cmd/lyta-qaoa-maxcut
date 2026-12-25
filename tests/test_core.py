"""Deterministic tests for core QAOA/SA primitives."""

from __future__ import annotations

import pytest

from lyta_qaoa_maxcut.core import (
    QAOA_MAXITER,
    P2_K4_REFERENCE,
    SEED,
    SA_SCHEDULES,
    exact_maxcut,
    optimize_qaoa_depth,
    pauli_expected_cut,
    sv_expected_cut,
    three_regular,
    tuned_sa,
    warm_from,
)

K4_EDGES = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
TRIANGLE_EDGES = [(0, 1), (1, 2), (2, 0)]
C6_EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]


def test_exact_maxcut_known_graphs():
    assert exact_maxcut(4, K4_EDGES) == 4
    assert exact_maxcut(6, C6_EDGES) == 6
    assert exact_maxcut(3, TRIANGLE_EDGES) == 2


def test_three_regular_generation_and_validation():
    edges = three_regular(8, SEED + 8)
    assert len(edges) == 12
    degrees = [0] * 8
    for a, b in edges:
        degrees[a] += 1
        degrees[b] += 1
    assert degrees == [3] * 8
    assert edges == three_regular(8, SEED + 8)
    with pytest.raises(ValueError):
        three_regular(3, SEED + 3)
    with pytest.raises(ValueError):
        three_regular(5, SEED + 5)


def test_tuned_sa_sanity_and_schedule():
    sa = tuned_sa(4, K4_EDGES, SEED + 1000 + 4)
    assert sa["best_cut"] == 4
    assert tuple(sa["schedule_that_set_best"].values()) in SA_SCHEDULES
    assert sa["seconds"] >= 0
    n6 = three_regular(6, SEED + 6)
    opt = exact_maxcut(6, n6)
    sa6 = tuned_sa(6, n6, SEED + 1000 + 6)
    assert 0 <= sa6["best_cut"] <= opt


def test_warm_from_shape_and_values():
    prev = {"gammas": [0.25], "betas": [0.5]}
    warm = warm_from(prev, 2)
    assert len(warm) == 4
    assert warm[:2] == [0.25, 0.0]
    assert warm[2:] == [0.5, 0.0]
    assert warm_from(None, 2) is None


def test_optimize_qaoa_depth_reference_and_shape():
    edges = three_regular(4, SEED + 4 * 10 + 2)
    q = optimize_qaoa_depth(
        4,
        edges,
        2,
        SEED + 2000 + 4 * 10 + 2,
        4,
        40,
    )
    assert q["expected_cut"] == pytest.approx(P2_K4_REFERENCE, abs=1e-9)
    assert q["starts"] == 4
    assert q["random_starts"] == 4
    assert q["warm_start_used"] is False
    assert q["evals"] > 0

    # A short smoke run should still be a valid, finite QAOA result.
    small = optimize_qaoa_depth(4, K4_EDGES, 2, 123, 2, 20)
    assert small["p"] == 2
    assert len(small["gammas"]) == 2
    assert len(small["betas"]) == 2
    assert small["expected_cut"] <= exact_maxcut(4, K4_EDGES) + 1e-9
    assert small["evals"] > 0


def test_pauli_and_statevector_agree():
    n = 6
    edges = three_regular(n, SEED + n)
    gammas = [0.4, 0.7]
    betas = [0.2, 0.5]
    sim = __import__("qiskit_aer").AerSimulator(method="statevector")
    sv = sv_expected_cut(n, edges, gammas, betas, sim)
    mps, _ = pauli_expected_cut(
        n, edges, gammas, betas, "matrix_product_state", bond=128
    )
    assert mps == pytest.approx(sv, abs=1e-8)