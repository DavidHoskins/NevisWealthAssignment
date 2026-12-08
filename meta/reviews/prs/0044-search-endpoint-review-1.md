---
date: "2026-12-08"
type: pr-review
ticket: "0044"
round: 1
mode: lean
base: c14fd1d
---

# 0044 Search Endpoint: Review 1 (lean, blockers only)

Diff: `c14fd1d...ticket/0044-search-endpoint` (a0e938f, 9626189).
Checked against the ticket, the plan, design 4.1-4.6, 5.1, 5.2 and ADR-0003.

## Checked closely

- **Query builders** (`app/search/queries.py`): only `term`, `multi_match`,
  `match`, `nested`, `neural`, `hybrid`; `q` appears only as a JSON string
  value, never a key, field, index or script. The six named clauses, fields,
  boosts, `operator: and`, `fuzziness: AUTO` / `prefix_length: 1` /
  `max_expansions: 20` and `"2<75%"` match 4.2. `hybrid` is top level, the
  nested `neural` carries `min_score = (1 + cos) / 2`, no model ID or
  pipeline is named (2.5), and `_source` is limited to the five summary
  fields. Cost is bounded by the 256-character / 10-word cap.
- **RRF** (`app/search/rrf.py`): sort key `(-1/(k+rank), type, rank)` gives
  alternation, ties to the client, and the cut at `limit`; empty lists work.
- **Service** (`app/services/search.py`): `gather` over two tasks, `finally`
  cancels both; the first failure propagates as the plain domain error;
  `gather` marks a second failure as retrieved, so no stray asyncio log.
- **`q` validation** (`app/schemas/search.py`, `app/api/routes/search.py`):
  NFKC and the control-character check run before trimming; invisible-only
  is blank; length and word limits from settings; `hide_input_in_errors`
  plus `include_input=False`, and the 422 handler emits only `loc` and
  `msg`, so `q` is never echoed.
- **Response schema**: `DocumentSummary` (`extra="forbid"`, no `content`),
  `Client` with every key, discriminated `SearchResult`; a `_source` that
  doesn't validate is `unexpected()` (503), not 500. `q` reaches logs only
  under the redacted `q` key.

## Findings

No blockers.

- minor: `app/schemas/search.py:38-44` `_normalise` repeats
  `app/schemas/text.py:nfc_text` with NFKC plus the control check; a shared
  `normalised_text(form)` helper would remove the copy.
- minor: `app/schemas/search.py:20-31` `ClientResult` / `DocumentResult`
  lack `extra="forbid"`, unlike the other models; response-only, so no
  effect.

## Checks

- `make check` (tools container): passed (lint, mypy, 1153 unit and component tests, 100% coverage)
- `make test-integration`: not re-run; the recorded run in
  `meta/validations/2026-12-08-0044-search-endpoint.md` shows 72 passed,
  including `tests/integration/test_search.py` (9).

## Verdict

**Approve.** No blockers; the two minors are optional.
