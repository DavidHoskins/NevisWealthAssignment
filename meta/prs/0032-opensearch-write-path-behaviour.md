---
date: "2026-12-08T00:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0032"
pr_title: "OpenSearch Write Path Behaviour"
status: complete
---

# 0032: OpenSearch Write Path Behaviour

## Summary

A spike, run by hand with curl and opensearch-py 3.2 against the dev
stack (OpenSearch 3.10.1), on scratch `spike-` resources built from the
real mapping and pipeline files. It answers six questions about the write
flows before any repository code depends on them.

| # | Question | Answer |
|---|---|---|
| 1 | `_create` with `refresh=wait_for` through an alias | `201`; `_index` is the concrete `-v1` index; a `term` search straight after finds it (without `wait_for` it doesn't) |
| 2 | Duplicate `_create` | `409` `version_conflict_engine_exception`, `ConflictError`, on all three indices; the original unchanged |
| 3 | Emails as IDs | all nine `EmailStr` addresses tried (`/ ? # %2F + * & =`, non-ASCII) land as exactly that `_id`; unencoded, `/` and `?` are refused and `#` stores `a` |
| 4 | Failing ingest pipeline | undeployed model: `400` "Model not ready yet" (`RequestError`); after a restart, `500` then that `400` for about 17 s, the model reading `DEPLOYED` for 9 s; nothing stored |
| 5 | A document at the cap | prose: 28 chunks, about 1.9 s; the worst case (one-letter words) is `500` on the analyser token limit; with the limit raised, 84 chunks in 2.8–3.9 s |
| 6 | opensearch-py, `max_retries=0` | `ConnectionTimeout`, `ConnectionError`, or a plain `TransportError(status)`, one request each; today's client retries `502`/`503`/`504` three times; `retry_on_timeout` is off. **A timed-out create is applied anyway** |

Recommended `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`: **15 s**.

**Two decisions for review:**

1. **A timeout is "outcome unknown"** (the plan's option 1, pre-decided by
   the orchestrator). A timed-out client save keeps its reservation, logs
   at ERROR and returns `503`; a timed-out document save returns `503`, and
   a retried upload can store it twice.
2. **The analyser token limit** rejects a valid document at the cap. 0042
   sets `index.analyze.max_token_count` (or lowers the cap).

No app code changes: every file on the branch is under `meta/`.

## Changes

### 1. Plan

`meta/plans/2026-12-08-0032-opensearch-write-path-behaviour.md` (new)

- **What:** eight phases: before state, scratch resources and questions
  1–2, email IDs, the document at the cap, the client's exceptions and
  retries, the failing pipeline (undeploy, restart), clean-up and after
  state, and the design edits. The body generators, filters and probes are
  fixed in it, and the timeout rule is fixed before anything is measured.
- **Why:** the spike's method and controls, set in advance.
- **Effect:** none outside this ticket. This commit sets it to `complete`.

### 2. Notes

`meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md` (new)

- **What:** the six answers; a table of each outcome, what OpenSearch
  answers, what opensearch-py raises and the status it maps to; the
  timeout default and its rule; the two REVIEW decisions; one line for
  each follow-up ticket; every command and output as run; every body,
  filter and probe in full.
- **Why:** the ticket asks for the answers, with proof, under
  `meta/notes/`.
- **Effect:** 0035, 0037, 0039, 0040, 0042 and 0043 build on it.

### 3. Validation

`meta/validations/2026-12-08-0032-opensearch-write-path-behaviour.md`
(new)

- **What:** the dev stack before and after (version, cluster settings,
  models, the real indices with UUIDs and counts, aliases, pipelines,
  `spike-*`, `make ps`, opensearch-py), the clean-up, the Phase 8 checks,
  and a check that `index.analyze.max_token_count` can be changed on an
  open index.
- **Why:** rule 3: work with no code is checked by commands, before and
  after.
- **Effect:** shows everything the spike created was deleted and MiniLM is
  `DEPLOYED` under the same ID.

### 4. Design

`meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **2.3:** a duplicate `_create` is `409` `ConflictError` through the
    alias.
  - **2.4:** the analyser token limit and its fix (0042).
  - **3.1 step 5:** a timed-out client save keeps its reservation, logs at
    ERROR, `503`.
  - **3.2 step 4:** OpenSearch's `400` and `500` answers for a failing
    pipeline are `503`; a timeout can leave the document stored.
  - **4.1, email row:** the encoding result.
  - **8.7:** the restart window as measured (about 17 s), and a new
    limitation: a timed-out document save may still be stored.
- **Why:** the plan's "in every case" edits, plus each contradiction.
- **Effect:** the write flows' error handling follows these.

### 5. Tickets 0035, 0037, 0040, 0042, 0043

- **What:**
  - **0035:** the timeout default is 15 s, with the reason; today's client
    retries `502`/`503`/`504` three times.
  - **0037:** OpenSearch's `400` "Model not ready yet" and its `500` after
    a restart are `503`, never passed through.
  - **0040:** a timed-out client save keeps the reservation.
  - **0042:** a requirement and an acceptance criterion for the token
    limit, and a note that the setting is dynamic but the startup check
    doesn't apply settings to an existing index.
  - **0043:** a timed-out save may be stored; the pipeline's `400` and
    `500` answers are `503`.
- **Why:** each ticket said it would follow 0032's notes.
- **Effect:** none until those tickets are planned.

### 6. Ticket 0032 and plan: closed

This commit sets ticket 0032 to `done`, with its four acceptance criteria
ticked, and the plan to `complete`, with its user-review item ticked for
the unattended run.

## Tests and validation

There's no production code, so there are no tests (rule 3 applies to
code). The proof is the recorded output, checked against controls:

- **Visibility:** the `wait_for` create is found by a search straight
  after it; the same create without it isn't.
- **IDs:** the client's log shows the encoded URL that reached the
  cluster; raw, unencoded curl calls show what the encoding prevents.
- **Nothing stored on failure:** each failed ID is looked up (80 after the
  restart, 0 found), and `_count` is compared before and after.
- **Retries:** a fake server counts the requests, so a hidden retry shows
  as a number.
- **The state is restored:** the After output matches the Before.

**Unexpected findings:**

- **An undeployed model is a `400`**, not a 5xx: a repository that passed
  OpenSearch's status through would tell the caller their valid request
  was bad.
- **ML Commons reads `DEPLOYED` while creates fail**, for 9 s after a
  restart.
- **`_cat/indices` counts nested documents**, so the notes use `_count`.
- **WSL relays stdout and stderr separately**, so a script's stderr can
  overwrite its stdout in a file; every script now starts with
  `exec 2>&1`.

**`make check` is unaffected:** 558 passed, coverage 100%, `(exit 0)`.
Only files under `meta/` changed.

## Spike check

This is a spike, so the simplify and review stages were skipped. Instead,
the orchestrator checked that every check the plan calls for was run and
recorded, each with its command, output and exit code:

| Plan check | Recorded in | Result |
|---|---|---|
| Phase 1: before state | validation, Before | pass |
| Phase 2: scratch resources; questions 1 and 2 | notes, 1 and 2 | pass |
| Phase 3: question 3, controls | notes, 3 | pass (run twice; see the notes) |
| Phase 4: question 5, nine timed creates | notes, 5 | six `201`s; `words` `500`, timed on a scratch copy (REVIEW 2) |
| Phase 5: question 6, client and timeout probes | notes, 6 | pass (the client probe fixed and rerun) |
| Phase 6: question 4, undeploy and restart | notes, 4 | pass; the model redeployed |
| Phase 7: clean-up, after state, notes | validation, Clean-up and After | pass |
| Phase 8: grep, `make check`, `git status`, `make ps` | validation, Phase 8 | pass (first left in the scratchpad, then added) |

## Commits on the branch

| Commit | Message |
|---|---|
| `5b7b2e4` | Add approved plan for spike 0032 |
| `139b00e` | Record spike 0032: OpenSearch write path behaviour |

This walkthrough's commit adds this document, records the Phase 8 checks,
carries the findings into the follow-up tickets, and closes the ticket and
the plan.
