---
ticket_id: 0047
title: "Embedding Model and Uses Line Evaluation"
date: "2026-12-08T21:00:00+00:00"
author: DavidHoskins
type: spike
status: draft
priority: medium
parent: "0048"
tags: [search, embeddings, evaluation, ollama, opensearch, spike]
---

# 0047: Embedding Model and Uses Line Evaluation

**Type**: Spike
**Status**: Draft
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Compare the four combinations of `EMBEDDING_MODEL` (`minilm`, `bge-m3`)
and `DOCUMENT_USES_EXPANSION` (off, on) on the real stack, with a held-out
labelled set written before any model output is seen. Report, for each
combination, the errors at its threshold, the separation gap, a tuned
threshold, ingest latency and memory, and recommend the defaults. The
user picks the defaults; if they do, the ticket sets them.

## Context

Every figure so far comes from 0022's five documents and ten queries,
which the probes were tuned on. bge-m3's margin was 0.011; the uses line
named "proof of address" for the bill in 4 of 10 runs (0045 probe,
"Stability"). Neither result is enough to choose a default. 0045 (uses
line, `DOCUMENT_USES_EXPANSION`) and 0046 (`EMBEDDING_MODEL`) make all
four combinations selectable by settings.

## Requirements

- **Dataset, written first.** About 20 new synthetic documents (tenancy
  agreement, bank statement, P60, payslip, insurance renewal letter, HMRC
  letter, mortgage offer, pension statement, driving licence, birth
  certificate, solicitor's letter, gas bill, mobile phone bill, recipe,
  meeting notes, car service invoice, school report, gym membership,
  theatre booking, and similar), plus 0022's five, with about 20 queries:
  the brief's two examples, KYC needs ("proof of income", "proof of
  identity", "source of wealth", "tax document", "insurance cover", …),
  paraphrases, and negatives that match nothing ("NevisWealth",
  "cryptocurrency mining rig", "holiday in Portugal"; no travel document
  is added, so the last stays a negative). Every query labels each document
  `relevant`, `irrelevant` (the default) or `ambiguous` (left out of
  error counts), with one line of reason for each `relevant`.
- The dataset and labels are committed **before** any run, and the notes
  give that commit, so the labels can be shown to predate the results.
  No synthetic text copies a probe's model output.
- **Runs.** Each combination on a fresh `nevis-eval` stack (its own
  compose project, Ollama models in a kept volume), set up through the
  public API: `POST /clients`, then `POST /clients/{id}/documents` for
  each document, so summaries, uses lines and the ingest pipeline run for
  real. Uses-on combinations run 3 times (the uses line is sampled);
  uses-off runs once.
- **Measured per combination** (and per run where repeated):
  - each labelled pair's best-chunk cosine, from a raw `neural` query
    (cosine = 2 × score − 1, as 0022);
  - errors at the model's default threshold: relevant below it, irrelevant
    at or above it, and the brief's two examples called out;
  - the separation gap (lowest relevant − highest irrelevant), overall and
    per query;
  - the tuned threshold: the value with the fewest errors (the midpoint
    of the widest such interval), with its errors and its margin, and the
    same tuned on 0022's five documents and checked on the 20 new ones;
  - `GET /search` at the tuned threshold: the brief's examples and every
    negative query (returns no documents?);
  - ingest latency per upload (wall time, and `summary_seconds`,
    `uses_seconds`, `save_seconds` from the api log): median, p90, max;
  - warm search latency (median of 10 queries);
  - memory: ollama and opensearch containers, idle, after ingest and
    during searches (0033's cgroup method and `docker stats` peak);
  - for uses-on runs, each document's stored uses line.
- **Report** in `meta/notes/<date>-0047-embedding-and-uses-evaluation.md`:
  a table of the four combinations, the method, every command with its
  output and exit code, and a recommendation for `EMBEDDING_MODEL`,
  `DOCUMENT_USES_EXPANSION` and each model's threshold, with its reasons
  and its caveats (25 documents is small).
- **Defaults are the user's decision.** If they pick, a last phase sets
  them in `app/config.py`, `.env.example`, README and the design, test
  first (the default assertions change before the code).
- Scripts and dataset stay in the repo; no other production code.

## Acceptance Criteria

- [x] `data/evaluation/documents.json` and `data/evaluation/queries.json`
      hold the 25 documents and about 20 labelled queries, committed before
      the first run; the notes name that commit.
- [x] `make eval EMBEDDING_MODEL=… DOCUMENT_USES_EXPANSION=…` runs one
      combination on a fresh `nevis-eval` stack and writes its results as
      JSON; it leaves the dev and test stacks alone. (Since bge-m3 was
      removed, `make eval` takes only `DOCUMENT_USES_EXPANSION` and `RUN`.)
- [x] All four combinations are run (uses-on ones 3 times) and every
      command, output and exit code is recorded in the notes.
- [x] The notes' table gives, per combination: errors at its default
      threshold, the separation gap, the tuned threshold with its errors,
      ingest latency, search latency and memory.
- [x] The notes recommend the defaults, and the user's choice is recorded.
- [x] If the user picks new defaults: they're set test first, and
      `make check` and `make test-integration` pass.
- [x] Open question 2 and 4.4's threshold text in the design point at the
      notes.

## Open Questions

- Which defaults to adopt (user, after the report).

## Dependencies

- Blocked by: 0045, 0046
- Blocks: none

## Assumptions

- 0045 merged with `DOCUMENT_USES_EXPANSION` and 0046 with
  `EMBEDDING_MODEL` and `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3`.
- The four combinations run one after another, never two stacks at once
  (memory).
- About 25 uploads at 5–10 s each per run: roughly 10 runs × 4 min, plus
  stack starts.

## Technical Notes

- The eval stack reuses `docker-compose.test.yml`'s pattern: a
  `docker-compose.eval.yml` override that passes the two settings to the
  api, binds no ports, and keeps Ollama models in an external volume
  `nevis-eval-ollama-models` (qwen and bge-m3 pulled once).
- Scripts in `scripts/evaluation/` run in the `tools` container: `run.py`
  (seed through the API, collect cosines, latencies and memory into
  JSON) and `report.py` (tables and tuned thresholds from the JSON files).
  The memory sampling runs in WSL beside it, as in 0033.
- The design's 7.4 dataset is for seeding and a pass/fail `make
  test-eval`; this held-out set is for measuring, so it lives in its own
  folder and isn't used for seeding.

## Drafting Notes

- **Out of scope:** `make seed`, `make test-eval` and the 7.4 seed set
  (step 5); query expansion (0023); a third embedding model; prompt work on
  the uses line.
- **Decided while drafting:** the dataset goes under `data/evaluation/`
  (7.4 puts data in `data/`); a `make eval` target so it runs through the
  `Makefile` (CLAUDE.md rule 5); 3 runs for uses-on combinations; ties in
  the tuned threshold go to the widest interval's midpoint.
- Spike: no simplify; the orchestrator checks every planned check was run
  and recorded.

## References

- Notes: `meta/notes/2026-12-06-0022-brief-address-proof-example.md`
  (0022's documents, queries, labels, `judge.py`),
  `meta/notes/2026-12-08-0045-uses-expansion-probe.md`,
  `meta/notes/2026-12-08-0045-embedding-model-probe.md`,
  `meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (4.4,
  7.4, open question 2)
- Tickets: 0022, 0045, 0046
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`, ADR-0010 (from 0046)
- Parent: 0048
