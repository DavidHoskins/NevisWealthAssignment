---
date: "2026-12-08"
type: pr-review
ticket: "0040"
round: 1
mode: lean
verdict: approve
---

# 0040 review 1 (lean): `POST /clients`

Diff: `base/after-0041...ticket/0040-create-client-endpoint` (a70272b, f3a5c43).
`make check` (tools container): lint, mypy, 977 passed, 100% coverage.
`make test-integration` and the `make up` curl check were not run here (lean plan).

## Checked

- **Compensation** (`app/services/clients.py:35-44`): `WriteOutcomeUnknown` on save is caught
  before `Exception`, so it keeps the reservation, logs one `ERROR` and re-raises. Every other save
  error releases, then the bare `raise` re-raises the save's error (not a release error). Release is
  retried on any error; that is safe because 0039's `release` deletes only while the reservation
  holds this client ID, with `if_seq_no`/`if_primary_term`. Timeouts and post-connect drops map to
  `WriteOutcomeUnknown` in `opensearch_errors(write=True)`, so release runs only after a definite
  failure.
- **Ordering under concurrency:** reserve (`_create` on the email key) comes before save, so there is
  no check-then-write race. The integration test covers 10 parallel requests.
- **Logs against `LOG_REDACT_FIELDS`:** client data goes only under `context.email` (`mask`).
  `client_id` is not personal data. Messages name only the `client-emails` index. Release warnings
  carry `attempt` and the error type name only. Component tests check the formatted output for the
  full email.
- **201 body:** `response_model=Client`, every key, `null`/`[]` defaults, and no `Location` header.
  `409`/`503` bodies are generic, and the tests check them for the email, the name and the ID.

## Findings

No blockers.

- minor, `app/repositories/clients.py:33-34` (0042/0039 code, not this diff): a 2xx `_create`
  answer whose `result` is not `created` raises plain `DependencyUnavailable` via `unexpected()`.
  The service then releases the reservation even though the write may have been applied. This only
  happens with a malformed OpenSearch answer. Raising `WriteOutcomeUnknown` there would be the safe
  side.
- minor, `app/services/clients.py:42`: a `CancelledError` (a `BaseException`) during save skips both
  the release and the `ERROR` line, so a stray reservation can go unlogged. Normal requests are not
  cancelled.
- minor, `app/services/clients.py:54-57`: release `WARNING` lines have no `client_id`, so they can be
  tied to the final `ERROR` only through the request ID.
- minor: the AC items "`make test-integration` passes" and "`make up` + curl, `make logs` shows no
  email" are unverified in this round.

## Verdict

Approve. No blockers.
