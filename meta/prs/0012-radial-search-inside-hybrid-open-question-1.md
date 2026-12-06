---
date: "2026-12-06T00:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0012"
pr_title: "Radial Search Inside Hybrid (Open Question 1)"
status: complete
---

# 0012: Radial Search Inside Hybrid (Open Question 1)

## Summary

A spike, run by hand with curl against the dev stack, that resolves design
open question 1. In OpenSearch 3.10.1, radial `min_score` on the nested
`lucene` `knn_vector` works inside a `hybrid` query, through the index's
default search pipeline. The design keeps **approach A** (radial search in
the engine), and fallback B (a raw-score filter in the API) isn't needed.

The spike also showed that the brief's "address proof" example fails with
MiniLM. That's a model problem, not a radial search problem. The bill's
cosine for "address proof" is 0.093, lower than its 0.226 for the unrelated
"NevisWealth", so no single threshold lets the bill in for the first and
keeps it out for the second. This led to a new ticket, **0022**, which comes
before 0016–0018.

No app code changes: every file on the branch is under `meta/`.

## Changes

### 1. Plan

`meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md` (new)

- **What:** four phases: before state, run the spike and write the notes,
  clean up and after state, documents. No phase is tested first; each is
  checked by commands (CLAUDE.md rule 3).
- **Why:** sets out the scratch names, the definitions to apply and the
  controls in advance, so the result can't be read in more than one way.
- **Effect:** none outside this ticket. This commit sets it to `complete`.

### 2. Notes

`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md` (new)

- **What:** answers the four research questions, each with the commands and
  output. It also holds the two documents (an electricity bill and garden
  notes), the three definitions that worked (with `<MODEL>` in place of the
  model ID) and the query body.
- **Why:** the ticket asks for written proof, and for the definitions that
  0017 and 0018 can reuse.
- **Effect:** 0017 and 0018 can take the ingest pipeline, search pipeline
  and index definitions from here: they match design 2.2, 2.4 and 2.5 with
  no changes. 0021 and 0022 reuse the documents and the measured scores as
  their baseline.

### 3. Validation

`meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md` (new)

- **What:** the dev stack before and after the spike: version, cluster
  setting, MiniLM model state, and the `spike-*` index and pipelines.
- **Why:** rule 3 asks for configuration work with no code to be checked by
  commands, before and after.
- **Effect:** shows the spike left nothing behind. MiniLM is still
  `DEPLOYED` and the ML Commons setting from 0009 is unchanged.

### 4. Design

`meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **Summary:** "address proof" *should* find a utility bill; with MiniLM
    alone it didn't in 0012 (open question 2, 0022).
  - **4.4:** the decision heading is now "A, radial search in the engine
    (confirmed in 0012)". The "Early test" warning is replaced with the
    result and a link to the notes. B is marked "not needed". The expected
    similarity bands are kept but marked as expectations, next to the
    measured numbers (0.58–0.63 for "utility bill" and "electricity bill",
    0.093 for "address proof", 0.226 for "NevisWealth"). Option D's heading
    becomes "(a candidate in 0022)".
  - **7.3:** the radial search test names 0021, and says its pairs must be
    well clear of the threshold and not match the lexical sub-query. The
    brief's example test is marked "(depends on 0022)".
  - **Open questions:** question 1 is **Resolved (0012):** yes, approach A.
    Question 2 gets the early signal from 0012 and points to 0022.
- **Why:** the design states that open questions are answered before code
  depends on them. These are the places that assumed the result, or the
  brief's example.
- **Effect:** 0017's search pipeline and 0018's index are built for approach
  A. No fallback B code is planned.

### 5. ADR-0003 (hybrid search strategy)

`meta/decisions/ADR-0003-hybrid-search-strategy.md`

- **What:** the "Absolute relevance check" paragraph says 0012 confirmed
  radial search inside `hybrid` (approach A), so the fallback isn't needed.
  The first Positive bullet notes that MiniLM alone didn't pass "address
  proof" (open question 2, 0022).
- **Why:** the ADR named the fallback as live, and claimed both brief
  examples were handled. 0012's data changed both statements.
- **Effect:** the decision itself is the same. Only the record of its
  evidence changes.

### 6. ADR-0004 (local embedding model)

`meta/decisions/ADR-0004-local-embedding-model.md`

- **What:** the "Good enough to connect 'address proof' with 'utility bill'"
  driver gets the qualifier "(0012: MiniLM alone didn't; 0022 is reviewing
  this)".
- **Why:** the claim no longer matches the measured data.
- **Effect:** none yet. If 0022 picks another model, this ADR is revisited
  then.

### 7. New ticket 0022: Brief's Address Proof Example

`meta/tickets/0022-brief-address-proof-example.md` (new)

- **What:** a spike to make "address proof" find the bill while
  "NevisWealth" still returns nothing. It tries three candidates by hand:
  (1) embed the LLM summary with the chunks, (2) a different embedding model
  with its own threshold, (3) option D, a cross-encoder re-rank, which must
  replace or lower the radial cut, since the cut runs before the re-rank.
  Each candidate's cost and effect on the design is recorded, and the user
  chooses one. During development everything stays at v1 (design 1.2).
- **Why:** 0012 found the problem, but it's open question 2's, not
  question 1's. A ticket of its own keeps 0012 to its question (decided with
  the user).
- **Effect:** blocks 0016, 0017 and 0018, because each candidate changes
  what they build: the ingest pipeline, the model and its dimension, or the
  search pipeline. Also blocks document search and the brief's example in
  7.3 and 7.4.

### 8. Ticket 0021 amended: Radial Search Integration Test

`meta/tickets/0021-radial-search-integration-test.md`

- **What:** the test now uses "utility bill" against the electricity bill,
  not "address proof". It first checks that the `multi_match` sub-query
  alone returns nothing. Then it checks the 0.35 threshold keeps the bill
  and drops the garden notes, and a threshold above the bill's score (Lucene
  0.80) returns nothing. The numbers are labelled as neural-only, and the
  fallback B branch is removed.
- **Why:** "address proof" fails with MiniLM, so it can't test the radial
  mechanism. "utility bill" scores well clear of the threshold, and
  "utility" isn't in the bill, so only the neural sub-query can return it.
- **Effect:** 0021 tests the mechanism only. The brief's example moves to
  0022. If 0022 changes the model or the threshold, 0021's pair and control
  are checked again.

### 9. Tickets 0016, 0017 and 0018: dependencies

- **What:** each adds 0022 to "Blocked by".
- **Why:** each candidate in 0022 changes one of them.
- **Effect:** after 0013, the next ticket in the epic order is 0022, then
  0014. 0016–0018 can't start before 0022 is done.

### 10. Epic 0011

`meta/tickets/0011-step-1-search-engine-foundations.md`

- **What:** the criterion becomes "Tickets 0012–0022 are done". 0022 is
  listed after 0013 in the child order. The out-of-scope line now reads
  "open question 2's calibration", with 0022 covering only the brief's
  example. A drafting note explains why 0022 was added and why it comes
  before 0016–0018. 0022 is added to Related.
- **Why:** the epic has to list every child ticket, in the order they run.
- **Effect:** the epic's status is unchanged (`0012` isn't the last ticket
  of the step).

### 11. Ticket 0012 and plan: closed

This commit sets ticket 0012 to `done` with its criteria ticked, and the
plan to `complete` with its Phase 4 manual checks ticked.

## Tests and validation

There's no production code, so there are no tests (the ticket's drafting
notes; rule 3 applies to code). 0021 turns the finding into a lasting
integration test on the real resources. The proof is in the notes, and
each claim is backed by a control, not only by a positive result:

- **The pipeline is used:** the 4.3 query names no pipeline and no
  `model_id`. With `?search_pipeline=_none` the same query fails with
  "model_id must be provided", so the index's default pipeline supplies the
  model.
- **The threshold is applied:**
  - with `k: 10` and no `min_score`, both documents come back (the garden
    notes at a normalised 0.0007)
  - with `min_score` 0.52 the bill comes back alone
  - with 0.547, just above the bill's measured 0.5464, nothing comes back
- **The semantic path is isolated:** the bill contains neither "address" nor
  "proof", so only the neural sub-query can return it.
- **The raw cosines** come from neural-only queries: "address proof" 0.093,
  "NevisWealth" 0.226, "proof of address" 0.121, "utility bill" 0.579,
  "electricity bill" 0.628 (all against the bill).
- **The setup** works as designed: the 2.2, 2.4 and 2.5 definitions applied
  unchanged, the bill got 1 chunk and the garden notes 3, every vector has
  384 values, and `embedding_source` is removed.

One plan criterion is left unticked: "`Q("address proof", min_score 0.675)`
… returns the bill". It returned no documents, which is the open question 2
finding above.

**Before and after:** the validation shows the same state both times:
OpenSearch 3.10.1, `only_run_on_ml_node: false`, MiniLM `DEPLOYED` with 384
dimensions, no `spike-*` index and no spike pipelines. The three deletes
returned `acknowledged: true`.

**`make check` is unaffected:** run in WSL Ubuntu on this branch for this
walkthrough. Lint and mypy pass ("no issues found in 13 source files"),
5 tests passed, 2 deselected, coverage 100%, `(exit 0)`. Only files under
`meta/` changed.

## Review

Two rounds, each over four lenses: correctness, documentation, architecture
and standards.

### Round 1: COMMENT, 3 major, 13 minor, 4 suggestions

`meta/reviews/prs/0012-radial-search-inside-hybrid-open-question-1-review-1.md`

Fixed by the user's choice (commit `b0014a6`):

- **Majors 1–3:**
  - 0021's "electricity bill" query matched lexically, so it changed to
    "utility bill" with a lexical precheck
  - 0022's fixed 0.35 threshold ruled out candidates 2 and 3, so each
    candidate now brings its own threshold logic
  - 0022's "v2" note contradicted the v1-and-wipe rule, and 0022 was moved
    before 0016–0018
- **Minors 4–8, 11–13 and 16:** the 7.3 lexical isolation rule; the claims
  that the brief's example works (Summary, 4.4, ADR-0003, ADR-0004); the
  4.4 heading and ADR-0003 on B; 0022's ambiguous criterion; candidate 1's
  costs; the notes' request bodies and documents; the validation's `MODEL`
  lookup; and the option D heading.
- **Suggestions 17, 19 and 20:** the validation title, section 2's positive
  proof, and whether the search pipeline's `version` was read back.

Deferred to this stage: minors 9, 10, 14 and 15, and suggestion 18.

### Round 2: COMMENT, no critical or major, 9 minor, 5 suggestions

`meta/reviews/prs/0012-radial-search-inside-hybrid-open-question-1-review-2.md`

All three majors and most fixes were confirmed. 13 and 16 were found only
partly done. With no critical or major findings, the user chose to leave
all of round 2's findings as comments:

1. **4.4 option D body still assumes D sits on top of A and B.** It's left
   because 0022 candidate 3 already states the ordering constraint, and
   4.4 is rewritten if the user chooses D.
2. **The After re-lookup of `MODEL` is stated but not recorded.** It's left
   because the After output shows the same model ID `DEPLOYED` at 384, so
   the state check holds.
3. **Choosing D would reopen decision A, ADR-0003 and 0021.** It's left
   because 0022 already needs the user's agreement before any design or ADR
   change, and that's when this comes up.
4. **0022's deferral question conflicts with it blocking 0016–0018.** It's
   left because that open question is decided with the user during 0022.
5. **0014 isn't blocked by 0022, and its note says "both spikes".** It's
   left because the file is outside this diff, and the epic order already
   puts 0022 before 0014.
6. **0022's candidates 2 and 3 set their threshold on the pairs they're
   judged on.** It's left because 0022's criteria can be tightened when it's
   planned.
7. **"Shares no lexical match" isn't literally true for "utility bill".**
   It's left because 0021's `multi_match`-alone precheck guards it whatever
   the wording.
8. **"A bill that doesn't mention an address" should be "never uses the
   word 'address'".** It's left because the notes show the bill in full,
   and the conclusion doesn't change.
9. **Section 3's inline bodies may be rebuilt, not as run.** It's left
   because the inline 0.675 body is the same query as `q-ap-0675.json`, and
   no result depends on how the body was passed.
10. **The recorded exit codes are the filter's, not curl's.** It's left
    because it follows the 0009 notes' convention, and each output shows the
    result.
11. **0021 cites "0012's notes" without the path.** It's left because it's
    style only, and 0022 and the epic give the full path.
12. **The ADRs cite tickets by bare number.** It's left because it's style
    only: the surrounding words make clear they're tickets.
13. **ADR-0003's amended Positive bullet reads as self-contradicting.**
    It's left because it's wording, and it's revisited when 0022 settles the
    example.
14. **Candidate 1's prompt-injection risk is stated backwards.** It's left
    because 0022's planning revisits candidate 1's costs.

### Deferred items from round 1

- **Settled here:**
  - 9: the plan is set to `status: complete` and its manual checks are
    ticked
  - 14: ticket 0012 is set to `done` and its criteria are ticked
- **Still open:**
  - 10: the plan's `git status` criterion doesn't record the 0011,
    0016–0018, 0021, 0022 and ADR-0004 changes
  - the "Blocks 0022" part of 14: ticket 0012's Blocks line still reads
    "0013, 0017, 0018"
  - 15: epic 0011's Summary, Context and criterion still say step 1 answers
    only questions 1 and 3
  - 18: epic 0011's References → Notes lists only 0009's notes

## Commits on the branch

| Commit | Message |
|---|---|
| `4bfecc2` | Add plan for ticket 0012: radial search inside hybrid (open question 1) |
| `a5cdde2` | Record spike results for ticket 0012: radial search inside hybrid |
| `1c42ea3` | Clean up ticket 0012 spike resources and record the after state |
| `2419eac` | Resolve open question 1 in the design (ticket 0012) |
| `90abd42` | Add ticket 0022 and align 0021, epic 0011 and the design with 0012 |
| `20ef1db` | Drop an unused variable from the ticket 0012 notes |
| `b0014a6` | Address round 1 review of ticket 0012 |
| `ac75231` | Tighten ticket 0012 wording after simplify |

This walkthrough's commit adds this document and the round 2 review, and
closes the ticket and the plan.
