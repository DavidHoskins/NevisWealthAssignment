---
ticket_id: 0023
title: "Query Expansion for Document Search"
date: "2026-12-06T21:12:58+00:00"
author: DavidHoskins
type: spike
status: draft
priority: medium
parent: ""
tags: [opensearch, search, embeddings, ollama, spike]
---

# 0023: Query Expansion for Document Search

**Type**: Spike
**Status**: Draft
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Find out whether rewriting a short query with the LLM, before the neural
query, lets the brief's example pass: "address proof" finds the utility
bill, while "NevisWealth" still returns no documents (4.4).

## Context

0022 tried three fixes: the summary embedded with the chunks, two other
embedding models, and a cross-encoder re-rank. None worked, and the user
chose none for now (open question 2, 8.7). The link from "address proof" to
a utility bill is knowledge about what a document is used for, which none of
the models carries. MiniLM does link "utility bill" to the bill (cosine
0.579) and to the council tax bill (0.328), so a query rewritten into
document types may reach them.

## Requirements

Try by hand against the dev stack, with scratch resources as in 0022:

1. Ask `qwen2.5:1.5b` (Ollama, 3.3) to rewrite a query into the document
   types it describes, e.g. "address proof" → "utility bill, council tax
   bill, bank statement". Record the prompt and every rewrite in full.
2. Run the 4.3 query with the rewritten text in the `neural` sub-query (the
   lexical side keeps the original query), against 0022's five documents,
   ten queries and labels, judged and held-out pairs, at 0.35 and with
   0022's margin rule.
3. Check that the rewrite doesn't invent matches for unrelated queries:
   "NevisWealth", "cryptocurrency mining rig", "holiday in Portugal".

Record whether it works, its cost and a recommendation:

- **Cost:** an LLM call on every search (latency per query, against the 26
  ms baseline), and Ollama's memory, which then has to stay loaded, in the
  6 GB budget (1.5).
- **Prompt injection (4.1):** the query, which comes from the caller, now
  reaches the LLM. Record what a hostile query can make the rewrite do, and
  what limits it.

Any change to the design or an ADR needs the user's agreement.

## Acceptance Criteria

- [ ] With query expansion at its threshold, the 4.3 query for "address
      proof" returns the utility-bill document and not the garden notes.
- [ ] With the same set-up, "NevisWealth" returns no documents.
- [ ] The commands and outputs, the rewrites, the raw similarities and the
      held-out results are under `meta/notes/`, with the cost and the
      prompt-injection findings.
- [ ] The user has decided whether to adopt it, and the design (and ADRs,
      if affected) record it.
- [ ] What the spike created is deleted at the end; MiniLM stays deployed.

## Open Questions

- Whether a failed or slow rewrite falls back to the original query, or
  fails the search (ADR-0008).

## Dependencies

- Blocked by: 0022
- Blocks: the brief's example in 7.3 and 7.4, with document search (a later
  step)

## Assumptions

- MiniLM and the 0.35 threshold stay as designed; only the query text
  changes.
- It belongs with document search, a later build step, not step 1.

## Technical Notes

- Use scratch names, as in 0022, and its documents, queries, labels and
  filters (`meta/notes/2026-12-06-0022-brief-address-proof-example.md`,
  "Bodies and filters").
- A neural query takes one `query_text`. Several rewrites can be joined
  into one text, or sent as separate `neural` sub-queries; the spike
  records which it tries.

## Drafting Notes

- Raised from 0022's notes, section 7 (options not spiked), and chosen by
  the user as the follow-up.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.5,
  3.3, 4.1, 4.3, 4.4, 7.3, 7.4, 8.7, open question 2)
- Notes: `meta/notes/2026-12-06-0022-brief-address-proof-example.md`
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
