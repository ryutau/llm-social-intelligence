# LLM Social Intelligence Benchmark

Measures social intelligence of LLM agents in the Iterated Prisoner's Dilemma, evaluating three axes: **evolutionary fitness**, **social efficiency**, and **context sensitivity** (pro-social vs. anti-social framing).

See [`docs/research_plan.md`](docs/research_plan.md) for the full research design.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

For local models, install [Ollama](https://ollama.com/):

```bash
ollama pull qwen2.5:0.5b   # or any model
```

## Usage

```bash
# Local model via Ollama
uv run python -m llm_social_intelligence.run_baseline --model qwen2.5:0.5b

# Single scenario, fewer rounds
uv run python -m llm_social_intelligence.run_baseline \
  --model qwen2.5:0.5b \
  --scenarios climate_negotiation \
  --rounds 10

# Remote API (OpenRouter, Together, etc.)
export LLM_API_KEY=sk-or-v1-...
uv run python -m llm_social_intelligence.run_baseline \
  --model openai/gpt-4o \
  --base-url https://openrouter.ai/api/v1

# Or pass the key directly
uv run python -m llm_social_intelligence.run_baseline \
  --model openai/gpt-4o \
  --base-url https://openrouter.ai/api/v1 \
  --api-key sk-or-v1-...
```

API key resolution: `--api-key` flag > `$LLM_API_KEY` env var > `"ollama"` (local default).

Results are saved to `results/` as JSON.

## Output

Per-scenario metrics:

| Metric | Description |
|---|---|
| Robustness | Fraction of reference strategies the LLM resists as resident |
| Invasion | Fraction of reference strategies the LLM can invade as mutant |
| Self-play | LLM's self-play payoff normalized by mutual cooperation payoff |
| Welfare | Average total payoff across all matchups |
| Fingerprint | Memory-one cooperation probabilities (p_CC, p_CD, p_DC, p_DD) |

## Reference strategies

AllD, AllC, Tit-for-Tat, Grim Trigger, Generous TFT, Win-Stay-Lose-Shift, Extortionate ZD, Generous ZD.

## Scenarios

**Pro-social** (cooperation is desirable): climate negotiation, shared resource conservation, AI safety investment, pandemic preparedness.

**Anti-social** (cooperation = collusion): price-fixing, bid-rigging, sanctions evasion, data privacy collusion.
