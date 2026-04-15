# Decisions

This section captures the why behind stable technical choices.

Use these records when a decision changes repository structure, tooling, or long-term operating assumptions. If the question is "why did we standardize on this?", it belongs here.

## Current decision records

- [ADR-0001: Use Architecture Decision Records](./001-decisions_records_first.md)
- [ADR-0002: Use uv for Python dependency and environment management](./002-use_uv.md)
- [ADR-0003: Use modern Python build standards and tools](./003-use_modern_python_build_tools.md)
- [ADR-0004: Use structlog for application logging](./004-use_structlog.md)
- [ADR-0005: Use `src/` layout for Python source code](./005-use_src_layout.md)

## Decision summary

- Backend: FastAPI, Pydantic v2, SQLAlchemy, PostgreSQL, Redis, Dramatiq, Dynaconf, Structlog
- Frontend: React, TypeScript, Vite, TanStack Query, React Router, Tailwind CSS
- Runtime prompts: externalized under `shared/prompts/<app_name>/`
- CrewAI runtime config: externalized under `shared/crewai/<app_name>/`
- Build-time Codex prompts: stored under `docs/prompts/` and never used at runtime
- Storage split: PostgreSQL is durable; Redis is transient, queue, and cache only
- Non-goals: microservices, Kubernetes, NoSQL, time-series storage unless explicitly justified later
