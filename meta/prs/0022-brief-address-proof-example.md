---
date: "2026-12-06T00:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0022"
pr_title: "Brief's Address Proof Example"
status: complete
---

# 0022: Brief's Address Proof Example

## Summary

A spike, run by hand with curl against the dev stack. It tried three fixes
to make the brief's example pass: "address proof" finds the utility bill,
while "NevisWealth" finds no documents (4.4). **None of them does.**

1. The qwen summary embedded with the chunks, plus an upper bound with a
   hand-written bill summary that says "it can serve as proof of address"
2. Another embedding model: 2a `multi-qa-MiniLM-L6-cos-v1`, 2b
   `all-mpnet-base-v2`
3. Option D: an `ms-marco-MiniLM-L-6-v2` cross-encoder re-rank, with the
   check in the API

| Candidate | Threshold | Judged gap; margins (need ≥ margin) | "address proof" → bill? garden notes out? | "NevisWealth" → no documents? | Held-out wrong (of 34) | Memory added | Ingest time | Search latency |
|---|---|---|---|---|---|---|---|---|
| Baseline: MiniLM | 0.35 | −0.133; −0.257 / +0.124 (0.05): below | no (no documents) / yes | yes | 5 | — | 0.120 s | 26 ms |
| 1: qwen summary embedded | 0.35 | −0.110; −0.288 / +0.178 (0.05): below | no (no documents) / yes | yes | 5 | none in OpenSearch | 0.137 s | 27 ms |
| 1, upper bound | 0.35 | −0.072; −0.216 / +0.144 (0.05): below | no (no documents) / yes | yes | 5 | as 1 | as 1 | 27.5 ms |
| 2a: `multi-qa-MiniLM-L6-cos-v1` (384) | T = 0.11 | −0.148; −0.072 / −0.076 (0.05): below | no (the passport only) / yes | no (bill, passport, council tax bill) | 12 | +0.17 GiB | 0.150 s | 26.5 ms |
| 2b: `all-mpnet-base-v2` (768) | T = 0.20 | −0.120; −0.056 / −0.064 (0.05): below | no (no documents) / yes | no (the bill) | 4 | +0.91 GiB | 0.654 s | 76 ms |
| 3: cross-encoder re-rank | T3 = −11.09 (logit) | −0.168; −0.086 / −0.083 (1.0): below | yes, with three other documents / no | no (the garden notes) | 10 | not isolable; a 91.8 MB model | unchanged | 21.5 ms (26 ms without) |

Every judged gap is negative, so on 0012's pairs alone no threshold lets
the bill in for "address proof" and keeps it out for "NevisWealth". The
link from "address proof" to a utility bill is knowledge about what a
document is used for, which none of the models carries.

The user chose **none**. The design keeps MiniLM and the radial cut at
0.35, records the brief's example as a known limitation (8.7), and 0016–0018
build the current design. A new spike, **0023**, tries LLM query expansion,
with document search (a later step).

No app code changes: every file on the branch is under `meta/`.

## Changes

### 1. Plan

`meta/plans/2026-12-06-0022-brief-address-proof-example.md` (new)

- **What:** eight phases: before state, the MiniLM baseline on five
  documents and ten queries, each candidate, clean-up and after state, the
  notes and the user's choice, and the design edits per possible choice.
  Labels for judged and held-out pairs are fixed before anything is
  measured.
- **Why:** fixes the method, thresholds and margins in advance, so a
  threshold can't be squeezed between pairs to pass by construction (0012
  review 2, finding 6).
- **Effect:** none outside this ticket. This commit sets it to `complete`.

### 2. Notes

`meta/notes/2026-12-06-0022-brief-address-proof-example.md` (new)

- **What:** the comparison table and verdicts; for each candidate the
  commands and output, score matrix, `judge.py` report and the 4.3 queries;
  cost (memory, ingest time, latency); the effect each would have had on
  the design; the recommendation (none) and options not spiked; every
  script, body and filter in full.
- **Why:** the ticket asks for the raw similarities and outputs under
  `meta/notes/`.
- **Effect:** 0023 reuses its documents, queries, labels and filters.

### 3. Validation

`meta/validations/2026-12-06-0022-brief-address-proof-example.md` (new)

- **What:** the dev stack before and after (version, cluster settings,
  models, model groups, ML tasks, indices, pipelines, processors, Ollama
  models, `docker stats`), and the Phase 8 checks with `make check`.
- **Why:** rule 3: configuration work with no code is checked by commands,
  before and after.
- **Effect:** shows everything the spike created was deleted and MiniLM is
  still the only model, `DEPLOYED`.

### 4. Design

`meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **Summary:** "address proof" should find a utility bill; it doesn't,
    and none of the fixes tried in 0022 made it.
  - **4.4, Threshold:** the 0022 result, the default stays 0.35, with the
    notes path. "A and B use the same variable" is gone.
  - **4.4, option D:** "Tried in 0022, not taken", with what was learned:
    the radial cut runs before the re-rank, no response processor drops
    hits by score, the processor needs `content` in `_source` and
    `ext.rerank` on every request, and it scored "address proof" as
    irrelevant to every document.
  - **7.3:** the "address proof" test isn't written, since no set-up passes
    it.
  - **8.7:** a new known limitation: the brief's example isn't met; query
    expansion is next (0023).
  - **Open question 2:** the threshold stays with the evaluation set (7.4);
    the example is **not met (0022)**, with both notes paths.
- **Why:** the plan's "in every case" edits, for the choice "none".
- **Effect:** 0016–0018 build the design as it was; the integration tests
  (7.3) don't include the brief's document example.

### 5. ADR-0003 and ADR-0004

- **What:** ADR-0003's Positive bullet says "NevisWealth" is handled by
  design and "address proof" isn't (query expansion in 0023). ADR-0004's
  decision driver says MiniLM doesn't link the two, and neither did the two
  other pretrained models tried.
- **Why:** both pointed at 0022 as pending.
- **Effect:** the decisions are unchanged; only the outcome is recorded.

### 6. Ticket 0022: two wording fixes

- **What:** Context says the bill "gives the supply address but never uses
  the word 'address'" (it did state an address). Requirements say a
  misleading or injected summary "would then affect the ranking, not just
  what's shown".
- **Why:** the old wording was inaccurate; fixed with the plan.
- **Effect:** none beyond the ticket.

### 7. Ticket 0023 (new)

`meta/tickets/0023-query-expansion-for-document-search.md`

- **What:** a spike: ask `qwen2.5:1.5b` to rewrite a query into document
  types ("address proof" → "utility bill, council tax bill, bank
  statement") before the neural query, measured with 0022's documents,
  labels and margin rule. It records the per-search LLM cost and the
  prompt-injection risk of sending the caller's query to the LLM.
- **Why:** the user chose it from the notes' options not spiked. MiniLM
  already links "utility bill" to the bill (0.579) and the council tax bill
  (0.328).
- **Effect:** blocks the brief's example in 7.3 and 7.4, with document
  search; it doesn't block step 1.

### 8. Ticket 0022 and plan: closed

This commit sets ticket 0022 to `done` and the plan to `complete`, with its
user-review item ticked. **The first two acceptance criteria are left
unticked:** they require a candidate that passes the brief's example, and
none did. The other three (notes, the user's choice recorded, clean-up) are
ticked.

## Tests and validation

There's no production code, so there are no tests (rule 3 applies to
code). The proof is in the notes:

- **Judged vs held-out:** 0012's pairs (the bill and the garden notes,
  against "address proof", "NevisWealth" and three controls) are the
  judged pairs, and each candidate's threshold is the midpoint of their
  gap, which must clear every pair by a margin (0.05 cosine; 1.0 for the
  cross-encoder's logits). Three new documents (a council tax bill, a
  passport, a portfolio review) and five new queries give 34 held-out
  pairs, labelled in the plan before measuring, and scored at that
  threshold with no retuning.
- **Clean pairs:** the lexical sub-query alone matches nothing except
  "electricity bill" → the bill, so only the semantic side can find a pair.
- **Same set-up as 0012:** the baseline re-measured the bill at 0.0928 for
  "address proof" and 0.2259 for "NevisWealth" (0012: 0.093, 0.226).
- **The main numbers:** see the table. The qwen summary lowered the bill's
  "address proof" cosine to 0.0619; even the upper bound raised it only to
  0.1336, below its 0.2059 for "NevisWealth". 2b had the fewest held-out
  errors (4) but returns the bill for "NevisWealth". The cross-encoder
  separates topical queries sharply ("electricity bill": bill 7.01, others
  ≤ −8.78) but scores "address proof" between −11.4 and −10.6 for every
  document.
- **Costs:** with MiniLM and qwen loaded, the stack used 4.86–4.90 GiB, in
  the 6 GB budget; 2b with qwen reached 5.95 GiB. Ingest and latency are in
  the table; 2b costs 5× the ingest time and 3× the search time.

**Unexpected findings:**

- **OpenSearch doesn't release memory after an undeploy** or after the
  clean-up: 4.842 GiB at the end against 3.236 GiB before. So the
  cross-encoder's own memory can't be isolated.
- **The `rerank` processor needs `ext.rerank` on every request** through
  its pipeline, or it fails with `500 null_pointer_exception`. The planned
  ordering control hit this; it was re-run with the `ext` block, beyond the
  plan, and returned no documents, as expected.
- **The `rerank` processor reads only what `_source` returns:** with
  `content` excluded, the bill is scored on its title alone (−10.83 →
  −11.37), with no error.
- **qwen got a fact wrong** in the portfolio summary ("a 2.4% return, up
  from 2.1%"; 2.1% is the benchmark). With candidate 1 that error would
  reach the vectors.

**Before and after:** identical except memory. MiniLM
`s1MdTKIBsNrceW0Dntz3` the only model, `DEPLOYED`; the same model group and
two ML tasks; no `spike-*` index; `{}` for both pipeline lists; the same
cluster settings, version, processors and Ollama model. Every delete was
acknowledged.

**Exit codes:** the three `(exit 1)`s in the notes are `diff` showing
intended differences between files; the two in the validation are `grep`
finding nothing, the expected result.

**`make check` is unaffected:** run in WSL Ubuntu on this branch for this
walkthrough: 5 passed, 2 deselected, coverage 100%, `(exit 0)`. Only files
under `meta/` changed.

## Review

This is a spike, so by the user's decision the simplify and review stages
were skipped. Instead, the orchestrator checked that every check the plan
calls for was run and recorded in the notes and validation, each with its
command, output and exit code.

## Commits on the branch

| Commit | Message |
|---|---|
| `64af343` | Add plan for ticket 0022: brief's address proof example |
| `c0ad22e` | Record spike results for ticket 0022: brief's address proof example |
| `c22b452` | Record 0022 outcome: brief's address proof example is a known limitation |

This walkthrough's commit adds this document and closes the ticket and the
plan.
