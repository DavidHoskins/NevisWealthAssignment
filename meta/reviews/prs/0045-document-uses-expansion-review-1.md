---
date: "2026-12-08"
type: pr-review
skill: review-pr
ticket: "0045"
round: 1
mode: lean
verdict: COMMENT
lenses: [correctness, documentation, security, test-coverage, architecture, code-quality]
---

# 0045 Document Uses Expansion: Review 1 (lean, blockers only)

Diff: `master...ticket/0045-document-uses-expansion` (4 commits, 39 files).
PR description: the ticket and the plan.

**Verdict:** COMMENT. No `critical` or `major` findings. The uses line is
threaded correctly from the setting through the service, the repository,
the v2 ingest pipeline and the v2 mapping. It never reaches API responses
(`_source` is limited to the summary fields), logs or error text. Every
document now says plainly that the brief's "address proof" example is met
only about 4 times in 10; none claims it works. Keeping the uses line on by
default is the user's decision and is not a finding.

## Cross-cutting themes

- **Second Ollama call reported and bounded as "the summary"** (correctness,
  code quality, architecture, security). `generate` is shared, so a uses
  call that times out or fails says "No summary within
  SUMMARY_TIMEOUT_SECONDS" / "The summary request failed". The timeout
  applies per call, so an upload can take about twice
  `SUMMARY_TIMEOUT_SECONDS`, and a uses failure throws away a good summary.
- **`uses_expansion: bool = True` repeats the config default** (code
  quality, architecture).

## Findings

### Critical

None.

### Major

None.

### Minor

| Lens | File:line | Finding |
|---|---|---|
| correctness | `README.md:304-305` | The upload timeout is per call; the worst case is about 2 × `SUMMARY_TIMEOUT_SECONDS`, and the timing note doesn't add the uses call. |
| correctness | `app/summarizer/ollama.py:171-177` | A cut, one-line uses reply with no comma fails the whole upload with `502` (the ticket's "unusable is 502" rule; a known trade-off). |
| correctness, code quality, architecture | `app/summarizer/ollama.py:94-98` (and 103, 107) | Timeout and transport errors of the uses call say "summary"; pass `what` into `generate` as `generated` does. The route's OpenAPI 502/504 descriptions also name only the summary. |
| code quality | `app/services/documents.py:33` | `uses_expansion: bool = True` duplicates `Settings.document_uses_expansion`; make it required. |
| architecture | `app/services/documents.py:42-45` | An optional enrichment is a hard dependency of every upload; consider saving with `uses=None` on a uses failure later. |
| security | `app/summarizer/ollama.py:33-46` | Uploader content can steer the hidden uses line by prompt injection (search poisoning, not an access breach; README notes it). |
| test coverage | `tests/unit/steps/test_pipelines.py:90` (and `tests/unit/steps/test_indices.py`) | Version-mismatch tests try only a newer version, not the older one an existing stack has. |
| test coverage | `tests/integration/test_documents.py:104-105` | The real-upload search for the uses line's first phrase can pass through BM25 on title or content; the seeded test is the real guard. |
| documentation | `meta/research/2026-12-01-search-api-architecture.md:314` | Design 2.0 still said `_meta.schema_version: 1`; `documents` is now at 2. **Fixed.** |
| documentation | `meta/decisions/ADR-0003-hybrid-search-strategy.md:91-92, 104` (outside the diff) | ADR-0003 still said query expansion "is spiked in 0023"; 0023 was not built and 0045 is the change made. **Fixed.** |

### Suggestions

| Lens | File:line | Finding |
|---|---|---|
| correctness | `app/summarizer/ollama.py:170` | The uses line is always the reply's first line, even a heading such as "Uses:". |
| code quality | `app/summarizer/ollama.py:171-172` | A cut uses line isn't logged, unlike the cut summary. |
| code quality | `app/summarizer/ollama.py:86` | `max_tokens or ...` fallback; pass both request values explicitly. |
| code quality | `tests/integration/test_documents.py:12` | Imports the bill fixture from `test_radial_search`; move it to `tests/integration/helpers.py`. |
| code quality | general | `Summarizer` and the `SUMMARY_*` settings now also cover a non-summary call. |
| architecture | `app/summarizer/protocol.py:7` | The port now carries a second, switchable job; split it if it grows. |
| architecture | `app/repositories/documents.py:18` | The stored record is split between `Document` and a side parameter. |
| security | `app/services/documents.py:299-304` | Two LLM calls per upload double the Ollama time a caller can take. |
| security | `app/config.py:104-107` (general) | `DEFAULT_REDACT_FIELDS` doesn't list `uses`; nothing logs it today. |
| test coverage | `tests/unit/steps/test_indices.py:20-29` | `index_body` uses `0` to mean "no `_meta`". |
| test coverage | general | The real-upload test's "NevisWealth" assertion depends on the model's line. |

## Strengths

- ✅ `uses` is kept off `Document` and out of the `_source` projection, so it can't be returned or break `DocumentSummary` (`extra="forbid"`).
- ✅ The `uses` mapping is `index: false`: BM25 and "NevisWealth" are unchanged.
- ✅ The mapping and pipeline move to v2, so an older stack stops at startup with the `make clean` hint instead of failing every upload.
- ✅ Reply checks are shared in `generated`; the summary path behaves as before.
- ✅ The switch is applied at one point; tests cover it at setting, service, route, repository and integration level.
- ✅ The real-upload integration test asserts the mechanism, not the model's wording; the seeded test proves "address proof" → bill through the uses chunk.
- ✅ README, design 4.4/8.7, ADR-0004, ADR-0006 and the validation record state the 4-in-10 limitation plainly.

## Fixes after review

Clear factual documentation errors only (no `critical` or `major` findings):

- `meta/research/2026-12-01-search-api-architecture.md` 2.0: `_meta.schema_version` is the mapping's version.
- `meta/decisions/ADR-0003-hybrid-search-strategy.md`: 0023 wasn't built; 0045's uses line meets the example only some of the time.

## Checks

- `make check` after the fixes: passed (lint, mypy on 128 files, 1227 passed, 100% coverage).
- `make test-integration`: not re-run; the fixes are documentation only.
