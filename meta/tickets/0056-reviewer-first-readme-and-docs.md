---
ticket_id: 0056
title: "Reviewer-First README and docs/"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0051"
tags: [readme, documentation]
---

# 0056: Reviewer-First README and `docs/`

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Rewrite the README for a reviewer: a short overview with a diagram, the
ingest and query flow, the trade-offs linked to their ADRs, the design,
where to look in the code and the deliberate extras, then the API. Move
operator detail to `docs/`, and cut the README to about 200–250 lines with
no ticket history.

## Context

The README is 717 lines. Its first API example is at line 265 and search at
387; logging and redaction take ~85 lines; the design and `meta/decisions/`
are never linked; "design 8.3/2.1/8.7" are never resolved; and it is full
of ticket numbers, ticket-dated note links, and upgrade notes for stacks
"started before 0045/0050" that no fresh clone has. (Review majors 2, 3
and 7; minors on the startup check, evaluation and agent workflow.)

## Requirements

- **Top section, before Quick start:** what it is in two sentences; an
  ASCII diagram (api, OpenSearch with the two pipelines, Ollama, the
  networks); the ingest flow (validate → client exists → summary → uses
  line → save through the ingest pipeline) and the query flow (two
  searches in parallel → RRF); 5–8 trade-offs, each linked to its ADR
  (0001, 0003–0009; 0002 and 0010 as superseded or withdrawn); a link to
  the design; "Where to look in the code"; "Deliberate extras beyond the
  brief" (redaction, startup check, body limits, problem+json, request
  IDs, `/health`, the uses line, the evaluation harness, stricter client
  validation) and what is deliberately not there (no `GET`, so no way to
  read a document's `content` after upload).
- **README keeps:** Quick start (rewritten in 0057), authentication in
  short, the three endpoints with their examples, Search (as corrected in
  0055), an error table, `/health` in short, Known limitations, Future
  work, and links to `docs/`.
- **Moved to `docs/`, content kept:** `docs/configuration.md`
  (configuration, logging, redaction, summaries and document limits, the
  authentication details); `docs/operations.md` (the `make` targets,
  running the stack, the startup check, health internals, the test
  stacks); `docs/evaluation.md` (`make eval`, the threshold evidence);
  `docs/development.md` (the agent workflow and project rules). The
  document save's log lines include 0052's `Document save outcome
  unknown; it may be stored`.
- **Removed:** ticket numbers, links to ticket-dated notes and validations
  (in the README and `docs/`; `docs/evaluation.md` may link the two
  evaluation notes as evidence), and the upgrade notes for stacks started
  before 0045 or 0050, including the `.env` 0.45 note.
- If 0054 is merged, the service table drops Ollama's port and the
  local-only warning covers what remains.

## Acceptance Criteria

- [ ] `wc -l README.md` is between 200 and 250 (command).
- [ ] `grep -nE '\b00[0-9]{2}\b|meta/(notes|validations|tickets|plans)'`
      finds nothing in `README.md` and nothing but the evaluation note
      links in `docs/` (command).
- [ ] Every relative link in `README.md` and `docs/` resolves to a file
      or heading (command, a small link check in WSL).
- [ ] Every section heading of the old README is in the new README or a
      `docs/` file, or listed as removed in the PR doc (command and
      read-through).
- [ ] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0055
- Blocks: 0057

## Assumptions

- `docs/` is new and lane B's alone.

## Drafting Notes

- Lane B. Lean `/orchestrate` mode.
- Review fixes 2 and 3 in one ticket: both rewrite the whole README.
- ASCII diagram, not Mermaid: it reads the same on GitHub, in an editor and
  in a terminal, like the design's diagrams.

## References

- Review: majors 2, 3, 7; top-5 fixes 2 and 3
- Design: `meta/research/2026-12-01-search-api-architecture.md`
- Decisions: `meta/decisions/`
