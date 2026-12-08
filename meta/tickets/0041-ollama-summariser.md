---
ticket_id: 0041
title: "Ollama Summariser"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: review
priority: high
parent: "0031"
tags: [ollama, summaries, config]
---

# 0041: Ollama Summariser

**Type**: Task
**Status**: Review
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
- The request (design 3.3, as measured in 0033): `model=SUMMARY_MODEL`,
  `stream: false`, the exact 3.3 system prompt (`system`), the prompt
  `<document>\n{title}\n\n{content}\n</document>` with the markers escaped
  in the title and content, the top-level fields `truncate: false` and
  `shift: false`, and the options `num_ctx=SUMMARY_NUM_CTX`,
  `num_predict=SUMMARY_MAX_TOKENS`, `temperature=SUMMARY_TEMPERATURE`.
- The call is bounded by `SUMMARY_TIMEOUT_SECONDS` (the shared client's
  default timeout is httpx's 5 s).
- The reply is checked (0033): a status other than `200`, a reply that
  isn't JSON or lacks `response`, an empty or whitespace-only `response`,
  or `done` not `true` are failures. `done_reason` `stop` is accepted.
- `done_reason` `length` (the summary reached `num_predict`; about half
  of them do): keep the summary up to its last full sentence and log that
  it was cut. If no full sentence is left, it is a failure.
- Failures: unreachable → `DependencyUnavailable("ollama")` (`503`),
  timeout → `DependencyTimeout("ollama")` (`504`), any other status or a
  failed check → `DependencyFailed("ollama")` (`502`), logging Ollama's
  `error`. Ollama's own status varies: unknown model `404`, malformed
  request `400`, wrongly typed option `500`, prompt over `num_ctx` `400`.
- New settings, validated: `SUMMARY_NUM_CTX` (8192),
  `SUMMARY_MAX_TOKENS` (150), `SUMMARY_TEMPERATURE` (0.2, 0–2),
  `SUMMARY_TIMEOUT_SECONDS` (**110**, from 0033; design 6.7 says 60).
- A fake summariser for unit and component tests, with a way to fail.
- `.env.example`, the README and design 3.3 and 6.7 list the settings and
  the checks.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] With `respx`: the request carries the model, the system prompt, the
      content between the markers, `truncate: false`, `shift: false`, and
      options whose names are exactly `num_ctx`, `num_predict` and
      `temperature` (unit).
- [x] An empty reply, `done` not `true`, each of Ollama's error statuses
      (`400`, `404`, `500`), a timeout and a refused connection each raise
      their error (unit).
- [x] A `length` reply is cut back to its last full sentence; one with no
      full sentence raises `DependencyFailed` (unit).
- [x] Given content that holds the end marker, it can't close the data
      block early (unit; the plan picks how).
- [x] Given invalid values for the new settings, loading fails naming the
      variable (unit).
- [x] On `nevis-test`, a one-page bill gives a non-empty summary within the
      timeout (integration).
- [x] `make check` and `make test-integration` pass.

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
- From 0033 (`meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md`):
  - Without `truncate: false`, Ollama answers `200` to a prompt over
    `num_ctx` and silently keeps only its end, dropping the system prompt.
    With it, `400` "request (N tokens) exceeds the available context
    size". Without `shift: false`, output that reaches the end of the
    context shifts it silently.
  - A misspelt option is accepted with `200` and ignored, so `num_ctx`
    would fall back to 4096 unnoticed: the option-name test pins it.
  - `prompt_eval_count` includes cached tokens.
  - Times on CPU: a bill 5–8 s, English at the cap 30–32 s, the largest
    content that fits 8192 tokens 48–51 s; 110 s is twice the slowest. A
    client timeout makes Ollama stop the work.
  - Prompt injection in the content succeeded in 6 of 6 runs; escaping the
    markers still matters, since an early `</document>` is honoured.

## Drafting Notes

- The summariser comes after `POST /clients` and before the document
  ticket, so the upload ticket wires up parts that are each tested.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 3.2, 3.3, 4.1, 6.2, 6.7, 7.1, 7.3)
- Notes: 0033's notes
- Decisions: `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
