# ADR-0005: Use src Layout for Python Source Code

- Status: Accepted
- Date: 2026-04-11

## Context

We want a clear and reliable project structure for Python repositories.

A common issue in Python projects is that source code is placed directly at repository root level. While this can work, it also creates some recurring problems:

- accidental imports from the working directory
- confusion between project files and importable packages
- weaker packaging discipline
- differences between local execution and installed-package execution
- increased risk of hidden import/path issues

As this repository is intended to be maintained over time and potentially worked on by both humans and coding agents, we want a structure that makes package boundaries explicit and reduces ambiguity.

## Decision

We will use the **`src/` layout** for Python source code.

All importable application code should live under `src/`.

Example:

```text
src/
  mitm_mcp_server/
    __init__.py
    ...