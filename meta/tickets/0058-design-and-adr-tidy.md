---
ticket_id: 0058
title: "Design and ADR Tidy"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: medium
parent: "0051"
tags: [design, adr, documentation]
---

# 0058: Design and ADR Tidy

**Type**: Task
**Status**: Draft
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Bring the design and the ADRs in line with the code, now that the README
links them for reviewers: the differences the system explainer found, the
review's "design section 6 drift", and this epic's own changes.

## Context

0056 links the design and every ADR from the README's top section, so a
reviewer will read them. The explainer
(`meta/research/2026-12-08-system-explainer.md`, section 12) and the review
found these differences:

1. Design 6.6 lists `make certs`, `deploy-env`, `test-deploy-smoke`,
   `test-eval`, `seed` and `test`, which don't exist (`seed` will, after
   0053).
2. Design 6.7 and ADR-0009 list `OPENSEARCH_USERNAME`, `OPENSEARCH_PASSWORD`,
   `OPENSEARCH_CA_CERT` and an HTTPS rule; none exist, and there is no
   `docker-compose.deploy.yml`.
3. Design 1.1's diagram says `_msearch`; the code makes two `_search`
   calls (design 4.1 already says so).
4. Design 6.1 shows `v1` resources and files that don't exist
   (`docker-compose.deploy.yml`, `opensearch/security/`, `certs/`,
   `tests/evaluation/`, `data/clients.json` …) and omits
   `docker-compose.eval.yml`, `scripts/evaluation/` and, after 0053,
   `docker-compose.seed.yml` and `data/seed.json`; "later clients.py …"
   and "later the services" are stale.
5. Design 7 and 7.4 describe a pytest evaluation suite and
   `must_include`/`must_exclude` data; the real thing is `make eval` with
   `data/evaluation/` and relevant/ambiguous labels.
6. Design 7.3 says the radial test runs at the default threshold; it
   uses 0.35 (true after 0054, if included).
7. ADR-0007 says the reservation `_id` is the lowercased email; it is
   `email_key` (NFKC, casefold, NFKC).
8. Design 6.2 names only `get_clients` and `get_email_reservations`; after
   0052 `dependencies.py` also holds `get_documents` and `get_summarizer`.
9. Design 1.2 says 0045 moved `documents-ingest` to version 2; 0050 moved
   it to 3.
10. Design 3.2 and 5.4: after 0052 the document save is `503` for every
    OpenSearch failure and logs the outcome-unknown line.
11. Design 8.2 lists Ollama's port (removed if 0054 is included).
12. Design 6.6 and 7.4, and the build-order table (step 5): `make seed`
    now exists and loads `data/seed.json`; the synthetic dataset,
    `SEED_DIR` and `make test-eval` stay future work.

## Requirements

- Each item above fixed in place, briefly. Planned deployment pieces (items
  1, 2, 4) stay, marked "planned, not built (Future Work)", rather than
  being deleted.
- ADR-0007 and ADR-0009 get a dated implementation note rather than a
  rewritten decision.
- No ticket numbers are added (the design keeps the ones it has).

## Acceptance Criteria

- [ ] For each item, a `grep` before and after shows the old text gone or
      marked, and the new text present (commands).
- [ ] Every file path named in design 6.1 exists, or is marked planned
      (a small WSL script over the layout block).
- [ ] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0052, 0053 (0054 if included)
- Blocks: none

## Drafting Notes

- Lane B: the design and ADRs are lane B's files only.
- 0055 fixes design 4.4's search wording; this ticket doesn't touch 4.4.

## References

- Explainer: `meta/research/2026-12-08-system-explainer.md`, section 12
- Review: minor "Design section 6 drifted from the code"
- Design: 1.1, 1.2, 3.2, 5.4, 6.1, 6.2, 6.6, 6.7, 7, 7.3, 7.4, 8.2, Open Questions
- Decisions: ADR-0007, ADR-0009
