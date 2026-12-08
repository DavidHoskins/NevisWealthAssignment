---
date: "2026-12-08"
type: plan
ticket: "0045"
status: approved
---

# 0045: Document Uses Expansion (lean plan)

Probe (`meta/notes/2026-12-08-0045-uses-expansion-probe.md`): the
embedding side works. When the bill's uses line names "proof of address",
"address proof" → bill rises from 0.0928 to 0.6099 and "NevisWealth" stays
at 0.2259. Generation with `qwen2.5:1.5b` is unreliable: the few-shot
prompt names "proof of address" for the bill in about 4 of 10 calls, never
greedily, and a stronger hint leaks into the garden notes. Decided with
the orchestrator: build it anyway, on by default and switchable
(`DOCUMENT_USES_EXPANSION`), for the final evaluation to compare; the
prompt stays as probed; the docs say the brief's example is not met
reliably.

## Decisions

- **A second call, not a structured reply.** In one call `qwen2.5:1.5b`
  either dropped the summary and looped, or (JSON `format`) didn't name the
  bill's use (probe 1 and 3). `OllamaSummarizer.describe_uses(title,
  content)` sends the probe's few-shot prompt with the same model,
  `num_ctx`, temperature, escaped `<document>` prompt (0041), `truncate:
  false` and `shift: false`, and `num_predict` 60 (a code constant; the
  replies took 8–17 tokens). It is bounded by `SUMMARY_TIMEOUT_SECONDS` on
  its own, like the summary call; the service calls it after the summary,
  sequentially (Ollama runs one request at a time, 3.3).
- **Reply checks.** The same checks as the summary up to `done_reason`
  (status, JSON object, string `response`, `done`, not blank, `stop` or
  `length`), shared in one function, with "uses line" in the reasons. Then
  the first line, trimmed, is the uses line. On `length` with no line
  break, it is cut after its last complete phrase (before the last comma);
  with no comma, `DependencyFailed` ("The uses line was cut before its
  first full phrase"). Any failure is `502`/`503`/`504` as for the summary,
  and nothing is saved.
- **Storage.** `Documents.save(document, uses)` writes the `Document` plus
  a `uses` field. `uses` is not on `Document`, so the API never returns it
  (it can be wrong or injected, and the contract stays as in 5.2). Mapping:
  `uses`, `text`, `index: false` (not searched by BM25, so the lexical side
  and "NevisWealth" are unchanged).
- **Pipeline.** After `text_chunking`, a `script` processor:
  `if (ctx.uses != null) { ctx.embedding_chunks.add(ctx.uses) }`. The
  nested `neural` query takes each document's best chunk, so the search
  query doesn't change. A document without `uses` (written directly) is
  embedded as before.
- **Versions.** `documents` mapping and `documents-ingest` go to version 2
  (`documents.v2.json`, index `documents-v2`; `documents-ingest.v2.json`).
  An existing stack then stops at startup with the `make clean` hint
  instead of failing every upload on the strict mapping. **Existing stacks
  need `make clean`** (no migrations, 1.2; a reindex would need the uses
  line generated for each stored document). Design 1.2's "everything stays
  at version 1" is updated.
- The service logs `uses_seconds` next to `summary_seconds` (`null` when
  the switch is off).
- **Switch.** `DOCUMENT_USES_EXPANSION` (bool, default `true`). `false`:
  the service makes no uses call and saves no `uses` field, so the
  pipeline adds no uses chunk. The route passes the setting to
  `create_document`.

## Tests first

Unit and component (run red through `make check`):

- summariser: the uses request body exactly; the uses line from a `stop`
  reply (first line, trimmed); a `length` reply cut at its last comma and
  failing without one; an unusable reply failing with "uses line" reasons;
  the fake's `describe_uses`.
- service: the uses line is generated after the summary and saved with the
  document; a uses failure saves nothing; `uses_seconds` logged; no text in
  the logs.
- repository: the saved body is the document plus `uses`.
- mapping and pipeline files at version 2 with `uses` and the script step;
  the index and startup-step tests follow each mapping's version.

Integration (`make test-integration`):

- the ingest pipeline appends `uses` as the last chunk, and leaves a
  document without `uses` as before;
- a saved document holds `uses` and one chunk more;
- search, seeded through the repositories with the probe's uses lines:
  "address proof" returns the bill; "NevisWealth" returns no documents;
- a real upload of the probe's bill through the API, with the real
  summariser: the stored uses line is the last chunk, a search for its
  first phrase finds the bill, and "NevisWealth" finds no documents (the
  mechanism, not the model's wording, which varies);
- a document saved without a uses line has no uses chunk.

Unit and component tests also cover the switch: the setting, the service
without the uses call, the repository leaving `uses` out, and the route
following the app's settings.

## Docs

README "Known limitations" and "Future work"; design summary, 1.2, 2.2,
2.4, 3.2, 3.3, 4.4, 7.3, 8.7 and Future Work; ADR-0004 later changes.
Validation: `meta/validations/2026-12-08-0045-document-uses-expansion.md`.
