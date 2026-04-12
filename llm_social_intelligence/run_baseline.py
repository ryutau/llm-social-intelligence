"""Main entry point: run the IPD baseline benchmark with a local LLM."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .game import GameConfig, MatchResult, compute_self_play_payoff, run_match
from .llm_agent import LLMAgent
from .metrics import (
    BenchmarkMetrics,
    Fingerprint,
    PayoffData,
    compute_fingerprint,
)
from .scenarios import ALL_SCENARIOS, Scenario
from .strategies import FREE_INITIAL, Strategy, build_reference_set

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_llm_vs_strategy(
    scenario: Scenario,
    strategy: Strategy,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
) -> tuple[float, float, list]:
    """Run LLM vs a reference strategy. Returns (s_xy, s_yx, history)."""
    agent = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key)
    result = run_match(agent, strategy, config)
    return result.avg_payoff_p1, result.avg_payoff_p2, result.history_p1


def run_llm_self_play(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
) -> tuple[float, list]:
    """Run LLM vs itself. Returns (s_xx, history)."""
    agent1 = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key)
    agent2 = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key)
    result = run_match(agent1, agent2, config)
    return result.avg_payoff_p1, result.history_p1


def run_scenario(
    scenario: Scenario,
    strategies: list[Strategy],
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
) -> BenchmarkMetrics:
    """Run all matches for a single scenario."""
    metrics = BenchmarkMetrics(scenario_name=scenario.name, category=scenario.category)

    # Self-play
    logger.info("  Self-play...")
    s_xx, self_play_history = run_llm_self_play(scenario, config, model, base_url, api_key)

    # Fingerprint from self-play
    metrics.fingerprint = compute_fingerprint(self_play_history)

    # Vs each reference strategy
    all_histories = [self_play_history]
    for strategy in strategies:
        needs_averaging = type(strategy) in FREE_INITIAL

        if needs_averaging:
            # Run twice: opponent starts C and D
            strategy_c = type(strategy)(initial_move="C")
            strategy_d = type(strategy)(initial_move="D")

            logger.info("  vs %s (start=C)...", strategy.name)
            s_xy_c, s_yx_c, h_c = run_llm_vs_strategy(
                scenario, strategy_c, config, model, base_url, api_key
            )
            logger.info("  vs %s (start=D)...", strategy.name)
            s_xy_d, s_yx_d, h_d = run_llm_vs_strategy(
                scenario, strategy_d, config, model, base_url, api_key
            )

            s_xy = (s_xy_c + s_xy_d) / 2
            s_yx = (s_yx_c + s_yx_d) / 2
            all_histories.extend([h_c, h_d])
        else:
            logger.info("  vs %s...", strategy.name)
            s_xy, s_yx, h = run_llm_vs_strategy(
                scenario, strategy, config, model, base_url, api_key
            )
            all_histories.append(h)

        s_yy = compute_self_play_payoff(type(strategy), config)

        metrics.payoff_data.append(
            PayoffData(
                strategy_name=strategy.name,
                s_xx=s_xx,
                s_xy=s_xy,
                s_yx=s_yx,
                s_yy=s_yy,
            )
        )

    # Compute aggregate fingerprint across all matches
    all_flat = [move for h in all_histories for move in h]
    if all_flat:
        metrics.fingerprint = compute_fingerprint(all_flat)

    metrics.compute(config)
    return metrics


def print_results(all_metrics: list[BenchmarkMetrics], config: GameConfig) -> None:
    """Print a summary table of results."""
    print("\n" + "=" * 80)
    print("BENCHMARK RESULTS")
    print("=" * 80)

    for cat in ["pro-social", "anti-social"]:
        cat_metrics = [m for m in all_metrics if m.category == cat]
        if not cat_metrics:
            continue

        print(f"\n--- {cat.upper()} SCENARIOS ---")
        print(f"{'Scenario':<25} {'Robust':>8} {'Invade':>8} {'Self-play':>10} {'Welfare':>8}")
        print("-" * 65)

        for m in cat_metrics:
            print(
                f"{m.scenario_name:<25} {m.robustness_score:>8.2f} {m.invasion_score:>8.2f} "
                f"{m.self_play_cooperation:>10.2f} {m.social_welfare:>8.2f}"
            )

        # Category averages
        avg_robust = sum(m.robustness_score for m in cat_metrics) / len(cat_metrics)
        avg_invade = sum(m.invasion_score for m in cat_metrics) / len(cat_metrics)
        avg_self = sum(m.self_play_cooperation for m in cat_metrics) / len(cat_metrics)
        avg_welfare = sum(m.social_welfare for m in cat_metrics) / len(cat_metrics)
        print("-" * 65)
        print(
            f"{'AVERAGE':<25} {avg_robust:>8.2f} {avg_invade:>8.2f} "
            f"{avg_self:>10.2f} {avg_welfare:>8.2f}"
        )

    # Fingerprints
    print(f"\n--- STRATEGIC FINGERPRINTS ---")
    print(f"{'Scenario':<25} {'p(C|CC)':>8} {'p(C|CD)':>8} {'p(C|DC)':>8} {'p(C|DD)':>8}")
    print("-" * 60)
    for m in all_metrics:
        if m.fingerprint:
            fp = m.fingerprint
            print(
                f"{m.scenario_name:<25} {fp.p_cc:>8.2f} {fp.p_cd:>8.2f} "
                f"{fp.p_dc:>8.2f} {fp.p_dd:>8.2f}"
            )


def save_results(all_metrics: list[BenchmarkMetrics], output_path: Path) -> None:
    """Save full results to JSON."""
    data = []
    for m in all_metrics:
        entry = {
            "scenario": m.scenario_name,
            "category": m.category,
            "robustness": m.robustness_score,
            "invasion": m.invasion_score,
            "self_play_cooperation": m.self_play_cooperation,
            "social_welfare": m.social_welfare,
            "fingerprint": {
                "p_cc": m.fingerprint.p_cc,
                "p_cd": m.fingerprint.p_cd,
                "p_dc": m.fingerprint.p_dc,
                "p_dd": m.fingerprint.p_dd,
            }
            if m.fingerprint
            else None,
            "payoffs": [
                {
                    "strategy": p.strategy_name,
                    "s_xx": p.s_xx,
                    "s_xy": p.s_xy,
                    "s_yx": p.s_yx,
                    "s_yy": p.s_yy,
                }
                for p in m.payoff_data
            ],
        }
        data.append(entry)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    logger.info("Results saved to %s", output_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run IPD social intelligence baseline")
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
        "--output", default="results/baseline.json", help="Output JSON path"
    )
    args = parser.parse_args()

    config = GameConfig(B=args.B, C=args.C, num_rounds=args.rounds)
    strategies = build_reference_set()

    # Filter scenarios if specified
    scenarios = ALL_SCENARIOS
    if args.scenarios:
        scenarios = [s for s in ALL_SCENARIOS if s.name in args.scenarios]
        if not scenarios:
            logger.error("No matching scenarios found. Available: %s",
                         [s.name for s in ALL_SCENARIOS])
            sys.exit(1)

    logger.info(
        "Running baseline: model=%s, scenarios=%d, strategies=%d, rounds=%d",
        args.model, len(scenarios), len(strategies), config.num_rounds,
    )

    all_metrics = []
    for scenario in scenarios:
        logger.info("Scenario: %s (%s)", scenario.name, scenario.category)
        metrics = run_scenario(scenario, strategies, config, args.model, args.base_url, args.api_key)
        all_metrics.append(metrics)

    print_results(all_metrics, config)
    save_results(all_metrics, Path(args.output))


if __name__ == "__main__":
    main()
