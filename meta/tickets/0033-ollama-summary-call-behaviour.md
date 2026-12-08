---
ticket_id: 0033
title: "Ollama Summary Call Behaviour"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: spike
status: draft
priority: high
parent: "0031"
tags: [ollama, summaries, spike]
---

# 0033: Ollama Summary Call Behaviour

**Type**: Spike
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Check by hand, with curl against the dev stack's Ollama 0.40.19 and
`qwen2.5:1.5b`, the summary call 3.3 designs: what it returns, how long it
takes, whether input longer than `num_ctx` is cut off silently and how to
detect it, and how Ollama reports errors. The answers fix the summariser's
checks and timeouts before 0041 is written.

## Context

3.3 sets `num_ctx` to 8192 and caps `content` at 20,000 characters so that
nothing is silently cut off (ADR-0006, ADR-0008). The cap assumes about 4
characters per token; text dense in numbers or in other scripts has fewer,
and Ollama's behaviour past `num_ctx` is unchecked. 3.3 also estimates
3–15 s per summary on CPU against a 60 s timeout, and 1.5 estimates
Ollama's memory without the 8192 context. Every later summary depends on
these numbers.

## Requirements

Research questions, with `POST /api/generate`, `stream: false`, and the
3.3 options and system prompt, the content between clear markers (4.1):

1. The response fields: `response`, `done`, `done_reason`,
   `prompt_eval_count`, `eval_count` and the durations.
2. For a one-page bill and a 20,000-character English financial document:
   the prompt tokens, the time (warm and after the model is unloaded), the
   summary text, and the ollama container's memory, three runs each.
3. For input past `num_ctx` (a 20,000-character text dense in numbers, and
   one about 40,000 characters long): is it cut off, refused or reported?
   Is there a field (such as `prompt_eval_count`, or `done_reason`) the
   summariser can check to fail loudly? What is the largest content that
   fits with the prompt and `num_predict`?
4. A summary that reaches `num_predict` (150): its `done_reason`, and
   whether 150 tokens fit 2–3 sentences.
5. Errors: an unknown model, a malformed request, and a request cut by a
   client timeout: status codes and bodies.
6. Prompt injection: content that tells the model to ignore its
   instructions. Record what the summary says (4.1, 8.7).

Record a recommendation for 0041 and 0042: the checks on the reply, whether
`DOCUMENT_CONTENT_MAX_CHARS` or `SUMMARY_NUM_CTX` should change, and whether
`SUMMARY_TIMEOUT_SECONDS` (60) holds for a cold model. Time-box: half a day.

## Acceptance Criteria

- [ ] Each question has a written answer, with the commands and outputs that
      prove it, under `meta/notes/`.
- [ ] The notes say whether 3.3's "nothing is silently cut off" holds with
      the 20,000-character cap, and if not, what makes it hold.
- [ ] If an answer contradicts the design (1.5, 3.3, 6.7) or ADR-0006, the
      design records it.
- [ ] The dev stack's model volume is unchanged.

## Open Questions

- None beyond the research questions above.

## Dependencies

- Blocked by: 0032
- Blocks: 0034

## Assumptions

- The dev stack's `qwen2.5:1.5b` from 0009 is still pulled.

## Technical Notes

- `keep_alive: 0` on a request unloads the model afterwards, for the cold
  timing.
- `docker stats --no-stream` gives the container's memory.
- The test documents are synthetic, as in 0022: no real personal data.

## Drafting Notes

- A spike, so no tests. 0041 turns the answers into unit tests with `respx`
  and one integration test against the real model.
- Blocked by 0032 only to keep the tickets in one order; the two spikes
  are independent.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.5, 3.2, 3.3, 4.1, 6.7, 8.7)
- Notes: `meta/notes/2026-12-06-0022-brief-address-proof-example.md` (synthetic documents)
- Decisions: `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
