---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0040"
pr_title: "Create Client Endpoint"
status: complete
---

# 0040: Create Client Endpoint

Branch `ticket/0040-create-client-endpoint`, based on `base/after-0041`.
Built in lane A of an `/orchestrate` run, in the worktree
`F:\Nevis-lanes\laneA`, in lean mode.

## Summary

- **`POST /clients`**: generate a UUID, reserve the email key, save the
  client, answer `201` with the `Client`. No `Location` header (5.7).
- **Taken email:** `409` with the fixed detail "A client with this email
  already exists"; the email is logged only under `context.email`, masked.
- **Outcome unknown** (`WriteOutcomeUnknown` on reserve or save): the
  reservation is kept, one `ERROR` line with the client ID and masked
  email, `503`.
- **Other save failures:** `release` is retried up to 3 times with
  doubling backoff from 0.2 s, each failed try a `WARNING`; if all fail,
  one `ERROR` line says how to find the reservation by client ID. The
  save's error is re-raised (`503`).
- The route is the first in `BUSINESS_ROUTERS`, so it is behind the API key
  and declares `409` and `503` in OpenAPI.

## Changes

- `app/services/clients.py` (new): `create_client`.
- `app/api/routes/clients.py` (new): the route.
- `app/main.py`: `BUSINESS_ROUTERS = (clients.router,)`.
- `README.md`: a "Clients" section with an example, and `409`/`503` in the
  `/docs` paragraph.
- Design 3.1 step 3: an unknown reservation outcome is `503`, logged at
  `ERROR`.
- Tests: `tests/unit/test_client_service.py`,
  `tests/component/test_clients.py`, `tests/integration/test_clients.py`;
  `tests/component/test_app.py` expects the new path.

## Tests

- Written first and run red through `make` (import errors on
  `app.services.clients`).
- `make check`: unit and component 977 passed, 100% coverage.
- `make test-integration`: 59 passed, including 10 parallel requests with
  the same email giving one `201`, nine `409`s and one stored client.
- See `meta/validations/2026-12-08-0040-create-client-endpoint.md`.

## Review

One lean round (`…-review-1.md`): approved, no blockers. The 4 minors are
left as comments:

1. A 2xx `_create` on save whose `result` is not `created` raises plain
   `DependencyUnavailable`, so the reservation is released although the
   client may be stored (0039/0042 code).
2. A `CancelledError` during save skips both the release and the `ERROR`
   line.
3. The release `WARNING` lines carry no `client_id`; only the request ID
   ties them to the `ERROR`.
4. `make test-integration` and the `make up` check were unverified in the
   round; the integration run has since passed (59).

## Not done

- The `make up` + `curl` and `make logs` check: the dev stack is shared
  between lanes.
- Example request and response in design 3.1 and 7.2: the README carries
  them.

## Commits on the branch

| Commit | Message |
|---|---|
| `a70272b` | Add POST /clients (ticket 0040) |
| `f3a5c43` | Document POST /clients and the 0040 plan |
| `263ad0c` | Add review of ticket 0040 |

The closing commit adds this document and the run log entry, and closes the
ticket and the plan.
