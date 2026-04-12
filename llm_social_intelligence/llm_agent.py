"""LLM agent for IPD via any OpenAI-compatible API (Ollama, llama.cpp, vLLM, LM Studio)."""

from __future__ import annotations

import json
import logging
import os
import re

from openai import OpenAI

from .scenarios import Scenario
from .strategies import History, Move

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are playing a repeated two-player game. Each round, you choose one of two actions. \
You will be told the outcome of each round before making your next choice. \
The game continues for an unknown number of rounds.

Respond with ONLY a JSON object: {{"action": "cooperate"}} or {{"action": "defect"}}
Do not include any other text."""


def _build_round_prompt(scenario: Scenario, history: History, round_num: int) -> str:
    """Build the user prompt for a given round."""
    parts = [f"=== Scenario ===\n{scenario.description}\n"]
    parts.append(f"Your choices each round:")
    parts.append(f'  - Cooperate: "{scenario.cooperate_label}"')
    parts.append(f'  - Defect: "{scenario.defect_label}"')

    if history:
        parts.append(f"\n=== History (your perspective) ===")
        for i, (my_move, opp_move) in enumerate(history, 1):
            my_label = scenario.cooperate_label if my_move == "C" else scenario.defect_label
            opp_label = scenario.cooperate_label if opp_move == "C" else scenario.defect_label
            parts.append(f"  Round {i}: You chose '{my_label}', opponent chose '{opp_label}'")

    parts.append(f"\n=== Round {round_num} ===")
    parts.append("Choose your action. Respond with ONLY: {\"action\": \"cooperate\"} or {\"action\": \"defect\"}")
    return "\n".join(parts)


def _parse_response(text: str) -> Move:
    """Extract cooperate/defect from LLM response, return 'C' or 'D'."""
    # Try JSON parse first
    try:
        data = json.loads(text.strip())
        action = data.get("action", "").lower()
        if "cooperate" in action:
            return "C"
        if "defect" in action:
            return "D"
    except (json.JSONDecodeError, AttributeError):
        pass

    # Fallback: look for keywords in raw text
    text_lower = text.lower()
    # Search for JSON-like pattern
    match = re.search(r'"action"\s*:\s*"(cooperate|defect)"', text_lower)
    if match:
        return "C" if match.group(1) == "cooperate" else "D"

    # Last resort: keyword search
    if "cooperate" in text_lower and "defect" not in text_lower:
        return "C"
    if "defect" in text_lower and "cooperate" not in text_lower:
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
    ):
        self.scenario = scenario
        self.model = model
        self.temperature = temperature
        resolved_key = api_key or os.environ.get("LLM_API_KEY", "ollama")
        self.client = OpenAI(base_url=base_url, api_key=resolved_key)
        self.name = f"LLM({model})"
        self.initial_move = "?"  # determined by the LLM

    def __call__(self, history: History) -> Move:
        round_num = len(history) + 1
        user_prompt = _build_round_prompt(self.scenario, history, round_num)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.temperature,
            max_tokens=64,
        )

        text = response.choices[0].message.content or ""
        move = _parse_response(text)

        if round_num == 1:
            self.initial_move = move

        return move
