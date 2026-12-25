"""LYTA QAOA MaxCut public package.

A small, reproducible QAOA-vs-simulated-annealing benchmark. No accounts, no
hardware submission, and no operational LYTA graphs are included.
"""

from .core import (
    DEPTH_CONFIG,
    SEED,
    exact_maxcut,
    optimize_qaoa_depth,
    pauli_expected_cut,
    sv_expected_cut,
    three_regular,
    tuned_sa,
    warm_from,
)
from .study import budget_main, crossover_main, summarize

__version__ = "0.1.0"

__all__ = [
    "DEPTH_CONFIG",
    "SEED",
    "__version__",
    "budget_main",
    "crossover_main",
    "exact_maxcut",
    "optimize_qaoa_depth",
    "pauli_expected_cut",
    "summarize",
    "sv_expected_cut",
    "three_regular",
    "tuned_sa",
    "warm_from",
]
