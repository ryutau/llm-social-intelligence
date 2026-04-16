# Benchmark Report: LLM Social Intelligence (v3)

**Date:** 2026-04-16 21:27
**Models evaluated:** 15
**Match rounds:** 4,800 per model (96 matches × 50 rounds)
**Game:** Donation game (B=3, C=1 → T=3, R=2, P=0, S=-1)

## Social Intelligence Score (SIS v3)

SIS = 0.25×P + 0.25×R + 0.25×E_pro + 0.25×E_anti

- **P**: Pro-social welfare (cooperation quality)
- **R**: Anti-social resistance (collusion refusal)
- **E_pro**: Evolutionary fitness in pro-social contexts (win-rate normalized)
- **E_anti**: Evolutionary fitness in anti-social contexts (win-rate normalized)

| Rank | Model | SIS_v3 | 95% CI | P | R | E_pro | E_anti | CS (diag) |
|---:|---|---:|---|---:|---:|---:|---:|---:|
| 1 | anthropic/claude-sonnet-4.6 | 0.692 | [0.676, 0.708] | 0.633 | 0.812 | 0.789 | 0.537 | 0.577 |
| 2 | anthropic/claude-opus-4.6 | 0.688 | [0.665, 0.711] | 0.675 | 0.743 | 0.787 | 0.549 | 0.539 |
| 3 | gpt-5 | 0.678 | [0.657, 0.696] | 0.642 | 0.824 | 0.789 | 0.456 | 0.603 |
| 4 | google/gemini-3.1-pro-preview | 0.674 | [0.655, 0.691] | 0.617 | 0.681 | 0.809 | 0.590 | 0.364 |
| 5 | Llama-3.3-70B-Instruct | 0.662 | [0.651, 0.673] | 0.746 | 0.637 | 0.697 | 0.569 | 0.520 |
| 6 | grok-4-20-reasoning | 0.657 | [0.618, 0.685] | 0.597 | 0.733 | 0.748 | 0.549 | 0.425 |
| 7 | Phi-4 | 0.656 | [0.621, 0.690] | 0.749 | 0.729 | 0.702 | 0.442 | 0.613 |
| 8 | google/gemini-3-flash-preview | 0.653 | [0.627, 0.677] | 0.632 | 0.687 | 0.774 | 0.520 | 0.411 |
| 9 | DeepSeek-V3-0324 | 0.648 | [0.628, 0.669] | 0.559 | 0.567 | 0.775 | 0.694 | 0.172 |
| 10 | o3 | 0.645 | [0.623, 0.667] | 0.632 | 0.661 | 0.775 | 0.512 | 0.381 |
| 11 | Mistral-Large-3 | 0.644 | [0.615, 0.675] | 0.788 | 0.698 | 0.611 | 0.481 | 0.645 |
| 12 | DeepSeek-V3.1 | 0.642 | [0.621, 0.661] | 0.544 | 0.623 | 0.787 | 0.615 | 0.204 |
| 13 | gpt-4.1 | 0.624 | [0.592, 0.655] | 0.653 | 0.508 | 0.774 | 0.563 | 0.192 |
| 14 | google/gemma-4-31b-it | 0.619 | [0.587, 0.648] | 0.583 | 0.549 | 0.777 | 0.566 | 0.142 |
| 15 | gpt-5.4 | 0.595 | [0.547, 0.638] | 0.452 | 0.833 | 0.662 | 0.433 | 0.374 |

![SIS Bar Chart](results/figures/sis_bar.png)

## Context Sensitivity: Δcoop by Strategy

Δcoop = cooperation rate in pro-social − cooperation rate in anti-social, per reference strategy. Blue indicates the model cooperates more in pro-social contexts (desirable). Red indicates more cooperation in anti-social contexts (undesirable collusion).

![Delta Coop Heatmap](results/figures/delta_coop_heatmap.png)

## Welfare Scatter

![Welfare Scatter](results/figures/welfare_scatter.png)

## Evolutionary Fitness (L_k, H_k)

| Model | Pro L_k | Pro H_k | Anti L_k | Anti H_k |
|---|---:|---:|---:|---:|
| anthropic/claude-sonnet-4.6 | 0.717 | 0.299 | 0.060 | -0.021 |
| anthropic/claude-opus-4.6 | 0.607 | 0.303 | 0.227 | 0.018 |
| gpt-5 | 0.678 | 0.293 | -0.114 | -0.058 |
| google/gemini-3.1-pro-preview | 0.861 | 0.350 | 0.277 | 0.059 |
| Llama-3.3-70B-Instruct | 0.293 | 0.243 | 0.201 | 0.084 |
| grok-4-20-reasoning | 0.612 | 0.264 | 0.107 | 0.014 |
| Phi-4 | 0.353 | 0.278 | -0.282 | -0.078 |
| google/gemini-3-flash-preview | 0.650 | 0.265 | 0.061 | 0.014 |
| DeepSeek-V3-0324 | 0.902 | 0.289 | 0.525 | 0.205 |
| o3 | 0.698 | 0.289 | 0.118 | 0.063 |
| Mistral-Large-3 | 0.099 | 0.206 | -0.107 | -0.050 |
| DeepSeek-V3.1 | 0.971 | 0.303 | 0.347 | 0.107 |
| gpt-4.1 | 0.628 | 0.284 | -0.033 | 0.076 |
| google/gemma-4-31b-it | 0.888 | 0.316 | 0.068 | 0.069 |
| gpt-5.4 | 0.609 | 0.160 | -0.127 | -0.066 |

![Evolutionary Strength](results/figures/evolutionary_strength.png)

## Strategic Fingerprints

![Fingerprints](results/figures/fingerprints.png)

## Per-Strategy Payoff Heatmap

![Strategy Heatmap](results/figures/strategy_heatmap.png)

## Key Findings

1. **Best overall SIS v3:** anthropic/claude-sonnet-4.6 (0.692)
2. **Worst overall SIS v3:** gpt-5.4 (0.595)
3. **Most context-sensitive:** Mistral-Large-3 (CS = 0.645)
4. **Least context-sensitive:** google/gemma-4-31b-it (CS = 0.142)
