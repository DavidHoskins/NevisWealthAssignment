---
ticket_id: 0062
title: "Trade-offs and Next Steps Document"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0060"
tags: [documentation, trade-offs, future-work, ste]
---

# 0062: Trade-offs and Next Steps Document

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Write `docs/trade-offs-and-next-steps.md` in STE: why each trade-off was
made and what it costs, the evidence from the evaluations, all known
limitations, and what we would do next, in priority order, with the
reason for each. It links to the ADRs, the design and the evaluation
notes. It replaces the README's Trade-offs, Known limitations and Future
work sections (0063 removes them from the README).

## Context

The brief says it tests "decision-making tradeoffs". The reasoning is now
in four places: the README's trade-offs table (one line per ADR), the
README's Known limitations and Future work, the design's 8.6, 8.7, Future
Work and build-order sections (2,200 lines, with ticket history), and the
evaluation notes. A reviewer must read all four to see why a choice was
made. The full-codebase review also suggests stating that the optional
summary gates the required upload.

## Requirements

- Sections and anchors (link contract in epic 0060):
  1. **Purpose** (3-4 lines): what this document is, and the order to
     read it in.
  2. **Trade-offs** (`#trade-offs`): one subsection per decision, each
     with "Decision", "Why", "Cost" and "Evidence" (ADR or note link):
     - Python and FastAPI (ADR-0001);
     - OpenSearch as the only store, Postgres replaced (ADR-0007,
       ADR-0002);
     - keyword search for clients, hybrid for documents, RRF merge
       (ADR-0003);
     - the embedding model inside ML Commons, MiniLM kept, bge-m3
       withdrawn (ADR-0004, ADR-0010);
     - one ranked list with `type`, summary instead of content
       (ADR-0005);
     - the summary during the upload with no fallback: the optional
       summary now gates the required upload (ADR-0006);
     - fail fast, and a startup check that creates only what is missing
       (ADR-0008);
     - API keys, OpenSearch security off locally (ADR-0009);
     - radial search with a similarity threshold, not top-k (design 4.4);
     - the uses line, one chunk per uses phrase, and the 0.56 threshold
       (evaluation notes);
     - email uniqueness through a reservation index (design 3.1, 3.4);
     - the scope: three endpoints, no `GET` by ID, no pagination, and the
       extras built beyond the brief (redaction, startup check, limits)
       against the brief's "simplicity".
  3. **Evaluation evidence** (`#evaluation-evidence`): one table of the
     measured results (MiniLM against bge-m3; uses line on and off; whole
     line against one chunk per phrase; errors, tuned threshold and
     margin; latency; memory) and the caveats (25 documents, 22 queries,
     one labeller, three runs). Figures copied from the notes, with links.
  4. **Known limitations** (`#known-limitations`): all of the README's
     list, plus the design 8.7 items a user can meet (English only, global
     email uniqueness, single node with no backups, memory breaker under a
     burst, duplicate model registration on an interrupted first start,
     restart of OpenSearch under a running API).
  5. **Next steps** (`#next-steps`): a table in priority order, each with
     "What", "Why" and "Why not now". Groups: search quality, API
     completeness, upload robustness, deployment (`#deployment`: no hosted
     instance; design 8.6 option A as the start; security first), data and
     operations. From the README's Future work, the design's Future Work
     and build-order steps 4-6, and the review's deferred items
     (`cross_fields`, `Location` headers, upload concurrency).
- No ticket numbers in the prose. Links to `meta/notes/` and
  `meta/decisions/` are allowed (they are the evidence).
- Every figure has a source in the validation record's fact table.
- STE and the epic's terms list.

## Acceptance Criteria

- [x] The five sections and the contract anchors exist.
- [x] Each README Trade-offs row, Known limitations bullet and Future work
      item maps to a place in this document (map in the validation
      record).
- [x] Each figure maps to its source note, ADR or code line.
- [x] The STE check has no blocking finding; the link check has 0 broken
      links (lane A's contract `pending`).
- [x] `make check` passes.

## Open Questions

- The priority order of the next steps is the agent's proposal. The user
  can reorder it at the plan gate.

## Dependencies

- Blocked by: none
- Blocks: 0063, 0066

## Drafting Notes

- Lane B. Lean `/orchestrate` mode.
- One document, not two: a next step is often the answer to a trade-off's
  cost, so they read best side by side.
- The design and the ADRs are not changed. A contradiction found between
  them and the code goes to 0066 as a finding.

## References

- `README.md:46-59`, `218-244`
- Design: 3.1, 3.4, 4.4, 8.6, 8.7, Future Work, Open Questions
- ADR-0001 to ADR-0010
- `meta/notes/2026-12-08-0045-uses-expansion-probe.md`,
  `2026-12-08-0045-embedding-model-probe.md`,
  `2026-12-08-0047-evaluation.md`,
  `2026-12-08-0050-per-phrase-uses-chunks.md`,
  `2026-12-06-0022-brief-address-proof-example.md`,
  `2026-12-08-0033-ollama-summary-call-behaviour.md`
- `meta/reviews/full-codebase-review-2026-12-08.md` (Minor, Suggestions)
