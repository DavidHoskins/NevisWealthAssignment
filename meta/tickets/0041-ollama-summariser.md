---
ticket_id: 0041
title: "Ollama Summariser"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0031"
tags: [ollama, summaries, config]
---

# 0041: Ollama Summariser

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the `Summarizer` protocol and `OllamaSummarizer`, which summarises a
document's content with `POST /api/generate` and the 3.3 options, checks the
reply, and raises 0037's dependency errors: unreachable `503`, timeout
`504`, any other failure `502`.

## Context

Summaries are generated during the upload, before saving, with no fallback
(3.3, ADR-0006, ADR-0008). `num_ctx` is set explicitly so input isn't cut
off silently. The content sits between markers and the system prompt
treats it as data (4.1). 0033 found how Ollama 0.40.19 answers, how long a
summary takes, and whether a cut-off can be detected.

## Requirements

- `app/summarizer/`: a `Summarizer` protocol (`summarise(title, content)
  -> str`, or the plan's shape) and `OllamaSummarizer` on the startup
  context's Ollama client.
- The request: `model=SUMMARY_MODEL`, `stream: false`, the 3.3 system
  prompt, the content between clear markers, and the options
  `num_ctx=SUMMARY_NUM_CTX`, `num_predict=SUMMARY_MAX_TOKENS`,
  `temperature=SUMMARY_TEMPERATURE`.
- The call is bounded by `SUMMARY_TIMEOUT_SECONDS` (the shared client's
  default timeout is httpx's 5 s).
- The reply is checked: an empty or whitespace-only `response`, a reply
  that isn't JSON or lacks `response`, and any check 0033 recommends (a
  cut-off prompt) are failures.
- Failures: unreachable → `DependencyUnavailable("ollama")`, timeout →
  `DependencyTimeout("ollama")`, an error status or a failed check →
  `DependencyFailed("ollama")`.
- New settings, validated, with the 6.7 defaults unless 0033 changed them:
  `SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS` (150),
  `SUMMARY_TEMPERATURE` (0.2, 0–2), `SUMMARY_TIMEOUT_SECONDS` (60).
- A fake summariser for unit and component tests, with a way to fail.
- `.env.example`, the README and design 3.3 and 6.7 list the settings and
  the checks.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] With `respx`: the request carries the model, the options, the system
      prompt and the content between the markers (unit).
- [ ] An empty reply, an error status, a timeout and a refused connection
      each raise their error (unit).
- [ ] Given content that holds the end marker, it can't close the data
      block early (unit; the plan picks how).
- [ ] Given invalid values for the new settings, loading fails naming the
      variable (unit).
- [ ] On `nevis-test`, a one-page bill gives a non-empty summary within the
      timeout (integration).
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0040
- Blocks: 0042

## Assumptions

- 0033's notes give the reply fields and the cut-off check.

## Technical Notes

- An empty reply is a `502`: the dependency answered, but not with a usable
  summary (3.3 says only that it counts as a failure).
- The summary is stored as plain text and never executed (4.1); its length
  is capped by `num_predict`.
- The integration test needs the model in `nevis-test-ollama-models`,
  pulled by the startup check (0020).

## Drafting Notes

- The summariser comes after `POST /clients` and before the document
  ticket, so the upload ticket wires up parts that are each tested.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 3.2, 3.3, 4.1, 6.2, 6.7, 7.1, 7.3)
- Notes: 0033's notes
- Decisions: `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
