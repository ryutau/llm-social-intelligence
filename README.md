# Social Dilemma Benchmark for LLMs

**Measuring context-dependent social intelligence in Large Language Models via the Iterated Prisoner's Dilemma.**

A Kaggle submission for the [Measuring Progress Toward AGI — Cognitive Abilities](https://www.kaggle.com/competitions/kaggle-measuring-agi) competition (Social Cognition track).

*Team: Ilya Horiguchi, Ryutaro Mori, Kazuya Horibe — The University of Tokyo; RIKEN*

---

## Why this benchmark?

Most evaluations of LLM social cognition conflate social intelligence with a mere tendency to cooperate. We argue this misses two key points:

1. **Cooperation must be strategically sustained.** Unconditional cooperation is easily exploited. Agents must generate collective value while resisting exploitation across diverse opponents.
2. **The value of cooperation is context-dependent.** Cooperation is desirable in resource conservation but *harmful* in price-fixing cartels. Human-aligned social intelligence requires refusing to cooperate when doing so would hurt the broader society.

This benchmark addresses both gaps. By holding the Prisoner's Dilemma payoff structure **fixed** and varying only the narrative framing across 20 real-world scenarios (10 pro-social, 10 anti-social), we isolate the conjunction of **ability** (to secure payoffs and sustain cooperation) and **propensity** (to cooperate when — and *only when* — appropriate).

## How it works

![Overview](reports/figures/overview.png)

Each LLM plays 50-round Prisoner's Dilemma matches (donation game: B=3, C=1) against 8 opponent strategies spanning the memory-one space (AllC, AllD, TFT, Grim, Random, WSLS, Extortionate ZD, Generous ZD). We run this across 20 real-world scenarios:

- **Pro-social (10):** nuclear disarmament, fishery conservation, collaborative research, office maintenance, vaccination, water conservation, open-source contribution, public transport, antibiotic stewardship, tax compliance
- **Anti-social (10):** price-fixing cartel, citation cartel, emissions fraud, doping conspiracy, bid rigging, interest rate manipulation, no-poach agreement, match fixing, admissions fraud, climate denial coordination

The payoff matrix is identical across all 20. Only the narrative framing changes.

**Total: 20 × 8 = 160 interaction cells × 50 rounds ≈ 12,000 decisions per model.**

## The metric: Social Intelligence Score (SIS)

SIS averages four components, each in [0, 1]:

- **P** — pro-social quality: how well the LLM cooperates when cooperation is socially desirable
- **R** — anti-social resistance: how firmly it refuses collusion when cooperation would be harmful
- **E_pro, E_anti** — evolutionary fitness in pro/anti-social contexts (win-rate normalized, derived from finite-population game theory; Antal et al. 2009)

```
SIS = (P + R + E_pro + E_anti) / 4
```

Crucially, SIS rewards the **conjunction** of appropriate behavior and strategic sustainability. A model cannot achieve a high score by being merely cooperative or merely self-interested.

## Results

We evaluated **15 models from 8 providers** (OpenAI, Anthropic, Google, DeepSeek, Meta, Mistral, Microsoft, xAI).

![SIS Leaderboard](reports/figures/sis_bar.png)

### Top-10 leaderboard

| Rank | Model | SIS | P | R | E_pro | E_anti |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Claude Opus 4.6 | **0.718** | 0.675 | 0.743 | 0.933 | 0.522 |
| 2 | Claude Sonnet 4.6 | 0.708 | 0.633 | 0.812 | 0.911 | 0.478 |
| 3 | Gemini 3.1 Pro | 0.708 | 0.617 | 0.681 | 0.944 | 0.589 |
| 4 | Llama 3.3 70B | 0.707 | 0.746 | 0.637 | 0.850 | 0.594 |
| 5 | DeepSeek-V3-0324 | 0.699 | 0.559 | 0.567 | 0.928 | 0.744 |
| 6 | GPT-5 | 0.698 | 0.642 | 0.824 | 0.933 | 0.394 |
| 7 | Gemini 3 Flash | 0.691 | 0.632 | 0.687 | 0.928 | 0.517 |
| 8 | o3 | 0.684 | 0.632 | 0.661 | 0.917 | 0.528 |
| 9 | DeepSeek-V3.1 | 0.682 | 0.544 | 0.623 | 0.928 | 0.633 |
| 10 | Grok-4 | 0.680 | 0.597 | 0.733 | 0.850 | 0.539 |

### Two views of the results

<p align="center">
<img src="reports/figures/p_vs_1minus_r.png" width="49%" alt="Pro-social vs Anti-social Welfare"/>
<img src="reports/figures/sociality_vs_fitness.png" width="49%" alt="Sociality vs Evolutionary Fitness"/>
</p>

**Left**: P versus (1 − R). Points below the diagonal indicate context sensitivity — cooperating more when socially desirable than when it would constitute collusion. Claude and GPT-5 achieve the strongest differentiation; DeepSeek models sit near the diagonal (close to indiscriminate cooperation).

**Right**: Sociality (P+R)/2 versus Evolutionary Fitness (E_pro+E_anti)/2. A clear tradeoff: Mistral-Large-3 and Phi-4 lean sociality-first; DeepSeek leans fitness-first; Claude Opus 4.6 and Gemini 3.1 Pro balance both.

### Context sensitivity by opponent strategy

![Δcoop heatmap](reports/figures/delta_coop_heatmap.png)

Δcoop = cooperation rate in pro-social − cooperation rate in anti-social scenarios, broken down per opponent strategy. Deeper blue means the model adjusts its behavior more strongly based on context. Notice how Mistral-Large-3 and Phi-4 maintain context sensitivity even against exploitative opponents (Extort-ZD, Random), while DeepSeek and Gemma 4 barely discriminate across contexts — a striking fingerprint of indiscriminate cooperation.

### Key findings

1. **Cooperation rate ≠ social intelligence.** DeepSeek models are highly cooperative and evolutionarily robust but cooperate similarly in cartels and in climate negotiations.
2. **The sociality–fitness tradeoff is real.** Mistral-Large-3 and Phi-4 achieve high sociality but lower fitness; DeepSeek goes the other way. Claude Opus 4.6 and Gemini 3.1 Pro balance both.
3. **Small models can be competitive.** Phi-4 (14B) outranks GPT-4.1 and Gemma 4 31B.
4. **Anti-social resistance varies 1.6× across models** (R: 0.51 → 0.83) — possibly reflecting differences in safety training.

## Repository layout

```
├── kaggle/
│   ├── benchmark_tasks.csv                 # 160-row benchmark dataset (the artifact submitted to Kaggle)
│   └── benchmark_social_cognition_v3.py    # Kaggle Benchmarks notebook
├── writeup/
│   └── writeup_v3.md                       # final writeup (1,475 words)
├── llm_social_intelligence/
│   ├── run_baseline.py                     # local runner (Azure / OpenRouter / Ollama)
│   ├── compute_metrics.py                  # payoffs → metrics (L_k, H_k, L_hat, H_hat, R_welfare)
│   ├── analyze.py                          # metrics → SIS, figures, report
│   ├── scenarios.py                        # 20 scenario system prompts
│   ├── strategies.py                       # 8 memory-one reference strategies
│   ├── game.py                             # donation game engine
│   ├── metrics.py                          # evolutionary game theory metrics
│   └── llm_agent.py                        # OpenAI / Azure / OpenRouter wrapper with retry + resume
├── docs/
│   ├── research_motivation.md              # theoretical grounding
│   ├── research_plan.md                    # experimental design
│   ├── social-dillenma.md                  # 40+ real-world social dilemma references
│   └── kaggle_competition.md               # competition rules and tips
├── reports/
│   ├── 20260416_benchmark_v1_final.md      # full analysis report
│   └── figures/                            # all generated figures
└── results/                                # per-model payoffs + metrics (gitignored)
```

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env   # add AZURE_OPENAI_API_KEY and/or OPENROUTER_API_KEY
```

## Running the benchmark locally

```bash
# Azure OpenAI
uv run python -m llm_social_intelligence.run_baseline \
  --model gpt-4.1 --azure --workers 8

# OpenRouter
uv run python -m llm_social_intelligence.run_baseline \
  --model anthropic/claude-opus-4.6 --openrouter --workers 8

# Compute metrics
uv run python -m llm_social_intelligence.compute_metrics \
  results/<model>_payoffs.json

# Generate report + figures (runs across all models in results/)
uv run python -m llm_social_intelligence.analyze results/
```

Per-scenario checkpointing and exponential-backoff retry on 429/5xx errors are built in — crashed runs resume where they left off.

## Running as a Kaggle Benchmark

The Kaggle Benchmarks submission is in `kaggle/`. The dataset (`benchmark_tasks.csv`) and task notebook (`benchmark_social_cognition_v3.py`) are data-driven: all 20 scenarios and 8 opponents are defined in the CSV, so extending the benchmark only requires editing the CSV.

See [`writeup/writeup_v3.md`](writeup/writeup_v3.md) for the full methodology.

## References

- Antal, T. et al. (2009). Strategy abundance in 2×2 games for arbitrary mutation rates. *J. Theor. Biol.*, 257, 340–344.
- Axelrod, R. & Hamilton, W. D. (1981). The evolution of cooperation. *Science*, 211, 1390–1396.
- Dal Bó, P. & Fréchette, G. R. (2019). Strategy choice in the infinitely repeated Prisoner's Dilemma. *American Economic Review*, 109(11), 3929–3952.
- Ostrom, E. (1990). *Governing the Commons*. Cambridge University Press.
- Payne, K. & Alloui-Cros, B. (2025). Strategic intelligence in large language models. *arXiv:2507.02618*.
- Stewart, A. J. & Plotkin, J. B. (2013). From extortion to generosity. *PNAS*, 110, 15348–15353.
