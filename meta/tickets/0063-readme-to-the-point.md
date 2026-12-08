---
ticket_id: 0063
title: "README Cut to the Point, API Detail to docs/api.md"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0060"
tags: [documentation, readme, api, ste]
---

# 0063: README Cut to the Point, API Detail to `docs/api.md`

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Cut `README.md` to at most 150 lines of important notes, in STE. Move the
API detail to a new `docs/api.md`. Replace the README's quick start,
trade-offs, known limitations, future work and code map with short
summaries and links to `QUICKSTART.md` (0061) and
`docs/trade-offs-and-next-steps.md` (0062).

## Context

The README is 250 lines. Lines 99-216 (Authentication, Clients, Documents,
Search, Errors, Health) are an API reference. Lines 46-59 and 218-244
(Trade-offs, Known limitations, Future work) are now in 0062's document.
Open review comments on the README: "no `GET` … endpoints" reads as a
contradiction of `GET /search` and `GET /health` (0056); "How it works"
names only the email analyzers for clients (0056); the dense-content
limitation applies "digits" to the chunk loss, which the design gives for
CJK and emoji only (0056); the upload example after `make seed` stores a
second bill (0057); the client rules stricter than the brief are not
listed (full-codebase review).

## Requirements

- **README (at most 150 lines), in this order:**
  1. Title, two sentences on what it is, a link line: Quick start, API,
     Trade-offs and next steps, Configuration, Operations.
  2. Endpoint table: the three business endpoints, `GET /health`, `/docs`.
  3. How it works (`#how-it-works`): the diagram, then the upload flow and
     the search flow in 3-4 lines each. Clients match on name, email and
     description.
  4. Run it: the requirements in one line, `make up`, `make seed`,
     `make down`, `make clean`, the local-only security note, no hosted
     instance. Links to `QUICKSTART.md` and `docs/operations.md`.
  5. Tests: `make check`, `make test-integration` (the brief's examples
     are in `tests/integration/test_search.py`), `make eval`.
  6. API at a glance: the API key header; one line per endpoint; the
     `utility bill` search and its recorded response (the brief asks for
     example searches and responses in the README); a link to
     `docs/examples.md` for the other three; the error format in one
     sentence. Link to `docs/api.md`.
  7. Key limitations: at most five bullets (the "address proof" example,
     wrong uses lines, the small evaluation set, slow uploads, no `GET` by
     ID or pagination). Link to the full list.
  8. Links: the code map in `QUICKSTART.md`, the design, the ADRs,
     `docs/*.md`.
- **`docs/api.md`, in STE:** Authentication (`#authentication`), Clients
  (`#clients`: the request, the response, the input rules stricter than
  the brief, `409` for a duplicate email in any case), Documents
  (`#documents`: the upload, the summary and the uses line, the upload
  time, `404`), Search (`#search`: the `q` rules, client matching,
  document selection and ranking, the limits, RRF), Errors (`#errors`:
  the table), Health (`#health`). Content from the README, unchanged in
  substance.
- The documents example states that, after `make seed`, it stores a
  second copy of the bill.
- Every fact that leaves the README is in `docs/api.md`, `QUICKSTART.md`
  or `docs/trade-offs-and-next-steps.md`, or listed as removed with a
  reason.
- The brief's README items stay: setup instructions, example search
  queries and responses.
- STE and the epic's terms list.
- **Scope addition (orchestrator): `QUICKSTART.md` minors from the 0061
  review** (`meta/reviews/prs/0061-quick-start-guide-review-1.md`),
  keeping it at most 100 lines and STE-clean:
  1. Step 6 run twice gives `409` and an empty `CLIENT` (finding 1): make
     the example robust.
  2. Show the status codes the text promises (finding 3), for example
     with `-w '\n%{http_code}\n'`.
  3. The path without make rebuilds the image:
     `docker compose up -d --build --wait` (finding 5).
  4. "To start again, run `make clean`, `make up` and `make seed`": one
     instruction per sentence, say the models download again, and use
     "reset" as in the terms table (finding 7).
  5. Show how to set `vm.max_map_count`, not only how to read it
     (finding 8).
  6. Say that `KEY` and `CLIENT` exist only in the current terminal
     (finding 4).

## Acceptance Criteria

- [x] `wc -l README.md` is at most 150.
- [x] A section map: each old README heading and fact group → its new
      place (validation record).
- [x] The STE check on `README.md` and `docs/api.md` has no blocking
      finding.
- [x] The link check over `README.md`, `QUICKSTART.md` and `docs/*.md`
      has 0 broken links (lane B's contract may still be `pending` if
      0064 is not merged). The 3 broken links are the lane B links to
      removed README anchors that 0064 repoints.
- [x] No ticket numbers or `meta/(tickets|plans|validations)` paths in
      `README.md` or `docs/api.md` (ADR names allowed).
- [x] `make check` passes.
- [x] `QUICKSTART.md`: the six minors above are fixed, `wc -l` is at most
      100, and the STE check has no blocking finding.

## Open Questions

- None.

## Dependencies

- Blocked by: 0061 (the quick start leaves the README), 0062 (the
  trade-offs, limitations and future work leave the README)
- Blocks: 0066

## Drafting Notes

- Lane A. Lean `/orchestrate` mode.
- `docs/api.md` is a new file in lane A, so the cut and its destination
  are checked in one ticket.
- The README keeps the diagram: it is the quickest view of the system for
  a reviewer.
- Swagger stays the full API reference; `docs/api.md` adds the behaviour
  Swagger does not show (search rules, upload time, error format).

## References

- `README.md`; `app/schemas/clients.py:69-94`; `app/schemas/documents.py`;
  `app/search/queries.py`
- `meta/prs/0056-*`, `0057-*` (Review); `meta/reviews/full-codebase-review-2026-12-08.md`
- Epic 0060: terms, STE rules, checks, link contract
