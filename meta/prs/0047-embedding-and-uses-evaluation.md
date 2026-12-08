---
date: "2026-12-08T23:45:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0047"
pr_title: "Embedding Model and Uses Line Evaluation"
status: complete
---

# 0047: Embedding Model and Uses Line Evaluation

Branch `ticket/0047-embedding-and-uses-evaluation`, from `master` (`89fd471`).
Closed in lean `/orchestrate` mode. This is a spike, plus the defaults the
user picked afterwards.

## Summary

All four combinations of embedding model (MiniLM, bge-m3) and uses line
(off, on) were measured on the real stack. The labelled set (25 documents,
22 queries) was committed before any run. Using the results, the user kept
MiniLM, kept the uses line on, and raised `SEARCH_DOCUMENT_MIN_SIMILARITY`
from 0.35 to 0.45. bge-m3 (0046) is removed completely. The evaluation
harness stays as `make eval`.

## Changes

- **Dataset** (`data/evaluation/documents.json`, `queries.json`). It has 20
  new synthetic documents plus 0022's five, and 22 queries. Each pair is
  labelled relevant (with a reason), ambiguous or irrelevant. It was
  committed first (`30e08c8`) so the labels predate the results. No effect
  on the app: it isn't used for seeding.
- **Harness** (`docker-compose.eval.yml`, `scripts/evaluation/run.py`,
  `report.py`, `memory.sh`, `make eval`, `make eval-report`). One run
  brings up a fresh `nevis-eval` stack with no ports and no `.env`, and
  shares the test Ollama volume. It seeds through the public API, records
  raw cosines, `/search` results, latency, memory and the stored uses
  lines, then tears the stack down. `report.py` computes the errors, gaps
  and tuned thresholds. This lets the evaluation be repeated. It doesn't
  touch the dev (`nevis`) or test stacks. `scripts/` is now a package, so
  the unit tests import `report.py`.
- **Results and notes** (`meta/evaluation/0047/`,
  `meta/notes/2026-12-08-0047-evaluation.md`). These hold the raw run
  folders and the report: method, tables, recommendation, the user's
  decision, and every command with its output.
- **Threshold 0.35 → 0.45** (`app/config.py`, `.env.example`, README,
  design 4.4 and open question 2). The user picked it from the evaluation.
  Document search now needs cosine ≥ 0.45 (Lucene score 0.725). This
  removes most of the false hits the uses line adds, and still returns the
  bill for "address proof".
- **bge-m3 removed**. 0046's code was reverse-applied:
  - the `EMBEDDING_MODEL`, `EMBEDDING_OLLAMA_MODEL`,
    `EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS` and
    `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3` settings;
  - the remote-model and cluster startup steps;
  - the per-model indices and pipelines;
  - the compose `embed` network;
  - their unit and integration tests.

  bge-m3 lost to MiniLM at every threshold and doubled search latency. The
  MiniLM path in `app/`, `docker-compose.yml` and `.env.example` is now
  identical to master before 0046 (`41dfccd`), apart from the threshold.
  ADR-0010 is marked withdrawn, with a line added to ADR-0004.
- **Uses line stays on** (`DOCUMENT_USES_EXPANSION=true`, from 0045). This
  is unchanged.
- **Close-out**:
  - README gets an Evaluation subsection under Developer workflow.
  - Design 8.7 and open question 2 now give the uses-line hit rate from
    both 0045 (4 of 10) and 0047 (6 of 6).
  - Ticket set to done, plan to complete, epic 0048 to done.

## Tests and validation

- `report.py` was written test first, against
  `tests/unit/test_evaluation_report.py`, which covers labelling, missing
  pairs, errors at a threshold, gaps and the tuned threshold.
- Threshold, test first (`meta/validations/2026-12-08-0047-embedding-and-uses-evaluation.md`):
  - the four default assertions changed to 0.45 gave a red run, with 5
    failed including the `.env.example` check (exit 2);
  - with 0.45 set, the run was green: 1306 passed (exit 0).
- After the bge-m3 removal:
  - `make check` gave 1242 passed, 100% coverage (exit 0);
  - `make test-integration` gave 81 passed (exit 0);
  - `make -n eval` was run without `EMBEDDING_MODEL`.
- At close, `make check` on the final tree gave 1242 passed, 100%
  coverage (exit 0). Only documentation changed at close, so
  `make test-integration` was not re-run.

## Evaluation results

The labelled set has 550 pairs: 50 relevant, 24 ambiguous, 476 irrelevant.
T is each combination's default threshold at the time: 0.35 for MiniLM and
0.375 for bge-m3. Uses-on rows give each of the three runs.

| Combination (runs) | Errors at default T (of 526) | Brief-example errors (of 45) | Gap | Tuned T (errors, margin) | Upload median | Warm `/search` median | Memory after ingest (ollama + opensearch) |
|---|---|---|---|---|---|---|---|
| minilm / off (1) | 35 | 6 | −0.4712 | 0.3481 (35, 0.0076) | 4.0 s | 21.9 ms | 1,845 + 3,387 MiB |
| minilm / on (3) | 56 / 60 / 63 | 2 / 5 / 5 | −0.63 / −0.48 / −0.54 | ≈0.464 (28 / 32 / 32, ≈0.01) | 6.0 s | 23.9–25.1 ms | ≈1,670 + 3,200–3,300 MiB |
| bge-m3 / off (1) | 250 | 27 | −0.2420 | 0.5069 (38, 0.0007) | 4.1 s | 48.5 ms | 2,885 + 2,819 MiB |
| bge-m3 / on (3) | 407 / 403 / 407 | 37 / 35 / 37 | −0.36 / −0.35 / −0.35 | 0.62–0.70 (45 / 46 / 40, ≤0.0031) | 6.0 s | 48.5–53.8 ms | ≈2,920 + 2,820–2,930 MiB |

With MiniLM and the uses line on, a threshold of 0.45 gives 33–34 errors
per run. For "address proof" it keeps both the electricity bill and the
council tax bill, and the negative queries return nothing. No threshold
separates every pair for any combination, and every tuned margin is 0.011
or less.

**The user's decision:**

- MiniLM only;
- `DOCUMENT_USES_EXPANSION=true`;
- `SEARCH_DOCUMENT_MIN_SIMILARITY=0.45`;
- remove bge-m3 entirely.

## Review

One round (`meta/reviews/prs/0047-embedding-and-uses-evaluation-review-1.md`)
used five lenses: correctness, test coverage, documentation, code quality
and compatibility. The verdict is COMMENT, with no critical or major
findings. The lenses confirmed:

- no dangling bge-m3 references;
- the MiniLM path matches master before 0046 apart from the threshold.

**Fixed:**

- Design 8.7 and open question 2 gave only 0045's "4 times in 10", which
  contradicted the overview and README. Both now give both figures.
- The README Evaluation subsection covers two findings: `make eval`
  overwriting the recorded runs by default, and running it alongside
  `make test-integration`.

**Left as comments** (lean mode fixes blockers only; none of these breaks
an endpoint or leaks data):

- In the eval tooling:
  - `make eval-report` crashes on a partial run (`report.py:268`);
  - `run.py`'s long `main` and its duplicated score conversion;
  - no mypy on `scripts/`;
  - `analyse()`/`report()` and `tune()`'s interval merge are untested.
- Upgrade behaviour: a stale `.env` threshold, and ignored bge-m3
  variables. Both are covered by the upgrade notes below.
- Docs:
  - The "worse on every measure" wording in the ADRs and design. It matches
    the user's decision record, but is broader than the notes'
    Recommendation ("worse at every threshold").
  - The design's Makefile table doesn't list `make eval`.

## Upgrade notes

- The first `make up` after merge recreates the `opensearch` and `ollama`
  containers if they were created with the `embed` network.
- Existing stacks need `make clean` because of 0045's v2 index.
- An existing `.env` keeps `SEARCH_DOCUMENT_MIN_SIMILARITY=0.35`, since
  `make env`/`make up` never overwrite it. Set it to 0.45, or delete the
  line. Delete any `EMBEDDING_MODEL`, `EMBEDDING_OLLAMA_MODEL`,
  `EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS` and
  `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3` lines: they are now ignored.
- The bge-m3 model can be removed from `nevis-test-ollama-models`. It has
  already been removed on this machine (validation, step 6).

## Commits on the branch

- `30e08c8` Add evaluation dataset for ticket 0047
- `1a430a9` Add plan for ticket 0047
- `511ac91` Add four-way evaluation harness, results and notes (ticket 0047)
- `1e7b4e9` Set search threshold to 0.45 and remove bge-m3 (ticket 0047)
- (close) the review, the PR doc, README Evaluation, and the status updates
