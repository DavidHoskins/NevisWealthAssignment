---
ticket_id: 0051
title: "Pre-Send Review Fixes"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: epic
status: done
priority: high
parent: ""
tags: [review, readme, documentation, seed, code-quality]
---

# 0051: Pre-Send Review Fixes

**Type**: Epic
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Fix what the full-codebase review
(`meta/reviews/full-codebase-review-2026-12-08.md`) asks for before the
repository is sent: the README's wrong account of document search, a
reviewer-first README of about 200–250 lines with the operator detail moved
to `docs/`, a Quick start that reaches a first search through a new
`make seed`, two small code fixes, and the design and ADRs brought back in
line with the code.

## Outcome

Done on 2026-12-08. Tickets 0052–0059 are all done, each with its PR doc
in `meta/prs/`:

- 0052: document dependencies and save errors.
- 0053: `make seed`.
- 0054: the minor tidies.
- 0055: the document-search explanation.
- 0056: the reviewer-first README and `docs/`.
- 0057: the Quick start to a first search.
- 0058: the design and ADR tidy.
- 0059: added after 0057's review. `/health` and startup use the model's
  live state, so `make up` waits for ML Commons' redeploy.

Left open: `meta/research/2026-12-08-system-explainer.md` still describes
the pre-0059 health and startup behaviour (0059 review).

## Context

The review's verdict is "send after fixing X": the code is correct, secure
for local use and well tested, but the README explains document selection
wrongly against `app/search/queries.py`, buries the trade-offs and the API
under operator detail and ticket history, and its examples can't be
reproduced. The user approved the review's top 5 fixes for planning. The
system explainer (`meta/research/2026-12-08-system-explainer.md`, section
12) found ten more differences between the design, the ADRs and the code;
they are folded into 0052 and 0058.

## Requirements

- The README and the design describe the hybrid document query as it is:
  the union of a keyword and a meaning sub-query, the threshold applying to
  the meaning side only.
- The README opens with what a reviewer needs: a diagram, the ingest and
  query flow, the trade-offs linked to their ADRs, the design, where to
  look in the code, and the deliberate extras.
- The README is about 200–250 lines; operator detail lives in `docs/`; no
  ticket numbers, ticket-dated notes or author-only upgrade notes in either.
- Quick start lists the requirements first and reaches a first search with
  `make up` and `make seed`, with a make-less fallback.
- The duplicate `get_documents` is gone, and the document save uses the
  shared OpenSearch error translation.
- The design and ADRs match the code.

## Acceptance Criteria

- [ ] Tickets 0052, 0053, 0055, 0056, 0057 and 0058 are done (0054 if the
      user includes it).
- [ ] `make check` and `make test-integration` pass on `master`.
- [ ] On a dev stack after `make clean`, `make up` and `make seed`, the
      README's example requests give the README's responses (IDs and times
      aside; "address proof" varies with the model, as the README says).

## Open Questions

- 0052: the review asks that a 4xx from the ingest pipeline isn't reported
  as `503`, but the shared translation maps it to `503` and design 3.2
  chose `503` on purpose (an undeployed model answers `400` "Model not
  ready yet"). Recommendation: keep `503`. See 0052.
- 0054 (minor items) is optional: the user decides whether to include it.

## Dependencies

- Blocked by: none
- Blocks: sending the assignment

## Assumptions

- Lean `/orchestrate` mode: one review round, blockers only.
- The dev stack can be wiped (`make clean`) for 0057's recapture once the
  user has finished testing on it; the orchestrator asks first.

## Technical Notes

| # | Type | Lane | Title | Blocked by |
|---|---|---|---|---|
| 0052 | task | A | Document dependencies and save errors | none |
| 0053 | task | A | `make seed` with the README's example data | none |
| 0054 | task | A | Minor tidies: radial test threshold, Ollama port, Swagger metadata (optional) | none |
| 0055 | task | B | Correct the document-search explanation | none |
| 0056 | task | B | Reviewer-first README and `docs/` | 0055 |
| 0057 | task | B | Quick start to a first search, recaptured examples | 0053, 0056 |
| 0058 | task | B | Design and ADR tidy | 0052, 0053 (0054 if included) |

**Lanes share no files.**

- Lane A (code): `app/`, `tests/`, `scripts/seed.py`, `data/seed.json`,
  `Makefile`, `docker-compose.yml`, `docker-compose.seed.yml`.
- Lane B (docs): `README.md`, `docs/`, `meta/research/2026-12-01-search-api-architecture.md`,
  `meta/decisions/`, `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md`.

Lane A's documentation changes (0052's log line, 0053's `make seed`, 0054's
port and test) are written by lane B's 0056–0058, which merge after them.

**Merge order:** ticket number. 0055 and 0056 run alongside lane A; 0057
starts once 0053 is merged, 0058 once lane A is merged.

**Stack turns:** 0052 and 0054 run `make test-integration` (separate
`nevis-test` stack). 0057 wipes and reseeds the dev stack: a user gate.

## Drafting Notes

- The review's fixes 2 and 3 are one ticket (0056): both rewrite the whole
  README, and splitting them would mean editing every section twice.
- Fix 1 stays its own ticket (0055) so the correctness fix lands first and
  small, even if the README rewrite slips.
- Fix 4 is split by lane: the code (`make seed`) in 0053, the README in 0057.
- Explainer items 1–9 and the review's "design section 6 drift" go to 0058;
  item 10 goes to 0052.
- Not taken from the review's minor list: `cross_fields` for documents (a
  behaviour change), the uses-line control test, upload concurrency limits,
  `Location` headers and the other suggestions.

## References

- Review: `meta/reviews/full-codebase-review-2026-12-08.md`
- Explainer: `meta/research/2026-12-08-system-explainer.md`, section 12
- Design: `meta/research/2026-12-01-search-api-architecture.md`
- Decisions: ADR-0001, ADR-0003 to ADR-0009
