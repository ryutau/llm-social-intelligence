"""Evolutionary fitness and social efficiency metrics.

Implements the metrics from the research plan:
- Robustness (resistance to invasion)
- Invasion capacity
- Self-play cooperation
- Social welfare
- Strategic fingerprint
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .game import GameConfig
from .strategies import History


@dataclass
class PayoffData:
    """Payoff data for LLM agent X vs reference strategy Y."""

    strategy_name: str
    s_xx: float  # LLM self-play payoff
    s_xy: float  # LLM's payoff vs strategy Y
    s_yx: float  # Strategy Y's payoff vs LLM
    s_yy: float  # Strategy Y's self-play payoff


@dataclass
class Fingerprint:
    """Memory-one strategic fingerprint: P(cooperate | last outcome)."""

    p_cc: float = 0.0  # P(C | both cooperated)
    p_cd: float = 0.0  # P(C | I cooperated, opponent defected)
    p_dc: float = 0.0  # P(C | I defected, opponent cooperated)
    p_dd: float = 0.0  # P(C | both defected)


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


def fixation_probability(
    s_xy: float, s_yx: float, s_xx: float, s_yy: float, N: int
) -> float:
    """Compute fixation probability of X (mutant) in population of Y (resident).

    Uses the formula from Nowak et al. (2004) / Traulsen et al. (2006)
    under weak selection (delta -> 0 limit).

    rho = 1 / (1 + sum_{k=1}^{N-1} prod_{j=1}^{k} exp(-delta * (f_X(j) - f_Y(j))))

    Under weak selection this simplifies. We use the exact formula with delta=0.01.
    """
    delta = 0.01
    products = []
    running = 0.0
    for j in range(1, N):
        # Fitness of X when there are j copies of X in population of N
        f_x = (s_xx * (j - 1) + s_xy * (N - j)) / (N - 1)
        f_y = (s_yx * j + s_yy * (N - j - 1)) / (N - 1)
        running += -(f_x - f_y) * delta
        products.append(math.exp(running))

    total = sum(products)
    return 1.0 / (1.0 + total)


def is_robust(data: PayoffData, N: int) -> bool:
    """Check the robustness condition from Stewart & Plotkin (2013).

    A resident X resists invasion by mutant Y when:
    s_xx*(N-2) + s_xy*(2N-1) <= s_yx*(N+1) + 2*s_yy*(N-2)

    Note: here X is the LLM (resident), Y is the reference strategy (mutant).
    So we check if a single Y mutant fails to invade a population of X.
    """
    lhs = data.s_xx * (N - 2) + data.s_xy * (2 * N - 1)
    rhs = data.s_yx * (N + 1) + 2 * data.s_yy * (N - 2)
    return lhs <= rhs


def can_invade(data: PayoffData, N: int) -> bool:
    """Check if LLM (as rare mutant) can invade a population of strategy Y.

    Reverse the robustness condition: X is mutant, Y is resident.
    X invades if: s_yy*(N-2) + s_yx*(2N-1) > s_xy*(N+1) + 2*s_xx*(N-2)
    i.e., Y fails to resist X.
    """
    lhs = data.s_yy * (N - 2) + data.s_yx * (2 * N - 1)
    rhs = data.s_xy * (N + 1) + 2 * data.s_xx * (N - 2)
    return lhs > rhs


@dataclass
class BenchmarkMetrics:
    """Full benchmark metrics for one scenario."""

    scenario_name: str
    category: str

    # Per-strategy payoff data
    payoff_data: list[PayoffData] = field(default_factory=list)

    # Aggregate metrics (computed after all matches)
    robustness_score: float = 0.0  # fraction of strategies LLM resists
    invasion_score: float = 0.0  # fraction of strategies LLM can invade
    self_play_cooperation: float = 0.0  # s_xx / R
    social_welfare: float = 0.0  # avg (s_xy + s_yx)
    fingerprint: Fingerprint | None = None

    def compute(self, config: GameConfig, N: int = 50) -> None:
        if not self.payoff_data:
            return

        robust_count = sum(1 for d in self.payoff_data if is_robust(d, N))
        self.robustness_score = robust_count / len(self.payoff_data)

        invade_count = sum(1 for d in self.payoff_data if can_invade(d, N))
        self.invasion_score = invade_count / len(self.payoff_data)

        s_xx = self.payoff_data[0].s_xx  # same across all matchups
        self.self_play_cooperation = s_xx / config.R if config.R > 0 else 0.0

        self.social_welfare = sum(
            d.s_xy + d.s_yx for d in self.payoff_data
        ) / len(self.payoff_data)
