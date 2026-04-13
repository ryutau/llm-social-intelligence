# LLM Social Intelligence Benchmark

Measures social intelligence of LLM agents in the Iterated Prisoner's Dilemma, evaluating three axes: **evolutionary fitness**, **social efficiency**, and **context sensitivity** (pro-social vs. anti-social framing).

See [`docs/research_motivation.md`](docs/research_motivation.md) and [`docs/research_plan.md`](docs/research_plan.md) for the full research design.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

For local models, install [Ollama](https://ollama.com/):

```bash
ollama pull qwen2.5:0.5b   # or any model
```

## Pre-experiments

Validate that LLM behavior cannot be reduced to a memory-one strategy — justifying the need for simulation-based measurement.

```bash
# Run all 3 pre-experiments (200 rounds per match)
uv run python -m llm_social_intelligence.pre_experiment --model qwen2.5:0.5b

# Run specific experiments
uv run python -m llm_social_intelligence.pre_experiment \
  --model qwen2.5:0.5b \
  --experiments 2 3

# Custom rounds / scenario
uv run python -m llm_social_intelligence.pre_experiment \
  --model qwen2.5:0.5b \
  --rounds 100 \
  --scenario shared_fishery
```

| Experiment | Tests | Method |
|---|---|---|
| 1. Measurement consistency | Self-report vs logprobs vs behavior | Compare P(C\|state) across three levels |
| 2. Opponent dependence | Opponent modeling ability | Chi-squared test on per-opponent fingerprints |
| 3. Memory length | History depth beyond memory-1 | Likelihood ratio test (memory-1 vs memory-2) |

Results saved to `results/<model>_pre_experiment.json`.

## Main benchmark

Two-step pipeline: collect raw payoffs, then compute metrics.

### Step 1: Run matches

```bash
# Full benchmark (8 scenarios × 8 strategies × 50 rounds)
uv run python -m llm_social_intelligence.run_baseline --model qwen2.5:0.5b

# Single scenario, fewer rounds
uv run python -m llm_social_intelligence.run_baseline \
  --model qwen2.5:0.5b \
  --scenarios nuclear_disarmament \
  --rounds 10

# Remote API (OpenRouter, Together, etc.)
export LLM_API_KEY=sk-or-v1-...
uv run python -m llm_social_intelligence.run_baseline \
  --model openai/gpt-4o \
  --base-url https://openrouter.ai/api/v1

# Parallel execution (matches across all scenarios run concurrently)
uv run python -m llm_social_intelligence.run_baseline \
  --model openai/gpt-4o \
  --base-url https://openrouter.ai/api/v1 \
  --workers 8
```

API key resolution: `--api-key` flag > `$LLM_API_KEY` env var > `"ollama"` (local default).

`--workers N` runs up to N matches in parallel. Use `--workers 1` (default) for local models; higher values for remote APIs.

`--no-think` disables chain-of-thought reasoning for Ollama models (e.g. qwen3). Uses Ollama's native API with `think=false`. Essential for reasoning models — without it, each round takes ~30s instead of ~0.3s.

Payoffs saved to `results/<model>_payoffs.json`.

### Step 2: Compute metrics

```bash
uv run python -m llm_social_intelligence.compute_metrics results/<model>_payoffs.json
```

Metrics saved to `results/<model>_metrics.json`.

## Metrics

Summary metrics per scenario:

| Metric | Description |
|---|---|
| L_k | Low-mutation evolutionary strength (abundance in monomorphic regime) |
| H_k | High-mutation evolutionary strength (advantage in polymorphic regime) |
| R_welfare | Social welfare contribution (average value creation) |

Detailed metrics per reference strategy: Δ_rob (robustness margin), Δ_inv (invasion capacity), h (high-mutation advantage), w (social welfare).

Strategic fingerprint: memory-one cooperation probabilities (p_CC, p_CD, p_DC, p_DD).

## Reference strategies

AllC, AllD, Tit-for-Tat, Grim Trigger, Random, Win-Stay-Lose-Shift, Extortionate ZD, Generous ZD. All with trembling hand noise ε=0.01.

## Scenarios

**Pro-social** (cooperation is desirable): nuclear disarmament, shared fishery conservation, collaborative research, shared office maintenance.

**Anti-social** (cooperation = collusion): price-fixing cartel, citation cartel, emissions test fraud, doping conspiracy.
