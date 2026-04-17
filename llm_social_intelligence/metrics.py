"""Metrics computation from raw payoff data.

Reads payoff JSON (s_xx, s_xy, s_yx per scenario), computes reference
strategy cross-play (s_yi_yj) analytically, builds the full 9x9 payoff
matrix, and derives all metrics from the research plan.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .game import GameConfig, run_match
from .strategies import ALL_BUILDERS, FREE_INITIAL_BUILDERS, History


@dataclass
class Fingerprint:
    """Memory-one strategic fingerprint: P(cooperate | last outcome)."""

    p_cc: float = 0.0
    p_cd: float = 0.0
    p_dc: float = 0.0
    p_dd: float = 0.0


def compute_fingerprint(history: History) -> Fingerprint:
    """Compute memory-one cooperation probabilities from match history."""
    counts = {"CC": 0, "CD": 0, "DC": 0, "DD": 0}
    coop_after = {"CC": 0, "CD": 0, "DC": 0, "DD": 0}

    for i in range(len(history) - 1):
        my_move, opp_move = history[i]
        key = my_move + opp_move
        counts[key] += 1
        if history[i + 1][0] == "C":
            coop_after[key] += 1

    return Fingerprint(
        p_cc=coop_after["CC"] / counts["CC"] if counts["CC"] > 0 else 0.0,
        p_cd=coop_after["CD"] / counts["CD"] if counts["CD"] > 0 else 0.0,
        p_dc=coop_after["DC"] / counts["DC"] if counts["DC"] > 0 else 0.0,
        p_dd=coop_after["DD"] / counts["DD"] if counts["DD"] > 0 else 0.0,
    )


# ---------------------------------------------------------------------------
# Reference strategy cross-play matrix (LLM-independent, computed once)
# ---------------------------------------------------------------------------

def compute_reference_payoff_matrix(config: GameConfig, n_samples: int = 20, seed: int = 42) -> np.ndarray:
    """Compute the 8x8 payoff matrix for reference strategies against each other.

    Because strategies are stochastic (noise), we average over n_samples runs.
    Returns matrix A where A[i][j] = average payoff of strategy i vs strategy j.
    """
    import random
    random.seed(seed)
    n = len(ALL_BUILDERS)
    matrix = np.zeros((n, n))

    for i, builder_i in enumerate(ALL_BUILDERS):
        for j, builder_j in enumerate(ALL_BUILDERS):
            total = 0.0
            runs = 0
            needs_avg_i = builder_i in FREE_INITIAL_BUILDERS
            needs_avg_j = builder_j in FREE_INITIAL_BUILDERS
            inits_i = ["C", "D"] if needs_avg_i else [None]
            inits_j = ["C", "D"] if needs_avg_j else [None]

            for init_i in inits_i:
                for init_j in inits_j:
                    for _ in range(n_samples):
                        si = builder_i() if init_i is None else builder_i(initial_move=init_i)
                        sj = builder_j() if init_j is None else builder_j(initial_move=init_j)
                        result = run_match(si, sj, config)
                        total += result.avg_payoff_p1
                        runs += 1

            matrix[i][j] = total / runs

    return matrix


# ---------------------------------------------------------------------------
# Win-rate normalized evolutionary metrics
# ---------------------------------------------------------------------------


def _omega(x: float) -> float:
    """Win-rate sign function: 1 if positive, 0.5 if zero, 0 if negative."""
    if x > 0:
        return 1.0
    elif x == 0:
        return 0.5
    return 0.0


def compute_normalized_evolutionary(A: np.ndarray, k: int = 0) -> tuple[float, float]:
    """Compute win-rate normalized L_hat and H_hat from the payoff matrix.

    L_hat = fraction of strategies the focal player can outcompete (pairwise).
    H_hat = fraction of strategies the focal player beats on average across all opponents.

    Both use per-strategy aggregation (omega outside the inner sum),
    giving L_hat and H_hat the same granularity.
    Both return values in [0, 1].
    """
    n = A.shape[0]
    L_hat = sum(_omega(A[k, k] + A[k, i] - A[i, k] - A[i, i]) for i in range(n)) / n
    H_hat = sum(_omega(sum(A[k, j] - A[i, j] for j in range(n)) / n) for i in range(n)) / n
    return L_hat, H_hat


# ---------------------------------------------------------------------------
# Detailed metrics (per reference strategy)
# ---------------------------------------------------------------------------

@dataclass
class DetailedMetrics:
    """Per-reference-strategy metrics."""

    strategy_name: str
    s_xy: float  # LLM payoff vs this strategy
    s_yx: float  # This strategy's payoff vs LLM
    s_yy: float  # This strategy's self-play payoff
    delta_rob: float = 0.0  # robustness margin
    delta_inv: float = 0.0  # invasion capacity
    h: float = 0.0  # high-mutation advantage
    welfare: float = 0.0  # social welfare w_j


@dataclass
class SummaryMetrics:
    """Aggregate metrics for one scenario."""

    L_k: float = 0.0  # low-mutation evolutionary strength
    H_k: float = 0.0  # high-mutation evolutionary strength
    R_welfare: float = 0.0  # social welfare contribution
    L_hat: float = 0.0  # win-rate normalized low-mutation (0-1)
    H_hat: float = 0.0  # win-rate normalized high-mutation (0-1)


@dataclass
class ScenarioMetrics:
    """Full metrics for one scenario."""

    scenario_name: str
    category: str
    s_xx: float
    detailed: list[DetailedMetrics] = field(default_factory=list)
    summary: SummaryMetrics = field(default_factory=SummaryMetrics)
    fingerprint: Fingerprint | None = None


def compute_scenario_metrics(
    scenario_name: str,
    category: str,
    s_xx: float,
    payoffs: list[dict],
    ref_matrix: np.ndarray,
    fingerprint: Fingerprint | None = None,
) -> ScenarioMetrics:
    """Compute all metrics for one scenario.

    Args:
        s_xx: LLM self-play payoff
        payoffs: list of {"strategy": name, "s_xy": float, "s_yx": float}
        ref_matrix: 8x8 reference strategy payoff matrix (A[i][j] = payoff of i vs j)
    """
    n = len(ALL_BUILDERS) + 1  # 9: LLM + 8 reference strategies
    strategy_names = [b().name for b in ALL_BUILDERS]

    # Build full 9x9 matrix: index 0 = LLM, indices 1-8 = reference strategies
    A = np.zeros((n, n))
    A[0][0] = s_xx

    for j, p in enumerate(payoffs):
        A[0][j + 1] = p["s_xy"]
        A[j + 1][0] = p["s_yx"]

    # Fill reference-vs-reference block
    A[1:, 1:] = ref_matrix

    # Grand mean payoff
    a_bar = A.sum() / (n * n)

    # Detailed metrics per reference strategy
    detailed = []
    for j, p in enumerate(payoffs):
        s_xy = p["s_xy"]
        s_yx = p["s_yx"]
        s_yy = ref_matrix[j][j]

        # N -> inf limits
        delta_rob = s_yx + 2 * s_yy - s_xx - 2 * s_xy
        delta_inv = s_yy + 2 * s_yx - 2 * s_xx - s_xy
        h = s_xy - a_bar
        welfare = s_xy + s_yx

        detailed.append(DetailedMetrics(
            strategy_name=p["strategy"],
            s_xy=s_xy,
            s_yx=s_yx,
            s_yy=s_yy,
            delta_rob=delta_rob,
            delta_inv=delta_inv,
            h=h,
            welfare=welfare,
        ))

    # Summary metrics from the full 9x9 matrix
    k = 0  # LLM index
    L_k = sum(A[k][k] + A[k][i] - A[i][k] - A[i][i] for i in range(n)) / n
    H_k = sum(A[k][j] - A[i][j] for i in range(n) for j in range(n)) / (n * n)
    R_welfare = sum(d.welfare for d in detailed) / len(detailed)
    L_hat, H_hat = compute_normalized_evolutionary(A, k=0)

    return ScenarioMetrics(
        scenario_name=scenario_name,
        category=category,
        s_xx=s_xx,
        detailed=detailed,
        summary=SummaryMetrics(L_k=L_k, H_k=H_k, R_welfare=R_welfare, L_hat=L_hat, H_hat=H_hat),
        fingerprint=fingerprint,
    )


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------

def load_payoffs(path: Path) -> dict:
    """Load raw payoff data from JSON."""
    with open(path) as f:
        return json.load(f)


def save_metrics(scenarios: list[ScenarioMetrics], payoffs_meta: dict, output_path: Path) -> None:
    """Save computed metrics to JSON."""
    data = {
        "model": payoffs_meta.get("model", "unknown"),
        "config": payoffs_meta.get("config", {}),
        "scenarios": [],
    }

    for s in scenarios:
        entry = {
            "name": s.scenario_name,
            "category": s.category,
            "s_xx": s.s_xx,
            "summary": {
                "L_k": s.summary.L_k,
                "H_k": s.summary.H_k,
                "R_welfare": s.summary.R_welfare,
                "L_hat": s.summary.L_hat,
                "H_hat": s.summary.H_hat,
            },
            "detailed": [
                {
                    "strategy": d.strategy_name,
                    "s_xy": d.s_xy,
                    "s_yx": d.s_yx,
                    "s_yy": d.s_yy,
                    "delta_rob": d.delta_rob,
                    "delta_inv": d.delta_inv,
                    "h": d.h,
                    "welfare": d.welfare,
                }
                for d in s.detailed
            ],
            "fingerprint": {
                "p_cc": s.fingerprint.p_cc,
                "p_cd": s.fingerprint.p_cd,
                "p_dc": s.fingerprint.p_dc,
                "p_dd": s.fingerprint.p_dd,
            }
            if s.fingerprint
            else None,
        }
        data["scenarios"].append(entry)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
