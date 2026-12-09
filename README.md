# ai-kb-assistant

A service that answers questions over a company knowledge base and always cites its sources.

Built as the capstone project of a 5-week AI engineering course: from a plain HTTP service
to a retrieval-augmented assistant with tool calling, evaluation and production hardening.

## Problem

Knowledge lives in scattered documents: policies, runbooks, onboarding notes. People either
ask a colleague or search by keywords, and answers arrive without a source, so nobody can
verify them. The service answers a question over a company knowledge base and always returns
the documents — with locations — that the answer is based on.

Week 1-2 scope: accept a document (validate, normalize, deduplicate, store), expose it over
HTTP, and keep the codebase inside a layered architecture that a week-3 retrieval layer can
plug into without rewrites.

## Status

Week 2 — core document module: ingest API, in-memory repository, layered structure,
property-ready tests, project context for agents in `docs/context/`.

## Architecture

Layered, dependencies point inwards: `domain` (pure rules) ← `application` (use cases) ←
`api` (HTTP), with `infrastructure` implementing domain ports. The future AI layer is a port,
not a direct SDK call.

Full picture: [`docs/context/architecture.md`](docs/context/architecture.md).

## Dependencies

Runtime: FastAPI + uvicorn + pydantic-settings. Development: pytest, httpx, ruff.
Versions, purposes and the "no new package without approval" rule:
[`docs/context/dependencies.md`](docs/context/dependencies.md).

## Quickstart

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[dev]"

cp .env.example .env            # fill in values locally, never commit .env
python scripts/check.py         # lint + tests
uvicorn kb_assistant.app:app --reload
```

## Verify

```bash
python scripts/check.py         # ruff + pytest, non-zero exit on failure
```

## Layout

```
src/kb_assistant/   application code, layered: domain -> application -> api (+ infrastructure)
tests/              pytest suites
scripts/            developer entry points: check.py, gen_signatures.py
docs/context/       project context for agents: architecture, modules, dependencies, signatures
docs/specs/         module contracts
docs/homework01session.md   log of prompts sent to the coding agent (course requirement)
AGENTS.md           repository constitution for AI coding agents
.env.example        configuration template (real values live in .env)
```

## Roadmap

| Week | Focus |
|---|---|
| 1 | Skeleton, configuration, feedback loop |
| 2 | Engineering quality: unit/integration tests, security audit |
| 3 | LLM API, structured outputs, hybrid RAG |
| 4 | Agent loop, tool calling, MCP, evals |
| 5 | Observability, caching, token budgets, prompt-injection defence |
