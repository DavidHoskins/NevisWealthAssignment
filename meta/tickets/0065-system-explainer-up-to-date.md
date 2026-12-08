---
ticket_id: 0065
title: "System Explainer Up to Date After 0052-0059"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: todo
priority: medium
parent: "0060"
tags: [documentation, explainer, ste]
---

# 0065: System Explainer Up to Date After 0052-0059

**Type**: Task
**Status**: Todo
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Bring `meta/research/2026-12-08-system-explainer.md` in line with the code
on `master` after tickets 0052-0059. Change only what is out of date, in
the explainer's STE style. Check every `file:line` reference in the
sections that change.

## Context

The explainer describes the code at `63a7846`. Epic 0051 left it open
(0059 review). Out of date, found in drafting:

- 1.3: Ollama's port 11434 is "for debug work"; 0054 removed the
  published port.
- 1.4: `start_period` of 40 minutes and a worst case of about 32 minutes;
  now 45 and 37 minutes, with four waits (0059).
- 3.5: the state rules and step 6 do not show the wait for the live
  state in the ML Commons profile API before the model ID is set (0059).
- 8.2, last paragraph: the restart window. Now the startup check and
  `/health` wait for the redeploy; only a restart of OpenSearch under a
  running API still gives `503` (0059).
- 10.1: no `make seed` row (0053).
- 10.2: the caution names a `.env` from before 0050, which no fresh clone
  has.
- 12: lists ten differences between the documents and the code. 0052,
  0054 and 0058 fixed them (for example, one `get_documents` in
  `app/api/dependencies.py:38`; the radial test uses the default
  threshold, `tests/integration/test_radial_search.py:13`).
- 7.3 (added from the 0064 review): the caution says that a default
  `make eval` overwrites the recorded 0047 runs. Now `EVAL_RESULTS`
  defaults to `meta/evaluation/local`, which git ignores, `make
  eval-report` stops when that folder has no runs, and the runs behind
  0.56 are in `meta/evaluation/0050` (0064). 7.4 and 10.1 give the old
  `make eval-report` behaviour.
- Other facts from 0052 and 0054, in the sections that state them: 2.7
  (a cause that is not a `TransportError` is logged by its type name
  only), 5.5 (the document save uses `opensearch_errors(write=True)`),
  6.5 and 10.3 (the radial test uses `document_query`), 8.4 (`/health`
  reads the live state).
- Front matter and intro: `git_commit: 63a7846`. Line references in
  `app/bootstrap/steps/embedding_model.py`, `app/services/health.py`,
  `app/bootstrap/opensearch.py`, `app/repositories/documents.py`,
  `app/api/dependencies.py`, `docker-compose.yml` and `Makefile` moved.

## Requirements

- Each item above fixed, in STE, with the explainer's reference style.
- Section 12 says, per item, which change fixed it, or that it is still
  open. Its count line follows.
- A new short item in 1.4 or 3.5 (and the glossary, if needed) for the
  live model state.
- Each `file:line` reference in the explainer points to an existing file
  and a line range within it. In the files listed in Context, the
  reference also points to the code it names.
- The front matter names the new commit; a `last_updated` line.

## Acceptance Criteria

- [ ] A grep for the stale text (`40\s*minutes`, `32 minutes`, `11434`
      as published, `63a7846`, the `meta/evaluation/0047` default) finds
      none, apart from section 12's history.
- [ ] A reference check script: every `path:line` and `path:a-b` is in
      range (output in the validation record).
- [ ] The STE check on the changed sections has no blocking finding.
- [ ] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: 0066

## Drafting Notes

- Lane B. Lean `/orchestrate` mode.
- Not a full rewrite: the explainer is already in STE (0 contractions in
  the baseline). Its long sentences (about 14) are fixed only in the
  sections that change.
- The explainer stays an internal document; the README does not link it.

## References

- `meta/research/2026-12-08-system-explainer.md` (1.3, 1.4, 2.7, 3.5,
  5.5, 6.5, 7.3, 7.4, 8.2, 8.4, 10.1, 10.2, 10.3, 12)
- `meta/prs/0052-*`, `0053-*`, `0054-*`, `0058-*`, `0059-*`, `0064-*`
- `app/bootstrap/steps/embedding_model.py`, `app/services/health.py`,
  `app/bootstrap/opensearch.py`, `docker-compose.yml`, `Makefile`
