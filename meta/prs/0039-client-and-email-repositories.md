---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0039"
pr_title: "Client and Email Repositories"
status: complete
---

# 0039: Client and Email Repositories

Branch `ticket/0039-client-and-email-repositories`, based on
`base/after-0028`. Built in lane A of an `/orchestrate` run, in the
worktree `F:\Nevis-lanes\laneA`, closed in lean mode.

## Summary

- **`EmailReservations`** on the `client-emails` alias: `reserve(key,
  client_id)` is a `_create` keyed by the email key, a taken key raises
  `EmailTaken`; `release(key, client_id)` reads the reservation and deletes
  it only while it holds `client_id`, conditional on `_seq_no` and
  `_primary_term`.
- **`Clients`** on the `clients` alias: `save(client)` with
  `refresh=wait_for`, and `exists(id)`.
- **Errors:** every OpenSearch failure is `DependencyUnavailable`. A write
  that timed out or lost its connection after it may have been sent is
  `WriteOutcomeUnknown`; a write that failed while connecting
  (`ClientConnectorError`) is not.
- **One request per call:** opensearch-py's retries are off, and aiohttp's
  silent resend of idempotent requests is turned off through
  `SingleAttemptConnection`.
- **Redaction (0026's code):** percent-encoded emails with IDN domains are
  masked, and `%40` is not a domain character, so the pattern can't
  backtrack cubically.
- In-memory fakes for both protocols, shared by unit and component tests.

## Changes

- `app/repositories/` (new): the protocols, the OpenSearch repositories
  and the error mapping.
- `app/services/errors.py`: `WriteOutcomeUnknown`.
- `app/bootstrap/opensearch.py`: `SingleAttemptConnection`.
- `app/logging/redaction.py`: `DOMAIN_CHAR` and `TLD_CHAR` accept `%XX`
  escapes other than `%40`.
- `app/api/dependencies.py`: the repository dependencies.
- `tests/fakes.py`, `tests/repository_scenarios.py`: the fakes and the
  cases shared by the fakes and the repositories.
- The design (3.1, 5.4, 6.2, 6.5 among others); tickets 0039 and 0040.

## Tests

- Unit 736 (735 after round 1, plus the timing test for `"a%40" * 1000`),
  component 114, integration 55 (including the repositories against
  `nevis-test`).
- `make check` 850 passed, 100% coverage; `make test-integration` 55
  passed. Each fix ran red first; see
  `meta/validations/2026-12-08-0039-client-and-email-repositories.md`.

## Review

- **Round 1** (`…-review-1.md`): 4 majors (retyped validation blocks, a
  dropped write reported as "not written", IDN emails unmasked, the
  ticket's `release(key)`), fixed in `697e5e4`.
- **Round 2** (`…-review-2.md`): 2 majors, fixed in the closing change,
  not re-reviewed:
  - the widened email pattern backtracked cubically (72 s on 4 KB, reachable
    through the request log); `%40` excluded, timing test added;
  - design 6.5 described the old pattern; rewritten, with 3.1 and 5.4 on
    connect timeouts (finding 3).
- Round 2's other minors and suggestions stay open (run log).

## Caveat

`SingleAttemptConnection` sets aiohttp's private
`ClientSession._retry_connection`; there is no public setting.
`test_a_dropped_connection_is_not_resent` fails if an upgrade undoes it,
but only while aiohttp resends on fresh connections (review 2, finding 9).
A request on a pooled connection OpenSearch has just closed now fails: a
read is a `503`, a write is `WriteOutcomeUnknown`.

## Commits on the branch

| Commit | Message |
|---|---|
| `22c0049` | Add approved plan for ticket 0039 |
| `b2c6cc4` | Add client and email repositories (ticket 0039) |
| `81dc3f5` | Document the repositories and conditional release, tick 0039 plan |
| `2c16c8f` | Tidy repository tests (ticket 0039) |
| `ae98f53` | Add round 1 review of ticket 0039 |
| `697e5e4` | Address round 1 review of ticket 0039 |
| `87a6640` | Add round 2 review of ticket 0039 |

The closing commit fixes round 2's majors, records the runs, adds this
document and the run log entry, and closes the ticket and the plan.
