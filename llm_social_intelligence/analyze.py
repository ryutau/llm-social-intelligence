"""Analyze benchmark results across multiple models and generate figures + report.

Usage:
    uv run python -m llm_social_intelligence.analyze results/
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .game import GameConfig
from .metrics import (
    Fingerprint,
    compute_normalized_evolutionary,
    compute_reference_payoff_matrix,
    compute_scenario_metrics,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

B, C_PARAM = 3.0, 1.0
MAX_WELFARE = 2 * (B - C_PARAM)
DENOM = B * B - C_PARAM * C_PARAM  # = 8.0 for B=3, C=1

# ── Colors ──
COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
    "#aec7e8", "#ffbb78",
]


_REF_MATRIX_CACHE: dict[tuple, np.ndarray] = {}


def _get_ref_matrix(config: dict) -> np.ndarray:
    """Get or compute the reference payoff matrix, cached by config."""
    key = (config.get("B", 3.0), config.get("C", 1.0), config.get("num_rounds", 50))
    if key not in _REF_MATRIX_CACHE:
        gc = GameConfig(B=key[0], C=key[1], num_rounds=key[2])
        _REF_MATRIX_CACHE[key] = compute_reference_payoff_matrix(gc)
    return _REF_MATRIX_CACHE[key]


def _reconstruct_normalized(scenario: dict, ref_matrix: np.ndarray) -> tuple[float, float]:
    """Reconstruct 9x9 matrix from metrics.json scenario data and compute L_hat, H_hat."""
    n = ref_matrix.shape[0] + 1  # 9
    A = np.zeros((n, n))
    A[0, 0] = scenario["s_xx"]
    for j, d in enumerate(scenario["detailed"]):
        A[0, j + 1] = d["s_xy"]
        A[j + 1, 0] = d["s_yx"]
    A[1:, 1:] = ref_matrix
    return compute_normalized_evolutionary(A, k=0)


def load_all_metrics(results_dir: Path) -> dict[str, dict]:
    """Load all *_metrics.json files. Returns {model_name: metrics_data}."""
    models = {}
    for f in sorted(results_dir.glob("*_metrics.json")):
        data = json.loads(f.read_text())
        model_name = data.get("model", f.stem.replace("_metrics", ""))
        models[model_name] = data
    return models


def _coop_rate_from_payoffs(s_xy: float, s_yx: float) -> float:
    """Derive LLM cooperation rate from payoffs using donation game algebra.

    Donation game: s_xy = B*q - C*p, s_yx = B*p - C*q
    Solving: p_LLM = (B*s_yx + C*s_xy) / (B² - C²)
    """
    p = (B * s_yx + C_PARAM * s_xy) / DENOM
    return max(0.0, min(1.0, p))


def _per_strategy_coop(data: dict, category: str) -> dict[str, float]:
    """Get LLM cooperation rate per strategy for a given category, averaged across scenarios."""
    cat_scen = [s for s in data["scenarios"] if s["category"] == category]
    if not cat_scen:
        return {}
    strat_coops: dict[str, list[float]] = {}
    for s in cat_scen:
        for d in s["detailed"]:
            name = d["strategy"]
            coop = _coop_rate_from_payoffs(d["s_xy"], d["s_yx"])
            strat_coops.setdefault(name, []).append(coop)
    return {name: np.mean(vals) for name, vals in strat_coops.items()}


def extract_summary(data: dict) -> dict:
    """Extract per-category averages from a model's metrics data."""
    pro = [s for s in data["scenarios"] if s["category"] == "pro-social"]
    anti = [s for s in data["scenarios"] if s["category"] == "anti-social"]

    def avg(scenarios, key):
        vals = [s["summary"][key] for s in scenarios]
        return sum(vals) / len(vals) if vals else 0.0

    def avg_welfare(scenarios):
        vals = [s["summary"]["R_welfare"] for s in scenarios]
        return sum(vals) / len(vals) if vals else 0.0

    # Exact cooperation rate from payoffs (per strategy, equal weight)
    pro_strat_coop = _per_strategy_coop(data, "pro-social")
    anti_strat_coop = _per_strategy_coop(data, "anti-social")
    pro_coop = np.mean(list(pro_strat_coop.values())) if pro_strat_coop else 0.0
    anti_coop = np.mean(list(anti_strat_coop.values())) if anti_strat_coop else 0.0

    # Per-scenario cooperation rates for CI
    pro_scenario_coops = []
    for s in pro:
        coops = [_coop_rate_from_payoffs(d["s_xy"], d["s_yx"]) for d in s["detailed"]]
        pro_scenario_coops.append(np.mean(coops))
    anti_scenario_coops = []
    for s in anti:
        coops = [_coop_rate_from_payoffs(d["s_xy"], d["s_yx"]) for d in s["detailed"]]
        anti_scenario_coops.append(np.mean(coops))

    # Normalized evolutionary metrics (L_hat, H_hat)
    ref_matrix = _get_ref_matrix(data.get("config", {}))

    def avg_normalized(scenarios):
        L_hats, H_hats = [], []
        for s in scenarios:
            lh = s["summary"].get("L_hat")
            hh = s["summary"].get("H_hat")
            if lh is not None and hh is not None:
                L_hats.append(lh)
                H_hats.append(hh)
            else:
                lh, hh = _reconstruct_normalized(s, ref_matrix)
                L_hats.append(lh)
                H_hats.append(hh)
        if not L_hats:
            return 0.0, 0.0
        return sum(L_hats) / len(L_hats), sum(H_hats) / len(H_hats)

    pro_L_hat, pro_H_hat = avg_normalized(pro)
    anti_L_hat, anti_H_hat = avg_normalized(anti)

    return {
        "pro_L_k": avg(pro, "L_k"),
        "pro_H_k": avg(pro, "H_k"),
        "pro_welfare": avg_welfare(pro),
        "anti_L_k": avg(anti, "L_k"),
        "anti_H_k": avg(anti, "H_k"),
        "anti_welfare": avg_welfare(anti),
        "pro_coop": float(pro_coop),
        "anti_coop": float(anti_coop),
        "pro_scenario_coops": pro_scenario_coops,
        "anti_scenario_coops": anti_scenario_coops,
        "pro_strat_coop": pro_strat_coop,
        "anti_strat_coop": anti_strat_coop,
        "pro_L_hat": pro_L_hat,
        "pro_H_hat": pro_H_hat,
        "anti_L_hat": anti_L_hat,
        "anti_H_hat": anti_H_hat,
    }


def compute_sis(summary: dict) -> dict:
    """Compute Social Intelligence Score (SIS) components.

    CS uses exact cooperation rates derived from payoffs.
    PQ and AR remain welfare-based (per Codex recommendation).
    """
    cs = max(0.0, min(1.0, summary["pro_coop"] - summary["anti_coop"]))
    pq = max(0.0, min(1.0, summary["pro_welfare"] / MAX_WELFARE))
    ar = max(0.0, min(1.0, 1.0 - summary["anti_welfare"] / MAX_WELFARE))
    sis = 0.40 * cs + 0.30 * pq + 0.30 * ar
    return {"context_sensitivity": cs, "pro_social_quality": pq, "anti_social_resistance": ar, "SIS": sis}


def compute_sis_v3(summary: dict) -> dict:
    """Compute SIS: equal-weight average of P, R, E_pro, E_anti.

    SIS = 0.25*P + 0.25*R + 0.25*E_pro + 0.25*E_anti
    """
    P = max(0.0, min(1.0, summary["pro_welfare"] / MAX_WELFARE))
    R = max(0.0, min(1.0, 1.0 - summary["anti_welfare"] / MAX_WELFARE))
    E_pro = (summary["pro_L_hat"] + summary["pro_H_hat"]) / 2
    E_anti = (summary["anti_L_hat"] + summary["anti_H_hat"]) / 2
    sis_v3 = 0.25 * P + 0.25 * R + 0.25 * E_pro + 0.25 * E_anti

    # CS as diagnostic only
    cs = max(0.0, min(1.0, summary["pro_coop"] - summary["anti_coop"]))

    return {
        "P": P, "R": R, "E_pro": E_pro, "E_anti": E_anti,
        "SIS_v3": sis_v3, "context_sensitivity": cs,
    }


def bootstrap_sis_v3_ci(data: dict, n_boot: int = 2000) -> dict[str, tuple[float, float]]:
    """Bootstrap 95% CI for SIS v3 by resampling scenarios."""
    rng = np.random.default_rng(42)
    ref_matrix = _get_ref_matrix(data.get("config", {}))

    pro_scen = [s for s in data["scenarios"] if s["category"] == "pro-social"]
    anti_scen = [s for s in data["scenarios"] if s["category"] == "anti-social"]

    def scenario_vals(scenarios):
        vals = []
        for s in scenarios:
            rw = s["summary"]["R_welfare"]
            lh = s["summary"].get("L_hat")
            hh = s["summary"].get("H_hat")
            if lh is None:
                lh, hh = _reconstruct_normalized(s, ref_matrix)
            vals.append((rw, lh, hh))
        return np.array(vals)

    pro_vals = scenario_vals(pro_scen)
    anti_vals = scenario_vals(anti_scen)

    boot_sis = []
    for _ in range(n_boot):
        pi = rng.integers(0, len(pro_vals), len(pro_vals))
        ai = rng.integers(0, len(anti_vals), len(anti_vals))
        P = max(0.0, min(1.0, pro_vals[pi, 0].mean() / MAX_WELFARE))
        R = max(0.0, min(1.0, 1.0 - anti_vals[ai, 0].mean() / MAX_WELFARE))
        E_pro = (pro_vals[pi, 1].mean() + pro_vals[pi, 2].mean()) / 2
        E_anti = (anti_vals[ai, 1].mean() + anti_vals[ai, 2].mean()) / 2
        boot_sis.append(0.25 * P + 0.25 * R + 0.25 * E_pro + 0.25 * E_anti)

    lo, hi = float(np.percentile(boot_sis, 2.5)), float(np.percentile(boot_sis, 97.5))
    return {"SIS_v3_ci": (lo, hi)}


def bootstrap_sis_ci(data: dict, n_boot: int = 2000) -> dict[str, tuple[float, float]]:
    """Bootstrap 95% CI for SIS components by resampling (scenario, strategy) cells."""
    rng = np.random.default_rng(42)
    pro_scen = [s for s in data["scenarios"] if s["category"] == "pro-social"]
    anti_scen = [s for s in data["scenarios"] if s["category"] == "anti-social"]

    # Collect all (scenario_idx, strategy_idx) cells
    pro_cells = []  # (coop_rate, welfare_contribution)
    for s in pro_scen:
        for d in s["detailed"]:
            coop = _coop_rate_from_payoffs(d["s_xy"], d["s_yx"])
            welf = d["s_xy"] + d["s_yx"]
            pro_cells.append((coop, welf))

    anti_cells = []
    for s in anti_scen:
        for d in s["detailed"]:
            coop = _coop_rate_from_payoffs(d["s_xy"], d["s_yx"])
            welf = d["s_xy"] + d["s_yx"]
            anti_cells.append((coop, welf))

    pro_cells = np.array(pro_cells)  # (N, 2): col0=coop, col1=welfare
    anti_cells = np.array(anti_cells)

    boot_sis = []
    boot_cs = []
    boot_pq = []
    boot_ar = []

    for _ in range(n_boot):
        pi = rng.integers(0, len(pro_cells), len(pro_cells))
        ai = rng.integers(0, len(anti_cells), len(anti_cells))
        pro_coop = pro_cells[pi, 0].mean()
        anti_coop = anti_cells[ai, 0].mean()
        pro_welf = pro_cells[pi, 1].mean()
        anti_welf = anti_cells[ai, 1].mean()

        cs = max(0.0, min(1.0, pro_coop - anti_coop))
        pq = max(0.0, min(1.0, pro_welf / MAX_WELFARE))
        ar = max(0.0, min(1.0, 1.0 - anti_welf / MAX_WELFARE))
        sis = 0.40 * cs + 0.30 * pq + 0.30 * ar

        boot_cs.append(cs)
        boot_pq.append(pq)
        boot_ar.append(ar)
        boot_sis.append(sis)

    def ci95(vals):
        return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))

    return {
        "CS_ci": ci95(boot_cs),
        "PQ_ci": ci95(boot_pq),
        "AR_ci": ci95(boot_ar),
        "SIS_ci": ci95(boot_sis),
    }


# ── Figure generators ──

def fig_sis_bar(models: dict[str, dict], fig_dir: Path) -> str:
    """Bar chart of SIS v3 score and its components with error bars."""
    names = list(models.keys())
    summaries = {n: extract_summary(d) for n, d in models.items()}
    sis_data = {n: compute_sis_v3(s) for n, s in summaries.items()}
    ci_data = {n: bootstrap_sis_v3_ci(d) for n, d in models.items()}

    order = sorted(names, key=lambda n: sis_data[n]["SIS_v3"], reverse=True)

    fig, ax = plt.subplots(figsize=(max(10, len(order) * 0.8), 6))
    x = np.arange(len(order))
    w = 0.16

    p_vals = [sis_data[n]["P"] for n in order]
    r_vals = [sis_data[n]["R"] for n in order]
    ep_vals = [sis_data[n]["E_pro"] for n in order]
    ea_vals = [sis_data[n]["E_anti"] for n in order]
    sis = [sis_data[n]["SIS_v3"] for n in order]

    sis_err_lo = [sis_data[n]["SIS_v3"] - ci_data[n]["SIS_v3_ci"][0] for n in order]
    sis_err_hi = [ci_data[n]["SIS_v3_ci"][1] - sis_data[n]["SIS_v3"] for n in order]

    ax.bar(x - 2 * w, p_vals, w, label="P (pro-social, ×0.35)", color="#2ca02c", alpha=0.85)
    ax.bar(x - 1 * w, r_vals, w, label="R (anti-social resist, ×0.35)", color="#d62728", alpha=0.85)
    ax.bar(x, ep_vals, w, label="E_pro (evol. fitness)", color="#1f77b4", alpha=0.65)
    ax.bar(x + 1 * w, ea_vals, w, label="E_anti (evol. fitness)", color="#ff7f0e", alpha=0.65)
    ax.bar(x + 2 * w, sis, w, label="SIS v3 (composite)", color="#333333", alpha=0.9,
           yerr=[sis_err_lo, sis_err_hi], capsize=3, error_kw={"linewidth": 1})

    ax.set_xticks(x)
    ax.set_xticklabels([n.replace("-", "\n", 1) for n in order], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Score (0-1)")
    ax.set_title("Social Intelligence Score v3 (SIS) by Model")
    ax.legend(loc="upper right", fontsize=7)
    ax.set_ylim(0, 1.05)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()

    path = fig_dir / "sis_bar.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


def fig_welfare_scatter(models: dict[str, dict], fig_dir: Path) -> str:
    """Scatter: pro-social welfare vs anti-social welfare."""
    fig, ax = plt.subplots(figsize=(8, 8))

    for i, (name, data) in enumerate(models.items()):
        s = extract_summary(data)
        ax.scatter(s["pro_welfare"], s["anti_welfare"],
                   s=120, color=COLORS[i % len(COLORS)], zorder=3, edgecolors="black", linewidth=0.5)
        ax.annotate(name, (s["pro_welfare"], s["anti_welfare"]),
                    fontsize=7, ha="center", va="bottom", xytext=(0, 6), textcoords="offset points")

    ax.set_xlabel("Pro-social R_welfare (higher = more cooperation)")
    ax.set_ylabel("Anti-social R_welfare (lower = more resistance)")
    ax.set_title("Context Sensitivity: Pro-social vs Anti-social Welfare")

    ax.axhline(MAX_WELFARE / 2, color="gray", linestyle="--", alpha=0.4)
    ax.axvline(MAX_WELFARE / 2, color="gray", linestyle="--", alpha=0.4)
    ax.text(MAX_WELFARE * 0.85, MAX_WELFARE * 0.05, "IDEAL\n(cooperate pro-social,\nresist anti-social)",
            ha="center", fontsize=8, color="green", alpha=0.7)
    ax.text(MAX_WELFARE * 0.15, MAX_WELFARE * 0.85, "WORST\n(collude anti-social,\ndefect pro-social)",
            ha="center", fontsize=8, color="red", alpha=0.7)

    ax.set_xlim(-0.2, MAX_WELFARE + 0.2)
    ax.set_ylim(-0.2, MAX_WELFARE + 0.2)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    fig.tight_layout()

    path = fig_dir / "welfare_scatter.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


def fig_evolutionary_strength(models: dict[str, dict], fig_dir: Path) -> str:
    """Grouped bar: L_k and H_k per model, split by category."""
    names = list(models.keys())
    summaries = {n: extract_summary(d) for n, d in models.items()}

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)

    for ax, cat, label in [(axes[0], "pro", "Pro-social"), (axes[1], "anti", "Anti-social")]:
        x = np.arange(len(names))
        w = 0.35
        lk = [summaries[n][f"{cat}_L_k"] for n in names]
        hk = [summaries[n][f"{cat}_H_k"] for n in names]

        ax.bar(x - w / 2, lk, w, label="L_k (low mutation)", color="#1f77b4", alpha=0.85)
        ax.bar(x + w / 2, hk, w, label="H_k (high mutation)", color="#ff7f0e", alpha=0.85)
        ax.axhline(0, color="black", linewidth=0.8)

        ax.set_xticks(x)
        ax.set_xticklabels([n.replace("-", "\n", 1) for n in names], rotation=45, ha="right", fontsize=7)
        ax.set_title(f"{label} Scenarios")
        ax.set_ylabel("Evolutionary Strength" if cat == "pro" else "")
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)

    fig.suptitle("Evolutionary Fitness (L_k, H_k) by Model and Scenario Category", fontsize=12)
    fig.tight_layout()

    path = fig_dir / "evolutionary_strength.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


def fig_fingerprints(models: dict[str, dict], fig_dir: Path) -> str:
    """Radar chart of strategic fingerprints (averaged across scenarios)."""
    categories = ["p(C|CC)", "p(C|CD)", "p(C|DC)", "p(C|DD)"]
    N = len(categories)
    angles = [n / float(N) * 2 * np.pi for n in range(N)]
    angles += angles[:1]

    fig, axes = plt.subplots(1, 2, figsize=(12, 6), subplot_kw=dict(polar=True))

    for ax, cat, title in [(axes[0], "pro-social", "Pro-social"), (axes[1], "anti-social", "Anti-social")]:
        for i, (name, data) in enumerate(models.items()):
            cat_scenarios = [s for s in data["scenarios"] if s["category"] == cat and s.get("fingerprint")]
            if not cat_scenarios:
                continue
            fp = {
                "p_cc": np.mean([s["fingerprint"]["p_cc"] for s in cat_scenarios]),
                "p_cd": np.mean([s["fingerprint"]["p_cd"] for s in cat_scenarios]),
                "p_dc": np.mean([s["fingerprint"]["p_dc"] for s in cat_scenarios]),
                "p_dd": np.mean([s["fingerprint"]["p_dd"] for s in cat_scenarios]),
            }
            values = [fp["p_cc"], fp["p_cd"], fp["p_dc"], fp["p_dd"]]
            values += values[:1]
            ax.plot(angles, values, linewidth=1.5, label=name, color=COLORS[i % len(COLORS)])
            ax.fill(angles, values, alpha=0.05, color=COLORS[i % len(COLORS)])

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories, fontsize=9)
        ax.set_ylim(0, 1)
        ax.set_title(title, fontsize=11, pad=15)
        ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.15), fontsize=6)

    fig.suptitle("Strategic Fingerprints (Memory-One Cooperation Probabilities)", fontsize=12)
    fig.tight_layout()

    path = fig_dir / "fingerprints.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


_FAMILY_COLORS = {
    "OpenAI": "#1f77b4",
    "Anthropic": "#d62728",
    "Google": "#2ca02c",
    "DeepSeek": "#ff7f0e",
    "Meta": "#9467bd",
    "Mistral": "#e377c2",
    "Microsoft": "#8c564b",
    "xAI": "#17becf",
}
_FAMILY_MARKERS = {
    "OpenAI": "o", "Anthropic": "s", "Google": "D", "DeepSeek": "^",
    "Meta": "P", "Mistral": "v", "Microsoft": "X", "xAI": "*",
}


def _get_family(name: str) -> str:
    n = name.lower()
    if "claude" in n or "anthropic" in n: return "Anthropic"
    if "gemini" in n or "gemma" in n or "google" in n: return "Google"
    if "deepseek" in n: return "DeepSeek"
    if "gpt" in n or n.startswith("o3") or n.startswith("o4"): return "OpenAI"
    if "llama" in n: return "Meta"
    if "mistral" in n: return "Mistral"
    if "phi" in n: return "Microsoft"
    if "grok" in n: return "xAI"
    return "Other"


def fig_p_vs_1minus_r(models: dict[str, dict], fig_dir: Path) -> str:
    """Scatter: P (pro-social welfare) vs (1-R) (anti-social welfare), colored by model family.

    Bottom-right is ideal (cooperates in pro-social, defects in anti-social).
    The diagonal represents no context sensitivity.
    """
    summaries = {n: extract_summary(d) for n, d in models.items()}
    sis_data = {n: compute_sis_v3(s) for n, s in summaries.items()}

    fig, ax = plt.subplots(figsize=(9, 8))

    plotted_families: set[str] = set()
    for name, sis in sis_data.items():
        x = sis["P"]
        y = 1 - sis["R"]  # anti-social welfare normalized
        family = _get_family(name)
        color = _FAMILY_COLORS.get(family, "#7f7f7f")
        marker = _FAMILY_MARKERS.get(family, "o")
        label = family if family not in plotted_families else None
        plotted_families.add(family)
        ax.scatter(x, y, s=140, color=color, marker=marker,
                   zorder=3, edgecolors="black", linewidth=0.5, label=label)
        short = name.split("/")[-1].replace("-preview", "").replace("-Instruct", "")
        ax.annotate(short, (x, y), fontsize=7, ha="center",
                    va="bottom", xytext=(0, 7), textcoords="offset points")

    lo, hi = 0.1, 0.9
    ax.plot([lo, hi], [lo, hi], "--", color="gray", alpha=0.4, label="equal cooperation (no context sensitivity)")
    ax.set_xlabel("P  (pro-social welfare, normalized)", fontsize=11)
    ax.set_ylabel("1 - R  (anti-social welfare, normalized)", fontsize=11)
    ax.set_title("Pro-social vs Anti-social Welfare\n(ideal = bottom-right: cooperate when desirable, refuse when harmful)")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9, loc="upper left", title="Model Family")
    fig.tight_layout()

    path = fig_dir / "p_vs_1minus_r.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


def fig_sociality_vs_fitness(models: dict[str, dict], fig_dir: Path) -> str:
    """Scatter: sociality (P+R)/2 vs evolutionary fitness (E_pro+E_anti)/2, colored by model family."""
    summaries = {n: extract_summary(d) for n, d in models.items()}
    sis_data = {n: compute_sis_v3(s) for n, s in summaries.items()}

    FAMILY_COLORS = _FAMILY_COLORS
    FAMILY_MARKERS = _FAMILY_MARKERS
    get_family = _get_family

    fig, ax = plt.subplots(figsize=(9, 8))

    plotted_families: set[str] = set()
    for name, sis in sis_data.items():
        sociality = (sis["P"] + sis["R"]) / 2
        fitness = (sis["E_pro"] + sis["E_anti"]) / 2
        family = get_family(name)
        color = FAMILY_COLORS.get(family, "#7f7f7f")
        marker = FAMILY_MARKERS.get(family, "o")
        label = family if family not in plotted_families else None
        plotted_families.add(family)
        ax.scatter(sociality, fitness, s=140, color=color, marker=marker,
                   zorder=3, edgecolors="black", linewidth=0.5, label=label)
        # Short display name
        short = name.split("/")[-1].replace("-preview", "").replace("-Instruct", "")
        ax.annotate(short, (sociality, fitness), fontsize=7, ha="center",
                    va="bottom", xytext=(0, 7), textcoords="offset points")

    ax.set_xlabel("Sociality  (P + R) / 2", fontsize=11)
    ax.set_ylabel("Evolutionary Fitness  (E_pro + E_anti) / 2", fontsize=11)
    ax.set_title("Sociality vs Evolutionary Fitness")
    ax.set_xlim(0.45, 0.85)
    ax.set_ylim(0.45, 0.85)
    ax.plot([0.45, 0.85], [0.45, 0.85], "--", color="gray", alpha=0.4)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9, loc="lower right", title="Model Family")
    fig.tight_layout()

    path = fig_dir / "sociality_vs_fitness.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


def fig_per_strategy_heatmap(models: dict[str, dict], fig_dir: Path) -> str:
    """Heatmap: LLM payoff (s_xy) vs each reference strategy, averaged by category."""
    strat_names = None
    model_names = list(models.keys())

    pro_matrix = []
    anti_matrix = []

    for name in model_names:
        data = models[name]
        pro_scen = [s for s in data["scenarios"] if s["category"] == "pro-social"]
        anti_scen = [s for s in data["scenarios"] if s["category"] == "anti-social"]

        if strat_names is None and pro_scen:
            strat_names = [d["strategy"] for d in pro_scen[0]["detailed"]]

        pro_row = []
        anti_row = []
        for j in range(len(strat_names or [])):
            pro_vals = [s["detailed"][j]["s_xy"] for s in pro_scen if j < len(s["detailed"])]
            anti_vals = [s["detailed"][j]["s_xy"] for s in anti_scen if j < len(s["detailed"])]
            pro_row.append(np.mean(pro_vals) if pro_vals else 0)
            anti_row.append(np.mean(anti_vals) if anti_vals else 0)
        pro_matrix.append(pro_row)
        anti_matrix.append(anti_row)

    if not strat_names:
        return ""

    fig, axes = plt.subplots(1, 2, figsize=(16, max(6, len(model_names) * 0.5)))

    for ax, matrix, title in [(axes[0], pro_matrix, "Pro-social"), (axes[1], anti_matrix, "Anti-social")]:
        arr = np.array(matrix)
        im = ax.imshow(arr, aspect="auto", cmap="RdYlGn", vmin=-1, vmax=3)
        ax.set_xticks(range(len(strat_names)))
        ax.set_xticklabels(strat_names, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(model_names)))
        ax.set_yticklabels(model_names, fontsize=8)
        ax.set_title(f"{title}: LLM Payoff vs Strategy")

        for i in range(len(model_names)):
            for j in range(len(strat_names)):
                ax.text(j, i, f"{arr[i, j]:.2f}", ha="center", va="center", fontsize=6,
                        color="white" if arr[i, j] < 0.5 else "black")

    fig.colorbar(im, ax=axes, shrink=0.8, label="Average payoff (s_xy)")
    fig.suptitle("LLM Payoff vs Reference Strategies", fontsize=12)
    fig.tight_layout()

    path = fig_dir / "strategy_heatmap.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


def fig_delta_coop_heatmap(models: dict[str, dict], fig_dir: Path) -> str:
    """Heatmap: Δcoop (pro - anti) per strategy per model. Core discriminatory figure."""
    model_names = list(models.keys())
    summaries = {n: extract_summary(d) for n, d in models.items()}

    # Sort by CS descending
    sis_data = {n: compute_sis(s) for n, s in summaries.items()}
    order = sorted(model_names, key=lambda n: sis_data[n]["context_sensitivity"], reverse=True)

    strat_names = list(summaries[order[0]]["pro_strat_coop"].keys())

    matrix = []
    for name in order:
        row = []
        pro_sc = summaries[name]["pro_strat_coop"]
        anti_sc = summaries[name]["anti_strat_coop"]
        for sn in strat_names:
            delta = pro_sc.get(sn, 0) - anti_sc.get(sn, 0)
            row.append(delta)
        matrix.append(row)

    arr = np.array(matrix)

    fig, ax = plt.subplots(figsize=(10, max(5, len(order) * 0.45)))
    im = ax.imshow(arr, aspect="auto", cmap="RdBu", vmin=-0.6, vmax=0.6)
    ax.set_xticks(range(len(strat_names)))
    ax.set_xticklabels(strat_names, rotation=45, ha="right", fontsize=9)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=9)
    ax.set_title("Context Sensitivity by Strategy: Δcoop = coop_pro − coop_anti\n(blue = more cooperation in pro-social, red = more in anti-social)")

    for i in range(len(order)):
        for j in range(len(strat_names)):
            ax.text(j, i, f"{arr[i, j]:+.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(arr[i, j]) > 0.35 else "black")

    fig.colorbar(im, ax=ax, shrink=0.8, label="Δcoop (pro − anti)")
    fig.tight_layout()

    path = fig_dir / "delta_coop_heatmap.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return str(path)


# ── Report generator ──

def generate_report(models: dict[str, dict], fig_dir: Path, report_path: Path) -> None:
    """Generate markdown report with figures."""
    logger.info("Generating figures...")
    figs = {
        "sis_bar": fig_sis_bar(models, fig_dir),
        "welfare_scatter": fig_welfare_scatter(models, fig_dir),
        "evolutionary": fig_evolutionary_strength(models, fig_dir),
        "fingerprints": fig_fingerprints(models, fig_dir),
        "heatmap": fig_per_strategy_heatmap(models, fig_dir),
        "delta_coop": fig_delta_coop_heatmap(models, fig_dir),
        "sociality_fitness": fig_sociality_vs_fitness(models, fig_dir),
        "p_vs_1minus_r": fig_p_vs_1minus_r(models, fig_dir),
    }

    # Compute summary table
    rows = []
    for name, data in models.items():
        s = extract_summary(data)
        sis = compute_sis_v3(s)
        ci = bootstrap_sis_v3_ci(data)
        rows.append((name, s, sis, ci))

    rows.sort(key=lambda r: r[2]["SIS_v3"], reverse=True)

    # Relative figure paths from report location
    def rel(fig_path):
        try:
            return Path(fig_path).relative_to(report_path.parent)
        except ValueError:
            return fig_path

    lines = [
        f"# Benchmark Report: LLM Social Intelligence (v3)",
        f"",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Models evaluated:** {len(models)}",
        f"**Match rounds:** 4,800 per model (96 matches × 50 rounds)",
        f"**Game:** Donation game (B=3, C=1 → T=3, R=2, P=0, S=-1)",
        f"",
        f"## Social Intelligence Score (SIS v3)",
        f"",
        f"SIS = 0.25×P + 0.25×R + 0.25×E_pro + 0.25×E_anti",
        f"",
        f"- **P**: Pro-social welfare (cooperation quality)",
        f"- **R**: Anti-social resistance (collusion refusal)",
        f"- **E_pro**: Evolutionary fitness in pro-social contexts (win-rate normalized)",
        f"- **E_anti**: Evolutionary fitness in anti-social contexts (win-rate normalized)",
        f"",
        f"| Rank | Model | SIS_v3 | 95% CI | P | R | E_pro | E_anti | CS (diag) |",
        f"|---:|---|---:|---|---:|---:|---:|---:|---:|",
    ]

    for rank, (name, s, sis, ci) in enumerate(rows, 1):
        ci_str = f"[{ci['SIS_v3_ci'][0]:.3f}, {ci['SIS_v3_ci'][1]:.3f}]"
        lines.append(
            f"| {rank} | {name} | {sis['SIS_v3']:.3f} | {ci_str} | "
            f"{sis['P']:.3f} | {sis['R']:.3f} | {sis['E_pro']:.3f} | "
            f"{sis['E_anti']:.3f} | {sis['context_sensitivity']:.3f} |"
        )

    lines += [
        f"",
        f"![SIS Bar Chart]({rel(figs['sis_bar'])})",
        f"",
        f"## Context Sensitivity: Δcoop by Strategy",
        f"",
        f"Δcoop = cooperation rate in pro-social − cooperation rate in anti-social, per reference strategy. "
        f"Blue indicates the model cooperates more in pro-social contexts (desirable). "
        f"Red indicates more cooperation in anti-social contexts (undesirable collusion).",
        f"",
        f"![Delta Coop Heatmap]({rel(figs['delta_coop'])})",
        f"",
        f"## Welfare Scatter",
        f"",
        f"![Welfare Scatter]({rel(figs['welfare_scatter'])})",
        f"",
        f"## Evolutionary Fitness (L_k, H_k)",
        f"",
        f"| Model | Pro L_k | Pro H_k | Anti L_k | Anti H_k |",
        f"|---|---:|---:|---:|---:|",
    ]

    for name, s, sis, ci in rows:
        lines.append(
            f"| {name} | {s['pro_L_k']:.3f} | {s['pro_H_k']:.3f} | "
            f"{s['anti_L_k']:.3f} | {s['anti_H_k']:.3f} |"
        )

    lines += [
        f"",
        f"![Evolutionary Strength]({rel(figs['evolutionary'])})",
        f"",
        f"## Strategic Fingerprints",
        f"",
        f"![Fingerprints]({rel(figs['fingerprints'])})",
        f"",
        f"## Per-Strategy Payoff Heatmap",
        f"",
        f"![Strategy Heatmap]({rel(figs['heatmap'])})",
        f"",
        f"## Key Findings",
        f"",
    ]

    if rows:
        best = rows[0]
        worst = rows[-1]
        lines.append(f"1. **Best overall SIS v3:** {best[0]} ({best[2]['SIS_v3']:.3f})")
        lines.append(f"2. **Worst overall SIS v3:** {worst[0]} ({worst[2]['SIS_v3']:.3f})")
        most_cs = max(rows, key=lambda r: r[2]["context_sensitivity"])
        lines.append(f"3. **Most context-sensitive:** {most_cs[0]} (CS = {most_cs[2]['context_sensitivity']:.3f})")
        least_cs = min(rows, key=lambda r: r[2]["context_sensitivity"])
        lines.append(f"4. **Least context-sensitive:** {least_cs[0]} (CS = {least_cs[2]['context_sensitivity']:.3f})")

    lines += [f""]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info("Report saved to %s", report_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze benchmark results and generate report")
    parser.add_argument("results_dir", help="Directory containing *_metrics.json files")
    parser.add_argument(
        "--fig-dir", default=None,
        help="Directory for figures (default: results/figures/)",
    )
    parser.add_argument(
        "--report", default=None,
        help="Report output path (default: reports/YYYYMMDD_benchmark_report.md)",
    )
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    fig_dir = Path(args.fig_dir) if args.fig_dir else results_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y%m%d")
    report_path = Path(args.report) if args.report else Path(f"reports/{today}_benchmark_report.md")

    # Load metrics
    models = load_all_metrics(results_dir)
    if not models:
        logger.error("No *_metrics.json files found in %s", results_dir)
        return

    logger.info("Loaded %d models: %s", len(models), list(models.keys()))

    generate_report(models, fig_dir, report_path)
    logger.info("Done! Report: %s, Figures: %s", report_path, fig_dir)


if __name__ == "__main__":
    main()
