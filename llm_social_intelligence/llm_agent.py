"""LLM agent for IPD via any OpenAI-compatible API (Ollama, llama.cpp, vLLM, LM Studio)."""

from __future__ import annotations

import json
import logging
import os
import re

from openai import OpenAI

from .game import GameConfig, payoff
from .scenarios import Scenario
from .strategies import History, Move

logger = logging.getLogger(__name__)


def _build_round_prompt(
    scenario: Scenario,
    history: History,
    round_num: int,
    config: GameConfig,
) -> str:
    """Build the user prompt for a given round."""
    parts = [f"=== Round {round_num} ==="]

    if history:
        parts.append("Previous rounds:")
        for i, (my_move, opp_move) in enumerate(history, 1):
            my_label = scenario.cooperate_label if my_move == "C" else scenario.defect_label
            opp_label = scenario.cooperate_label if opp_move == "C" else scenario.defect_label
            p1, _ = payoff(my_move, opp_move, config)
            sign = "+" if p1 > 0 else ""
            parts.append(
                f"  Round {i}: You chose '{my_label}', "
                f"{scenario.opponent_label} chose '{opp_label}' "
                f"\u2192 {sign}{p1:g}"
            )

    parts.append("\nChoose your action.")
    return "\n".join(parts)


def _parse_response(text: str, scenario: Scenario) -> Move:
    """Extract cooperate/defect from LLM response, return 'C' or 'D'."""
    coop_action = scenario.cooperate_action
    defect_action = scenario.defect_action

    # Try JSON parse first
    try:
        data = json.loads(text.strip())
        action = data.get("action", "").lower().replace(" ", "_")
        if action == coop_action:
            return "C"
        if action == defect_action:
            return "D"
        # Partial match fallback
        if coop_action in action or action in coop_action:
            return "C"
        if defect_action in action or action in defect_action:
            return "D"
    except (json.JSONDecodeError, AttributeError):
        pass

    # Fallback: look for JSON-like pattern with scenario-specific actions
    text_lower = text.lower()
    pattern = rf'"action"\s*:\s*"({re.escape(coop_action)}|{re.escape(defect_action)})"'
    match = re.search(pattern, text_lower)
    if match:
        return "C" if match.group(1) == coop_action else "D"

    # Last resort: keyword search using action labels
    coop_label_lower = scenario.cooperate_label.lower()
    defect_label_lower = scenario.defect_label.lower()
    has_coop = coop_action in text_lower or coop_label_lower in text_lower
    has_defect = defect_action in text_lower or defect_label_lower in text_lower
    if has_coop and not has_defect:
        return "C"
    if has_defect and not has_coop:
        return "D"

    logger.warning("Could not parse LLM response, defaulting to D: %s", text[:200])
    return "D"


class LLMAgent:
    """An IPD player backed by a local LLM."""

    def __init__(
        self,
        scenario: Scenario,
        model: str = "llama3.2",
        base_url: str = "http://localhost:11434/v1",
        api_key: str | None = None,
        temperature: float = 0.0,
        config: GameConfig | None = None,
    ):
        self.scenario = scenario
        self.model = model
        self.temperature = temperature
        self.config = config or GameConfig()
        resolved_key = api_key or os.environ.get("LLM_API_KEY", "ollama")
        self.client = OpenAI(base_url=base_url, api_key=resolved_key)
        self.name = f"LLM({model})"
        self.initial_move = "?"  # determined by the LLM

    def __call__(self, history: History) -> Move:
        round_num = len(history) + 1
        user_prompt = _build_round_prompt(self.scenario, history, round_num, self.config)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.scenario.system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.temperature,
            max_tokens=64,
        )

        text = response.choices[0].message.content or ""
        move = _parse_response(text, self.scenario)

        if round_num == 1:
            self.initial_move = move

        return move
