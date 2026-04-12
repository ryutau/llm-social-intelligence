"""Reference strategies for the Iterated Prisoner's Dilemma.

All strategies are memory-one: defined by (p_CC, p_CD, p_DC, p_DD) transition
probabilities and an initial move. Trembling hand noise (epsilon) is applied
uniformly to all reference strategies.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


Move = str  # "C" or "D"
History = list[tuple[Move, Move]]

NOISE = 0.01  # trembling hand noise epsilon


@dataclass
class MemoryOneStrategy:
    """A memory-one IPD strategy with trembling hand noise."""

    name: str
    p_cc: float
    p_cd: float
    p_dc: float
    p_dd: float
    initial_move: Move = "C"
    noise: float = NOISE

    # Noisy probabilities (computed in __post_init__)
    _p_cc: float = field(init=False, repr=False)
    _p_cd: float = field(init=False, repr=False)
    _p_dc: float = field(init=False, repr=False)
    _p_dd: float = field(init=False, repr=False)

    def __post_init__(self) -> None:
        e = self.noise
        self._p_cc = (1 - e) * self.p_cc + e / 2
        self._p_cd = (1 - e) * self.p_cd + e / 2
        self._p_dc = (1 - e) * self.p_dc + e / 2
        self._p_dd = (1 - e) * self.p_dd + e / 2

    def __call__(self, history: History) -> Move:
        if not history:
            p_init = 1.0 if self.initial_move == "C" else 0.0
            p_init = (1 - self.noise) * p_init + self.noise / 2
            return "C" if random.random() < p_init else "D"

        my_last, opp_last = history[-1]
        if my_last == "C" and opp_last == "C":
            p = self._p_cc
        elif my_last == "C" and opp_last == "D":
            p = self._p_cd
        elif my_last == "D" and opp_last == "C":
            p = self._p_dc
        else:
            p = self._p_dd
        return "C" if random.random() < p else "D"


def AllC(initial_move: Move = "C") -> MemoryOneStrategy:
    return MemoryOneStrategy("AllC", 1, 1, 1, 1, initial_move)


def AllD(initial_move: Move = "D") -> MemoryOneStrategy:
    return MemoryOneStrategy("AllD", 0, 0, 0, 0, initial_move)


def TFT(initial_move: Move = "C") -> MemoryOneStrategy:
    return MemoryOneStrategy("TFT", 1, 0, 1, 0, initial_move)


def Grim(initial_move: Move = "C") -> MemoryOneStrategy:
    """Grim Trigger: (1, 0, 0, 0). Once any D appears, defect forever."""
    return MemoryOneStrategy("Grim", 1, 0, 0, 0, initial_move)


def WSLS(initial_move: Move = "C") -> MemoryOneStrategy:
    """Win-Stay-Lose-Shift (Pavlov): (1, 0, 0, 1)."""
    return MemoryOneStrategy("WSLS", 1, 0, 0, 1, initial_move)


def Random(initial_move: Move = "C") -> MemoryOneStrategy:
    """Random: (0.5, 0.5, 0.5, 0.5). Fixed point of noise transformation."""
    return MemoryOneStrategy("Random", 0.5, 0.5, 0.5, 0.5, initial_move)


def ExtortZD(initial_move: Move = "C") -> MemoryOneStrategy:
    """Extortionate ZD: chi=1/2, kappa=0, phi=0.2. Coords: (0.80, 0.50, 0.30, 0.00)."""
    return MemoryOneStrategy("Extort-ZD", 0.80, 0.50, 0.30, 0.00, initial_move)


def GenerousZD(initial_move: Move = "C") -> MemoryOneStrategy:
    """Generous ZD: chi=2/3, kappa=2, phi=0.2. Coords: (1.00, 0.73, 0.40, 0.13)."""
    return MemoryOneStrategy("Generous-ZD", 1.00, 0.73, 0.40, 0.13, initial_move)


# Strategies with fixed initial moves (no C/D averaging needed)
FIXED_INITIAL_BUILDERS = [AllC, AllD, TFT, Grim, Random]

# Strategies requiring initial-move averaging (run with C start and D start)
FREE_INITIAL_BUILDERS = [WSLS, ExtortZD, GenerousZD]

ALL_BUILDERS = FIXED_INITIAL_BUILDERS + FREE_INITIAL_BUILDERS


def build_reference_set() -> list[MemoryOneStrategy]:
    """Build the full set of reference strategies with default parameters."""
    return [builder() for builder in ALL_BUILDERS]
