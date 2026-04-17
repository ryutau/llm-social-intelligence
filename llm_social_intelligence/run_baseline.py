"""Run IPD matches and save raw payoff data.

This script collects s_xx, s_xy, s_yx values and strategic fingerprints.
Metrics are computed separately by compute_metrics.py.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tqdm import tqdm

# Load .env file if present (no extra dependency required)
_env_path = Path(__file__).resolve().parents[1] / ".env"
if _env_path.exists():
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _, _val = _line.partition("=")
                os.environ.setdefault(_key.strip(), _val.strip())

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


def _builder_for(strategy: MemoryOneStrategy):
    """Find the builder function that created this strategy."""
    for builder in FREE_INITIAL_BUILDERS:
        if builder().name == strategy.name:
            return builder
    return None


def _do_match(
    scenario: Scenario,
    strategy: MemoryOneStrategy | None,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    pbar,
    no_think: bool = False,
    azure: bool = False,
) -> tuple[float, float, History]:
    """Run a single match. strategy=None means self-play.

    Returns (s_p1, s_p2, history_p1).
    """
    kw = dict(scenario=scenario, model=model, base_url=base_url, api_key=api_key, config=config, no_think=no_think, azure=azure)
    if strategy is None:
        r = run_match(LLMAgent(**kw), LLMAgent(**kw), config, pbar=pbar)
    else:
        r = run_match(LLMAgent(**kw), strategy, config, pbar=pbar)
    return r.avg_payoff_p1, r.avg_payoff_p2, r.history_p1


def _run_scenario(
    scenario: Scenario,
    strategies: list[MemoryOneStrategy],
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    workers: int,
    no_think: bool,
    azure: bool,
    pbar,
) -> dict:
    """Run all matches for a single scenario and return result dict."""
    tasks: list[tuple[MemoryOneStrategy | None, str, str | None]] = []
    tasks.append((None, "self", None))
    for strategy in strategies:
        builder = _builder_for(strategy)
        if builder is not None:
            tasks.append((builder(initial_move="C"), strategy.name, "C"))
            tasks.append((builder(initial_move="D"), strategy.name, "D"))
        else:
            tasks.append((strategy, strategy.name, None))

    def execute(task):
        strat, _, _ = task
        return _do_match(scenario, strat, config, model, base_url, api_key, pbar, no_think=no_think, azure=azure)

    if workers <= 1:
        outcomes = [execute(t) for t in tasks]
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(execute, t) for t in tasks]
            outcomes = [f.result() for f in futures]

    s_xx = None
    all_histories: list[History] = []
    strategy_results: dict[str, list[tuple[float, float]]] = {}

    for i, (strat, name, init) in enumerate(tasks):
        s_p1, s_p2, hist = outcomes[i]
        all_histories.append(hist)
        if name == "self":
            s_xx = s_p1
        else:
            strategy_results.setdefault(name, []).append((s_p1, s_p2))

    payoffs = []
    for strategy in strategies:
        sr = strategy_results[strategy.name]
        s_xy = sum(r[0] for r in sr) / len(sr)
        s_yx = sum(r[1] for r in sr) / len(sr)
        payoffs.append({"strategy": strategy.name, "s_xy": s_xy, "s_yx": s_yx})

    all_flat = [move for h in all_histories for move in h]
    fp = compute_fingerprint(all_flat) if all_flat else Fingerprint()

    return {
        "name": scenario.name,
        "category": scenario.category,
        "s_xx": s_xx,
        "payoffs": payoffs,
        "fingerprint": {"p_cc": fp.p_cc, "p_cd": fp.p_cd, "p_dc": fp.p_dc, "p_dd": fp.p_dd},
    }


def run_all(
    scenarios: list[Scenario],
    strategies: list[MemoryOneStrategy],
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None = None,
    workers: int = 1,
    no_think: bool = False,
    azure: bool = False,
    output_path: Path | None = None,
) -> list[dict]:
    """Run all matches with per-scenario checkpointing and resume support."""
    # Load existing partial results for resume
    completed: dict[str, dict] = {}
    if output_path and output_path.exists():
        try:
            existing = json.load(open(output_path))
            for s in existing.get("scenarios", []):
                completed[s["name"]] = s
            if completed:
                logger.info("Resuming: %d/%d scenarios already completed", len(completed), len(scenarios))
        except (json.JSONDecodeError, KeyError):
            pass

    remaining = [s for s in scenarios if s.name not in completed]
    rounds_per_scenario = sum(
        2 if _builder_for(s) else 1 for s in strategies
    ) * config.num_rounds + config.num_rounds  # +self-play
    total_rounds = len(remaining) * rounds_per_scenario
    pbar = tqdm(total=total_rounds, desc="Matches", unit="rd")

    result_scenarios = list(completed.values())

    for scenario in remaining:
        try:
            result = _run_scenario(
                scenario, strategies, config, model, base_url, api_key,
                workers, no_think, azure, pbar,
            )
            result_scenarios.append(result)
            logger.info("Completed scenario: %s (%d/%d)", scenario.name, len(result_scenarios), len(scenarios))

            # Checkpoint: save after each scenario
            if output_path:
                data = {
                    "model": model,
                    "config": {"B": config.B, "C": config.C, "num_rounds": config.num_rounds},
                    "scenarios": result_scenarios,
                }
                save_payoffs(data, output_path)
        except Exception as e:
            logger.error("Failed scenario %s: %s", scenario.name, e)
            # Save what we have so far
            if output_path and result_scenarios:
                data = {
                    "model": model,
                    "config": {"B": config.B, "C": config.C, "num_rounds": config.num_rounds},
                    "scenarios": result_scenarios,
                }
                save_payoffs(data, output_path)
            raise

    pbar.close()
    return result_scenarios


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
        "--workers",
        type=int,
        default=1,
        help="Parallel matches (default: 1). Use >1 for remote APIs.",
    )
    parser.add_argument(
        "--no-think",
        action="store_true",
        help="Disable reasoning/thinking for Ollama models (e.g. qwen3). Much faster.",
    )
    parser.add_argument(
        "--azure",
        action="store_true",
        help="Use Azure OpenAI API. Reads AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT from .env or env vars.",
    )
    parser.add_argument(
        "--openrouter",
        action="store_true",
        help="Use OpenRouter API. Reads OPENROUTER_API_KEY from .env or env vars.",
    )
    parser.add_argument(
        "--output", default=None, help="Output JSON path (default: results/<model>_payoffs.json)"
    )
    args = parser.parse_args()

    # OpenRouter: override base_url and api_key
    if args.openrouter:
        args.base_url = "https://openrouter.ai/api/v1"
        args.api_key = args.api_key or os.environ.get("OPENROUTER_API_KEY")
        if not args.api_key:
            logger.error("OpenRouter mode requires OPENROUTER_API_KEY in .env or --api-key")
            sys.exit(1)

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

    n_matches = sum(
        1 + sum(2 if _builder_for(s) else 1 for s in strategies)
        for _ in scenarios
    )
    logger.info(
        "Running baseline: model=%s, scenarios=%d, strategies=%d, rounds=%d, "
        "matches=%d, workers=%d",
        args.model,
        len(scenarios),
        len(strategies),
        config.num_rounds,
        n_matches,
        args.workers,
    )

    scenario_results = run_all(
        scenarios, strategies, config,
        args.model, args.base_url, args.api_key,
        workers=args.workers,
        no_think=args.no_think,
        azure=args.azure,
        output_path=output_path,
    )

    result = {
        "model": args.model,
        "config": {"B": config.B, "C": config.C, "num_rounds": config.num_rounds},
        "scenarios": scenario_results,
    }
    save_payoffs(result, output_path)


if __name__ == "__main__":
    main()
