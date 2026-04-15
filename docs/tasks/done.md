# Done

Completed work that is already part of the platform:

- Monorepo scaffold is in place.
- Frontend, backend, worker, postgres, and redis run through Docker Compose.
- Dynaconf is the repository configuration pattern.
- Structlog is the repository logging pattern.
- `/api/health` is implemented.
- Generic jobs persistence and `/api/jobs/{job_id}` are implemented.
- Telegram Deals is migrated and remains the reference mini-app.
- Flights is migrated as the second concrete mini-app.
- Telegram and flight results are durably stored in PostgreSQL.
- Runtime prompts are externalized under `shared/prompts/`.
- CrewAI agent and task configuration is externalized under `shared/crewai/`.
- Frontend mini-app pages talk only to the backend.
