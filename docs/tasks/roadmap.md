# Task Roadmap

This is the ordered execution path. It answers "what should happen next, in sequence?"

For the work actively in progress right now, see [Current](./current.md).

## Phase 1: Platform scaffold plus Telegram migration

- Create the monorepo structure.
- Stand up Docker Compose, frontend shell, backend shell, worker shell, postgres, and redis.
- Add Dynaconf, Structlog, and the health endpoint.
- Migrate the Telegram deal app into the platform structure.

## Phase 2: Jobs system refinement

- Add the jobs model.
- Add the jobs API.
- Harden the job lifecycle.
- Clean up worker integration.

## Phase 3: Telegram improvements

- Extract runtime prompts.
- Add CrewAI YAML setup.
- Add typed agent wrappers where justified.
- Improve UI integration.

## Phase 4: Flights

- Add the second mini-app using the same structure.
- Port the flight search logic into the monorepo.
- Keep the first migrated version request-driven and job-backed.

## Phase 5: Hardening and shared abstractions

- Improve provider coverage and UX for Flights.
- Extract only repeated patterns justified by real duplication.
- Continue hardening implemented apps without introducing another platform rewrite.
