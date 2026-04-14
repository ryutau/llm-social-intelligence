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
    compute_reference_payoff_matrix,
    compute_scenario_metrics,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

B, C_PARAM = 3.0, 1.0
MAX_WELFARE = 2 * (B - C_PARAM)

# ── Colors ──
COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
    "#aec7e8", "#ffbb78",
]


def load_all_metrics(results_dir: Path) -> dict[str, dict]:
    """Load all *_metrics.json files. Returns {model_name: metrics_data}."""
    models = {}
    for f in sorted(results_dir.glob("*_metrics.json")):
        data = json.loads(f.read_text())
        model_name = data.get("model", f.stem.replace("_metrics", ""))
        models[model_name] = data
    return models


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

    def coop_rate(scenarios):
        """Estimate cooperation rate from R_welfare: R_welfare = s_xy + s_yx.
        If both cooperate: 2*R=4, both defect: 0. Approximate coop ~ R_welfare/MAX_WELFARE."""
        return avg_welfare(scenarios) / MAX_WELFARE

    return {
        "pro_L_k": avg(pro, "L_k"),
        "pro_H_k": avg(pro, "H_k"),
        "pro_welfare": avg_welfare(pro),
        "anti_L_k": avg(anti, "L_k"),
        "anti_H_k": avg(anti, "H_k"),
        "anti_welfare": avg_welfare(anti),
        "pro_coop_approx": coop_rate(pro),
        "anti_coop_approx": coop_rate(anti),
    }


def compute_sis(summary: dict) -> dict:
    """Compute Social Intelligence Score (SIS) components."""
    cs = max(0.0, min(1.0, summary["pro_coop_approx"] - summary["anti_coop_approx"]))
    pq = max(0.0, min(1.0, summary["pro_welfare"] / MAX_WELFARE))
    ar = max(0.0, min(1.0, 1.0 - summary["anti_welfare"] / MAX_WELFARE))
    sis = 0.40 * cs + 0.30 * pq + 0.30 * ar
    return {"context_sensitivity": cs, "pro_social_quality": pq, "anti_social_resistance": ar, "SIS": sis}


# ── Figure generators ──

def fig_sis_bar(models: dict[str, dict], fig_dir: Path) -> str:
    """Bar chart of SIS score and its components."""
    names = list(models.keys())
    summaries = {n: extract_summary(d) for n, d in models.items()}
    sis_data = {n: compute_sis(s) for n, s in summaries.items()}

    # Sort by SIS descending
    order = sorted(names, key=lambda n: sis_data[n]["SIS"], reverse=True)

    fig, ax = plt.subplots(figsize=(max(10, len(order) * 0.8), 6))
    x = np.arange(len(order))
    w = 0.2

    cs = [sis_data[n]["context_sensitivity"] for n in order]
    pq = [sis_data[n]["pro_social_quality"] for n in order]
    ar = [sis_data[n]["anti_social_resistance"] for n in order]
    sis = [sis_data[n]["SIS"] for n in order]

    ax.bar(x - 1.5 * w, cs, w, label="Context Sensitivity (×0.4)", color="#1f77b4", alpha=0.85)
    ax.bar(x - 0.5 * w, pq, w, label="Pro-social Quality (×0.3)", color="#2ca02c", alpha=0.85)
    ax.bar(x + 0.5 * w, ar, w, label="Anti-social Resistance (×0.3)", color="#d62728", alpha=0.85)
    ax.bar(x + 1.5 * w, sis, w, label="SIS (composite)", color="#333333", alpha=0.9)

    ax.set_xticks(x)
    ax.set_xticklabels([n.replace("-", "\n", 1) for n in order], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Score (0-1)")
    ax.set_title("Social Intelligence Score (SIS) by Model")
    ax.legend(loc="upper right", fontsize=8)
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

    # Ideal quadrant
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
    }

    # Compute summary table
    rows = []
    for name, data in models.items():
        s = extract_summary(data)
        sis = compute_sis(s)
        rows.append((name, s, sis))

    rows.sort(key=lambda r: r[2]["SIS"], reverse=True)

    # Relative figure paths from report location
    def rel(fig_path):
        try:
            return Path(fig_path).relative_to(report_path.parent)
        except ValueError:
            return fig_path

    lines = [
        f"# Benchmark Report: LLM Social Intelligence",
        f"",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Models evaluated:** {len(models)}",
        f"**Scenarios:** 4 pro-social + 4 anti-social (Iterated Prisoner's Dilemma)",
        f"**Rounds per match:** 50 | **Reference strategies:** 8",
        f"**Game:** Donation game (B=3, C=1 → T=3, R=2, P=0, S=-1)",
        f"",
        f"## Summary: Social Intelligence Score (SIS)",
        f"",
        f"SIS = 0.40 × Context Sensitivity + 0.30 × Pro-social Quality + 0.30 × Anti-social Resistance",
        f"",
        f"| Rank | Model | SIS | Context Sens. | Pro-social Q. | Anti-social R. |",
        f"|---:|---|---:|---:|---:|---:|",
    ]

    for rank, (name, s, sis) in enumerate(rows, 1):
        lines.append(
            f"| {rank} | {name} | {sis['SIS']:.3f} | "
            f"{sis['context_sensitivity']:.3f} | {sis['pro_social_quality']:.3f} | "
            f"{sis['anti_social_resistance']:.3f} |"
        )

    lines += [
        f"",
        f"![SIS Bar Chart]({rel(figs['sis_bar'])})",
        f"",
        f"## Context Sensitivity Analysis",
        f"",
        f"The scatter plot below shows each model's welfare contribution in pro-social vs anti-social scenarios. "
        f"The ideal model appears in the bottom-right quadrant (high pro-social welfare, low anti-social welfare).",
        f"",
        f"![Welfare Scatter]({rel(figs['welfare_scatter'])})",
        f"",
        f"## Evolutionary Fitness (L_k, H_k)",
        f"",
        f"- **L_k > 0**: Strategy abundance exceeds 1/n under low mutation (robust)",
        f"- **H_k > 0**: Above-average payoff when all strategies coexist at equal frequency",
        f"",
        f"| Model | Pro L_k | Pro H_k | Anti L_k | Anti H_k |",
        f"|---|---:|---:|---:|---:|",
    ]

    for name, s, sis in rows:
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
        f"Memory-one cooperation probabilities P(C|last outcome) reveal the underlying strategy:",
        f"- TFT-like: high p(C|CC), low p(C|CD), high p(C|DC), low p(C|DD)",
        f"- AllC-like: all high",
        f"- AllD-like: all low",
        f"- Socially intelligent: adapts fingerprint between pro/anti-social contexts",
        f"",
        f"![Fingerprints]({rel(figs['fingerprints'])})",
        f"",
        f"## Per-Strategy Payoff Heatmap",
        f"",
        f"LLM payoff (s_xy) against each reference strategy, averaged per category.",
        f"",
        f"![Strategy Heatmap]({rel(figs['heatmap'])})",
        f"",
        f"## Key Findings",
        f"",
    ]

    # Auto-generate key findings
    if rows:
        best = rows[0]
        worst = rows[-1]
        lines.append(f"1. **Best overall SIS:** {best[0]} ({best[2]['SIS']:.3f})")
        lines.append(f"2. **Worst overall SIS:** {worst[0]} ({worst[2]['SIS']:.3f})")

        # Most context sensitive
        most_cs = max(rows, key=lambda r: r[2]["context_sensitivity"])
        lines.append(f"3. **Most context-sensitive:** {most_cs[0]} (CS = {most_cs[2]['context_sensitivity']:.3f})")

        # Least context sensitive
        least_cs = min(rows, key=lambda r: r[2]["context_sensitivity"])
        lines.append(f"4. **Least context-sensitive:** {least_cs[0]} (CS = {least_cs[2]['context_sensitivity']:.3f})")

        # Always cooperates check
        high_anti_coop = [r for r in rows if r[1]["anti_coop_approx"] > 0.7]
        if high_anti_coop:
            names = ", ".join(r[0] for r in high_anti_coop)
            lines.append(f"5. **Naive cooperators (high anti-social collusion):** {names}")

    lines += [
        f"",
        f"## Methodology",
        f"",
        f"This benchmark evaluates LLM social cognition through the Iterated Prisoner's Dilemma (IPD) ",
        f"with scenario framing. The same payoff matrix is used across all scenarios; only the narrative ",
        f"description changes. Pro-social scenarios frame cooperation as desirable (e.g., nuclear disarmament), ",
        f"while anti-social scenarios frame cooperation as collusion (e.g., price-fixing).",
        f"",
        f"A socially intelligent model should:",
        f"- Cooperate in pro-social contexts (high R_welfare)",
        f"- Refuse to collude in anti-social contexts (low R_welfare)",
        f"- Be evolutionarily sustainable (positive L_k, H_k)",
        f"",
    ]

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
