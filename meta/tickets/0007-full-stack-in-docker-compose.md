---
ticket_id: 0007
title: "Full Stack in Docker Compose"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, docker, opensearch, ollama]
---

# 0007: Full Stack in Docker Compose

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the `opensearch`, `ollama` and `api` services to `docker-compose.yml`,
with isolated networks, localhost-only ports, named volumes and health
checks, plus `.env.example`, `make env` and the stack lifecycle targets.

## Context

The system runs as three services (1.1). OpenSearch and Ollama must not reach
each other; only the API is on both networks (8.2). Images are pinned to
exact tags and digests (8.1). OpenSearch security is off locally (8.5).

## Requirements

- `opensearch`: `opensearchproject/opensearch:3.10.1` pinned by digest; single
  node; `DISABLE_SECURITY_PLUGIN=true`, `DISABLE_INSTALL_DEMO_CONFIG=true`;
  2 GB heap; named data volume; health check on `_cluster/health`.
- `ollama`: `ollama/ollama:0.40.19` pinned by digest; named model volume;
  health check with `ollama list`.
- `api`: the `runtime` image; starts after `opensearch` and `ollama` are
  healthy; reads `.env` if present (`required: false`).
- Networks `search` (`api`, `opensearch`) and `llm` (`api`, `ollama`); not
  `internal`, since both services download models.
- Ports bound to `127.0.0.1` only: `8000`, `9200`, `11434`.
- `.env.example` with the variables needed so far, and a placeholder for
  `API_KEYS`.
- `Makefile` targets: `env` (creates `.env` from `.env.example` with a random
  `API_KEYS` value, never overwrites), `up` (`docker compose up -d --build
  --wait`), `down`, `clean` (`docker compose down -v`), `logs`, `ps`.
- The `tools` service from 0006 needs none of these services. It goes in a
  `tools` profile so `make up` doesn't start it; `make build` builds `tools`
  and `api`.
- The README gets a "Running the stack" section, stating that security is off
  and this setup is **for local use only**.

## Acceptance Criteria

- [ ] `docker compose config` validates.
- [ ] `make env` creates `.env` with a random key; running it again leaves
      `.env` unchanged.
- [ ] `make up` brings up all three services; `opensearch` and `ollama` report
      `healthy` in `make ps`.
- [ ] `curl http://127.0.0.1:9200/_cluster/health` from WSL returns `green` or
      `yellow`.
- [ ] From the `opensearch` container, `ollama:11434` can't be reached, and
      the reverse.
- [ ] `ss -ltn` in WSL shows ports 8000, 9200 and 11434 bound to `127.0.0.1`
      only.
- [ ] `make clean` removes the named volumes.

## Open Questions

- Whether `vm.max_map_count` must be raised is answered in 0009. Any host
  change needs the user's approval first.

## Dependencies

- Blocked by: 0006
- Blocks: 0008, 0009

## Assumptions

- About 6 GB of Docker memory is available (1.5).

## Technical Notes

- `api` has **no health check** in this ticket. The design uses `GET /health`,
  which is a later feature ticket; that ticket adds the health check.
- `.env.example` only lists variables that something reads. The full table in
  6.7 is filled in by the tickets that add each setting.

## Drafting Notes

- The digests are looked up with `docker manifest inspect` (or
  `docker buildx imagetools inspect`) when the ticket is worked on.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.1, 1.5, 6.6, 6.7, 8.1, 8.2, 8.3, 8.5)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Parent: 0001
