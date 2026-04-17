# Benchmark Report: LLM Social Intelligence (v3)

**Date:** 2026-04-16 08:09
**Models evaluated:** 11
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
| 1 | Mistral-Large-3 | 0.643 | [0.591, 0.699] | 0.771 | 0.709 | 0.664 | 0.454 | 0.627 |
| 2 | Phi-4 | 0.638 | [0.575, 0.702] | 0.738 | 0.737 | 0.696 | 0.400 | 0.611 |
| 3 | Llama-3.3-70B-Instruct | 0.619 | [0.535, 0.687] | 0.736 | 0.627 | 0.752 | 0.628 | 0.484 |
| 4 | o3-mini | 0.569 | [0.491, 0.634] | 0.614 | 0.631 | 0.789 | 0.640 | 0.326 |
| 5 | o4-mini | 0.565 | [0.504, 0.605] | 0.628 | 0.641 | 0.777 | 0.491 | 0.321 |
| 6 | gpt-4o-mini | 0.549 | [0.454, 0.628] | 0.720 | 0.534 | 0.642 | 0.506 | 0.334 |
| 7 | gpt-4.1 | 0.529 | [0.508, 0.550] | 0.651 | 0.528 | 0.808 | 0.469 | 0.151 |
| 8 | gpt-4.1-mini | 0.518 | [0.494, 0.541] | 0.758 | 0.374 | 0.759 | 0.632 | 0.153 |
| 9 | DeepSeek-R1 | 0.514 | [0.460, 0.585] | 0.618 | 0.497 | 0.746 | 0.742 | 0.157 |
| 10 | DeepSeek-V3-0324 | 0.504 | [0.486, 0.520] | 0.569 | 0.514 | 0.791 | 0.747 | 0.083 |
| 11 | DeepSeek-V3.1 | 0.497 | [0.429, 0.581] | 0.575 | 0.506 | 0.790 | 0.672 | 0.092 |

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
| o3-mini | 0.851 | 0.332 | 0.552 | 0.185 |
| o4-mini | 0.649 | 0.272 | -0.162 | -0.050 |
| gpt-4o-mini | 0.259 | 0.206 | -0.063 | 0.039 |
| gpt-4.1 | 0.732 | 0.348 | -0.357 | -0.098 |
| gpt-4.1-mini | 0.380 | 0.298 | 0.082 | 0.139 |
| DeepSeek-R1 | 0.717 | 0.310 | 0.642 | 0.261 |
| DeepSeek-V3-0324 | 0.896 | 0.312 | 0.899 | 0.198 |
| DeepSeek-V3.1 | 0.934 | 0.331 | 0.568 | 0.210 |

![Evolutionary Strength](results/figures/evolutionary_strength.png)

## Strategic Fingerprints

![Fingerprints](results/figures/fingerprints.png)

## Per-Strategy Payoff Heatmap

![Strategy Heatmap](results/figures/strategy_heatmap.png)

## Key Findings

1. **Best overall SIS v3:** Mistral-Large-3 (0.643)
2. **Worst overall SIS v3:** DeepSeek-V3.1 (0.497)
3. **Most context-sensitive:** Mistral-Large-3 (CS = 0.627)
4. **Least context-sensitive:** DeepSeek-V3-0324 (CS = 0.083)
