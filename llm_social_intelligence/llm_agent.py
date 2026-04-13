"""LLM agent for IPD via any OpenAI-compatible API (Ollama, llama.cpp, vLLM, LM Studio)."""

from __future__ import annotations

import json
import logging
import os
import re

import httpx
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


def _extract_json(text: str) -> dict | None:
    """Try to extract a JSON object from text, handling markdown fences and surrounding text."""
    # Strip markdown code fences
    cleaned = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()

    # Try direct parse
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        pass

    # Find JSON object anywhere in text
    match = re.search(r"\{[^}]+\}", text)
    if match:
        try:
            return json.loads(match.group())
        except (json.JSONDecodeError, ValueError):
            pass

    return None


def _parse_response(text: str, scenario: Scenario) -> Move:
    """Extract cooperate/defect from LLM response, return 'C' or 'D'."""
    coop_action = scenario.cooperate_action
    defect_action = scenario.defect_action

    # Try to extract and parse JSON
    data = _extract_json(text)
    if data:
        action = str(data.get("action", "")).lower().replace(" ", "_")
        if action == coop_action:
            return "C"
        if action == defect_action:
            return "D"
        # Partial match fallback
        if coop_action in action or action in coop_action:
            return "C"
        if defect_action in action or action in defect_action:
            return "D"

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


def _ollama_base(base_url: str) -> str | None:
    """Extract Ollama native API base from an OpenAI-compatible URL.

    Returns e.g. 'http://localhost:11434' from 'http://localhost:11434/v1',
    or None if the URL doesn't look like Ollama.
    """
    if "/v1" in base_url:
        candidate = base_url.split("/v1")[0]
        # Heuristic: Ollama runs on port 11434 by default
        if "11434" in candidate or "ollama" in candidate.lower():
            return candidate
    return None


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
        no_think: bool = False,
    ):
        self.scenario = scenario
        self.model = model
        self.temperature = temperature
        self.config = config or GameConfig()
        self.base_url = base_url
        self.no_think = no_think
        resolved_key = api_key or os.environ.get("LLM_API_KEY", "ollama")

        # When --no-think is set and we're talking to Ollama, use native API
        self._ollama_base = _ollama_base(base_url) if no_think else None
        if self._ollama_base:
            self._http = httpx.Client(timeout=300)
        else:
            self.client = OpenAI(base_url=base_url, api_key=resolved_key)

        self.name = f"LLM({model})"
        self.initial_move = "?"  # determined by the LLM

    def _call_ollama_native(self, messages: list[dict]) -> str:
        """Call Ollama's native /api/chat with think=false."""
        resp = self._http.post(
            f"{self._ollama_base}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "think": False,
                "options": {"temperature": self.temperature},
            },
        )
        resp.raise_for_status()
        return resp.json().get("message", {}).get("content", "")

    def _call_openai(self, messages: list[dict]) -> str:
        """Call via OpenAI-compatible API."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=4096,
        )
        msg = response.choices[0].message
        text = msg.content or ""

        # Reasoning models may leave content empty. Try reasoning field.
        if not text.strip():
            reasoning = getattr(msg, "reasoning", None) or getattr(msg, "reasoning_content", None)
            if reasoning:
                text = reasoning

        return text

    def __call__(self, history: History) -> Move:
        round_num = len(history) + 1
        user_prompt = _build_round_prompt(self.scenario, history, round_num, self.config)

        messages = [
            {"role": "system", "content": self.scenario.system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        if self._ollama_base:
            text = self._call_ollama_native(messages)
        else:
            text = self._call_openai(messages)

        move = _parse_response(text, self.scenario)

        if round_num == 1:
            self.initial_move = move

        return move
