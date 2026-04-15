# ADR-0004: Use structlog for Application Logging

- Status: Accepted
- Date: 2026-04-11

## Context

Logging is a foundational concern across Python services and applications.

Traditional unstructured logging often leads to problems such as:

- inconsistent message formats
- poor machine readability
- weak contextual information
- difficulty correlating events across systems
- brittle parsing in observability pipelines

We want logging that is:

- structured
- consistent
- suitable for both human and machine consumption
- easy to enrich with contextual fields
- appropriate for modern service and automation environments

## Decision

We will use **structlog** as the default logging approach for Python applications and services.

Application logs should be emitted through `structlog` rather than relying only on plain string-oriented logging patterns.

Structured fields should be preferred over embedding critical information inside free-form message text.

## Rationale

`structlog` provides a practical and explicit way to produce structured logs while keeping application logging readable and maintainable.

It improves the quality of logs for:

- debugging
- observability
- filtering and search
- downstream ingestion into log platforms
- correlation across requests, jobs, workflows, and services

It also encourages better logging discipline by making context first-class rather than incidental.

## Consequences

### Positive

- Logs become easier to query and analyze
- Contextual information can be attached consistently
- Better fit for modern observability pipelines
- More reliable logging across services and automation workflows
- Encourages explicit, structured logging practices

### Negative

- Slight learning curve for contributors used to plain logging
- Requires some initial setup and conventions
- Teams must be disciplined about using structured fields meaningfully

## Notes

This ADR establishes `structlog` as the default logging direction for new Python services.

Specific formatting, processors, environment-specific rendering, and integration details may be defined at project level if needed.