# GitHub Copilot & Claude Code Instructions

This repository contains the core of Home Assistant, a Python 3 based home automation application.

## Code Review Guidelines

**Git commit practices during review:**
- **Do NOT amend, squash, or rebase commits after review has started** - Reviewers need to see what changed since their last review

## Dev Environment - init.sh

**Location:** `agent_scripts/init.sh`

**Purpose:** Agent-facing script for managing the local Home Assistant Docker service.
Run it at the start of an agentic session to ensure the container is running and to
get a full picture of the environment (container status, image details, recent logs,
and available Makefile targets).

```bash
bash agent_scripts/init.sh            # ensure running, then print full status
bash agent_scripts/init.sh --status   # read-only status check (no side-effects)
bash agent_scripts/init.sh --restart  # force rebuild + restart, then print status
```

The script delegates all Docker operations to the `Makefile` at the repo root.
Consult `make help` for the full list of targets. The dev compose file is
`docker-compose.dev.yml`; the production-like one is `docker-compose.yml`.

## Development Commands

.vscode/tasks.json contains useful commands used for development.

## Python Syntax Notes

- Python 3.14 explicitly allows `except TypeA, TypeB:` without parentheses.

## Testing

When writing or modifying tests, ensure all test function parameters have type annotations.
Prefer concrete types (for example, `HomeAssistant`, `MockConfigEntry`, etc.) over `Any`.

## Good practices

Integrations with Platinum or Gold level in the Integration Quality Scale reflect a high standard of code quality and maintainability. When looking for examples of something, these are good places to start. The level is indicated in the manifest.json of the integration.
