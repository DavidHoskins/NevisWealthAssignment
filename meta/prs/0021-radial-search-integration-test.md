---
date: "2026-12-07T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0021"
pr_title: "Radial Search Integration Test"
status: complete
---

# 0021: Radial Search Integration Test

## Summary

- **0012's hand-run finding is now a test.** On `nevis-test`,
  `tests/integration/test_radial_search.py` runs the startup check, saves
  0012's electricity bill and garden notes through the `documents` alias,
  and runs design 4.3's query for "utility bill", built in the test, with
  no `model_id`: the index's default search pipeline supplies it.
- **Four checks, in order:**
  1. the `multi_match` sub-query alone returns nothing, so only the neural
     side can find the bill;
  2. `hybrid` with radial `min_score` at 0.35 cosine (Lucene 0.675)
     returns the bill alone;
  3. at 0.60 cosine (Lucene 0.80, just above the bill's 0.7893) it returns
     nothing, so the threshold is applied;
  4. at −0.5 cosine (Lucene 0.25, far below both documents) it returns
     both, so the garden notes are reachable and only the threshold drops
     them at 0.35 (added in review round 1).
- **No production code.** One test file, a line in design 7.3, and the
  validation record.

## Changes

### 1. The test

`tests/integration/test_radial_search.py` (new)

- **What:** one test function. It uses `without_the_indices`, then runs the
  full `STEPS`, so the index holds only its two documents. An alias guard
  comes before any write. The thresholds are cosine constants
  (`MIN_SIMILARITY = 0.35`, `ABOVE_THE_BILL = 0.60`,
  `BELOW_THE_GARDEN_NOTES = -0.5`), converted with `lucene_score`
  (`(1 + cos) / 2`, design 4.4). The helpers `lexical` and `hybrid` build
  4.3's query; `found` returns the hit IDs, compared as exact lists.
- **Why:** design 7.3 keeps open question 1's answer as an integration
  test, so an OpenSearch upgrade or a mapping or pipeline change can't break
  radial search inside `hybrid` silently.
- **Effect:** `make test-integration` has 41 tests (40 before) and takes a
  few seconds longer. Deleting the indices first is safe: every other
  integration test runs `STEPS` and saves its own data. The query dict can
  be reused by the 4.3 query builder in a later step.

### 2. Design 7.3

`meta/research/2026-12-01-search-api-architecture.md`

- **What:** the "Radial search (4.4)" bullet names the test, describes one
  document and query pair that the lexical side can't return ("bill"
  matches, the other term doesn't, so `2<75%` fails), and lists the four
  checks.
- **Why:** acceptance criterion 3. Round 1 corrected "pairs" and "no
  lexical match".
- **Effect:** none on code.

### 3. Ticket, plan and validation

- **Ticket** 0021: the lexical-miss reason corrected in round 1, the
  drafting note in round 2; `done`, all criteria ticked.
- **Plan** `meta/plans/2026-12-07-0021-radial-search-integration-test.md`:
  a "Changes After Review" section for the fourth check, and the AC2 row
  names it; `complete`.
- **Validation** `meta/validations/2026-12-07-0021-radial-search-integration-test.md`:
  every command and its output.
- **Epic** 0011: this is its last ticket. `done`, with the criteria that are
  shown ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make`, with the dev stack stopped
first (in 0020, running both stacks tripped OpenSearch's memory circuit
breaker) and brought back with `make up` at the end. The validation file
records each command with its exit code.

**Red run (Phase 1).** A scratch pytest plugin emptied `STEPS`, mounted
through a `TEST_COMPOSE` override, so nothing was created on the fresh
`nevis-test` stack. The test, unchanged from the one that later passes,
failed at the alias guard with `NotFoundError(404, 'alias [documents]
missing')`; `make` exited 2. Nothing was written: the only requests were
the fixture's three index deletes and the alias lookup. `make lint` and
`make typecheck` passed. `app/`, `Makefile` and the compose files were
unchanged.

**Green runs.**

| When | `make test-integration` | `make check` |
|---|---|---|
| Phase 2 | 41 passed in 80.74 s, exit 0 | 224 passed, 100%, exit 0 |
| Round 1 fixes | 41 passed in 86.58 s, exit 0 | 224 passed, 100%, exit 0 |

**Threshold mutants (Phase 3, acceptance criterion 2).** A scratch copy of
the test with only `MIN_SIMILARITY` changed, mounted over the real file:

- `0.9` (Lucene 0.95, far above the bill): the second check fails with
  `[] == [<bill id>]`, exit 2.
- `-0.5` (Lucene 0.25, far below the garden notes): the second check fails
  with both documents against the bill alone, exit 2.

The repo file's SHA-256 was the same before and after.

**Round 1 mutant.** A scratch copy that saves only the bill (`for body in
(bill,):`, the only change) passes checks 1 to 3 and fails on the new
fourth check (line 103) with one document against two, exit 2. Without
the fourth check this mutant would pass. The repo file's SHA-256 was the
same before and after.

## Review

Two rounds, over the test-coverage, correctness, code-quality, standards
and documentation lenses.

### Round 1: COMMENT, 1 major, 5 minor, 5 suggestions

`meta/reviews/prs/0021-radial-search-integration-test-review-1.md`

Fixed:

- **The garden notes were never shown to be found** (major). "The bill
  alone" at 0.35 would also pass if the garden notes (three chunks) were
  never searchable. The fourth check (−0.5 → both documents) was added and
  shown by the no-garden mutant above.
- **The lexical-miss reason was wrong** (minor). "bill" matches both
  fields (the `english` analyzer stems "Billing" in the content); only
  "utility" is missing, so `2<75%` fails. Corrected in the ticket, the
  plan's Key Discoveries and design 7.3.
- **`grep -c` recorded in the wrong phase** (minor). Moved to Phase 2 with
  a pointer from Phase 1.
- **The plan said each test file has its own `run_steps`** (suggestion).
  Corrected: `test_client_mapping.py` imports it.
- **Design 7.3 said "pairs"** (suggestion). It now says one pair.

Left as comments:

- **`run_steps` is copied and the alias guard doesn't use
  `alias_targets`** (minor, two findings). The integration files already
  share these helpers in two ways (imported by `test_client_mapping.py`,
  own variants in `test_pipelines.py` and `test_embedding_model.py`).
  Tidying one file doesn't settle that; a shared fixture is a later
  cleanup, together with 0020's simplify follow-ups (a shared `run_steps`
  and context fixture).
- **The 0.60 control is only 0.011 Lucene (0.021 cosine) above the bill**
  (minor). The ticket sets this control ("e.g. Lucene 0.80"), and a value
  just above the bill also shows the threshold is sharp. The scores are
  identical across 0012 and this ticket on the pinned model, but the
  margin is fragile across model or OpenSearch upgrades: a drift would
  fail check 3 and look like a radial-search regression. The ticket's
  drafting note already says the pair and the control are re-checked when
  the model or threshold changes.
- **The lexical precondition would also pass if lexical search broke**
  (suggestion). The plan ruled out other query pairs; lexical matching
  belongs to the 4.3 query-builder tests.
- **The garden content is built inline** (suggestion). Cosmetic.

### Round 2: COMMENT, no critical or major, 3 minor, 3 suggestions

`meta/reviews/prs/0021-radial-search-integration-test-review-2.md`

The round 1 fixes were found correct. Fixed in the closing change
(documentation only):

- **The plan still described a three-check test** (minor, two findings).
  A "Changes After Review" section, as in 0014, says round 1 added the
  fourth check and that it covers the "far below" half of AC2; the AC2 row
  names it.
- **The validation record's earlier line numbers and SHA-256 are from
  before the fix** (minor). The Round 1 intro now says the figures in
  Phases 1 to 3 (lines 91 and 100, `cc2d2cd6…`) are for commit `f620b4c`,
  and that those lines are now 92 and 101.
- **The ticket's drafting note said "pairs" and had a stray line**
  (suggestion). Now "one pair", reflowed.

Left as comments:

- **Design 7.3's "that the lexical side can't return" can read as
  modifying the threshold** (suggestion). The next sentences make the
  meaning clear; a reword can come with the next 7.3 edit.
- **The validation heading "Round 1 fixes" differs from earlier records'
  "Review round 1 fixes"** (suggestion). Cosmetic, and the plan's new
  section refers to it by its current name.

## Commits on the branch

| Commit | Message |
|---|---|
| `67730d7` | Add approved plan for ticket 0021 |
| `f620b4c` | Add the radial search integration test (ticket 0021) |
| `8c775fc` | Add round 1 review of ticket 0021 |
| `8ae5eab` | Address round 1 review of ticket 0021 |
| `a586714` | Add round 2 review of ticket 0021 |

The closing commit adds this document, makes the round 2 documentation
fixes, and closes the ticket, the plan and epic 0011.
