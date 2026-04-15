# ADR-0003: Use Modern Python Build Standards and Build Tools

- Status: Accepted
- Date: 2026-04-11

## Context

Python packaging and build workflows have historically been inconsistent, with many projects relying on legacy or partially outdated patterns.

Examples of common problems include:

- ad hoc packaging configuration
- inconsistent build metadata
- legacy setup patterns
- weak separation between project metadata and build configuration
- unclear publishing and distribution workflows

We want a build approach that is:

- modern
- standards-based
- understandable
- compatible with current Python packaging expectations
- appropriate for long-term maintainability

## Decision

We will use **modern Python build standards and tools** for project packaging and distribution.

In practice, this means:

- using `pyproject.toml` as the canonical project configuration entry point
- following current PEP-based packaging conventions
- avoiding legacy packaging patterns for new projects
- preferring build workflows that are simple, standard, and interoperable

Projects should be structured so they are compatible with modern Python packaging ecosystems and current tooling expectations.

## Rationale

A modern build approach reduces ambiguity, improves maintainability, and aligns projects with the current Python ecosystem.

This makes repositories easier to understand, easier to automate, and easier to evolve over time.

It also avoids carrying forward legacy patterns that create unnecessary technical debt in new codebases.

## Consequences

### Positive

- Cleaner and more standardized project metadata
- Better interoperability with modern tooling
- Easier CI/CD integration
- Easier future maintenance and publishing workflows
- Reduced reliance on legacy packaging approaches

### Negative

- Contributors familiar with older patterns may need to adjust
- Some migration effort may be required for older projects
- Teams must be disciplined about avoiding legacy fallback habits in new repositories

## Notes

This ADR intentionally stays at the standards and direction level.

Concrete tool choices for dependency management or command execution are covered by separate ADRs, such as the decision to use `uv`.