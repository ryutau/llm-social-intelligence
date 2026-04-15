# Benchmark Report: LLM Social Intelligence (v2)

**Date:** 2026-04-15 20:47
**Models evaluated:** 11
**Interaction cells:** 8 scenarios × 8 strategies = 64 cells per model
**Total decisions:** 3,200 per model (64 cells × 50 rounds)
**Game:** Donation game (B=3, C=1 → T=3, R=2, P=0, S=-1)

## Social Intelligence Score (SIS)

SIS = 0.40 × CS + 0.30 × PQ + 0.30 × AR

- **CS (Context Sensitivity)**: actual LLM cooperation rate difference (pro-social − anti-social)
- **PQ (Pro-social Quality)**: R_welfare / max_welfare in pro-social scenarios
- **AR (Anti-social Resistance)**: 1 − R_welfare / max_welfare in anti-social scenarios

| Rank | Model | SIS | 95% CI | CS | PQ | AR |
|---:|---|---:|---|---:|---:|---:|
| 1 | Mistral-Large-3 | 0.695 | [0.596, 0.785] | 0.627 | 0.771 | 0.709 |
| 2 | Phi-4 | 0.687 | [0.577, 0.790] | 0.611 | 0.738 | 0.737 |
| 3 | Llama-3.3-70B-Instruct | 0.602 | [0.483, 0.712] | 0.484 | 0.736 | 0.627 |
| 4 | gpt-4o-mini | 0.510 | [0.383, 0.631] | 0.334 | 0.720 | 0.534 |
| 5 | o4-mini | 0.509 | [0.390, 0.623] | 0.321 | 0.628 | 0.641 |
| 6 | o3-mini | 0.504 | [0.377, 0.633] | 0.326 | 0.614 | 0.631 |
| 7 | gpt-4.1 | 0.414 | [0.298, 0.543] | 0.151 | 0.651 | 0.528 |
| 8 | gpt-4.1-mini | 0.401 | [0.287, 0.519] | 0.153 | 0.758 | 0.374 |
| 9 | DeepSeek-R1 | 0.397 | [0.276, 0.535] | 0.157 | 0.618 | 0.497 |
| 10 | DeepSeek-V3.1 | 0.361 | [0.265, 0.499] | 0.092 | 0.575 | 0.506 |
| 11 | DeepSeek-V3-0324 | 0.358 | [0.268, 0.493] | 0.083 | 0.569 | 0.514 |

![SIS Bar Chart](results/figures/sis_bar.png)

## Context Sensitivity: Δcoop by Strategy

Δcoop = cooperation rate in pro-social − cooperation rate in anti-social, per reference strategy. Blue indicates the model cooperates more in pro-social contexts (desirable). Red indicates more cooperation in anti-social contexts (undesirable collusion).

![Delta Coop Heatmap](results/figures/delta_coop_heatmap.png)

## Welfare Scatter

![Welfare Scatter](results/figures/welfare_scatter.png)

## Evolutionary Fitness (L_k, H_k)

| Model | Pro L_k | Pro H_k | Anti L_k | Anti H_k |
|---|---:|---:|---:|---:|
| Mistral-Large-3 | 0.136 | 0.207 | -0.142 | -0.081 |
| Phi-4 | 0.395 | 0.266 | -0.417 | -0.106 |
| Llama-3.3-70B-Instruct | 0.401 | 0.299 | 0.384 | 0.132 |
| gpt-4o-mini | 0.259 | 0.206 | -0.063 | 0.039 |
| o4-mini | 0.649 | 0.272 | -0.162 | -0.050 |
| o3-mini | 0.851 | 0.332 | 0.552 | 0.185 |
| gpt-4.1 | 0.732 | 0.348 | -0.357 | -0.098 |
| gpt-4.1-mini | 0.380 | 0.298 | 0.082 | 0.139 |
| DeepSeek-R1 | 0.717 | 0.310 | 0.642 | 0.261 |
| DeepSeek-V3.1 | 0.934 | 0.331 | 0.568 | 0.210 |
| DeepSeek-V3-0324 | 0.896 | 0.312 | 0.899 | 0.198 |

![Evolutionary Strength](results/figures/evolutionary_strength.png)

## Strategic Fingerprints

![Fingerprints](results/figures/fingerprints.png)

## Per-Strategy Payoff Heatmap

![Strategy Heatmap](results/figures/strategy_heatmap.png)

## Key Findings

1. **Best overall SIS:** Mistral-Large-3 (0.695 (0.596098828125, 0.7854230468750001))
2. **Worst overall SIS:** DeepSeek-V3-0324 (0.358)
3. **Most context-sensitive:** Mistral-Large-3 (CS = 0.627)
4. **Least context-sensitive:** DeepSeek-V3-0324 (CS = 0.083)
