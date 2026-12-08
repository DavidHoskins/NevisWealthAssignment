---
adr_id: ADR-0006
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [summarisation, llm, ingest]
---

# ADR-0006: Document Summaries by a Local LLM When Documents Are Uploaded

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

Search results show a document summary instead of its full content
(ADR-0005). The project should run with docker-compose and no API keys
(ADR-0004), and client documents are sensitive. LLM summarisation is slow:
seconds per document on CPU, far too slow to run on every search.

## Decision Drivers

- Search must stay fast
- No API keys and no data leaving the deployment
- Summariser faults must be visible, not hidden (ADR-0008)
- Summaries should read well, not just be truncated text

## Considered Options

1. **Ollama container with a small instruct model (`llama3.2:3b` / `qwen2.5:1.5b`)** — good summaries, simple HTTP API, but a 1–2 GB model and slow on CPU
2. **Hugging Face summarisation model in-process (`distilbart-cnn`)** — no extra service, but weaker summaries and still heavy
3. **Extractive summary only (lead sentences / TextRank)** — instant and dependency-free, but lower quality
4. **Hosted LLM API** — best quality, but needs a key and sends data to a third party

## Decision

We will generate summaries **when a document is uploaded, never at search
time**, and store them in a `summary` field on the document record in
OpenSearch (ADR-0007).

- **Model:** an Ollama service in docker-compose running `qwen2.5:1.5b`
  (configurable), called through a `Summarizer` interface.
- **No fallback (ADR-0008):** if Ollama can't be reached, errors or times
  out, the failure is reported explicitly and no degraded summary is stored.
  An earlier draft stored an extractive summary as a fallback; that was
  rejected because it hides faults.
- **Timing:** the summary is generated **during the `POST` request, before
  the document is saved**. Any failure ends the request and nothing is
  saved, so every searchable document has a real summary. Background
  generation (fast `201`, an explicit summary state, re-queuing after
  restarts) is future work.
- **Context window:** `num_ctx` is set explicitly and `content` length is
  capped, and the call sends `truncate: false`, so Ollama refuses (→ `502`)
  rather than cuts input that exceeds `num_ctx`; input is never silently cut
  off. `num_ctx` and the cap are environment variables (architecture design,
  sections 3.3 and 6).

## Consequences

### Positive

- Search speed doesn't depend on the LLM
- Every stored summary is a real LLM summary; no hidden quality drop
- Data stays local

### Negative

- docker-compose pulls a multi-GB model on first run; documented in the README
- Document uploads depend on Ollama being available
- Uploading a document is slower if summarised synchronously
- Small local models can hallucinate; the prompt must keep the summary to the facts in the text

### Neutral

- The `Summarizer` interface allows a hosted LLM later through configuration

### Later changes

- 2026-12-08: the call sends `truncate: false`. Spike 0033 found that
  Ollama 0.40.19 silently cuts a prompt longer than `num_ctx` (it keeps the
  end and drops the system prompt), and that the 20,000-character cap fits
  8192 tokens only for English. With `truncate: false` Ollama refuses such
  a prompt with `400`, answered `502`
  (`meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md`).
- 2026-12-08: a second call per upload, with the same model and options,
  writes a short "uses" line that is embedded for search, not returned
  (0045, ADR-0004). One call for both failed with `qwen2.5:1.5b`
  (`meta/notes/2026-12-08-0045-uses-expansion-probe.md`).

## References

- `meta/decisions/ADR-0004-local-embedding-model.md` — Related local-model decision
- `meta/decisions/ADR-0005-unified-search-response.md` — Where summaries are shown
- `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md` — Why there is no fallback
