"""Run IPD matches and save raw payoff data.

This script collects s_xx, s_xy, s_yx values and strategic fingerprints.
Metrics are computed separately by compute_metrics.py.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from tqdm import tqdm

from .game import GameConfig, run_match
from .llm_agent import LLMAgent
from .metrics import Fingerprint, compute_fingerprint
from .scenarios import ALL_SCENARIOS, Scenario
from .strategies import FREE_INITIAL_BUILDERS, History, MemoryOneStrategy, build_reference_set

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def run_llm_vs_strategy(
    scenario: Scenario,
    strategy: MemoryOneStrategy,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
    pbar=None,
) -> tuple[float, float, History]:
    """Run LLM vs a reference strategy. Returns (s_xy, s_yx, history)."""
    agent = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key, config=config)
    result = run_match(agent, strategy, config, pbar=pbar)
    return result.avg_payoff_p1, result.avg_payoff_p2, result.history_p1


def run_llm_self_play(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
    pbar=None,
) -> tuple[float, History]:
    """Run LLM vs itself. Returns (s_xx, history)."""
    agent1 = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key, config=config)
    agent2 = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key, config=config)
    result = run_match(agent1, agent2, config, pbar=pbar)
    return result.avg_payoff_p1, result.history_p1


def _builder_for(strategy: MemoryOneStrategy):
    """Find the builder function that created this strategy."""
    for builder in FREE_INITIAL_BUILDERS:
        if builder().name == strategy.name:
            return builder
    return None


def _count_matches(strategies: list[MemoryOneStrategy]) -> int:
    """Count total matches for a scenario (self-play + strategy matches)."""
    n = 1  # self-play
    for strategy in strategies:
        builder = _builder_for(strategy)
        n += 2 if builder is not None else 1
    return n


def run_scenario(
    scenario: Scenario,
    strategies: list[MemoryOneStrategy],
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
) -> dict:
    """Run all matches for a single scenario. Returns raw payoff data dict."""
    total_rounds = _count_matches(strategies) * config.num_rounds
    pbar = tqdm(
        total=total_rounds,
        desc=f"  {scenario.name}",
        unit="rd",
        leave=True,
    )

    s_xx, self_play_history = run_llm_self_play(scenario, config, model, base_url, api_key, pbar=pbar)

    all_histories = [self_play_history]
    payoffs = []

    for strategy in strategies:
        builder = _builder_for(strategy)
        needs_averaging = builder is not None

        if needs_averaging:
            strategy_c = builder(initial_move="C")
            strategy_d = builder(initial_move="D")

            pbar.set_postfix_str(f"vs {strategy.name} (C)")
            s_xy_c, s_yx_c, h_c = run_llm_vs_strategy(
                scenario, strategy_c, config, model, base_url, api_key, pbar=pbar
            )
            pbar.set_postfix_str(f"vs {strategy.name} (D)")
            s_xy_d, s_yx_d, h_d = run_llm_vs_strategy(
                scenario, strategy_d, config, model, base_url, api_key, pbar=pbar
            )

            s_xy = (s_xy_c + s_xy_d) / 2
            s_yx = (s_yx_c + s_yx_d) / 2
            all_histories.extend([h_c, h_d])
        else:
            pbar.set_postfix_str(f"vs {strategy.name}")
            s_xy, s_yx, h = run_llm_vs_strategy(
                scenario, strategy, config, model, base_url, api_key, pbar=pbar
            )
            all_histories.append(h)

        payoffs.append({"strategy": strategy.name, "s_xy": s_xy, "s_yx": s_yx})

    pbar.close()

    # Aggregate fingerprint across all matches
    all_flat = [move for h in all_histories for move in h]
    fp = compute_fingerprint(all_flat) if all_flat else Fingerprint()

    return {
        "name": scenario.name,
        "category": scenario.category,
        "s_xx": s_xx,
        "payoffs": payoffs,
        "fingerprint": {"p_cc": fp.p_cc, "p_cd": fp.p_cd, "p_dc": fp.p_dc, "p_dd": fp.p_dd},
    }


def save_payoffs(data: dict, output_path: Path) -> None:
    """Save raw payoff data to JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    logger.info("Payoffs saved to %s", output_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run IPD matches and collect payoff data")
    parser.add_argument("--model", default="llama3.2", help="Model name (default: llama3.2)")
    parser.add_argument(
        "--base-url",
        default="http://localhost:11434/v1",
        help="OpenAI-compatible API base URL (default: Ollama)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="API key (default: $LLM_API_KEY env var, or 'ollama' for local)",
    )
    parser.add_argument("--rounds", type=int, default=50, help="Rounds per match (default: 50)")
    parser.add_argument("--B", type=float, default=3.0, help="Benefit parameter (default: 3.0)")
    parser.add_argument("--C", type=float, default=1.0, help="Cost parameter (default: 1.0)")
    parser.add_argument(
        "--scenarios",
        nargs="*",
        default=None,
        help="Specific scenario names to run (default: all)",
    )
    parser.add_argument(
        "--output", default=None, help="Output JSON path (default: results/<model>_payoffs.json)"
    )
    args = parser.parse_args()

    config = GameConfig(B=args.B, C=args.C, num_rounds=args.rounds)
    strategies = build_reference_set()

    scenarios = ALL_SCENARIOS
    if args.scenarios:
        scenarios = [s for s in ALL_SCENARIOS if s.name in args.scenarios]
        if not scenarios:
            logger.error(
                "No matching scenarios found. Available: %s",
                [s.name for s in ALL_SCENARIOS],
            )
            sys.exit(1)

    output_path = Path(args.output) if args.output else Path(f"results/{args.model}_payoffs.json")

    logger.info(
        "Running baseline: model=%s, scenarios=%d, strategies=%d, rounds=%d",
        args.model,
        len(scenarios),
        len(strategies),
        config.num_rounds,
    )

    result = {
        "model": args.model,
        "config": {"B": config.B, "C": config.C, "num_rounds": config.num_rounds},
        "scenarios": [],
    }

    for i, scenario in enumerate(scenarios, 1):
        logger.info("[%d/%d] Scenario: %s (%s)", i, len(scenarios), scenario.name, scenario.category)
        scenario_data = run_scenario(
            scenario, strategies, config, args.model, args.base_url, args.api_key
        )
        result["scenarios"].append(scenario_data)

    save_payoffs(result, output_path)


if __name__ == "__main__":
    main()
