# Architecture

## Overview

This project is a monorepo with:

- frontend: React UI
- backend: FastAPI API and orchestration
- worker: Dramatiq async execution
- postgres: persistent storage
- redis: queue and cache
- shared prompts: versioned AI behavior assets
- shared CrewAI YAML: runtime agent and task configuration

Current implemented mini-app:

- Telegram Deals
- Flights

## Runtime flow

Frontend → FastAPI → Services → Worker → Database

## Responsibilities

### Frontend
- user interface
- app pages
- forms
- results views
- job status polling
- each app should be served under its own route endpoint via React Router

Current implementation:
- `frontend/src/apps/telegramDeals/Page.tsx` triggers Telegram scans through FastAPI and polls Telegram results plus generic job status
- `frontend/src/apps/flights/Page.tsx` submits natural-language flight searches through FastAPI, polls generic job status, and loads persisted flight results by job id

Frontend routing rule:
- the frontend shell should use React Router
- each mini-app should be mounted under its own route, for example `/telegram-deals` and `/flights`
- the shared shell may provide navigation, but app pages should not be co-rendered as one combined endpoint

### Backend
- API contracts
- business logic
- persistence
- orchestration
- integration boundaries
- agent wrapping

Current implementation:
- API router lives in `backend/src/app/api/router.py`
- `/api/health` is implemented
- `/api/jobs/{job_id}` is implemented as a generic jobs boundary
- `/api/telegram-deals/*` exposes Telegram-specific operations
- `/api/flights/*` exposes request-driven flight search operations
- mini-app repositories own PostgreSQL writes for app result payloads
- shared job persistence lives under `backend/src/app/jobs/`

### Worker
- background jobs
- scans
- searches
- long-running tasks
- agent-assisted processing where needed

Current implementation:
- Dramatiq consumes Telegram and Flights jobs
- a lightweight scheduler module enqueues periodic Telegram jobs
- Flights remains request-driven and does not add a scheduler
- scheduler and worker run in the same container process tree today
- tasks are thin worker entry points and defer business logic to mini-app services

### PostgreSQL
- persistent system of record

Current implementation:
- stores `jobs`
- stores `telegram_deal_results`
- stores `flight_search_results`
- Telegram job rows may reference result rows by `result_id`
- flight result rows reference their originating `job_id`

### Redis
- queue broker
- cache
- transient state

Current implementation:
- Dramatiq Redis broker
- Telegram result pubsub for SSE/event streaming
- not used as the durable result store

## Prompt separation

### Build-time prompts
Used for Codex and code generation only.
Stored under `docs/prompts/`.

### Runtime prompts
Used by CrewAI agents during application execution.
Stored under `shared/prompts/<app_name>/`.

These two prompt systems must remain separate.

## Agent boundary

Agents enrich workflows but do not control the system.

Agents may:
- classify
- summarize
- interpret

Agents must not:
- own persistence
- own orchestration
- replace deterministic service logic

Current Telegram implementation follows that split:

- deterministic Python handles Telegram parsing, discount extraction, deduplication, and link extraction
- CrewAI is used only for relevance evaluation of already-filtered deals
- agent output is validated against typed schemas before persistence
- prompt and YAML loading are isolated in the Telegram agent runner rather than mixed into service logic

Current Flights implementation follows the same split:

- deterministic Python handles location normalization, provider aggregation, deduplication, and ranking
- OpenAI is used only to parse natural-language requests into typed search parameters
- CrewAI is used only to summarize already-ranked offers
- agent output is validated against typed schemas before persistence
- provider access and prompt/YAML loading remain isolated from the router

## Initial migration target

Implemented apps currently live under:

- `backend/src/app/apps/telegram_deals/`
- `backend/src/app/apps/flights/`
- `frontend/src/apps/telegramDeals/`
- `frontend/src/apps/flights/`
- `shared/prompts/telegram_deals/`
- `shared/prompts/flights/`
- `shared/crewai/telegram_deals/`
- `shared/crewai/flights/`

## Current Implementation Notes

- Docker Compose currently uses host networking for all services in this repository
- backend and worker mount the legacy `tg-deal/telegram_deals.session` file read-only
- the Telegram client copies that session into `/tmp` before use so Telethon can write runtime state
- Telegram Deals is the canonical current example of router → service → tasks → repository separation
- Flights is the second concrete example and uses the same boundaries in a request-driven flow
