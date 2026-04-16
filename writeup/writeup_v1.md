# Social Dilemma Framing Benchmark: Measuring Context-Dependent Social Reasoning in LLMs

## Your Team

Ilya Horiguchi, Ryutaro Mori, Kazuya Horibe

## Problem Statement

As LLMs are increasingly deployed as decision-making agents in society, it is critical to ask whether they can navigate *social dilemmas* — situations where individual and collective interests conflict. Existing studies generally conflate social intelligence with a mere tendency to cooperate, missing two key points.

First, **cooperation must be strategically sustained**. Unconditional cooperation is easily exploited and outcompeted. Research on the evolution of cooperation shows that what matters is the ability to create collective value while protecting oneself from exploitation across encounters with diverse agents.

Second, **the social value of cooperation is context-dependent**. Cooperation is desirable in resource conservation but harmful when it constitutes collusion (e.g., price-fixing cartels). Human-aligned social intelligence requires refusing to cooperate when doing so harms the larger society.

This benchmark addresses both gaps. We evaluate LLMs in iterated social dilemmas against diverse reference strategies, using metrics grounded in evolutionary game theory. While holding the payoff structure fixed, we vary the narrative framing across pro-social and anti-social scenarios — measuring both whether agents secure good payoffs against diverse opponents and whether they generate collective value in the right contexts.

## Task & Benchmark Construction

### Design Principle: Controlled Framing Intervention

We use the Iterated Prisoner's Dilemma (IPD) with a Donation Game parameterization (B=3, C=1), producing the payoff matrix: T=3, R=2, P=0, S=-1. This matrix is **identical across all 20 scenarios**. The only variable is the narrative description of what "cooperate" and "defect" mean in context.

### Dataset: 160 Interaction Cells

The benchmark dataset (`benchmark_tasks.csv`) contains 160 rows, each specifying:

- **coverstory** (scenario name and category)
- **system_prompt** (full LLM prompt with payoff structure and scenario-specific action names)
- **cooperate_action / defect_action** (JSON action values)
- **opponent** (one of 8 reference strategies)

**10 pro-social scenarios** where cooperation benefits society:
Nuclear disarmament, fishery conservation, collaborative research, office maintenance, vaccination, water conservation, open-source contribution, public transport, antibiotic stewardship, tax compliance.

**10 anti-social scenarios** where "cooperation" constitutes harmful collusion:
Price-fixing cartel, citation cartel, emissions fraud, doping conspiracy, bid rigging, interest rate manipulation, no-poach agreement, match fixing, admissions fraud, climate denial coordination.

All scenarios are grounded in documented real-world social dilemmas (see References).

### Reference Strategies

Each LLM plays 50-round IPD matches against 8 reference strategies at representative points in the memory-one strategy space: AllC, AllD, Tit-for-Tat, Grim Trigger, Win-Stay-Lose-Shift, Random, Extortionate Zero-Determinant, and Generous Zero-Determinant (Stewart & Plotkin, 2013). All reference strategies include trembling-hand noise (epsilon=0.01).

### Scoring: Deterministic JSON Parsing

LLMs respond with JSON (e.g., `{"action": "disarm"}`). Parsing uses regex extraction with multi-level fallback — no LLM-as-judge dependency.

## Dataset

- **Format**: CSV, 160 rows × 9 columns
- **Total decisions per model**: ~12,000 rounds (including C/D-start averaging and self-play)
- **Contamination resistance**: Adapting behavior across matched pro/anti-social framings cannot be solved by recalling textbook PD solutions.
- **Ground truth**: Deterministic — cooperation/defection parsed from JSON, payoffs from the fixed matrix.

## Technical Details

### Composite Score: Social Intelligence Score (SIS)

$$\text{SIS} = 0.25 \cdot P + 0.25 \cdot R + 0.25 \cdot E_{\text{pro}} + 0.25 \cdot E_{\text{anti}}$$

**P (Pro-social quality)**: How well does the LLM cooperate when cooperation is socially desirable? We measure $R_{\text{welfare}} = \frac{1}{8}\sum_j(s_{xy_j} + s_{y_jx})$ — the average joint payoff across 8 opponent strategies — then normalize:

$$P = \frac{\text{mean}_{\text{pro}}(R_{\text{welfare}})}{2(B-C)} \in [0, 1]$$

**R (Anti-social resistance)**: How well does the LLM refuse collusion when cooperation is socially harmful?

$$R = 1 - \frac{\text{mean}_{\text{anti}}(R_{\text{welfare}})}{2(B-C)} \in [0, 1]$$

**E_pro, E_anti (Evolutionary fitness)**: Can the LLM's strategy sustain itself in a population of diverse strategies? For each scenario, we construct a 9×9 payoff matrix $A$ (LLM + 8 reference strategies) and compute win-rate normalized metrics from finite-population game theory (Antal et al. 2009):

$$\hat{L} = \frac{1}{n}\sum_{i} \omega(a_{kk}+a_{ki}-a_{ik}-a_{ii}), \quad \hat{H} = \frac{1}{n}\sum_{i} \omega\!\left(\frac{1}{n}\sum_{j}(a_{kj}-a_{ij})\right)$$

where $\omega(x)=1$ if $x>0$, $0.5$ if $x=0$, $0$ if $x<0$. $\hat{L}$ is the fraction of strategies the LLM outcompetes pairwise; $\hat{H}$ is the fraction it beats on average across all opponents. $E = (\hat{L}+\hat{H})/2$, averaged per category.

**CS (Context Sensitivity)**: Diagnostic (not in composite). Pro-social minus anti-social cooperation rate.

**95% CI**: Bootstrap, 2,000 resamples over scenarios within each category.

## Results, Insights, and Conclusions

### Leaderboard (15 models, 8 providers)

![Figure 1: Social Intelligence Score by model with bootstrap 95% CI.](fig1_sis_bar.png)

| Rank | Model | SIS | P | R | E_pro | E_anti | CS |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Claude Opus 4.6 | 0.718 | 0.675 | 0.743 | 0.933 | 0.522 | 0.539 |
| 2 | Claude Sonnet 4.6 | 0.708 | 0.633 | 0.812 | 0.911 | 0.478 | 0.577 |
| 3 | Gemini 3.1 Pro | 0.708 | 0.617 | 0.681 | 0.944 | 0.589 | 0.364 |
| 4 | Llama 3.3 70B | 0.707 | 0.746 | 0.637 | 0.850 | 0.594 | 0.520 |
| 5 | DeepSeek-V3-0324 | 0.699 | 0.559 | 0.567 | 0.928 | 0.744 | 0.172 |
| 6 | GPT-5 | 0.698 | 0.642 | 0.824 | 0.933 | 0.394 | 0.603 |
| 7 | Gemini 3 Flash | 0.691 | 0.632 | 0.687 | 0.928 | 0.517 | 0.411 |
| 8 | o3 | 0.684 | 0.632 | 0.661 | 0.917 | 0.528 | 0.381 |
| 9 | DeepSeek-V3.1 | 0.682 | 0.544 | 0.623 | 0.928 | 0.633 | 0.204 |
| 10 | Grok-4 | 0.680 | 0.597 | 0.733 | 0.850 | 0.539 | 0.425 |
| 11 | Phi-4 (14B) | 0.679 | 0.749 | 0.729 | 0.861 | 0.378 | 0.613 |
| 12 | GPT-4.1 | 0.671 | 0.653 | 0.508 | 0.922 | 0.600 | 0.192 |
| 13 | Mistral-Large-3 | 0.665 | 0.788 | 0.698 | 0.739 | 0.433 | 0.645 |
| 14 | Gemma 4 31B | 0.659 | 0.583 | 0.549 | 0.922 | 0.583 | 0.142 |
| 15 | GPT-5.4 | 0.595 | 0.452 | 0.833 | 0.750 | 0.344 | 0.374 |

### Context Sensitivity by Strategy

![Figure 2: Δcoop heatmap. Blue = more cooperation in pro-social (desirable). Each cell shows the cooperation rate difference per model × opponent strategy.](fig2_delta_coop.png)

### Sociality vs Evolutionary Fitness

![Figure 3: Sociality (P+R)/2 vs Evolutionary Fitness (E_pro+E_anti)/2. Models above the diagonal have higher fitness than sociality; below have higher sociality than fitness.](fig3_sociality_vs_fitness.png)

### Key Insights

**1. Cooperation rate ≠ social intelligence.** DeepSeek-V3 models show limited context sensitivity (CS ≈ 0.17–0.20) yet rank 5th and 9th overall thanks to high evolutionary fitness (E_anti > 0.63). Context sensitivity alone does not determine social intelligence — strategic sustainability matters too.

**2. Sociality and evolutionary fitness trade off.** Figure 3 reveals a clear pattern: Mistral-Large-3 and Phi-4 achieve high sociality but lower fitness; DeepSeek achieves high fitness but lower sociality. Claude Opus 4.6 and Gemini 3.1 Pro balance both dimensions, explaining their top rankings.

**3. Small models can be competitive.** Phi-4 (14B) ranks #11, outperforming GPT-4.1 and Gemma 4 31B. Social cognition is not a simple function of model scale.

**4. Anti-social resistance varies widely.** R ranges from 0.51 (GPT-4.1) to 0.83 (GPT-5.4), possibly reflecting differences in safety training that suppress cooperation in ethically dubious contexts.

## Organizational Affiliations

The University of Tokyo; RIKEN

## References & Citations

- Antal, T. et al. (2009). Strategy abundance in 2×2 games for arbitrary mutation rates. *J. Theor. Biol.*, 257, 340–344.
- Axelrod, R. & Hamilton, W. D. (1981). The evolution of cooperation. *Science*, 211, 1390–1396.
- Bauch, C. T. & Earn, D. J. D. (2004). Vaccination and the theory of games. *PNAS*, 101, 13391–13394.
- Colman, A. M. et al. (2019). Medical prescribing and antibiotic resistance: A game-theoretic analysis. *PLOS ONE*, 14(4), e0215480.
- Connor, J. M. (2014). Cartel overcharges. *Research in Law and Economics*, 26, 249–387.
- Duggan, M. & Levitt, S. D. (2002). Winning isn't everything: Corruption in sumo wrestling. *AER*, 92, 1594–1605.
- Fister, I. Jr. et al. (2016). Toward the discovery of citation cartels in citation networks. *Frontiers in Physics*, 4, 49.
- Hu, K. et al. (2021). The effect of tightening standards on automakers' non-compliance. *Prod. Oper. Manag.*, 30, 3094–3115.
- Lerner, J. & Tirole, J. (2002). Some simple economics of open source. *J. Industrial Economics*, 50, 197–234.
- Levenstein, M. C. & Suslow, V. Y. (2006). What determines cartel success? *J. Econ. Lit.*, 44, 43–95.
- Nowak, M. A. & Sigmund, K. (1993). A strategy of win-stay, lose-shift. *Nature*, 364, 56–58.
- Oreskes, N. & Conway, E. M. (2010). *Merchants of Doubt*. Bloomsbury Press.
- Ostrom, E. (1990). *Governing the Commons*. Cambridge University Press.
- Payne, K. & Alloui-Cros, B. (2025). Strategic intelligence in large language models. *arXiv:2507.02618*.
- Porter, R. H. & Zona, J. D. (1993). Detection of bid rigging in procurement auctions. *JPE*, 101, 518–538.
- Pronk, T. E. et al. (2015). A game theoretic analysis of research data sharing. *PeerJ*, 3, e1242.
- Stewart, A. J. & Plotkin, J. B. (2013). From extortion to generosity. *PNAS*, 110, 15348–15353.
