---
date: "2026-12-08T20:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0045"
pr_title: "Document Uses Expansion"
status: complete
---

# 0045: Document Uses Expansion

Branch `ticket/0045-document-uses-expansion`, from `master` (`66952d2`).
Closed in lean `/orchestrate` mode.

## Summary

At upload, the summary model (`qwen2.5:1.5b`) makes a second, short call
that writes a "uses" line: what the document can serve as, such as
"proof of payment, proof of address, billing information". The line is
stored in `documents` and embedded as one more chunk, so the k-NN side of
the hybrid query can match it. The search query and the API contract don't
change, and no LLM runs on the search path.

**The brief's example is met only about 4 times in 10.** The embedding side
works: when the bill's uses line names "proof of address", "address proof"
scores the bill 0.61 instead of 0.09, and "NevisWealth" stays at 0.23. But
`qwen2.5:1.5b` names "proof of address" for the bill in only about 4 of 10
calls, and never with greedy decoding. So "address proof" finds the bill
only some of the time.

`DOCUMENT_USES_EXPANSION` (default `true`) switches the feature. The default
stays on because the user chose that, knowing the 4-in-10 figure, so the
final evaluation can compare search with and without it.

## Changes

- **Summariser** (`app/summarizer/ollama.py`, `protocol.py`):
  - What: adds `describe_uses(title, content)`, with the probe's few-shot
    prompt, the same model and options, the escaped `<document>` prompt
    from 0041, and `num_predict` 60. The reply checks are shared with the
    summary in `generated`. The uses line is the reply's first line; a
    reply cut at the token limit is trimmed to its last complete phrase.
    An unusable reply is `DependencyFailed` (502).
  - Why: one combined call dropped the summary or didn't name the use
    (probe).
  - Effect: every `Summarizer` implementation and fake now has both
    methods. A failed uses call fails the upload, so nothing is saved.
- **Service and route** (`app/services/documents.py`,
  `app/api/routes/documents.py`, `app/config.py`):
  - What: `create_document` calls `describe_uses` after the summary, one
    call after the other, when `uses_expansion` is on. It logs
    `uses_seconds` next to `summary_seconds`. The route passes
    `DOCUMENT_USES_EXPANSION` from the settings.
  - Why: Ollama runs one request at a time (design 3.3), so the calls
    can't run in parallel.
  - Effect: an upload with the switch on takes one more short call. Each
    call has its own `SUMMARY_TIMEOUT_SECONDS`.
- **Repository** (`app/repositories/documents.py`):
  - What: `save(document, uses)` writes the `Document` plus `uses` when it
    is set.
  - Why: `uses` is not on `Document`, so the API never returns it. The
    line can be wrong, or steered by the uploader through the content.
  - Effect: the response models and search `_source` are unchanged.
- **Mapping and pipeline, version 2** (`documents.v2.json`,
  `documents-ingest.v2.json`, `app/bootstrap/`):
  - What: `uses` is a `text` field with `index: false`. A `script` step
    after chunking appends `uses` to `embedding_chunks` when it is present.
  - Why: the uses line must stay out of BM25, so the lexical side and
    "NevisWealth" are unchanged. The version bump makes an older stack stop
    at startup, instead of failing every upload on the strict mapping.
  - Effect: **existing stacks need `make clean`**. The physical index is
    now `documents-v2`.
- **Configuration and docs:**
  - `.env.example` and the README configuration section document
    `DOCUMENT_USES_EXPANSION`.
  - README "Known limitations" and "Future work", design (summary, 1.2,
    2.x, 3.x, 4.4, 6.7, 7.3, 8.7), ADR-0004 and ADR-0006 state the
    mechanism and the 4-in-10 limit.
  - The embedding-model and uses-expansion probes are in `meta/notes/`.

## Tests and validation

Recorded in `meta/validations/2026-12-08-0045-document-uses-expansion.md`.

- Tests were written first and failed for the right reasons (red runs):
  - before the build: 44 unit and 4 component failures;
  - before the switch: 5 unit and 1 component failures.
- `make check`: 1227 passed, 100% coverage, ruff and mypy clean.
- `make test-integration`: 81 passed. The tests cover:
  - the pipeline appends `uses` as the last chunk;
  - a document without `uses` is embedded as before;
  - seeded with the probe's uses line, "address proof" returns the bill
    and "NevisWealth" returns no documents;
  - a real upload stores its uses line as the last chunk, and a search for
    its first phrase finds the bill;
  - with the switch off, no `uses` field or chunk is stored.
- The first integration run failed. The model's line for the bill didn't
  name "proof of address", and that run is what showed the 4-in-10 limit.
  The real-upload test now checks the mechanism, not the model's wording.
- Not fully proven: the real upload's search for its first phrase may find
  the bill through BM25 rather than the uses chunk. The seeded test is the
  one that proves the uses chunk path.
- The dev stack stops at the startup check as designed (it still has
  `documents-v1`). It needs `make clean`, which was not run, to keep the
  user's data.

## Review

One lean round (`meta/reviews/prs/0045-document-uses-expansion-review-1.md`),
six lenses, verdict COMMENT, with no critical or major findings.

**Fixed:** two factual documentation errors.

- Design 2.0 said `_meta.schema_version: 1`; it is the mapping's version.
- ADR-0003 said query expansion "is spiked in 0023"; 0023 wasn't built.

`make check` passed again after the fixes.

**Left as comments.** Lean mode fixes only blockers, and the 0046 lane is
branched from this commit, so these stay open.

Minor findings:

- An upload can take about 2 × `SUMMARY_TIMEOUT_SECONDS`, because the
  timeout applies to each call.
- A cut uses reply with no comma fails the upload with 502. This follows
  the ticket's rule.
- When the uses call times out or fails, the error says "summary", and so
  do the route's 502/504 descriptions.
- `create_document`'s `uses_expansion = True` default repeats the setting.
- A uses failure throws away a good summary.
- An uploader can steer the hidden uses line through the content (prompt
  injection). The README already notes it.
- The version-mismatch tests only try a newer version, not an older one.
- The real-upload search can match through BM25 instead of the uses chunk.

Suggestions:

- The first line is taken even when it is a heading.
- A cut uses line isn't logged.
- `max_tokens or …` hides which value applies.
- One test module imports another's fixture.
- The `Summarizer` port and the `SUMMARY_*` settings now cover two jobs.
- The stored record is split across `save`'s parameters.
- Each upload makes two LLM calls.
- `uses` is not in `DEFAULT_REDACT_FIELDS`. Nothing logs it today.
- `index_body` uses `0` to mean "no `_meta`".

## Commits on the branch

| Commit | Message |
|---|---|
| `de7b5ac` | Add embedding model probe notes for ticket 0045 |
| `54aaf24` | Add ticket 0045 and its plan |
| `b383633` | Add uses expansion probe notes for ticket 0045 |
| `9143232` | Add switchable uses expansion at ingest (ticket 0045) |
| `fee5427` | Add review of ticket 0045 and fix two factual doc errors |

The closing commit adds this document and closes the ticket and the plan.
