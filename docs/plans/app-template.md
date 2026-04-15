# App Template

## Goal

Every mini-app must follow the same structure and boundaries.

- `telegram_deals` is the **reference implementation**
- `flights` is the **second concrete implementation**
- future apps must conform to this contract

---

## Mini-app contract

A mini-app must provide:

- `router.py` → API surface
- `schemas.py` → typed request/response models
- `service.py` → deterministic business logic + orchestration
- `tasks.py` → async worker entrypoints

A mini-app may additionally provide:

- `repository.py` → persistence layer
- `agent.py` → AI interaction boundary
- `provider.py` → external API integration
- supporting modules only when justified by complexity

---

## Backend structure

`backend/src/app/apps/<app_name>/`

### Required

- `router.py`
- `schemas.py`
- `service.py`
- `tasks.py`

### Optional

- `repository.py`
- `agent.py`
- `provider.py`

Supporting modules allowed only when needed.

---

## Examples

### telegram_deals

Supporting modules:
- `client.py`
- `parser.py`
- `errors.py`
- `scheduler.py`

### flights

Supporting modules:
- `repository.py`
- `agent.py`
- `provider.py`
- `errors.py`

---

## App types

### Scheduled apps

- may include `scheduler.py`
- trigger jobs periodically via worker

Example:
- `telegram_deals`

### Request-driven apps

- triggered via API
- enqueue jobs from requests
- no scheduler required

Example:
- `flights`

---

## Responsibilities

### router.py

- defines endpoints (`/runs`, `/results`, `/events`)
- uses typed schemas
- contains **no business logic**
- delegates immediately to service

---

### service.py

- owns all deterministic logic
- orchestrates providers, agents, repositories
- decides when to enqueue jobs
- never exposes HTTP concerns

---

### tasks.py

- worker entrypoints (Dramatiq)
- calls service methods
- handles:
  - job status updates
  - failures

---

### repository.py

- owns app-specific persistence
- durable storage → PostgreSQL
- optional transient updates → Redis

---

### agent.py

- loads prompts and CrewAI YAML
- validates outputs against schemas
- returns structured data to service

---

### provider.py

- wraps external APIs
- normalizes responses
- never leaks into router/frontend

---

## Frontend structure

`frontend/src/apps/<app_name>/`

### Required

- `Page.tsx`
- `api.ts`

### Optional

- app-specific UI components
- route registration in the shared React Router shell

---

## Frontend contract

- `Page.tsx` owns the app UI
- `api.ts` wraps backend endpoints
- frontend **only talks to backend**
- each mini-app should be exposed on its own frontend route endpoint via React Router

Frontend must NOT:

- call providers directly
- call agents directly
- access prompts or CrewAI YAML
- implement business logic

Frontend routing rule:
- register one route per mini-app in the shared frontend router
- route paths should map cleanly to app identity, for example `/telegram-deals` and `/flights`
- avoid rendering multiple mini-app pages together at the same endpoint except for temporary developer scaffolding

---

## Platform rules

- async work → jobs + worker
- business logic → `service.py`
- prompts → externalized
- agent output → schema-validated
- jobs → shared under `backend/src/app/jobs/`
- durable data → PostgreSQL
- Redis → broker + transient only

---

## Runtime assets

Prompts:


shared/prompts/<app_name>/


CrewAI configuration:


shared/crewai/<app_name>/


---

## Architecture


Frontend → FastAPI → Service → Worker → Database


---

## Core principle

Same boundary for every app. Flexible internals only when justified.
