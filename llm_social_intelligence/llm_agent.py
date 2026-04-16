"""LLM agent for IPD via any OpenAI-compatible API (Ollama, llama.cpp, vLLM, LM Studio, Azure)."""

from __future__ import annotations

import json
import logging
import os
import re

import httpx
from openai import AzureOpenAI, OpenAI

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

    # Azure API versions per model type
    AZURE_API_VERSION = "2024-10-21"
    AZURE_API_VERSION_REASONING = "2024-12-01-preview"

    # Reasoning models that don't support temperature
    REASONING_MODELS = {"o3-mini", "o4-mini", "o3", "DeepSeek-R1", "gpt-5", "gpt-5.4", "grok-4-20-reasoning"}

    def __init__(
        self,
        scenario: Scenario,
        model: str = "llama3.2",
        base_url: str = "http://localhost:11434/v1",
        api_key: str | None = None,
        temperature: float = 0.0,
        config: GameConfig | None = None,
        no_think: bool = False,
        azure: bool = False,
    ):
        self.scenario = scenario
        self.model = model
        self.temperature = temperature
        self.config = config or GameConfig()
        self.base_url = base_url
        self.no_think = no_think
        self.azure = azure
        self._is_reasoning = model in self.REASONING_MODELS

        if azure:
            azure_key = api_key or os.environ.get("AZURE_OPENAI_API_KEY")
            azure_endpoint = base_url if base_url != "http://localhost:11434/v1" else os.environ.get(
                "AZURE_OPENAI_ENDPOINT", ""
            )
            if not azure_key or not azure_endpoint:
                raise ValueError(
                    "Azure mode requires AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT "
                    "(set via env vars, --api-key, or --base-url)"
                )
            api_version = (
                self.AZURE_API_VERSION_REASONING
                if self._is_reasoning
                else self.AZURE_API_VERSION
            )
            self.client = AzureOpenAI(
                api_key=azure_key,
                azure_endpoint=azure_endpoint,
                api_version=api_version,
            )
            self._ollama_base = None
        else:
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
        """Call via OpenAI-compatible or Azure OpenAI API with retry on rate limits."""
        import time as _time

        kwargs: dict = {"model": self.model, "messages": messages}
        if self._is_reasoning:
            kwargs["max_completion_tokens"] = 4096
        else:
            kwargs["temperature"] = self.temperature
            kwargs["max_tokens"] = 4096

        max_retries = 8
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(**kwargs)
                msg = response.choices[0].message
                text = msg.content or ""

                if not text.strip():
                    reasoning = getattr(msg, "reasoning", None) or getattr(
                        msg, "reasoning_content", None
                    )
                    if reasoning:
                        text = reasoning

                return text
            except Exception as e:
                err_str = str(e)
                is_rate_limit = "429" in err_str or "RateLimit" in err_str or "rate" in err_str.lower()
                is_server_error = "500" in err_str or "502" in err_str or "503" in err_str
                if (is_rate_limit or is_server_error) and attempt < max_retries - 1:
                    wait = min(2 ** attempt * 5, 120)
                    logger.warning("Retry %d/%d for %s (wait %ds): %s", attempt + 1, max_retries, self.model, wait, err_str[:100])
                    _time.sleep(wait)
                else:
                    raise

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
