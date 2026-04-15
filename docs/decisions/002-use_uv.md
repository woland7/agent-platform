# ADR-0002: Use uv for Python Dependency and Environment Management

- Status: Accepted
- Date: 2026-04-11

## Context

We want a modern, consistent approach to Python project management across repositories.

Historically, Python projects often combine several tools and workflows for:

- virtual environment creation
- dependency installation
- lockfile handling
- Python version management
- package publishing support
- script execution

This often leads to fragmented developer experience, slower onboarding, and inconsistent project setup across teams.

We want a tool that is:

- modern
- fast
- simple to adopt
- suitable for local development and CI
- appropriate as a default choice for new Python projects

## Decision

We will use **uv** as the default tool for Python dependency and environment management.

`uv` will be the standard entry point for:

- creating and managing virtual environments
- installing dependencies
- managing locked dependencies where applicable
- running project commands in a consistent way
- supporting modern Python project workflows

New Python projects should be set up with `uv` by default unless there is a strong, explicit reason to choose otherwise.

## Rationale

We choose `uv` because it offers a modern and efficient workflow that reduces friction for both developers and CI systems.

It provides a cleaner default experience than mixing older tools and conventions, and it supports a more standardized project setup across repositories.

## Consequences

### Positive

- Faster and simpler environment and dependency workflows
- More consistent setup across projects
- Better onboarding for new repositories
- Cleaner standardization for local and CI usage
- Aligns with modern Python tooling direction

### Negative

- Some contributors may be more familiar with older tooling
- Existing repositories may require migration effort
- Tooling and team habits may need to be updated

## Notes

This ADR defines the default direction for Python dependency and environment management.

Exceptions are allowed, but they should be explicit and justified.