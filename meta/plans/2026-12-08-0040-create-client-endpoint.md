---
date: "2026-12-08T12:00:00+00:00"
type: plan
skill: create-plan
ticket: "0040"
status: complete
---

# 0040: Create Client Endpoint Implementation Plan (lean)

## Overview

`POST /clients`: generate an ID, reserve the email key, save the client,
answer `201` with the `Client`. Built in lane A, lean mode: tests first,
then `make check` and `make test-integration`.

## Service: `app/services/clients.py`

`create_client(data, reservations, clients) -> Client`:

1. Build the `Client` with `id = str(uuid4())`; the key is
   `email_key(email)`.
2. `reserve(key, id)`:
   - `EmailTaken` → log `Email taken` at `INFO` with
     `context={"email": ...}`, raise `Conflict("A client with this email
     already exists")` from it (`409`).
   - `WriteOutcomeUnknown` → log at `ERROR` with `context={"client_id",
     "email"}` (the reservation may exist and hold this ID), re-raise
     (`503`); nothing is saved.
   - Any other error propagates (`503`).
3. `save(client)`:
   - `WriteOutcomeUnknown` → no compensation: the reservation is kept, log
     at `ERROR` with `client_id` and `email`, re-raise (`503`).
   - Any other exception → compensate: `release(key, id)` up to
     `RELEASE_ATTEMPTS = 3` times, sleeping `RELEASE_DELAY_SECONDS = 0.2`
     doubling between tries, each failed try logged at `WARNING` with
     `attempt` and the error type. If every try fails, log at `ERROR`
     with `client_id` and `email` and how to remove the reservation (the
     `client-emails` document whose `client_id` is this ID). Then re-raise
     the save's error. Retrying is safe: `release` deletes only while the
     reservation holds this ID (0039). Each try is bounded by
     `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` through the client.
4. Return the client.

Client values are logged only under `context`, under keys
`LOG_REDACT_FIELDS` lists (`email` is masked); `client_id` is not personal
data. The email is never formatted into a message.

## Route: `app/api/routes/clients.py`

`POST /clients`, `status_code=201`, `response_model=Client`, tag
`clients`, declaring `409` and `503` as `Problem`. Repositories come from
`get_email_reservations` and `get_clients`. `BUSINESS_ROUTERS =
(clients.router,)`, so it sits behind the API key. No `Location` header
(design 5.7).

## Tests (written first, run red through `make`)

- Unit `tests/unit/test_client_service.py` (fakes): success stores the
  client and the reservation under the key with the new ID; a taken email
  raises `Conflict`, saves nothing, logs the email only under `context`;
  `reserve` outcome unknown → re-raised, nothing saved, one `ERROR`; a
  failed save releases and re-raises the save's error; a release that
  fails then succeeds is retried; a release that always fails is tried
  `RELEASE_ATTEMPTS` times and logs one `ERROR` with the client ID and,
  through the redaction filter, a masked email and no full email; an
  outcome-unknown save keeps the reservation and makes no release call.
- Component `tests/component/test_clients.py` (fakes through
  `dependency_overrides`): `201` with every `Client` key and
  `null`/`[]` defaults; `409`, `422`, `401`, `503` as problem+json with no
  email or ID in the body; `make logs`-style output holds no full email;
  OpenAPI shows `POST /clients` with `ApiKey` and `409`/`503`.
  `test_app.py`'s health-only path test becomes the expected path set.
- Integration `tests/integration/test_clients.py` (in-process app,
  lifespan entered by the test): `201`, then found by a `term` search on
  `id`; the same email in another case → `409`; 10 parallel requests with
  one email → one `201`, nine `409`, one stored client.

## Documentation

README: a short "Clients" section with an example request and response,
and the `409`/`503` in the `/docs` paragraph. Design only where it
describes this endpoint wrongly.

## Not done

No simplify, no spikes, no `make up` curl check (lean mode; the stack is
shared).
