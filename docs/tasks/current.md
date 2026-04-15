# Current

This file captures the work currently in focus.

## Active focus

- Harden Flights as the second mini-app without changing platform boundaries.
- Refine the Flights frontend route so the request flow is clearer and more usable.
- Keep Telegram Deals and Flights aligned on the same `router -> service -> tasks -> repository` pattern.
- Preserve the jobs API and worker lifecycle while tightening behavior rather than rewriting the stack.
- Extract only small shared helpers that are already justified by real duplication.

## Guardrails for current work

- Do not introduce a new architecture, queue, storage model, or prompt system.
- Keep PostgreSQL as the durable store and Redis limited to broker, cache, and transient state.
- Keep runtime prompts in `shared/prompts/` and CrewAI YAML in `shared/crewai/`.
- Keep frontend mini-apps talking only to the FastAPI backend.
