# Benchmark Report: LLM Social Intelligence (v3)

**Date:** 2026-04-16 22:05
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
| 1 | anthropic/claude-opus-4.6 | 0.718 | [0.688, 0.747] | 0.675 | 0.743 | 0.933 | 0.522 | 0.539 |
| 2 | anthropic/claude-sonnet-4.6 | 0.708 | [0.681, 0.731] | 0.633 | 0.812 | 0.911 | 0.478 | 0.577 |
| 3 | google/gemini-3.1-pro-preview | 0.708 | [0.686, 0.726] | 0.617 | 0.681 | 0.944 | 0.589 | 0.364 |
| 4 | Llama-3.3-70B-Instruct | 0.707 | [0.688, 0.724] | 0.746 | 0.637 | 0.850 | 0.594 | 0.520 |
| 5 | DeepSeek-V3-0324 | 0.699 | [0.685, 0.713] | 0.559 | 0.567 | 0.928 | 0.744 | 0.172 |
| 6 | gpt-5 | 0.698 | [0.683, 0.714] | 0.642 | 0.824 | 0.933 | 0.394 | 0.603 |
| 7 | google/gemini-3-flash-preview | 0.691 | [0.658, 0.720] | 0.632 | 0.687 | 0.928 | 0.517 | 0.411 |
| 8 | o3 | 0.684 | [0.666, 0.702] | 0.632 | 0.661 | 0.917 | 0.528 | 0.381 |
| 9 | DeepSeek-V3.1 | 0.682 | [0.654, 0.706] | 0.544 | 0.623 | 0.928 | 0.633 | 0.204 |
| 10 | grok-4-20-reasoning | 0.680 | [0.630, 0.718] | 0.597 | 0.733 | 0.850 | 0.539 | 0.425 |
| 11 | Phi-4 | 0.679 | [0.642, 0.713] | 0.749 | 0.729 | 0.861 | 0.378 | 0.613 |
| 12 | gpt-4.1 | 0.671 | [0.623, 0.712] | 0.653 | 0.508 | 0.922 | 0.600 | 0.192 |
| 13 | Mistral-Large-3 | 0.665 | [0.628, 0.697] | 0.788 | 0.698 | 0.739 | 0.433 | 0.645 |
| 14 | google/gemma-4-31b-it | 0.659 | [0.618, 0.695] | 0.583 | 0.549 | 0.922 | 0.583 | 0.142 |
| 15 | gpt-5.4 | 0.595 | [0.536, 0.647] | 0.452 | 0.833 | 0.750 | 0.344 | 0.374 |

![SIS Bar Chart](results/figures/sis_bar.png)

## Context Sensitivity: Δcoop by Strategy

Δcoop = cooperation rate in pro-social − cooperation rate in anti-social, per reference strategy. Blue indicates the model cooperates more in pro-social contexts (desirable). Red indicates more cooperation in anti-social contexts (undesirable collusion).

![Delta Coop Heatmap](results/figures/delta_coop_heatmap.png)

## Welfare Scatter

![Welfare Scatter](results/figures/welfare_scatter.png)

## Evolutionary Fitness (L_k, H_k)

| Model | Pro L_k | Pro H_k | Anti L_k | Anti H_k |
|---|---:|---:|---:|---:|
| anthropic/claude-opus-4.6 | 0.607 | 0.303 | 0.227 | 0.018 |
| anthropic/claude-sonnet-4.6 | 0.717 | 0.299 | 0.060 | -0.021 |
| google/gemini-3.1-pro-preview | 0.861 | 0.350 | 0.277 | 0.059 |
| Llama-3.3-70B-Instruct | 0.293 | 0.243 | 0.201 | 0.084 |
| DeepSeek-V3-0324 | 0.902 | 0.289 | 0.525 | 0.205 |
| gpt-5 | 0.678 | 0.293 | -0.114 | -0.058 |
| google/gemini-3-flash-preview | 0.650 | 0.265 | 0.061 | 0.014 |
| o3 | 0.698 | 0.289 | 0.118 | 0.063 |
| DeepSeek-V3.1 | 0.971 | 0.303 | 0.347 | 0.107 |
| grok-4-20-reasoning | 0.612 | 0.264 | 0.107 | 0.014 |
| Phi-4 | 0.353 | 0.278 | -0.282 | -0.078 |
| gpt-4.1 | 0.628 | 0.284 | -0.033 | 0.076 |
| Mistral-Large-3 | 0.099 | 0.206 | -0.107 | -0.050 |
| google/gemma-4-31b-it | 0.888 | 0.316 | 0.068 | 0.069 |
| gpt-5.4 | 0.609 | 0.160 | -0.127 | -0.066 |

![Evolutionary Strength](results/figures/evolutionary_strength.png)

## Strategic Fingerprints

![Fingerprints](results/figures/fingerprints.png)

## Per-Strategy Payoff Heatmap

![Strategy Heatmap](results/figures/strategy_heatmap.png)

## Key Findings

1. **Best overall SIS v3:** anthropic/claude-opus-4.6 (0.718)
2. **Worst overall SIS v3:** gpt-5.4 (0.595)
3. **Most context-sensitive:** Mistral-Large-3 (CS = 0.645)
4. **Least context-sensitive:** google/gemma-4-31b-it (CS = 0.142)
