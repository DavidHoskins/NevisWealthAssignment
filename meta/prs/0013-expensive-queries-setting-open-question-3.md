---
date: "2026-12-06T00:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0013"
pr_title: "Expensive Queries Setting (Open Question 3)"
status: complete
---

# 0013: Expensive Queries Setting (Open Question 3)

## Summary

A spike, run by hand with curl against the dev stack, that resolves design
open question 3. With `search.allow_expensive_queries: false`, OpenSearch
3.10.1 rejects two query types the design depends on:

- `multi_match` with `fuzziness`, as `[fuzzy]`: the 4.2 typo clause, so the
  whole client query fails
- `nested`, as `[joining]`, whatever it wraps: the 4.3 chunk-level semantic
  search, so every document search fails

The user chose **option A, drop the setting**, over option B: keep it,
replace fuzzy with a trigram match (which finds "neviswelth" but not
"Jhon"), and redesign the documents index without `nested`. Protection
against expensive query types now comes from the query builders, which
only emit the query types 4.1 lists, and their unit tests (7.1).

No app code changes: every file on the branch is under `meta/`.

## Changes

### 1. Plan

`meta/plans/2026-12-06-0013-expensive-queries-setting-open-question-3.md` (new)

- **What:** six phases: before state, baseline, setting `false` and notes,
  restore and after state, design, and the fixes left over from 0012's
  review. Every shape has a control, and `wildcard`/`script` prove the
  setting is in force.
- **Why:** fixes the shapes, controls and expected results in advance, so
  the result can't be read in more than one way.
- **Effect:** none outside this ticket. This commit sets it to `complete`.

### 2. Notes

`meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md` (new)

- **What:** both research questions answered, with every command, output,
  request body and filter. A results table (baseline vs setting `false`),
  options A and B with their costs, the recommendation (A), and the scratch
  client mapping that 3.10.1 accepted.
- **Why:** the ticket asks for written proof under `meta/notes/`.
- **Effect:** 0019 can start from the client mapping. 0016 sets only the ML
  Commons setting.

### 3. Validation

`meta/validations/2026-12-06-0013-expensive-queries-setting-open-question-3.md` (new)

- **What:** the dev stack before and after: version, cluster settings,
  `search.allow_expensive_queries` per level, MiniLM state, `spike-*`
  resources.
- **Why:** rule 3: configuration work with no code is checked by commands,
  before and after.
- **Effect:** shows the setting was restored to unset (default `true`) and
  nothing was left behind.

### 4. Design

`meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **Open question 3:** **Resolved (0013):** yes, `fuzziness` and
    `nested`, so the setting was dropped (4.1), with the notes path.
  - **1.2, row 2:** only the ML Commons setting.
  - **4.1, "Expensive query types":** the ⚠️ note is replaced. The
    protection is by construction (the builders emit only `term`, `match`,
    `multi_match`, `nested`, `neural` and `hybrid`, unit-tested in 7.1); the
    setting isn't used, and why.
  - **7.1:** the query builder tests check "only the query types 4.1
    allows".
  - **8.5:** the `nevis_app` role reads and updates only the ML Commons
    setting.
- **Why:** these are the places that assumed the setting.
- **Effect:** the startup check has one cluster setting to apply, and the
  query builder tests (a later step) carry the guard the setting would have
  given.

### 5. Tickets 0016 and 0021: setting removed

- **What:** 0016's Summary, Context, Requirements, criteria and technical
  notes now name only the ML Commons setting; its open question on a setting
  already `true` is gone. 0021 no longer runs "with the expensive-queries
  setting as 0016 applies it".
- **Why:** part of the user's choice (plan Phase 5, rule 7).
- **Effect:** 0016 is smaller: one setting, one permission in 8.5.

### 6. Fixes left over from 0012's review

Approved by the user (rule 7), plan Phase 6.

- **0012 Blocks:** adds 0022 (review 1, item 14).
- **Epic 0011 wording:** Summary, Context, a Requirements bullet and the
  acceptance criterion now include spiking the brief's "address proof"
  example (0022) (item 15). The epic's status is unchanged.
- **Epic 0011 References:** the 0012 and 0013 notes are listed (item 18).
- **0014 blocked by 0022, and 0022 Blocks 0014:** 0014 sets the embedding
  model defaults that 0022's candidate 2 could change; its drafting note no
  longer says "both spikes" (review 2, item 5).
- **Effect:** the dependency links are symmetric, and the epic describes
  every child spike.

### 7. 0012 notes: escaping correction

`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`

- **What:** the ingest pipeline's `script` line in "Definitions that
  worked" is `'\n\n'` in JSON, not `'\\n\\n'`, with a pointer to 0013's
  notes.
- **Why:** 0013 applied the definition as written and Painless rejected it.
  0012 had applied the correct form; only the record was wrong.
- **Effect:** 0017 can copy the definition as it stands.

### 8. Ticket 0013 and plan: closed

This commit sets ticket 0013 to `done` with its criteria ticked, and the
plan to `complete` with its user-review items ticked.

## Tests and validation

There's no production code, so there are no tests (ticket drafting notes;
rule 3 applies to code). 0016 tests what it builds. The proof is in the
notes, each shape paired with a control that finds nothing, so a hit can
only come from the shape under test:

| Shape | Control | Baseline | Setting `false` |
|---|---|---|---|
| S1 `term` on `email`, upper case | C1 `doe@…`: none | John only | John only |
| S2 `multi_match` (`token`) | | John only | John only |
| S3a/S3b `fuzzy`, "neviswelth"/"Jhon" | C3a/C3b without `fuzziness`: none | John only | rejected: `[fuzzy]` |
| S4 `match` on `email.trigram`, "wealth" | C4 `token` "wealth": none | John only | John only |
| S5 `hybrid` + nested `neural`, "utility bill" | C5 `multi_match` alone: none | the bill only | rejected: `[joining]` |
| S6 full client query | | John, via `fuzzy` | rejected: `[fuzzy]` |

- **The setting was in force:** L1 `wildcard` and L2 `script` each return
  John in the baseline and are rejected with it `false` (`[wildcard]`,
  `[script]`, HTTP 400).
- **Other calls still work with it `false`:** the ML Commons `MODEL` lookup,
  and a document saved through the ingest pipeline (1 chunk, 384 values).
- **Beyond the plan:** `nested` wrapping `match_all` is rejected too, so
  the block is on `nested`, not `neural`. `hybrid` with two non-nested
  sub-queries runs, so `hybrid` itself is allowed. A `neural` query on the
  nested field without `nested` finds nothing, with the setting off or on,
  so it's no replacement. With the setting restored, the nested query
  returns the bill at 0.7893356, as in 0012.
- **Plan options:** the client query without `fuzzy` runs but finds nothing
  for "neviswelth"; the trigram replacement finds "neviswelth" but not
  "Jhon".
- **The baseline's one hiccup:** the ingest pipeline from 0012's notes was
  rejected (the escaping error in change 7). The escape was fixed, the
  pipeline and documents put again, and S5/C5 rerun; the client rows
  didn't depend on it.

**Before and after:** identical. OpenSearch 3.10.1, `_cluster/settings`
with only `only_run_on_ml_node: false`, `search.allow_expensive_queries`
`None` in `persistent` and `transient` and `true` in `defaults`, MiniLM
`s1MdTKIBsNrceW0Dntz3` `DEPLOYED` with 384 dimensions, no `spike-*` index or
pipelines. The restore and the four deletes returned `acknowledged: true`.

**`make check` is unaffected:** run in WSL Ubuntu on this branch for this
walkthrough. mypy "no issues found in 13 source files", 5 passed, 2
deselected, coverage 100%, `(exit 0)`. Only files under `meta/` changed.

## Review

This is a spike, so by the user's decision the simplify and review stages
were skipped. Instead, the orchestrator checked that every check the plan
calls for was run and recorded, each with its command, output and exit
code.

## Commits on the branch

| Commit | Message |
|---|---|
| `392eeb1` | Add plan for ticket 0013: expensive queries setting (open question 3) |
| `6d8af38` | Record spike results for ticket 0013: expensive queries setting |
| `f888362` | Resolve open question 3: drop search.allow_expensive_queries (ticket 0013) |

This walkthrough's commit adds this document and closes the ticket and the
plan.
