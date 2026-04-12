# LLM Social Intelligence Benchmark

## Project structure
- `src/llm_social_intelligence/` — main package
- `docs/research_plan.md` — full research plan
- `results/` — benchmark output (gitignored)

## Development
- Uses `uv` for dependency management
- `uv sync` — install all deps
- `uv run ruff check src/` — lint
- `uv run ruff format src/` — format
- `uv run pytest` — test
- `uv run python -m llm_social_intelligence.run_baseline --model llama3.2` — run baseline

## Key conventions
- Donation game parameterization: B=3, C=1 (T=3, R=2, P=0, S=-1)
- LLM accessed via OpenAI-compatible API (works with Ollama, llama.cpp, vLLM, LM Studio)
- Temperature 0 for deterministic baseline
- 50 rounds per match, not communicated to the LLM
