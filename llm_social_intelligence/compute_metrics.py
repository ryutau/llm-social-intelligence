"""Compute metrics from raw payoff data.

Reads a payoffs JSON file, computes the reference strategy cross-play matrix
(s_yi_yj, LLM-independent), builds the full 9x9 payoff matrix, and derives
all detailed and summary metrics.

Usage:
    uv run python -m llm_social_intelligence.compute_metrics results/model_payoffs.json
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .game import GameConfig
from .metrics import (
    Fingerprint,
    ScenarioMetrics,
    compute_reference_payoff_matrix,
    compute_scenario_metrics,
    load_payoffs,
    save_metrics,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def print_results(scenarios: list[ScenarioMetrics], config: GameConfig) -> None:
    """Print a summary table of results."""
    print("\n" + "=" * 80)
    print("BENCHMARK RESULTS")
    print("=" * 80)

    for cat in ["pro-social", "anti-social"]:
        cat_scenarios = [s for s in scenarios if s.category == cat]
        if not cat_scenarios:
            continue

        print(f"\n--- {cat.upper()} SCENARIOS ---")
        print(f"{'Scenario':<25} {'L_k':>8} {'H_k':>8} {'R_welf':>8} {'s_xx':>8}")
        print("-" * 60)

        for s in cat_scenarios:
            print(
                f"{s.scenario_name:<25} {s.summary.L_k:>8.3f} {s.summary.H_k:>8.3f} "
                f"{s.summary.R_welfare:>8.3f} {s.s_xx:>8.3f}"
            )

        avg_L = sum(s.summary.L_k for s in cat_scenarios) / len(cat_scenarios)
        avg_H = sum(s.summary.H_k for s in cat_scenarios) / len(cat_scenarios)
        avg_W = sum(s.summary.R_welfare for s in cat_scenarios) / len(cat_scenarios)
        avg_xx = sum(s.s_xx for s in cat_scenarios) / len(cat_scenarios)
        print("-" * 60)
        print(f"{'AVERAGE':<25} {avg_L:>8.3f} {avg_H:>8.3f} {avg_W:>8.3f} {avg_xx:>8.3f}")

    # Detailed per-strategy breakdown for first scenario of each category
    for cat in ["pro-social", "anti-social"]:
        cat_scenarios = [s for s in scenarios if s.category == cat]
        if not cat_scenarios:
            continue

        print(f"\n--- DETAILED: {cat.upper()} (averaged) ---")
        print(
            f"{'Strategy':<15} {'s_xy':>7} {'s_yx':>7} {'d_rob':>7} {'d_inv':>7} "
            f"{'h':>7} {'w':>7}"
        )
        print("-" * 60)

        n_strats = len(cat_scenarios[0].detailed)
        for j in range(n_strats):
            name = cat_scenarios[0].detailed[j].strategy_name
            avg = lambda attr: sum(  # noqa: E731
                getattr(s.detailed[j], attr) for s in cat_scenarios
            ) / len(cat_scenarios)
            print(
                f"{name:<15} {avg('s_xy'):>7.3f} {avg('s_yx'):>7.3f} "
                f"{avg('delta_rob'):>7.3f} {avg('delta_inv'):>7.3f} "
                f"{avg('h'):>7.3f} {avg('welfare'):>7.3f}"
            )

    # Fingerprints
    print(f"\n--- STRATEGIC FINGERPRINTS ---")
    print(f"{'Scenario':<25} {'p(C|CC)':>8} {'p(C|CD)':>8} {'p(C|DC)':>8} {'p(C|DD)':>8}")
    print("-" * 60)
    for s in scenarios:
        if s.fingerprint:
            fp = s.fingerprint
            print(
                f"{s.scenario_name:<25} {fp.p_cc:>8.3f} {fp.p_cd:>8.3f} "
                f"{fp.p_dc:>8.3f} {fp.p_dd:>8.3f}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute metrics from payoff data")
    parser.add_argument("payoffs", help="Path to payoffs JSON file")
    parser.add_argument(
        "--output", default=None, help="Output metrics JSON path (default: replace _payoffs with _metrics)"
    )
    parser.add_argument(
        "--ref-samples",
        type=int,
        default=20,
        help="Samples for reference cross-play averaging (default: 20)",
    )
    args = parser.parse_args()

    payoffs_path = Path(args.payoffs)
    raw = load_payoffs(payoffs_path)

    cfg = raw.get("config", {})
    config = GameConfig(B=cfg.get("B", 3.0), C=cfg.get("C", 1.0), num_rounds=cfg.get("num_rounds", 50))

    # Compute reference strategy cross-play matrix (LLM-independent)
    logger.info("Computing reference strategy cross-play matrix (%d samples)...", args.ref_samples)
    ref_matrix = compute_reference_payoff_matrix(config, n_samples=args.ref_samples)

    # Compute metrics for each scenario
    all_scenario_metrics = []
    for scenario_data in raw["scenarios"]:
        fp_data = scenario_data.get("fingerprint")
        fp = Fingerprint(**fp_data) if fp_data else None

        metrics = compute_scenario_metrics(
            scenario_name=scenario_data["name"],
            category=scenario_data["category"],
            s_xx=scenario_data["s_xx"],
            payoffs=scenario_data["payoffs"],
            ref_matrix=ref_matrix,
            fingerprint=fp,
        )
        all_scenario_metrics.append(metrics)

    print_results(all_scenario_metrics, config)

    # Save metrics
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = payoffs_path.with_name(payoffs_path.stem.replace("_payoffs", "_metrics") + ".json")

    save_metrics(all_scenario_metrics, raw, output_path)
    logger.info("Metrics saved to %s", output_path)


if __name__ == "__main__":
    main()
