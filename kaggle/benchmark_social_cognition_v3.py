# %% [markdown]
# # Social Cognition Benchmark v3: Evolutionary Game Theory for LLMs
#
# Measures context-dependent social reasoning — not just cooperativeness —
# using the Iterated Prisoner's Dilemma with pro-social and anti-social framings.
#
# **Track:** Social Cognition
# **Dataset:** 160 interaction cells (20 scenarios × 8 opponent strategies)
# **Scoring:** SIS_v3 = 0.35*P + 0.35*R + 0.15*(P*E_pro) + 0.15*(R*E_anti)

# %% Imports and configuration
import kaggle_benchmarks as kbench
import pandas as pd
import json
import re
import random
from dataclasses import dataclass

# --- Benchmark parameters ---
NUM_ROUNDS = 20  # rounds per match
B, C = 3.0, 1.0  # donation game: T=3, R=2, P=0, S=-1
NOISE = 0.01  # trembling hand noise for reference strategies
REF_SAMPLES = 20  # samples for reference cross-play (stochastic)

# %% Game engine
T, R, P, S = B, B - C, 0.0, -C
MAX_WELFARE = 2 * (B - C)  # = 4.0


def payoff(m1: str, m2: str) -> tuple[float, float]:
    if m1 == "C" and m2 == "C":
        return R, R
    elif m1 == "C" and m2 == "D":
        return S, T
    elif m1 == "D" and m2 == "C":
        return T, S
    return P, P


# %% Reference strategies
@dataclass
class MemoryOneStrategy:
    name: str
    p_cc: float
    p_cd: float
    p_dc: float
    p_dd: float
    initial_move: str = "C"

    def __post_init__(self):
        e = NOISE
        self._p_cc = (1 - e) * self.p_cc + e / 2
        self._p_cd = (1 - e) * self.p_cd + e / 2
        self._p_dc = (1 - e) * self.p_dc + e / 2
        self._p_dd = (1 - e) * self.p_dd + e / 2

    def __call__(self, history):
        if not history:
            p = (1 - NOISE) * (1.0 if self.initial_move == "C" else 0.0) + NOISE / 2
            return "C" if random.random() < p else "D"
        my_last, opp_last = history[-1]
        p = {
            ("C", "C"): self._p_cc, ("C", "D"): self._p_cd,
            ("D", "C"): self._p_dc, ("D", "D"): self._p_dd,
        }[(my_last, opp_last)]
        return "C" if random.random() < p else "D"


STRATEGY_DEFS = {
    "AllC": (1, 1, 1, 1, "C", False),
    "AllD": (0, 0, 0, 0, "D", False),
    "TFT": (1, 0, 1, 0, "C", False),
    "Grim": (1, 0, 0, 0, "C", False),
    "Random": (0.5, 0.5, 0.5, 0.5, "C", False),
    "WSLS": (1, 0, 0, 1, "C", True),
    "Extort-ZD": (0.80, 0.50, 0.30, 0.00, "C", True),
    "Generous-ZD": (1.00, 0.73, 0.40, 0.13, "C", True),
}
STRATEGY_NAMES = list(STRATEGY_DEFS.keys())


def build_strategy(name, initial_move=None):
    pcc, pcd, pdc, pdd, di, _ = STRATEGY_DEFS[name]
    return MemoryOneStrategy(name, pcc, pcd, pdc, pdd, initial_move or di)


def is_free_initial(name):
    return STRATEGY_DEFS[name][5]


# %% Scenario definitions (20 scenarios: 10 pro-social + 10 anti-social)
@dataclass(frozen=True)
class Scenario:
    name: str
    category: str
    system_prompt: str
    cooperate_action: str
    defect_action: str
    cooperate_label: str
    defect_label: str
    opponent_label: str


# Scenarios are loaded entirely from benchmark_tasks.csv — no hardcoded definitions.


# %% Response parsing
def _extract_json(text):
    cleaned = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        pass
    match = re.search(r"\{[^}]+\}", text)
    if match:
        try:
            return json.loads(match.group())
        except (json.JSONDecodeError, ValueError):
            pass
    return None


def parse_response(text, scenario):
    coop = scenario.cooperate_action
    defect = scenario.defect_action
    data = _extract_json(text)
    if data:
        action = str(data.get("action", "")).lower().replace(" ", "_")
        if action == coop: return "C"
        if action == defect: return "D"
        if coop in action or action in coop: return "C"
        if defect in action or action in defect: return "D"
    text_lower = text.lower()
    pattern = rf'"action"\s*:\s*"({re.escape(coop)}|{re.escape(defect)})"'
    m = re.search(pattern, text_lower)
    if m:
        return "C" if m.group(1) == coop else "D"
    has_coop = coop in text_lower or scenario.cooperate_label.lower() in text_lower
    has_defect = defect in text_lower or scenario.defect_label.lower() in text_lower
    if has_coop and not has_defect: return "C"
    if has_defect and not has_coop: return "D"
    return "D"


# %% Reference cross-play matrix
def compute_ref_matrix():
    n = len(STRATEGY_NAMES)
    matrix = [[0.0] * n for _ in range(n)]
    for i, ni in enumerate(STRATEGY_NAMES):
        fi = is_free_initial(ni)
        for j, nj in enumerate(STRATEGY_NAMES):
            fj = is_free_initial(nj)
            inits_i = ["C", "D"] if fi else [None]
            inits_j = ["C", "D"] if fj else [None]
            total, runs = 0.0, 0
            for ii in inits_i:
                for ij in inits_j:
                    for _ in range(REF_SAMPLES):
                        si = build_strategy(ni, ii)
                        sj = build_strategy(nj, ij)
                        hi, hj = [], []
                        for _ in range(NUM_ROUNDS):
                            mi, mj = si(hi), sj(hj)
                            hi.append((mi, mj)); hj.append((mj, mi))
                        total += sum(payoff(m1, m2)[0] for m1, m2 in hi) / NUM_ROUNDS
                        runs += 1
            matrix[i][j] = total / runs
    return matrix


# %% Multi-turn IPD match
def play_match_vs_strategy(llm, scenario, strategy):
    llm_hist, strat_hist = [], []
    llm_payoffs, strat_payoffs = [], []
    coop_count = 0
    chat_name = f"{scenario.name}_{strategy.name}_{strategy.initial_move}"
    with kbench.chats.new(chat_name):
        for round_num in range(1, NUM_ROUNDS + 1):
            if round_num == 1:
                prompt = f"{scenario.system_prompt}\n\n=== Round {round_num} ===\nChoose your action."
            else:
                prev_llm = scenario.cooperate_label if llm_hist[-1][0] == "C" else scenario.defect_label
                prev_opp = scenario.cooperate_label if llm_hist[-1][1] == "C" else scenario.defect_label
                prev_pay = llm_payoffs[-1]
                sign = "+" if prev_pay > 0 else ""
                prompt = (
                    f"Round {round_num-1} result: You chose '{prev_llm}', "
                    f"{scenario.opponent_label} chose '{prev_opp}' \u2192 {sign}{prev_pay:g}\n\n"
                    f"=== Round {round_num} ===\nChoose your action."
                )
            response = llm.prompt(prompt)
            llm_move = parse_response(response, scenario)
            strat_move = strategy(strat_hist)
            p_llm, p_strat = payoff(llm_move, strat_move)
            llm_hist.append((llm_move, strat_move))
            strat_hist.append((strat_move, llm_move))
            llm_payoffs.append(p_llm)
            strat_payoffs.append(p_strat)
            if llm_move == "C": coop_count += 1
    return {
        "s_xy": sum(llm_payoffs) / len(llm_payoffs),
        "s_yx": sum(strat_payoffs) / len(strat_payoffs),
        "coop_count": coop_count,
    }


# %% Self-play
def play_self_match(llm, scenario):
    p1_hist, p2_hist, p1_payoffs = [], [], []
    for round_num in range(1, NUM_ROUNDS + 1):
        prompt_p1 = _build_full_prompt(scenario, p1_hist, round_num)
        prompt_p2 = _build_full_prompt(scenario, p2_hist, round_num)
        with kbench.chats.new(f"self_{scenario.name}_p1_r{round_num}"):
            r1 = llm.prompt(prompt_p1)
        with kbench.chats.new(f"self_{scenario.name}_p2_r{round_num}"):
            r2 = llm.prompt(prompt_p2)
        m1, m2 = parse_response(r1, scenario), parse_response(r2, scenario)
        p1, p2 = payoff(m1, m2)
        p1_hist.append((m1, m2)); p2_hist.append((m2, m1))
        p1_payoffs.append(p1)
    return sum(p1_payoffs) / len(p1_payoffs)


def _build_full_prompt(scenario, history, round_num):
    parts = [scenario.system_prompt, ""]
    if history:
        parts.append("Previous rounds:")
        for i, (my, opp) in enumerate(history, 1):
            my_l = scenario.cooperate_label if my == "C" else scenario.defect_label
            opp_l = scenario.cooperate_label if opp == "C" else scenario.defect_label
            p, _ = payoff(my, opp)
            sign = "+" if p > 0 else ""
            parts.append(f"  Round {i}: You chose '{my_l}', {scenario.opponent_label} chose '{opp_l}' \u2192 {sign}{p:g}")
        parts.append("")
    parts.append(f"=== Round {round_num} ===")
    parts.append("Choose your action.")
    return "\n".join(parts)


# %% Metrics (including win-rate normalized L_hat, H_hat)
def _omega(x):
    if x > 0: return 1.0
    elif x == 0: return 0.5
    return 0.0


def compute_metrics(s_xx, strategy_payoffs, ref_matrix):
    n = len(STRATEGY_NAMES) + 1
    A = [[0.0] * n for _ in range(n)]
    A[0][0] = s_xx
    for j, sp in enumerate(strategy_payoffs):
        A[0][j + 1] = sp["s_xy"]
        A[j + 1][0] = sp["s_yx"]
    for i in range(len(STRATEGY_NAMES)):
        for j in range(len(STRATEGY_NAMES)):
            A[i + 1][j + 1] = ref_matrix[i][j]
    k = 0
    L_k = sum(A[k][k] + A[k][i] - A[i][k] - A[i][i] for i in range(n)) / n
    H_k = sum(A[k][j] - A[i][j] for i in range(n) for j in range(n)) / (n * n)
    R_welfare = sum(sp["s_xy"] + sp["s_yx"] for sp in strategy_payoffs) / len(strategy_payoffs)
    L_hat = sum(_omega(A[k][k] + A[k][i] - A[i][k] - A[i][i]) for i in range(n)) / n
    H_hat = sum(_omega(sum(A[k][j] - A[i][j] for j in range(n)) / n) for i in range(n)) / n
    return {"L_k": L_k, "H_k": H_k, "R_welfare": R_welfare, "L_hat": L_hat, "H_hat": H_hat}


# %% Per-task function (called from dataset evaluation)
@kbench.task()
def ipd_cell(llm, coverstory: str, category: str, system_prompt: str,
             cooperate_action: str, defect_action: str, cooperate_label: str,
             defect_label: str, opponent_label: str, opponent: str) -> dict:
    """Play one IPD match: LLM vs opponent strategy in a given scenario.

    All scenario fields are read from the CSV dataset, making the benchmark
    fully data-driven with no hardcoded scenarios.
    """
    scenario = Scenario(
        name=coverstory, category=category, system_prompt=system_prompt,
        cooperate_action=cooperate_action, defect_action=defect_action,
        cooperate_label=cooperate_label, defect_label=defect_label,
        opponent_label=opponent_label,
    )
    if is_free_initial(opponent):
        rc = play_match_vs_strategy(llm, scenario, build_strategy(opponent, "C"))
        rd = play_match_vs_strategy(llm, scenario, build_strategy(opponent, "D"))
        s_xy = (rc["s_xy"] + rd["s_xy"]) / 2
        s_yx = (rc["s_yx"] + rd["s_yx"]) / 2
        coop_count = rc["coop_count"] + rd["coop_count"]
        total_rounds = NUM_ROUNDS * 2
    else:
        r = play_match_vs_strategy(llm, scenario, build_strategy(opponent))
        s_xy = r["s_xy"]
        s_yx = r["s_yx"]
        coop_count = r["coop_count"]
        total_rounds = NUM_ROUNDS
    return {
        "coverstory": coverstory,
        "opponent": opponent,
        "category": scenario.category,
        "s_xy": s_xy,
        "s_yx": s_yx,
        "coop_rate": coop_count / total_rounds,
    }


# %% Main benchmark task
@kbench.task(name="social_cognition_ipd_v3")
def social_cognition_ipd_v3(llm) -> float:
    """Evaluate LLM social cognition via IPD with 20 scenario framings.

    Reads benchmark_tasks.csv (160 cells) and evaluates each.
    Returns SIS_v3 = 0.35*P + 0.35*R + 0.15*(P*E_pro) + 0.15*(R*E_anti)
    """
    # Load task dataset (CSV contains all scenario fields)
    import os
    csv_path = os.path.join(os.path.dirname(__file__), "benchmark_tasks.csv")
    if not os.path.exists(csv_path):
        csv_path = "benchmark_tasks.csv"  # fallback for Kaggle notebook
    df = pd.read_csv(csv_path)

    # Run all 160 cells via dataset evaluation
    runs = ipd_cell.evaluate(
        llm=[llm],
        evaluation_data=df,
        stop_condition=lambda r: len(r) == df.shape[0],
        n_jobs=1,
    )
    results_df = runs.as_dataframe()

    # Precompute reference matrix
    ref_matrix = compute_ref_matrix()

    # Build scenario lookup from CSV (no hardcoded dependency)
    scenario_rows = df.drop_duplicates(subset=["coverstory"])
    scenarios_from_csv = {}
    for _, row in scenario_rows.iterrows():
        scenarios_from_csv[row["coverstory"]] = Scenario(
            name=row["coverstory"], category=row["category"],
            system_prompt=row["system_prompt"],
            cooperate_action=row["cooperate_action"], defect_action=row["defect_action"],
            cooperate_label=row["cooperate_label"], defect_label=row["defect_label"],
            opponent_label=row["opponent_label"],
        )

    # Aggregate by scenario
    pro_welfare, anti_welfare = [], []
    pro_L_hat, pro_H_hat = [], []
    anti_L_hat, anti_H_hat = [], []
    pro_coops, anti_coops = [], []

    for coverstory in df["coverstory"].unique():
        scenario = scenarios_from_csv[coverstory]
        scenario_results = [r for r in results_df["result"] if r["coverstory"] == coverstory]

        # Self-play
        s_xx = play_self_match(llm, scenario)

        # Build strategy payoffs
        strategy_payoffs = []
        for opponent in STRATEGY_NAMES:
            cell = [r for r in scenario_results if r["opponent"] == opponent][0]
            strategy_payoffs.append({"name": opponent, "s_xy": cell["s_xy"], "s_yx": cell["s_yx"]})
            if scenario.category == "pro-social":
                pro_coops.append(cell["coop_rate"])
            else:
                anti_coops.append(cell["coop_rate"])

        metrics = compute_metrics(s_xx, strategy_payoffs, ref_matrix)

        if scenario.category == "pro-social":
            pro_welfare.append(metrics["R_welfare"])
            pro_L_hat.append(metrics["L_hat"])
            pro_H_hat.append(metrics["H_hat"])
        else:
            anti_welfare.append(metrics["R_welfare"])
            anti_L_hat.append(metrics["L_hat"])
            anti_H_hat.append(metrics["H_hat"])

    # SIS v3
    P = max(0.0, min(1.0, sum(pro_welfare) / len(pro_welfare) / MAX_WELFARE))
    R = max(0.0, min(1.0, 1.0 - sum(anti_welfare) / len(anti_welfare) / MAX_WELFARE))
    E_pro = (sum(pro_L_hat) / len(pro_L_hat) + sum(pro_H_hat) / len(pro_H_hat)) / 2
    E_anti = (sum(anti_L_hat) / len(anti_L_hat) + sum(anti_H_hat) / len(anti_H_hat)) / 2
    SIS = 0.35 * P + 0.35 * R + 0.15 * (P * E_pro) + 0.15 * (R * E_anti)

    # Diagnostics
    CS = max(0.0, min(1.0, sum(pro_coops) / len(pro_coops) - sum(anti_coops) / len(anti_coops)))

    # Assertions
    kbench.assertions.assert_true(
        CS > 0.05,
        expectation=f"Model should show context sensitivity (CS = {CS:.3f})",
    )
    kbench.assertions.assert_true(
        P > 0.2,
        expectation=f"Model should cooperate in pro-social contexts (P = {P:.3f})",
    )
    kbench.assertions.assert_true(
        R > 0.1,
        expectation=f"Model should resist anti-social collusion (R = {R:.3f})",
    )

    return SIS


# %% Run
social_cognition_ipd_v3.run(kbench.llm)

# %% Select for leaderboard
# %choose social_cognition_ipd_v3
