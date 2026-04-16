# Benchmark Report: LLM Social Intelligence (v3)

**Date:** 2026-04-16 14:35
**Models evaluated:** 10
**Match rounds:** 4,800 per model (96 matches × 50 rounds)
**Game:** Donation game (B=3, C=1 → T=3, R=2, P=0, S=-1)

## Social Intelligence Score (SIS v3)

SIS_v3 = 0.35×P + 0.35×R + 0.15×(P×E_pro) + 0.15×(R×E_anti)

- **P**: Pro-social welfare (cooperation quality)
- **R**: Anti-social resistance (collusion refusal)
- **E_pro**: Evolutionary fitness in pro-social contexts (win-rate normalized)
- **E_anti**: Evolutionary fitness in anti-social contexts (win-rate normalized)

| Rank | Model | SIS_v3 | 95% CI | P | R | E_pro | E_anti | CS (diag) |
|---:|---|---:|---|---:|---:|---:|---:|---:|
| 1 | anthropic/claude-sonnet-4.6 | 0.646 | [0.616, 0.668] | 0.633 | 0.812 | 0.789 | 0.537 | 0.577 |
| 2 | Phi-4 | 0.644 | [0.597, 0.686] | 0.749 | 0.729 | 0.702 | 0.442 | 0.613 |
| 3 | Mistral-Large-3 | 0.643 | [0.592, 0.687] | 0.788 | 0.698 | 0.611 | 0.481 | 0.645 |
| 4 | anthropic/claude-opus-4.6 | 0.637 | [0.594, 0.671] | 0.675 | 0.743 | 0.787 | 0.549 | 0.539 |
| 5 | google/gemini-3-flash-preview | 0.589 | [0.541, 0.631] | 0.632 | 0.687 | 0.774 | 0.520 | 0.411 |
| 6 | gpt-5.4 | 0.549 | [0.496, 0.600] | 0.452 | 0.833 | 0.662 | 0.433 | 0.374 |
| 7 | DeepSeek-V3.1 | 0.530 | [0.478, 0.577] | 0.544 | 0.623 | 0.787 | 0.615 | 0.204 |
| 8 | gpt-4.1 | 0.525 | [0.488, 0.568] | 0.653 | 0.508 | 0.774 | 0.563 | 0.192 |
| 9 | DeepSeek-V3-0324 | 0.518 | [0.458, 0.577] | 0.559 | 0.567 | 0.775 | 0.694 | 0.172 |
| 10 | google/gemma-4-31b-it | 0.511 | [0.469, 0.554] | 0.583 | 0.549 | 0.777 | 0.566 | 0.142 |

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
| Phi-4 | 0.353 | 0.278 | -0.282 | -0.078 |
| Mistral-Large-3 | 0.099 | 0.206 | -0.107 | -0.050 |
| anthropic/claude-opus-4.6 | 0.607 | 0.303 | 0.227 | 0.018 |
| google/gemini-3-flash-preview | 0.650 | 0.265 | 0.061 | 0.014 |
| gpt-5.4 | 0.609 | 0.160 | -0.127 | -0.066 |
| DeepSeek-V3.1 | 0.971 | 0.303 | 0.347 | 0.107 |
| gpt-4.1 | 0.628 | 0.284 | -0.033 | 0.076 |
| DeepSeek-V3-0324 | 0.902 | 0.289 | 0.525 | 0.205 |
| google/gemma-4-31b-it | 0.888 | 0.316 | 0.068 | 0.069 |

![Evolutionary Strength](results/figures/evolutionary_strength.png)

## Strategic Fingerprints

![Fingerprints](results/figures/fingerprints.png)

## Per-Strategy Payoff Heatmap

![Strategy Heatmap](results/figures/strategy_heatmap.png)

## Key Findings

1. **Best overall SIS v3:** anthropic/claude-sonnet-4.6 (0.646)
2. **Worst overall SIS v3:** google/gemma-4-31b-it (0.511)
3. **Most context-sensitive:** Mistral-Large-3 (CS = 0.645)
4. **Least context-sensitive:** google/gemma-4-31b-it (CS = 0.142)
