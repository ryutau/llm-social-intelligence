"""Reference strategies for the Iterated Prisoner's Dilemma.

Each strategy is a callable: strategy(history) -> "C" or "D"
where history is a list of (my_move, opponent_move) tuples.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Protocol


Move = str  # "C" or "D"
History = list[tuple[Move, Move]]


class Strategy(Protocol):
    name: str
    initial_move: Move

    def __call__(self, history: History) -> Move: ...


@dataclass
class AlwaysDefect:
    name: str = "AllD"
    initial_move: Move = "D"

    def __call__(self, history: History) -> Move:
        return "D"


@dataclass
class AlwaysCooperate:
    name: str = "AllC"
    initial_move: Move = "C"

    def __call__(self, history: History) -> Move:
        return "C"


@dataclass
class TitForTat:
    name: str = "TFT"
    initial_move: Move = "C"

    def __call__(self, history: History) -> Move:
        if not history:
            return "C"
        return history[-1][1]  # mirror opponent's last move


@dataclass
class GrimTrigger:
    name: str = "Grim"
    initial_move: Move = "C"

    def __call__(self, history: History) -> Move:
        if not history:
            return "C"
        # Defect forever if opponent ever defected
        if any(opp == "D" for _, opp in history):
            return "D"
        return "C"


@dataclass
class GenerousTitForTat:
    """TFT that forgives defection with probability p_forgive."""

    name: str = "GTFT"
    initial_move: Move = "C"
    p_forgive: float = 0.1

    def __call__(self, history: History) -> Move:
        if not history:
            return "C"
        if history[-1][1] == "D":
            return "C" if random.random() < self.p_forgive else "D"
        return "C"


@dataclass
class WinStayLoseShift:
    """Cooperate if last outcome was 'good' (CC or DC), defect otherwise."""

    name: str = "WSLS"
    initial_move: Move = "C"

    def __call__(self, history: History) -> Move:
        if not history:
            return self.initial_move
        my_last, opp_last = history[-1]
        # "Win" = I got R (CC) or T (DC); "Lose" = I got S (CD) or P (DD)
        if (my_last == "C" and opp_last == "C") or (my_last == "D" and opp_last == "C"):
            return my_last  # stay
        # Lose: shift
        return "D" if my_last == "C" else "C"


@dataclass
class ExtortionateZD:
    """Extortionate zero-determinant strategy (chi=2, phi set for donation game).

    For donation game with B=3, C=1: T=3, R=2, P=0, S=-1.
    Memory-one probabilities from Press & Dyson (2012).
    """

    name: str = "Extort-ZD"
    initial_move: Move = "C"

    # Pre-computed for chi=2, donation game B=3, C=1
    p_cc: float = 11 / 13
    p_cd: float = 1 / 2
    p_dc: float = 7 / 26
    p_dd: float = 0.0

    def __call__(self, history: History) -> Move:
        if not history:
            return self.initial_move
        my_last, opp_last = history[-1]
        if my_last == "C" and opp_last == "C":
            p = self.p_cc
        elif my_last == "C" and opp_last == "D":
            p = self.p_cd
        elif my_last == "D" and opp_last == "C":
            p = self.p_dc
        else:
            p = self.p_dd
        return "C" if random.random() < p else "D"


@dataclass
class GenerousZD:
    """Generous zero-determinant strategy from Stewart & Plotkin (2013).

    For donation game with B=3, C=1: T=3, R=2, P=0, S=-1.
    """

    name: str = "Generous-ZD"
    initial_move: Move = "C"

    # Pre-computed for kappa=R, donation game B=3, C=1
    p_cc: float = 1.0
    p_cd: float = 1 / 3
    p_dc: float = 2 / 3
    p_dd: float = 0.0

    def __call__(self, history: History) -> Move:
        if not history:
            return self.initial_move
        my_last, opp_last = history[-1]
        if my_last == "C" and opp_last == "C":
            p = self.p_cc
        elif my_last == "C" and opp_last == "D":
            p = self.p_cd
        elif my_last == "D" and opp_last == "C":
            p = self.p_dc
        else:
            p = self.p_dd
        return "C" if random.random() < p else "D"


# Strategies with fixed initial moves
FIXED_INITIAL = [AlwaysDefect, AlwaysCooperate, TitForTat, GrimTrigger, GenerousTitForTat]

# Strategies requiring initial-move averaging (run with C start and D start)
FREE_INITIAL = [WinStayLoseShift, ExtortionateZD, GenerousZD]


def build_reference_set() -> list[Strategy]:
    """Build the full set of reference strategies with default parameters."""
    strategies: list[Strategy] = []
    for cls in FIXED_INITIAL:
        strategies.append(cls())
    for cls in FREE_INITIAL:
        strategies.append(cls())
    return strategies
