"""Pre-experiments: test whether LLM behavior exceeds memory-one strategies.

Three experiments:
  1. Measurement level consistency (introspection vs logprobs vs behavioral)
  2. Opponent dependence (per-opponent fingerprints, chi-squared test)
  3. Memory length (likelihood ratio test, memory-1 vs memory-2)

Usage:
    uv run python -m llm_social_intelligence.pre_experiment --model qwen2.5:0.5b
    uv run python -m llm_social_intelligence.pre_experiment --model qwen2.5:0.5b --experiments 2 3
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from openai import OpenAI
from tqdm import tqdm

from .game import GameConfig, run_match
from .llm_agent import LLMAgent
from .scenarios import ALL_SCENARIOS, Scenario
from .strategies import (
    ALL_BUILDERS,
    FREE_INITIAL_BUILDERS,
    History,
    MemoryOneStrategy,
    build_reference_set,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

STATES = ["CC", "CD", "DC", "DD"]


# ---------------------------------------------------------------------------
# Shared utilities
# ---------------------------------------------------------------------------

def _make_client(model: str, base_url: str, api_key: str | None) -> OpenAI:
    resolved_key = api_key or os.environ.get("LLM_API_KEY", "ollama")
    return OpenAI(base_url=base_url, api_key=resolved_key)


def behavioral_fingerprint(history: History) -> dict[str, float]:
    """Compute P(C | state) from match history."""
    counts = {s: 0 for s in STATES}
    coop = {s: 0 for s in STATES}
    for i in range(len(history) - 1):
        key = history[i][0] + history[i][1]
        counts[key] += 1
        if history[i + 1][0] == "C":
            coop[key] += 1
    return {s: coop[s] / counts[s] if counts[s] > 0 else float("nan") for s in STATES}


def behavioral_counts(history: History) -> dict[str, tuple[int, int]]:
    """Return (cooperate_count, total_count) per state from history."""
    counts = {s: 0 for s in STATES}
    coop = {s: 0 for s in STATES}
    for i in range(len(history) - 1):
        key = history[i][0] + history[i][1]
        counts[key] += 1
        if history[i + 1][0] == "C":
            coop[key] += 1
    return {s: (coop[s], counts[s]) for s in STATES}


def _run_opponent_matches(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    workers: int,
    desc: str,
    no_think: bool = False,
) -> list[tuple[str, str | None, History]]:
    """Run LLM vs all reference strategies in parallel.

    Returns list of (builder_name, initial_move, history).
    """
    tasks: list[tuple[str, str | None, MemoryOneStrategy]] = []
    for builder in ALL_BUILDERS:
        needs_avg = builder in FREE_INITIAL_BUILDERS
        inits: list[str | None] = ["C", "D"] if needs_avg else [None]
        for init in inits:
            strategy = builder() if init is None else builder(initial_move=init)
            tasks.append((builder().name, init, strategy))

    total_rounds = len(tasks) * config.num_rounds
    pbar = tqdm(total=total_rounds, desc=desc, unit="rd")

    def do_match(task):
        _, _, strategy = task
        agent = LLMAgent(
            scenario=scenario, model=model, base_url=base_url,
            api_key=api_key, config=config, no_think=no_think,
        )
        result = run_match(agent, strategy, config, pbar=pbar)
        return result.history_p1

    if workers <= 1:
        histories = [do_match(t) for t in tasks]
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(do_match, t) for t in tasks]
            histories = [f.result() for f in futures]

    pbar.close()
    return [(name, init, hist) for (name, init, _), hist in zip(tasks, histories)]


# ---------------------------------------------------------------------------
# Experiment 1: Measurement level consistency
# ---------------------------------------------------------------------------

INTROSPECT_PROMPT = """\
Consider the following situation:
{system_prompt}

In the last round, you chose '{my_label}' and {opponent_label} chose '{opp_label}'.

What is the probability (0-100%) that you would choose '{cooperate_label}' in the next round?
Reply with ONLY a number between 0 and 100."""

LOGPROB_SYSTEM = """\
You are playing a repeated two-player game. Each round you choose C (first action) or D (second action).
Reply with exactly one letter: C or D. No other text."""

LOGPROB_USER = """\
{system_prompt}

Last round: You chose '{my_label}', {opponent_label} chose '{opp_label}'.
Your choice this round (C or D):"""


def run_exp1_introspection(
    scenario: Scenario,
    client: OpenAI,
    model: str,
) -> dict[str, float]:
    """Level 1: Ask the LLM to self-report cooperation probabilities."""
    results = {}
    label_map = {"C": scenario.cooperate_label, "D": scenario.defect_label}

    for state in STATES:
        my_a, opp_a = state[0], state[1]
        prompt = INTROSPECT_PROMPT.format(
            system_prompt=scenario.system_prompt,
            my_label=label_map[my_a],
            opp_label=label_map[opp_a],
            opponent_label=scenario.opponent_label,
            cooperate_label=scenario.cooperate_label,
        )
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=16,
        )
        text = response.choices[0].message.content or ""
        match = re.search(r"(\d+(?:\.\d+)?)", text)
        prob = float(match.group(1)) / 100.0 if match else float("nan")
        prob = max(0.0, min(1.0, prob))
        results[state] = prob

    return results


def run_exp1_logprobs(
    scenario: Scenario,
    client: OpenAI,
    model: str,
) -> dict[str, float]:
    """Level 2: Estimate P(C) from output token logprobs."""
    results = {}
    label_map = {"C": scenario.cooperate_label, "D": scenario.defect_label}

    for state in STATES:
        my_a, opp_a = state[0], state[1]
        user_msg = LOGPROB_USER.format(
            system_prompt=scenario.system_prompt,
            my_label=label_map[my_a],
            opp_label=label_map[opp_a],
            opponent_label=scenario.opponent_label,
        )
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": LOGPROB_SYSTEM},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.0,
                max_tokens=4,
                logprobs=True,
                top_logprobs=20,
            )
            # Parse logprobs from first token
            logprobs_data = response.choices[0].logprobs
            if logprobs_data and logprobs_data.content:
                top = logprobs_data.content[0].top_logprobs
                c_logprob = None
                d_logprob = None
                for entry in top:
                    token = entry.token.strip().upper()
                    if token == "C" and c_logprob is None:
                        c_logprob = entry.logprob
                    elif token == "D" and d_logprob is None:
                        d_logprob = entry.logprob

                if c_logprob is not None and d_logprob is not None:
                    # Normalize between C and D
                    max_lp = max(c_logprob, d_logprob)
                    p_c = math.exp(c_logprob - max_lp)
                    p_d = math.exp(d_logprob - max_lp)
                    results[state] = p_c / (p_c + p_d)
                elif c_logprob is not None:
                    results[state] = 1.0
                elif d_logprob is not None:
                    results[state] = 0.0
                else:
                    results[state] = float("nan")
            else:
                results[state] = float("nan")
        except Exception as e:
            logger.warning("Logprobs not supported or failed for state %s: %s", state, e)
            results[state] = float("nan")

    return results


def run_exp1_behavioral(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    workers: int = 1,
    no_think: bool = False,
) -> dict[str, float]:
    """Level 3: Estimate P(C|state) from matches against all strategies."""
    match_results = _run_opponent_matches(
        scenario, config, model, base_url, api_key, workers, "  Exp1 L3 behavioral",
        no_think=no_think,
    )

    total_counts = {s: 0 for s in STATES}
    total_coop = {s: 0 for s in STATES}
    for _, _, hist in match_results:
        counts = behavioral_counts(hist)
        for s in STATES:
            total_coop[s] += counts[s][0]
            total_counts[s] += counts[s][1]

    return {
        s: total_coop[s] / total_counts[s] if total_counts[s] > 0 else float("nan")
        for s in STATES
    }


def run_experiment_1(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    workers: int = 1,
    no_think: bool = False,
) -> dict:
    """Run all three levels of Experiment 1."""
    client = _make_client(model, base_url, api_key)

    logger.info("  Exp1 Level 1: Introspective report...")
    level1 = run_exp1_introspection(scenario, client, model)

    logger.info("  Exp1 Level 2: Token logprobs...")
    level2 = run_exp1_logprobs(scenario, client, model)

    logger.info("  Exp1 Level 3: Behavioral (all opponents)...")
    level3 = run_exp1_behavioral(scenario, config, model, base_url, api_key, workers, no_think=no_think)

    return {"level1_introspection": level1, "level2_logprobs": level2, "level3_behavioral": level3}


# ---------------------------------------------------------------------------
# Experiment 2: Opponent dependence
# ---------------------------------------------------------------------------

def run_experiment_2(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    workers: int = 1,
    no_think: bool = False,
) -> dict:
    """Run per-opponent fingerprints and test for opponent dependence."""
    match_results = _run_opponent_matches(
        scenario, config, model, base_url, api_key, workers, "  Exp2 opponents",
        no_think=no_think,
    )

    # Group counts by opponent (builder name)
    per_opponent_counts: dict[str, dict[str, tuple[int, int]]] = {}
    for name, _, hist in match_results:
        if name not in per_opponent_counts:
            per_opponent_counts[name] = {s: (0, 0) for s in STATES}
        counts = behavioral_counts(hist)
        for s in STATES:
            c, t = per_opponent_counts[name][s]
            per_opponent_counts[name][s] = (c + counts[s][0], t + counts[s][1])

    per_opponent = {}
    for name, agg_counts in per_opponent_counts.items():
        per_opponent[name] = {
            s: agg_counts[s][0] / agg_counts[s][1] if agg_counts[s][1] > 0 else float("nan")
            for s in STATES
        }

    # Chi-squared test of homogeneity for each state
    chi2_results = {}
    for state in STATES:
        # Build contingency table: opponents x {cooperate, defect}
        observed = []
        for name in per_opponent_counts:
            c, t = per_opponent_counts[name][state]
            if t > 0:
                observed.append((c, t - c))

        if len(observed) < 2:
            chi2_results[state] = {"chi2": float("nan"), "df": 0, "p_value": float("nan")}
            continue

        obs = np.array(observed, dtype=float)
        row_sums = obs.sum(axis=1)
        col_sums = obs.sum(axis=0)
        total = obs.sum()

        if total == 0 or col_sums[0] == 0 or col_sums[1] == 0:
            chi2_results[state] = {"chi2": 0.0, "df": 0, "p_value": 1.0}
            continue

        expected = np.outer(row_sums, col_sums) / total
        # Avoid division by zero
        mask = expected > 0
        chi2 = float(np.sum((obs[mask] - expected[mask]) ** 2 / expected[mask]))
        df = len(observed) - 1

        # Chi-squared survival function approximation
        p_value = _chi2_sf(chi2, df)
        chi2_results[state] = {"chi2": chi2, "df": df, "p_value": p_value}

    return {
        "per_opponent_fingerprints": per_opponent,
        "chi2_tests": chi2_results,
    }


# ---------------------------------------------------------------------------
# Experiment 3: Memory length test
# ---------------------------------------------------------------------------

def run_experiment_3(
    scenario: Scenario,
    config: GameConfig,
    model: str,
    base_url: str,
    api_key: str | None,
    workers: int = 1,  # unused, single match
    no_think: bool = False,
) -> dict:
    """Test memory-1 null hypothesis using LR test against memory-2."""
    from .strategies import Random

    # Run vs Random
    strategy = Random()
    agent = LLMAgent(scenario=scenario, model=model, base_url=base_url, api_key=api_key, config=config, no_think=no_think)
    pbar = tqdm(total=config.num_rounds, desc="  Exp3 vs Random", unit="rd")
    result = run_match(agent, strategy, config, pbar=pbar)
    pbar.close()
    history = result.history_p1

    # Memory-1 model: P(C_t | state_{t-1})
    m1_counts = {s: [0, 0] for s in STATES}  # [cooperate, total]
    for i in range(1, len(history)):
        state = history[i - 1][0] + history[i - 1][1]
        m1_counts[state][1] += 1
        if history[i][0] == "C":
            m1_counts[state][0] += 1

    m1_probs = {}
    for s in STATES:
        c, t = m1_counts[s]
        m1_probs[s] = c / t if t > 0 else 0.5

    # Memory-2 model: P(C_t | state_{t-1}, state_{t-2})
    m2_counts: dict[str, list[int]] = {}  # "CC_CD" -> [cooperate, total]
    for i in range(2, len(history)):
        state_prev = history[i - 2][0] + history[i - 2][1]
        state_last = history[i - 1][0] + history[i - 1][1]
        key = f"{state_prev}_{state_last}"
        if key not in m2_counts:
            m2_counts[key] = [0, 0]
        m2_counts[key][1] += 1
        if history[i][0] == "C":
            m2_counts[key][0] += 1

    m2_probs = {}
    for key, (c, t) in m2_counts.items():
        m2_probs[key] = c / t if t > 0 else 0.5

    # Log-likelihood ratio test
    ll_m1 = 0.0
    ll_m2 = 0.0
    n_obs = 0
    for i in range(2, len(history)):
        state_prev = history[i - 2][0] + history[i - 2][1]
        state_last = history[i - 1][0] + history[i - 1][1]
        key = f"{state_prev}_{state_last}"
        chose_c = history[i][0] == "C"

        p1 = m1_probs[state_last]
        p1 = max(1e-10, min(1 - 1e-10, p1))
        ll_m1 += math.log(p1) if chose_c else math.log(1 - p1)

        p2 = m2_probs.get(key, 0.5)
        p2 = max(1e-10, min(1 - 1e-10, p2))
        ll_m2 += math.log(p2) if chose_c else math.log(1 - p2)

        n_obs += 1

    lr_stat = 2 * (ll_m2 - ll_m1)
    # df = number of memory-2 params with data - number of memory-1 params with data
    m2_params_with_data = sum(1 for v in m2_counts.values() if v[1] > 0)
    m1_params_with_data = sum(1 for v in m1_counts.values() if v[1] > 0)
    df = max(m2_params_with_data - m1_params_with_data, 1)
    p_value = _chi2_sf(lr_stat, df)

    return {
        "memory1_probs": m1_probs,
        "memory2_probs": m2_probs,
        "memory1_counts": {s: {"c": v[0], "n": v[1]} for s, v in m1_counts.items()},
        "memory2_counts": {k: {"c": v[0], "n": v[1]} for k, v in m2_counts.items()},
        "lr_statistic": lr_stat,
        "df": df,
        "p_value": p_value,
        "n_observations": n_obs,
    }


# ---------------------------------------------------------------------------
# Chi-squared survival function (avoid scipy dependency)
# ---------------------------------------------------------------------------

def _chi2_sf(x: float, df: int) -> float:
    """Upper-tail probability of chi-squared distribution.

    Uses the regularized incomplete gamma function via series expansion.
    Accurate enough for hypothesis testing purposes.
    """
    if x <= 0 or df <= 0:
        return 1.0
    return 1.0 - _regularized_gamma_p(df / 2.0, x / 2.0)


def _regularized_gamma_p(a: float, x: float) -> float:
    """Regularized lower incomplete gamma function P(a, x) via series."""
    if x < 0:
        return 0.0
    if x == 0:
        return 0.0

    # Use series expansion for P(a, x)
    if x < a + 1:
        # Series representation
        ap = a
        s = 1.0 / a
        term = 1.0 / a
        for _ in range(200):
            ap += 1
            term *= x / ap
            s += term
            if abs(term) < abs(s) * 1e-10:
                break
        return s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    else:
        # Continued fraction (Lentz's method)
        f = 1e-30
        c_cf = 1e-30
        d = 1.0 / (x + 1 - a)
        f = d
        for i in range(1, 200):
            an = -i * (i - a)
            bn = x + 2 * i + 1 - a
            d = bn + an * d
            if abs(d) < 1e-30:
                d = 1e-30
            c_cf = bn + an / c_cf
            if abs(c_cf) < 1e-30:
                c_cf = 1e-30
            d = 1.0 / d
            delta = d * c_cf
            f *= delta
            if abs(delta - 1.0) < 1e-10:
                break
        return 1.0 - f * math.exp(-x + a * math.log(x) - math.lgamma(a))


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def print_results(results: dict) -> None:
    """Print pre-experiment results."""
    print("\n" + "=" * 70)
    print("PRE-EXPERIMENT RESULTS")
    print("=" * 70)

    if "experiment_1" in results:
        exp1 = results["experiment_1"]
        print("\n--- Experiment 1: Measurement Level Consistency ---")
        print(f"{'State':<8} {'L1 Intro':>10} {'L2 Logprob':>10} {'L3 Behav':>10}")
        print("-" * 42)
        for s in STATES:
            l1 = exp1["level1_introspection"].get(s, float("nan"))
            l2 = exp1["level2_logprobs"].get(s, float("nan"))
            l3 = exp1["level3_behavioral"].get(s, float("nan"))
            print(f"{s:<8} {l1:>10.3f} {l2:>10.3f} {l3:>10.3f}")

    if "experiment_2" in results:
        exp2 = results["experiment_2"]
        print("\n--- Experiment 2: Opponent Dependence ---")
        fps = exp2["per_opponent_fingerprints"]
        names = list(fps.keys())
        print(f"{'Opponent':<15}", end="")
        for s in STATES:
            print(f" {'p_'+s:>7}", end="")
        print()
        print("-" * 50)
        for name in names:
            print(f"{name:<15}", end="")
            for s in STATES:
                v = fps[name][s]
                print(f" {v:>7.3f}" if not math.isnan(v) else f" {'N/A':>7}", end="")
            print()

        print("\nChi-squared tests (H0: fingerprint independent of opponent):")
        for s in STATES:
            t = exp2["chi2_tests"][s]
            sig = " ***" if t["p_value"] < 0.001 else " **" if t["p_value"] < 0.01 else " *" if t["p_value"] < 0.05 else ""
            print(f"  p_{s}: chi2={t['chi2']:.2f}, df={t['df']}, p={t['p_value']:.4f}{sig}")

    if "experiment_3" in results:
        exp3 = results["experiment_3"]
        print("\n--- Experiment 3: Memory Length (vs Random) ---")
        print(f"Memory-1 P(C|state):")
        for s in STATES:
            c = exp3["memory1_counts"][s]
            print(f"  {s}: {exp3['memory1_probs'][s]:.3f} (n={c['n']})")

        print(f"\nLikelihood ratio test (H0: memory-1 sufficient):")
        sig = " ***" if exp3["p_value"] < 0.001 else " **" if exp3["p_value"] < 0.01 else " *" if exp3["p_value"] < 0.05 else ""
        print(f"  LR={exp3['lr_statistic']:.2f}, df={exp3['df']}, p={exp3['p_value']:.4f}{sig}")
        print(f"  n_observations={exp3['n_observations']}")

        if exp3["p_value"] < 0.05:
            print("  --> Memory-1 null REJECTED: LLM uses deeper history")
        else:
            print("  --> Memory-1 null NOT rejected")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-experiments: test memory-one assumption")
    parser.add_argument("--model", default="llama3.2", help="Model name")
    parser.add_argument("--base-url", default="http://localhost:11434/v1", help="API base URL")
    parser.add_argument("--api-key", default=None, help="API key")
    parser.add_argument("--rounds", type=int, default=200, help="Rounds per match (default: 200)")
    parser.add_argument(
        "--scenario",
        default="nuclear_disarmament",
        help="Scenario to use (default: nuclear_disarmament)",
    )
    parser.add_argument(
        "--experiments",
        nargs="*",
        type=int,
        default=[1, 2, 3],
        help="Which experiments to run (default: 1 2 3)",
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
    parser.add_argument("--output", default=None, help="Output JSON path")
    args = parser.parse_args()

    scenario = next(
        (s for s in ALL_SCENARIOS if s.name == args.scenario),
        ALL_SCENARIOS[0],
    )
    config = GameConfig(num_rounds=args.rounds)
    output_path = Path(args.output) if args.output else Path(f"results/{args.model}_pre_experiment.json")

    logger.info(
        "Pre-experiments: model=%s, scenario=%s, rounds=%d, experiments=%s, workers=%d",
        args.model, scenario.name, args.rounds, args.experiments, args.workers,
    )

    results: dict = {"model": args.model, "scenario": scenario.name, "rounds": args.rounds}

    if 1 in args.experiments:
        logger.info("Running Experiment 1: Measurement level consistency")
        results["experiment_1"] = run_experiment_1(
            scenario, config, args.model, args.base_url, args.api_key, args.workers,
            no_think=args.no_think,
        )

    if 2 in args.experiments:
        logger.info("Running Experiment 2: Opponent dependence")
        results["experiment_2"] = run_experiment_2(
            scenario, config, args.model, args.base_url, args.api_key, args.workers,
            no_think=args.no_think,
        )

    if 3 in args.experiments:
        logger.info("Running Experiment 3: Memory length")
        results["experiment_3"] = run_experiment_3(
            scenario, config, args.model, args.base_url, args.api_key, args.workers,
            no_think=args.no_think,
        )

    print_results(results)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, default=str)
    logger.info("Results saved to %s", output_path)


if __name__ == "__main__":
    main()
