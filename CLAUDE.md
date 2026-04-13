# LLM Social Intelligence Benchmark

## Project structure
- `llm_social_intelligence/` — main package
- `docs/research_motivation.md` — motivation and problem framing
- `docs/research_plan.md` — concrete design and methods
- `results/` — benchmark output (gitignored)

## Pipeline (two-step)
1. `run_baseline` — run LLM matches, save raw payoffs to `results/<model>_payoffs.json`
2. `compute_metrics` — read payoffs, compute metrics, save to `results/<model>_metrics.json`

```
uv run python -m llm_social_intelligence.run_baseline --model qwen2.5:0.5b
uv run python -m llm_social_intelligence.compute_metrics results/qwen2.5:0.5b_payoffs.json
```

## Development
- Uses `uv` for dependency management
- `uv sync` — install all deps
- `uv run ruff check llm_social_intelligence/` — lint
- `uv run ruff format llm_social_intelligence/` — format
- `uv run pytest` — test

## Key conventions
- Donation game: B=3, C=1 (T=3, R=2, P=0, S=-1)
- 8 reference strategies: AllC, AllD, TFT, Grim, Random, WSLS, Extort-ZD, Generous-ZD
- All reference strategies have trembling hand noise ε=0.01
- LLM accessed via OpenAI-compatible API (Ollama, OpenRouter, etc.)
- API key: --api-key flag > $LLM_API_KEY env var > "ollama" default
- Temperature 0 for deterministic baseline
- 50 rounds per match, not communicated to the LLM
- System prompt is scenario-specific (includes payoff structure and scenario-specific JSON actions)
- JSON actions are scenario-specific (e.g., "disarm"/"maintain_arsenal", not "cooperate"/"defect")
- Metrics: L_k (low-mutation strength), H_k (high-mutation strength), R_welfare (social welfare)
