# Current Platform Plan

## Intent

Keep Telegram Deals and Flights aligned on the same platform boundaries, then use that implementation reality to guide the next phase.

## Plan

1. Keep Telegram Deals as the canonical reference mini-app and Flights as the second concrete implementation.
2. Preserve the current `router -> service -> tasks -> repository` split across both mini-apps.
3. Keep Dynaconf, Structlog, PostgreSQL, Redis, and Dramatiq as the fixed platform stack.
4. Preserve the generic jobs API and job lifecycle model under `backend/src/app/jobs/`.
5. Keep runtime prompts and CrewAI YAML externalized under `shared/prompts/` and `shared/crewai/`.
6. Extract only small shared helpers already justified by duplication, such as job persistence and runtime asset loading.
7. Define the next product phase around Flights improvements, not around another platform rewrite.
8. Align the frontend shell with the routing rule that each mini-app should live under its own React Router endpoint.

## Definition Of Done

The current stabilization phase is complete when:

- `docker compose up --build` starts frontend, backend, worker, postgres, and redis.
- Backend `/health` returns success.
- Jobs lookup works through `/api/jobs/{job_id}`.
- Telegram Deals runs through the platform service, task, and router boundaries.
- Flights runs through the same boundaries in a request-driven, job-backed flow.
- Job records, Telegram results, and flight search results are durably stored in PostgreSQL.
- Redis remains limited to broker and transient event/state responsibilities.
- Runtime prompts and CrewAI YAML remain in the proper directories.
- Frontend contains Telegram Deals and Flights pages that talk only to the backend.
- Each frontend mini-app is mounted under its own React Router route endpoint.

The next phase begins when:

- The current Flights migration is hardened with richer provider coverage and UI refinement.
- No new architecture or framework is introduced to support those improvements.
