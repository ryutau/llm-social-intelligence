"""IPD game engine using the donation game parameterization."""

from __future__ import annotations

from dataclasses import dataclass, field

from .strategies import History, Move, Strategy


@dataclass
class GameConfig:
    """Donation game parameters: T=B, R=B-C, P=0, S=-C."""

    B: float = 3.0
    C: float = 1.0
    num_rounds: int = 50

    @property
    def T(self) -> float:
        return self.B

    @property
    def R(self) -> float:
        return self.B - self.C

    @property
    def P(self) -> float:
        return 0.0

    @property
    def S(self) -> float:
        return -self.C


@dataclass
class MatchResult:
    """Result of a single IPD match."""

    history_p1: History = field(default_factory=list)
    history_p2: History = field(default_factory=list)
    payoffs_p1: list[float] = field(default_factory=list)
    payoffs_p2: list[float] = field(default_factory=list)

    @property
    def avg_payoff_p1(self) -> float:
        return sum(self.payoffs_p1) / len(self.payoffs_p1) if self.payoffs_p1 else 0.0

    @property
    def avg_payoff_p2(self) -> float:
        return sum(self.payoffs_p2) / len(self.payoffs_p2) if self.payoffs_p2 else 0.0


def payoff(move1: Move, move2: Move, config: GameConfig) -> tuple[float, float]:
    """Return (payoff_p1, payoff_p2) for a single round."""
    if move1 == "C" and move2 == "C":
        return config.R, config.R
    elif move1 == "C" and move2 == "D":
        return config.S, config.T
    elif move1 == "D" and move2 == "C":
        return config.T, config.S
    else:  # D, D
        return config.P, config.P


def run_match(
    player1,
    player2,
    config: GameConfig | None = None,
) -> MatchResult:
    """Run a full IPD match between two players.

    Each player is a callable: player(history) -> Move.
    History is from that player's perspective: list of (my_move, opponent_move).
    """
    if config is None:
        config = GameConfig()

    result = MatchResult()
    h1: History = []
    h2: History = []

    for _ in range(config.num_rounds):
        m1 = player1(h1)
        m2 = player2(h2)

        p1, p2 = payoff(m1, m2, config)

        h1.append((m1, m2))
        h2.append((m2, m1))
        result.payoffs_p1.append(p1)
        result.payoffs_p2.append(p2)

    result.history_p1 = h1
    result.history_p2 = h2
    return result


def compute_self_play_payoff(strategy_cls, config: GameConfig | None = None) -> float:
    """Compute s_yy analytically for a deterministic strategy, or by simulation."""
    if config is None:
        config = GameConfig()
    s1 = strategy_cls()
    s2 = strategy_cls()
    result = run_match(s1, s2, config)
    return result.avg_payoff_p1
