# AGENTS.md

## Purpose

This repository is a monorepo for a modular AI utility platform built with:

- React frontend
- FastAPI backend
- Dramatiq worker
- PostgreSQL
- Redis
- Dynaconf
- Structlog
- CrewAI as an internal subsystem

## Prompt separation (CRITICAL)

There are two distinct prompt systems.

### 1. Codex / development prompts
- used to generate or refactor code
- stored under `docs/prompts/`
- supported by `AGENTS.md` and the staged docs under `docs/`, especially `docs/decisions/`, `docs/plans/`, and `docs/tasks/`
- must never be used at runtime

### 2. CrewAI / runtime prompts
- used by agents during application execution
- stored under `shared/prompts/<app_name>/`
- referenced by `shared/crewai/<app_name>/*.yaml`

Rules:
- do not mix these two systems
- do not store Codex prompts under `shared/prompts/`
- do not store runtime prompts under `docs/`

## Core architecture rules

- Frontend talks only to FastAPI
- Backend owns business logic, orchestration, persistence, and integrations
- Agents are internal only and must never be exposed as raw API concepts
- Long-running operations must use the jobs system and the worker
- Deterministic logic belongs in services, not in prompts or agents

## Infrastructure rules

- PostgreSQL is the system of record
- Redis is used for cache, queue, and transient state
- Dramatiq is the async worker system
- Do not introduce alternative queue systems unless explicitly requested
- Do not introduce NoSQL or time-series databases unless explicitly requested

## Configuration rules

- Use Dynaconf
- All configuration access must go through `app.core.config.settings`
- Do not use `os.getenv` directly in application code
- Configuration is read-only at runtime
- Secrets must not be committed

## Logging rules

- Use Structlog
- Do not use `print()` for application logging
- Include structured fields such as `event`, `job_id`, `app_name`, and `component` when relevant

## Mini-app backend pattern

Each mini-app lives under `backend/app/apps/<app_name>/` and should contain:

- `router.py`
- `schemas.py`
- `service.py`
- `tasks.py`

Optional:
- `repository.py`
- `agent.py`

## Mini-app frontend pattern

Each mini-app lives under `frontend/src/apps/<app_name>/` and should contain:

- `Page.tsx`
- `api.ts`
- supporting UI components

## Agent boundary

Use agents only for:
- classification
- summarization
- interpretation
- controlled extraction when deterministic rules are painful

Do not use agents for:
- database writes
- job orchestration
- routing
- filtering that can be done deterministically
- core system control flow

Agent outputs must be validated against typed schemas.

## Prompt management

- Prompts are stored in the repository
- Prompts must not be hardcoded in Python
- Runtime prompts are versioned as `v1.md`, `v2.md`, and so on
- CrewAI YAML should reference prompt files instead of embedding long prompt text

## CrewAI configuration

- CrewAI agents and tasks are defined in YAML under `shared/crewai/`
- Prompt content is stored separately in Markdown under `shared/prompts/`
- Python loads YAML and Markdown, binds tools, and validates outputs

## Storage split

PostgreSQL stores:
- jobs
- results
- settings
- saved searches
- histories

Redis stores:
- queue state
- cache
- transient execution state

## Naming conventions

- Python modules: snake_case
- Python classes: PascalCase
- React components: PascalCase
- API paths: kebab-case
- database tables: snake_case plural

## Testing expectations

- deterministic logic should be tested
- services and APIs should have tests
- agent wrappers should be mock-tested
- avoid giant brittle end-to-end suites for the initial migration

## First migration priority

The first substantial task is to port the existing Telegram deal app into this platform architecture without losing current functionality.

## Do not

- introduce microservices
- expose raw agent endpoints
- bypass the service layer
- mix random configuration patterns
- invent a different structure for each mini-app
