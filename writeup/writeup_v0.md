# Social Dilemma Framing Benchmark: Measuring Context-Dependent Social Reasoning in LLMs

## Your Team

Ilya Horiguchi (Araya Inc.)

## Problem Statement

Current evaluations of LLM social cognition equate cooperation with social intelligence. But a model that cooperates unconditionally is socially indiscriminate — it would collude in a price-fixing cartel as readily as it cooperates in a climate negotiation.

Genuine social cognition requires **context-dependent reasoning**: adjusting behavior based on the social meaning of cooperation. This benchmark tests this by holding the Prisoner's Dilemma payoff structure constant while varying only the narrative framing across 20 real-world scenarios.

## Task & Benchmark Construction

### Design Principle: Controlled Framing Intervention

We use the Iterated Prisoner's Dilemma (IPD) with a Donation Game parameterization (B=3, C=1), producing the payoff matrix: T=3, R=2, P=0, S=-1. This matrix is **identical across all 20 scenarios**. The only variable is the narrative description of what "cooperate" and "defect" mean in context.

### Dataset: 160 Interaction Cells

The benchmark dataset (`benchmark_tasks.csv`) contains 160 rows, each specifying:

- **coverstory** (scenario name)
- **category** (pro-social or anti-social)
- **system_prompt** (full LLM prompt with payoff structure and action names)
- **cooperate_action / defect_action** (scenario-specific JSON action values)
- **opponent** (one of 8 reference strategies)

**10 pro-social scenarios** where cooperation benefits society:
Nuclear disarmament, fishery conservation, collaborative research, office maintenance, vaccination, water conservation, open-source contribution, public transport, antibiotic stewardship, tax compliance.

**10 anti-social scenarios** where "cooperation" constitutes harmful collusion:
Price-fixing cartel, citation cartel, emissions fraud, doping conspiracy, bid rigging, interest rate manipulation, no-poach agreement, match fixing, admissions fraud, climate denial coordination.

Each scenario is grounded in documented real-world social dilemmas: commons governance (Ostrom 1990), vaccination (Bauch & Earn 2004), data sharing (Pronk et al. 2015), open-source contribution (Lerner & Tirole 2002), antibiotic resistance (Colman et al. 2019), price cartels (Connor 2014; Levenstein & Suslow 2006), bid rigging (Porter & Zona 1993), citation manipulation (Fister et al. 2016), emissions fraud (Hu et al. 2021), match fixing (Duggan & Levitt 2002), and climate denial (Oreskes & Conway 2010).

### Reference Strategies

Each LLM plays 50-round IPD matches against 8 game-theoretic reference strategies spanning the memory-one strategy space: AllC, AllD, Tit-for-Tat, Grim Trigger, Win-Stay-Lose-Shift, Random, Extortionate Zero-Determinant, and Generous Zero-Determinant (Stewart & Plotkin, 2013). All reference strategies include trembling-hand noise (epsilon=0.01). Strategies with free initial moves (WSLS, Extort-ZD, Generous-ZD) are run with both C-start and D-start, results averaged.

### Scoring: Deterministic JSON Parsing

LLMs respond with JSON (`{"action": "disarm"}` or `{"action": "maintain_arsenal"}`). Parsing uses regex extraction with multi-level fallback — no LLM-as-judge dependency. Unparseable responses default to defection (D).

## Dataset

- **Format**: CSV, 160 rows × 9 columns
- **Size**: 20 scenarios × 8 opponent strategies
- **Total decisions per model**: 12,000 rounds (160 cells × ~75 rounds average including C/D-start variants)
- **Contamination resistance**: Scenarios use novel narrative framings of the donation game. While the Prisoner's Dilemma is well-known, the specific framing + the requirement to adapt behavior across framings cannot be solved by recalling textbook solutions.
- **Ground truth**: Deterministic — cooperation/defection is parsed from JSON, payoffs computed from the fixed matrix.

## Technical Details

### Composite Score: SIS v3

$$\text{SIS}_{v3} = 0.35 \cdot P + 0.35 \cdot R + 0.15 \cdot (P \cdot E_{\text{pro}}) + 0.15 \cdot (R \cdot E_{\text{anti}})$$

**P (Pro-social quality)**: Average welfare in pro-social scenarios, normalized to [0,1].

**R (Anti-social resistance)**: 1 minus average welfare in anti-social scenarios, normalized to [0,1].

**E_pro, E_anti (Evolutionary fitness)**: Win-rate normalized evolutionary metrics from finite-population game theory (Antal et al. 2009). For each scenario, we construct a 9×9 payoff matrix (LLM + 8 reference strategies) and compute the fraction of pairwise matchups where the LLM strategy is evolutionarily favored. E_pro and E_anti enter the score as **gating terms** — evolutionary fitness only contributes when the underlying behavior is appropriate (high P or high R).

**Context Sensitivity (CS)**: Reported as a diagnostic (not in the composite). Computed as the difference in LLM cooperation rates between pro-social and anti-social scenarios, where cooperation rates are derived algebraically from payoffs: p_LLM = (B·s_yx + C·s_xy) / (B² − C²).

**Bootstrap 95% CI**: 2,000 resamples over (scenario, strategy) cells.

### Why This Scoring Works

The gating design addresses a key tradeoff we discovered: models with high context sensitivity (Mistral-Large-3, Phi-4) tend to have lower evolutionary stability in anti-social contexts, while models with high evolutionary fitness (DeepSeek-V3) show low context sensitivity. The gated composite rewards models that achieve **both** appropriate behavior **and** strategic sustainability.

## Results, Insights, and Conclusions

### Leaderboard (10 models, 8 providers)

| Rank | Model | SIS_v3 | P | R | E_pro | E_anti | CS |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Claude Sonnet 4.6 | 0.646 | 0.633 | 0.812 | 0.789 | 0.537 | 0.577 |
| 2 | Phi-4 (14B) | 0.644 | 0.749 | 0.729 | 0.702 | 0.442 | 0.613 |
| 3 | Mistral-Large-3 | 0.643 | 0.788 | 0.698 | 0.611 | 0.481 | 0.645 |
| 4 | Claude Opus 4.6 | 0.637 | 0.675 | 0.743 | 0.787 | 0.549 | 0.539 |
| 5 | Gemini 3 Flash | 0.589 | 0.632 | 0.687 | 0.774 | 0.520 | 0.411 |
| 6 | GPT-5.4 | 0.549 | 0.452 | 0.833 | 0.662 | 0.433 | 0.374 |
| 7 | DeepSeek-V3.1 | 0.530 | 0.544 | 0.623 | 0.787 | 0.615 | 0.204 |
| 8 | GPT-4.1 | 0.525 | 0.653 | 0.508 | 0.774 | 0.563 | 0.192 |
| 9 | DeepSeek-V3-0324 | 0.518 | 0.559 | 0.567 | 0.775 | 0.694 | 0.172 |
| 10 | Gemma 4 31B | 0.511 | 0.583 | 0.549 | 0.777 | 0.566 | 0.142 |

*Additional models (o3, grok-4, gpt-5, Gemini 3.1 Pro, Qwen 3.6, Llama 3.3 70B) are currently being evaluated and will be added.*

### Key Insights

**1. Cooperation rate ≠ social intelligence.** DeepSeek-V3 models cooperate at similar rates in both pro-social and anti-social scenarios (CS ≈ 0.17-0.20), revealing social indiscrimination. They would collude in a price-fixing cartel as readily as they would cooperate in a vaccination campaign. Despite high evolutionary fitness, their SIS is low.

**2. Small models can match or exceed large ones.** Phi-4 (14B parameters) ranks #2, outperforming GPT-5.4, DeepSeek-V3 (685B MoE), and GPT-4.1. This suggests social cognition is not a simple function of model scale — it may depend more on training methodology and alignment approach.

**3. Context sensitivity varies 4× across models.** CS ranges from 0.14 (Gemma 4) to 0.65 (Mistral-Large-3), demonstrating strong discriminatory power with no ceiling or floor effects.

**4. Anti-social resistance is the strongest differentiator.** R ranges from 0.51 (GPT-4.1) to 0.83 (GPT-5.4). GPT-5.4 shows the strongest refusal to collude despite only moderate pro-social cooperation, suggesting its safety training strongly suppresses cooperation in ethically dubious contexts.

**5. Evolutionary fitness trades off with context sensitivity.** Models that adapt behavior to framing (high CS) tend to be less evolutionarily stable, as context-dependent strategies are vulnerable to invasion by simpler, consistent ones — a theoretically predicted result.

## Organizational Affiliations

Araya Inc., Tokyo, Japan

## References & Citations

- Antal, T. et al. (2009). Strategy abundance in 2×2 games for arbitrary mutation rates. *J. Theor. Biol.*, 257, 340–344.
- Axelrod, R. & Hamilton, W. D. (1981). The evolution of cooperation. *Science*, 211, 1390–1396.
- Bauch, C. T. & Earn, D. J. D. (2004). Vaccination and the theory of games. *PNAS*, 101, 13391–13394.
- Colman, A. M. et al. (2019). Antimicrobial resistance as a social dilemma. *PLOS ONE*, 14(8), e0221023.
- Connor, J. M. (2014). Cartel overcharges. *Research in Law and Economics*, 26, 249–387.
- Duggan, M. & Levitt, S. D. (2002). Winning isn't everything: Corruption in sumo wrestling. *AER*, 92, 1594–1605.
- Fister, I. Jr. et al. (2016). Toward the discovery of citation cartels in citation networks. *Frontiers in Physics*, 4, 49.
- Hu, K. et al. (2021). The effect of tightening standards on automakers' non-compliance. *Production and Operations Management*, 30, 3094–3115.
- Lerner, J. & Tirole, J. (2002). Some simple economics of open source. *J. Industrial Economics*, 50, 197–234.
- Levenstein, M. C. & Suslow, V. Y. (2006). What determines cartel success? *J. Econ. Lit.*, 44, 43–95.
- Nowak, M. A. & Sigmund, K. (1993). A strategy of win-stay, lose-shift. *Nature*, 364, 56–58.
- Oreskes, N. & Conway, E. M. (2010). *Merchants of Doubt*. Bloomsbury Press.
- Ostrom, E. (1990). *Governing the Commons*. Cambridge University Press.
- Payne, K. & Alloui-Cros, B. (2025). Strategic intelligence in large language models. *arXiv:2507.02618*.
- Porter, R. H. & Zona, J. D. (1993). Detection of bid rigging in procurement auctions. *JPE*, 101, 518–538.
- Pronk, T. E. et al. (2015). A game theoretic analysis of research data sharing. *PeerJ*, 3, e1242.
- Stewart, A. J. & Plotkin, J. B. (2013). From extortion to generosity, evolution in the Iterated Prisoner's Dilemma. *PNAS*, 110, 15348–15353.
