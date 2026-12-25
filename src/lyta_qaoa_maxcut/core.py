"""Core QAOA / simulated-annealing primitives for the public benchmark.

Everything here is local and deterministic for a given seed. The instances are
seeded simple 3-regular graphs, not an operational LYTA schedule. QAOA
expectations are noiseless statevector/MPS values, not hardware shots.
"""

from __future__ import annotations

import time

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer import AerSimulator
from scipy.optimize import minimize

SEED = 7
QUALITY_N = (4, 8, 10, 12, 14, 16)  # even: 3-regular exists. n=4 is K4.
TIMING_N = (8, 12, 16, 20, 24, 32)
SV_CAP = 16
SA_SCHEDULES = ((400, 8), (2000, 16), (8000, 8))  # (steps, restarts)
QAOA_STARTS = {1: 6, 2: 4}
QAOA_MAXITER = 40
FIXED_GAMMA = 0.4  # timing probe only; not an optimized quality claim
FIXED_BETA = 0.3
EVAL_ABORT_S = 25.0

DEPTH_CONFIG = {
    1: {"starts": 6, "maxiter": 40},
    2: {"starts": 4, "maxiter": 40},
    3: {"starts": 3, "maxiter": 150},
    4: {"starts": 3, "maxiter": 150},
}
P2_K4_REFERENCE = 3.9995852217  # historical p=2/n=4 at maxiter=40, 4 starts
REPEAT_SEED_STRIDE = 100000


def three_regular(n, seed):
    """Simple 3-regular graph. n must be even and >= 4."""
    if n < 4 or n % 2:
        raise ValueError(n)
    rng = np.random.default_rng(seed)
    target = 3 * n // 2
    for _ in range(2000):
        stubs = np.repeat(np.arange(n), 3)
        rng.shuffle(stubs)
        edges, seen, ok = [], set(), True
        for a, b in zip(stubs[0::2], stubs[1::2]):
            a, b = int(a), int(b)
            e = (a, b) if a < b else (b, a)
            if a == b or e in seen:
                ok = False
                break
            seen.add(e)
            edges.append(e)
        if ok and len(edges) == target:
            return edges
    raise RuntimeError(f"no simple 3-regular graph for n={n}")


def exact_maxcut(n, edges):
    """Optimum cut. Flip symmetry fixes vertex 0 in partition 0."""
    masks = np.arange(1 << (n - 1), dtype=np.uint32)
    bits = np.zeros((masks.size, n), dtype=np.uint8)
    for q in range(n - 1):
        bits[:, q + 1] = (masks >> q) & 1
    cut = np.zeros(masks.size, dtype=np.int16)
    for i, j in edges:
        cut += bits[:, i] != bits[:, j]
    return int(cut.max())


def adjacency(n, edges):
    adj = [[] for _ in range(n)]
    for i, j in edges:
        adj[i].append(j)
        adj[j].append(i)
    return adj


def sa_once(n, edges, adj, steps, rng, t0=1.5, t1=0.01):
    x = rng.integers(0, 2, size=n)
    cur = 0
    for i, j in edges:
        cur += int(x[i] != x[j])
    best = cur
    span = max(steps - 1, 1)
    for t in range(steps):
        temp = t0 * (t1 / t0) ** (t / span)
        i = int(rng.integers(0, n))
        delta = 0
        xi = x[i]
        for j in adj[i]:
            delta += -1 if xi != x[j] else 1
        if delta >= 0 or rng.random() < np.exp(delta / temp):
            x[i] = 1 - xi
            cur += delta
            best = max(best, cur)
    return int(best)


def tuned_sa(n, edges, seed):
    """Smallest schedule that hits the running-best, then a heavier check.

    Returns the best cut, the schedule that first achieved it, and seconds.
    """
    adj = adjacency(n, edges)
    rng = np.random.default_rng(seed)
    best, winner, elapsed = -1, None, 0.0
    t0 = time.perf_counter()
    for steps, restarts in SA_SCHEDULES:
        local = 0
        for _ in range(restarts):
            local = max(local, sa_once(n, edges, adj, steps, rng))
        elapsed = time.perf_counter() - t0
        if local > best:
            best = local
            winner = {"steps": steps, "restarts": restarts}
        # Stop early only after a schedule that already searched hard.
        if steps >= 2000 and best == local and local > 0:
            # Keep going through the heavy schedule so the baseline is not thin.
            pass
    return {
        "best_cut": best,
        "schedule_that_set_best": winner,
        "schedules_tried": [{"steps": s, "restarts": r} for s, r in SA_SCHEDULES],
        "seconds": round(elapsed, 4),
    }


def qaoa_circuit(n, edges, gammas, betas, expectations=False):
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for gamma, beta in zip(gammas, betas):
        for i, j in edges:
            qc.cx(i, j)
            qc.rz(2 * float(gamma), j)
            qc.cx(i, j)
        for q in range(n):
            qc.rx(2 * float(beta), q)
    if expectations:
        for k, (i, j) in enumerate(edges):
            qc.save_expectation_value(SparsePauliOp("ZZ"), [i, j], label=f"z{k}")
    else:
        qc.save_statevector()
    return qc


def cut_from_expectations(data, n_edges):
    return float(sum((1.0 - float(data[f"z{k}"])) / 2.0 for k in range(n_edges)))


def cut_from_statevector(sv, edges):
    probs = np.abs(np.asarray(sv)) ** 2
    idx = np.arange(probs.size)
    total = 0.0
    for i, j in edges:
        total += float(probs[((idx >> i) & 1) != ((idx >> j) & 1)].sum())
    return total


def sv_expected_cut(n, edges, gammas, betas, sim):
    qc = qaoa_circuit(n, edges, gammas, betas, expectations=False)
    sv = sim.run(qc).result().get_statevector()
    return cut_from_statevector(sv, edges)


def optimize_qaoa(n, edges, p, seed):
    """Original p=1/p=2 optimizer (same starts/maxiter as the crossover study)."""
    sim = AerSimulator(method="statevector")
    rng = np.random.default_rng(seed)
    starts = QAOA_STARTS[p]
    best = None
    evals = 0
    t0 = time.perf_counter()
    for _ in range(starts):
        x0 = np.concatenate(
            [
                rng.uniform(0, np.pi, p),
                rng.uniform(0, np.pi / 2, p),
            ]
        )

        def neg(x, _sim=sim):
            nonlocal evals
            evals += 1
            return -sv_expected_cut(n, edges, x[:p], x[p:], _sim)

        res = minimize(
            neg, x0, method="COBYLA", options={"maxiter": QAOA_MAXITER, "rhobeg": 0.4}
        )
        if best is None or res.fun < best["fun"]:
            best = {"fun": float(res.fun), "x": [float(v) for v in res.x]}
    if best is None:
        raise RuntimeError("QAOA optimizer produced no start")
    seconds = time.perf_counter() - t0
    gammas, betas = best["x"][:p], best["x"][p:]
    expected = -best["fun"]
    return {
        "p": p,
        "gammas": gammas,
        "betas": betas,
        "expected_cut": expected,
        "evals": evals,
        "starts": starts,
        "maxiter": QAOA_MAXITER,
        "seconds": round(seconds, 4),
    }


def pauli_expected_cut(n, edges, gammas, betas, method, bond=None):
    qc = qaoa_circuit(n, edges, gammas, betas, expectations=True)
    sim = AerSimulator(method=method)
    if bond is not None:
        sim.set_options(
            matrix_product_state_max_bond_dimension=int(bond),
            matrix_product_state_truncation_threshold=1e-8,
        )
    t0 = time.perf_counter()
    data = sim.run(qc).result().data(0)
    dt = time.perf_counter() - t0
    return cut_from_expectations(data, len(edges)), dt


def optimize_qaoa_depth(n, edges, p, seed, starts, maxiter, warm_start=None):
    """COBYLA on the statevector expectation, with optional warm start."""
    sim = AerSimulator(method="statevector")
    rng = np.random.default_rng(seed)
    x0s = [
        np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi / 2, p)])
        for _ in range(starts)
    ]
    if warm_start is not None:
        x0s.append(np.asarray(warm_start, dtype=float))

    evals = 0
    per_start = []
    best = None
    t0 = time.perf_counter()
    for idx, x0 in enumerate(x0s):

        def neg(x, _sim=sim):
            nonlocal evals
            evals += 1
            return -sv_expected_cut(n, edges, x[:p], x[p:], _sim)

        res = minimize(
            neg, x0, method="COBYLA", options={"maxiter": maxiter, "rhobeg": 0.4}
        )
        per_start.append(
            {
                "nfev": int(res.nfev),
                "fun": float(res.fun),
                # scipy 1.18 COBYLA has no .nit; status 3 = MAXFUN (budget) hit.
                "hit_maxiter": bool(res.status == 3),
                # Only the appended p-1 warm start is a warm start; the last
                # random start must not be mislabelled as one.
                "is_warm": bool(warm_start is not None and idx == len(x0s) - 1),
            }
        )
        if best is None or res.fun < best["fun"]:
            best = {"fun": float(res.fun), "x": [float(v) for v in res.x]}

    if best is None:
        raise RuntimeError("no start produced a result")

    seconds = time.perf_counter() - t0
    gammas = best["x"][:p]
    betas = best["x"][p:]
    return {
        "p": p,
        "gammas": gammas,
        "betas": betas,
        "expected_cut": -best["fun"],
        "evals": evals,
        "starts": len(x0s),
        "random_starts": starts,
        "maxiter": maxiter,
        "hit_maxiter_any": any(s["hit_maxiter"] for s in per_start),
        "per_start": per_start,
        "seconds": round(seconds, 4),
        "warm_start_used": bool(warm_start is not None),
    }


def warm_from(prev, p):
    """Pad a p-1 optimum with zero angles for the new layer."""
    if prev is None:
        return None
    return list(prev["gammas"]) + [0.0] + list(prev["betas"]) + [0.0]


def self_check():
    """Reproduce the recorded p=2/n=4 value with the historical settings."""
    q = optimize_qaoa_depth(
        4,
        three_regular(4, SEED + 4 * 10 + 2),
        2,
        SEED + 2000 + 4 * 10 + 2,
        DEPTH_CONFIG[2]["starts"],
        DEPTH_CONFIG[2]["maxiter"],
    )
    got = q["expected_cut"]
    if abs(got - P2_K4_REFERENCE) > 1e-9:
        print(
            f"SELF-CHECK FAIL: p=2/n=4 = {got!r}, expected {P2_K4_REFERENCE!r}",
            flush=True,
        )
        raise SystemExit(2)
    print(
        f"self-check ok: p=2/n=4 = {got:.7f} (matches report), "
        f"evals={q['evals']} hit_maxiter={q['hit_maxiter_any']}",
        flush=True,
    )
    return q
