---
date: "2026-12-08T13:30:00+00:00"
type: plan
skill: create-plan
ticket: "0039"
status: approved
---

# 0039: Client and Email Repositories Implementation Plan

## Overview

The first request-time OpenSearch code: the `app/repositories/` package
(design 6.1, 6.2), with two `typing.Protocol` interfaces, their OpenSearch
implementations, in-memory fakes, and the FastAPI dependencies that build
them from the startup context.

- **`EmailReservations`** (`app/repositories/emails.py`), on the
  `client-emails` alias:
  - `reserve(key, client_id)`: `client-emails/_create/{key}` with
    `{"client_id": ...}`. An existing reservation raises `EmailTaken`, which
    0040's service turns into `Conflict` (`409`).
  - `release(key, client_id)`: reads the reservation (a real-time `GET`)
    and deletes it only while it still holds that client ID, with
    `if_seq_no`/`if_primary_term`. A missing reservation, or one that now
    belongs to another client, isn't an error.
- **`Clients`** (`app/repositories/clients.py`), on the `clients` alias:
  - `save(client)`: `clients/_create/{id}` with `refresh=wait_for`.
  - `exists(client_id)`: `GET clients/_doc/{id}` with `_source=false`.
- **Errors** (one translation in `app/repositories/opensearch.py`):
  - a timeout on a write (`reserve`, `save`, `release`'s delete) raises the
    new `WriteOutcomeUnknown`, a `DependencyUnavailable` (`503`), because
    OpenSearch may still apply it (0032);
  - every other OpenSearch failure (refused connection, a timeout on a
    read, any error status, including a `ConflictError` on
    `clients/_create`, an index-level `404`) and a `2xx` without what the
    call reads raise `DependencyUnavailable("opensearch")`, raised `from`
    the library's exception.
- **Fakes** `FakeEmailReservations` and `FakeClients` in `tests/fakes.py`,
  shared by unit and component tests, each call able to fail. One set of
  scenarios runs on the fakes (unit) and on the real repositories against
  `nevis-test` (integration), so the fakes are shown to behave like the
  repositories.
- **Dependencies** `get_email_reservations` and `get_clients` in
  `app/api/dependencies.py`. No route uses them yet (0040, 0043).

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent records the baseline, writes the
  failing unit, component and integration tests, runs them through `make`
  (the integration file through a collection run in the `tools` container),
  and keeps the output. No file under `app/` changes in this phase, and
  `tests/fakes.py` doesn't either.
- **Phase 2** is the code and the fakes, worked on until `make check` and
  `make test-integration` pass.
- **Phase 3** is the documentation (design 2.3, 3.1, 5.4, 6.1, 6.2; ticket
  0040's technical note), checked by `grep`.
- **No phase is configuration checked by commands.** Everything here is
  code with tests; the recorded commands are the baseline, the red runs,
  the green runs, the integration run and the documentation `grep`.

**Shared stack.** Only one step needs the shared Docker stack: Phase 2's
`make test-integration` (marked **STACK** below). The implementer stops
before it and returns `STACK:`, and runs it when told the stack is free.
Every other command uses only the `tools` container (`make lint`,
`make typecheck`, `make test-unit`, `make test-component`, `make check`,
`docker compose run --rm -T tools ...`). Nothing else here touches
`opensearch`, `ollama` or `api`.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-08-0039-client-and-email-repositories.md`.

**Recording rule.**

- Save each command's output, stdout and stderr merged, to its own new file
  under the implementing agent's scratchpad (`$S/out/NN-<name>.txt`, with
  `NN` a running number). Never overwrite or append to an earlier file; a
  helper that refuses to write to an existing file does this (as `$S/lib.sh`
  did in 0036–0038). A rerun gets a new number.
- Paste a validation block only from one of these files, unchanged, or
  trimmed with a note saying where. Name each block's file in the
  validation, so a reviewer can compare the two.
- Record integration runs in full, never shortened with `tail`; if a long
  output must be shortened, filter it with `grep -v` and say so (0036 lost
  a failing run's cause to `tail -4`).
- `git status` runs on the host with read-only `git -C`, since git doesn't
  work inside WSL in the worktree; its output is saved the same way.

## Current State Analysis

- **No `app/repositories/` package yet.** No request-time code calls
  OpenSearch; `BUSINESS_ROUTERS` is empty.
- **The client** is built once by `build_opensearch(settings)`
  (`app/bootstrap/opensearch.py:8-14`): `max_retries=0`,
  `retry_on_timeout=False`, `timeout=OPENSEARCH_REQUEST_TIMEOUT_SECONDS`
  (0035). The lifespan keeps it in `StartupContext.opensearch`
  (`app/bootstrap/context.py`); `get_startup` (`app/api/dependencies.py:18-20`)
  returns the context.
- **Domain errors** (`app/services/errors.py`): `Conflict(detail)`,
  `DependencyUnavailable(dependency, reason=None, fields=None)` and the
  others. `ERROR_HANDLERS` (`app/api/errors.py:109-119`) maps by class, so a
  subclass of `DependencyUnavailable` is a `503` with no new entry (0037).
  Design 5.4 already foresees "a timed-out write whose outcome is unknown
  (0039)" as such a subclass.
- **`email_key(email)`** (`app/schemas/clients.py:75-77`) gives the opaque
  key, at most 512 UTF-8 bytes (0038). `Client` (`:110-118`) is the stored
  shape: `id`, `first_name`, `last_name`, `email`, `description`,
  `social_links`, matching the strict `clients` mapping.
- **Aliases:** `MAPPINGS` (`app/bootstrap/indices.py:51`) gives `clients`,
  `documents` and `client-emails`, each an alias over `<name>-v1`.
- **Tests:** `tests/fakes.py` has `FakeApi(errors)` with
  `fail_if_set(method)`, the pattern for "make each call fail".
  `tests/unit/test_opensearch.py` has an in-process aiohttp loopback server
  (`serve`, GET only), `closed_port()` and a `settings_for` fixture: real
  opensearch-py over HTTP, under the `unit` marker. Integration tests call
  `run_steps()` to get the indices and use the `opensearch` fixture
  (`build_opensearch(Settings())`).
- **Counts (probed on this branch, 2026-12-08):** unit 646, component 113,
  integration 43.

### Key Discoveries

- **opensearch-py 3.2.0** (probed in the `tools` image): `create`, `get`
  and `delete` are typed `(*, index, id, [body,] params=None,
  headers=None)`. Query parameters such as `refresh` aren't in the typed
  signature, so mypy strict needs `params={"refresh": "wait_for"}`, as
  `tests/integration/test_client_mapping.py:24` does. `HTTP_EXCEPTIONS`:
  `400 RequestError`, `401`, `403`, `404 NotFoundError`, `409
  ConflictError`; any other status is a plain `TransportError`.
  `ConnectionTimeout` → `ConnectionError` → `TransportError` →
  `OpenSearchException`, so the timeout is caught first.
- **From 0032's notes:**
  - a duplicate `_create` is `409` `ConflictError` on every index; on
    `client-emails` that is the taken email, on `clients` a fault (the API
    generated the UUID), so `503`;
  - opensearch-py percent-encodes the `_id` (`a%2Fb%40x.com`,
    `a%23b%40x.com`), and every key tried landed as exactly that `_id`;
  - a `_create` that times out on the client can still be applied
    (found 2 s later): "outcome unknown";
  - a write with no pipeline (`client-emails`, `clients`) is unaffected by
    the model's "Model not ready" `400` and restart `500`, but those are
    `DependencyUnavailable` whichever index answers them.
- **Two kinds of `404`.** A missing document answers `404` with a body
  (`{"_index": ..., "found": false}` for `GET`, `"result": "not_found"` for
  `DELETE`); a missing index answers `404` `index_not_found_exception`. Both
  are `NotFoundError`. Only the first means "not there"; the second is a
  broken store and must be `503`, or `exists` would answer "no such client"
  (`404` in 0043) for every ID.
- **A retried unconditional delete can remove another request's
  reservation.** If the compensating delete times out but is applied, a
  second request can reserve the same email before 0040's retry; an
  unconditional retry would then delete that request's reservation, and a
  third request could create a duplicate email. Ticket 0040's "Retrying a
  delete is safe: it is idempotent" holds only if the delete is
  conditional. Hence `release(key, client_id)`: read, compare the client ID,
  delete with `if_seq_no`/`if_primary_term`; a `409` on the delete means
  the reservation changed hands, which is "already released".
- **Logs.** The `opensearch` logger is capped at `WARNING` (0025) and logs a
  failed request's URL, so a failed reserve logs the key percent-encoded.
  Percent-encoding makes every key ASCII with `%40` for `@`, but an
  internationalised domain stays `%XX` escapes (`zo%C3%AB%40b%C3%BCcher.de`),
  which the redaction filter's email pattern (0026) did not match, so the
  address was logged unmasked. Fixed in review round 1: the pattern's
  domain accepts `%XX` escapes, and the address is masked as
  `z***@b%C3%BCcher.de`.

## Desired End State

- `app/repositories/__init__.py` (empty), `opensearch.py`, `emails.py`,
  `clients.py`; `WriteOutcomeUnknown` in `app/services/errors.py`;
  `get_email_reservations` and `get_clients` in `app/api/dependencies.py`.
- `FakeEmailReservations` and `FakeClients` in `tests/fakes.py`.
- Every acceptance criterion of the ticket is a test, written and run red
  first.
- Design 2.3, 3.1, 5.4, 6.1 and 6.2 describe the repositories; ticket 0040's
  technical note matches `release`.
- `make check` passes, coverage 100% on the new modules;
  `make test-integration` passes.

## What We're NOT Doing

- **No service, route or compensation logic.** `POST /clients`, turning
  `EmailTaken` into `Conflict`, the bounded retry of `release`, and the
  outcome-unknown handling are 0040. No component test overrides the new
  dependencies yet; 0040's do.
- **No documents repository** (0042) and no search (step 4).
- **No retries** in the repositories: one request per call (0035). Retries
  belong to the code that knows the operation (0040).
- **No re-validation of the key.** It is passed only as the `_id`; the
  repository doesn't parse, check or log it (0038).
- **No move of `build_opensearch` out of `bootstrap`** (left open by 0035).
  The repositories take an `AsyncOpenSearch`, not the factory, so where the
  factory lives doesn't touch them; design 6.2 already names it.
- **No change to ADR-0007's two lines on the old key**; 0038 left them for
  the user.
- **No README change:** nothing user-visible changes until 0040.
- **No simplify, review or ticket-closing steps** in this plan. The
  orchestrator runs those.

## Implementation Approach

Three phases:

1. **Tests first.** Baseline, then the unit, component and integration
   tests and the shared scenarios; red runs through `make`.
2. **The code and the fakes**, until `make check` and (**STACK**)
   `make test-integration` pass.
3. **The documentation**, checked by `grep`.

### Sketch

`app/repositories/opensearch.py`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, NoReturn

from opensearchpy import ConnectionTimeout, NotFoundError, OpenSearchException

from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown

OPENSEARCH = "opensearch"


@contextmanager
def opensearch_errors(*, write: bool) -> Iterator[None]:
    try:
        yield
    except ConnectionTimeout as error:
        raise (WriteOutcomeUnknown if write else DependencyUnavailable)(OPENSEARCH) from error
    except OpenSearchException as error:
        raise DependencyUnavailable(OPENSEARCH) from error


def is_missing_document(error: NotFoundError) -> bool:
    info = error.info
    return isinstance(info, dict) and (info.get("found") is False or info.get("result") == "not_found")


def unexpected() -> NoReturn:
    raise DependencyUnavailable(OPENSEARCH, reason="unexpected response")
```

`app/repositories/emails.py`:

```python
CLIENT_EMAILS = "client-emails"


class EmailTaken(Exception):
    pass


class EmailReservations(Protocol):
    async def reserve(self, key: str, client_id: str) -> None: ...
    async def release(self, key: str, client_id: str) -> None: ...


class OpenSearchEmailReservations:
    def __init__(self, client: AsyncOpenSearch) -> None:
        self.client = client

    async def reserve(self, key: str, client_id: str) -> None:
        with opensearch_errors(write=True):
            try:
                answer = await self.client.create(index=CLIENT_EMAILS, id=key, body={"client_id": client_id})
            except ConflictError as error:
                raise EmailTaken from error
        if answer.get("result") != "created":
            unexpected()

    async def release(self, key: str, client_id: str) -> None:
        with opensearch_errors(write=False):
            try:
                found = await self.client.get(index=CLIENT_EMAILS, id=key)
            except NotFoundError as error:
                if is_missing_document(error):
                    return
                raise
        held = found.get("_source", {}).get("client_id")
        seq_no, term = found.get("_seq_no"), found.get("_primary_term")
        if not isinstance(seq_no, int) or not isinstance(term, int):
            unexpected()
        if held != client_id:
            return
        with opensearch_errors(write=True):
            try:
                await self.client.delete(
                    index=CLIENT_EMAILS, id=key, params={"if_seq_no": seq_no, "if_primary_term": term}
                )
            except ConflictError:
                return
            except NotFoundError as error:
                if not is_missing_document(error):
                    raise
```

`app/repositories/clients.py`:

```python
CLIENTS = "clients"


class Clients(Protocol):
    async def save(self, client: Client) -> None: ...
    async def exists(self, client_id: str) -> bool: ...


class OpenSearchClients:
    def __init__(self, client: AsyncOpenSearch) -> None:
        self.client = client

    async def save(self, client: Client) -> None:
        with opensearch_errors(write=True):
            answer = await self.client.create(
                index=CLIENTS, id=client.id, body=client.model_dump(), params={"refresh": "wait_for"}
            )
        if answer.get("result") != "created":
            unexpected()

    async def exists(self, client_id: str) -> bool:
        with opensearch_errors(write=False):
            try:
                found = await self.client.get(index=CLIENTS, id=client_id, params={"_source": "false"})
            except NotFoundError as error:
                if is_missing_document(error):
                    return False
                raise
        if found.get("found") is not True:
            unexpected()
        return True
```

`app/services/errors.py` gains `class WriteOutcomeUnknown(DependencyUnavailable): pass`.

`app/api/dependencies.py` gains:

```python
def get_email_reservations(startup: Annotated[StartupContext, Depends(get_startup)]) -> EmailReservations:
    return OpenSearchEmailReservations(startup.opensearch)


def get_clients(startup: Annotated[StartupContext, Depends(get_startup)]) -> Clients:
    return OpenSearchClients(startup.opensearch)
```

`tests/fakes.py` gains:

```python
class FakeEmailReservations(FakeApi):
    def __init__(self, errors: dict[str, BaseException] | None = None) -> None:
        super().__init__(errors or {})
        self.reservations: dict[str, str] = {}

    async def reserve(self, key: str, client_id: str) -> None:
        self.fail_if_set("reserve")
        if key in self.reservations:
            raise EmailTaken
        self.reservations[key] = client_id

    async def release(self, key: str, client_id: str) -> None:
        self.fail_if_set("release")
        if self.reservations.get(key) == client_id:
            del self.reservations[key]


class FakeClients(FakeApi):
    def __init__(self, errors: dict[str, BaseException] | None = None) -> None:
        super().__init__(errors or {})
        self.clients: dict[str, Client] = {}

    async def save(self, client: Client) -> None:
        self.fail_if_set("save")
        if client.id in self.clients:
            raise DependencyUnavailable("opensearch")
        self.clients[client.id] = client

    async def exists(self, client_id: str) -> bool:
        self.fail_if_set("exists")
        return client_id in self.clients
```

Line lengths and import order follow `ruff format` and `ruff check`; the
sketch is the shape, not the final layout.

### Routine decisions

- **`EmailTaken` is a repository error, not a domain error.** The ticket
  says the repository raises "a conflict error the service turns into
  `409`", and 0040's ticket has the service raise `Conflict("A client with
  this email already exists")`; the business message stays in the service.
  It lives in `app/repositories/emails.py` with the protocol it belongs to.
- **`WriteOutcomeUnknown(DependencyUnavailable)`** in
  `app/services/errors.py`, as design 5.4 foresees: still a `503` with no
  new handler, but 0040 can catch it before `DependencyUnavailable` and keep
  the reservation. Every write raises it on a timeout, not only `save`, so
  the rule is one line; reads (`exists`, `release`'s `GET`) raise plain
  `DependencyUnavailable` on a timeout, since nothing was written.
- **`release(key, client_id)`, conditional** (Key Discoveries): this
  changes the ticket's `release(key)`. It costs one real-time `GET` on the
  rare compensation path and makes 0040's retries safe. A `409` or a
  "not found" on the delete is "already released".
- **`OpenSearchException`, not only `TransportError`, becomes
  `DependencyUnavailable`:** it also covers a `SerializationError` on a
  malformed body ("unexpected responses", ticket). A `2xx` without what the
  call reads (`result: created`, `found: true`, `_seq_no`,
  `_primary_term`) is `DependencyUnavailable` with `reason` `unexpected
  response`, rather than a `KeyError` and a `500`.
- **No `reason` or `fields` on the other errors.** The chained cause names
  the failure (`ConnectionTimeout`, `TransportError(503, ...)`), and the
  repository holds no client value worth logging: the key is personal data
  and opaque, and the client ID is 0040's to log.
- **`reserve` uses no `refresh`:** the create's conflict check is real time,
  and nothing searches `client-emails`. `release` and `exists` use a `GET`,
  which is real time too.
- **Alias names are module constants** (`CLIENTS`, `CLIENT_EMAILS`); a unit
  test checks each is the alias of a mapping in `MAPPINGS` and not its
  versioned index. The repositories don't import `app.bootstrap.indices`
  (design 6.2 limits imports from `bootstrap`).
- **The repositories take the `AsyncOpenSearch`** from the context, built
  per request by the two dependencies (a plain object, no I/O on creation).
- **The no-HTTP import test also covers `app.repositories`:** the test in
  `tests/unit/test_domain_errors.py` is parametrised over `app.services` and
  `app.repositories`, so a repository can't pull in FastAPI.
- **Shared scenarios** in a new `tests/repository_scenarios.py`: async
  functions taking `(reservations, clients)`, each with its own random keys
  and IDs, so they can share `nevis-test`'s indices. The unit file runs
  them on the fakes, the integration file on the OpenSearch repositories.
- **The loopback server is shared:** `serve` and `closed_port` move from
  `tests/unit/test_opensearch.py` to a new `tests/unit/loopback.py`, with
  `serve` taking any method (`add_route("*", ...)`), and `settings_for`
  moves to `tests/unit/conftest.py`. `test_opensearch.py`'s tests are
  unchanged.
- **Fakes take an optional `errors` mapping** (method name → exception),
  like the other fakes; their stores (`reservations`, `clients`) are public
  so 0040's tests can inspect them.

## Phase 1: Baseline and the tests (tests first)

### Overview

Record the baseline, then write the tests and run them red. No file under
`app/` changes in this phase, and `tests/fakes.py` doesn't either.

### Changes Required

#### 1. Baseline (validation, "Before")

- `git -C F:/Nevis-lanes/laneA status --porcelain` shows only this plan,
  and the branch is `ticket/0039-client-and-email-repositories`.
- Counts: `docker compose run --rm -T tools pytest -m <suite> --collect-only
  -q | tail -1` for `unit`, `component`, `integration`: 646, 113, 43. (`tail
  -1` is part of a collection count, not a test run.)
- `make check` passes.

#### 2. Test helpers

- **`tests/unit/loopback.py` (new):** `serve(handler)` (any method, any
  path) and `closed_port()`, moved from `test_opensearch.py`.
- **`tests/unit/conftest.py`:** the `settings_for` fixture, moved from
  `test_opensearch.py`, which now imports all three.
- **`tests/repository_scenarios.py` (new):** `Scenario = Callable[
  [EmailReservations, Clients], Awaitable[None]]` and `SCENARIOS`, each
  building its keys with `email_key(f"{uuid4()}@neviswealth.com")` (or the
  opaque keys below) and its clients with `Client(id=str(uuid4()), ...)`:
  1. `a_reserved_key_cannot_be_reserved_again`: the same client ID and
     another both raise `EmailTaken`.
  2. `a_released_key_can_be_reserved_again`.
  3. `release_leaves_another_clients_reservation`: reserve for A, release
     for B, reserving again raises `EmailTaken`.
  4. `releasing_a_missing_key_is_not_an_error`, twice in a row.
  5. `an_opaque_key_is_reserved_as_given`: for `a/b@x.com`, `a?b@x.com`,
     `a#b@x.com` and `a b\c%2F@x` (with a random prefix), reserve, then
     reserving again raises `EmailTaken`; the key cut at the first
     special character (`a`, with the prefix) is still free.
  6. `a_saved_client_exists`.
  7. `an_unknown_id_does_not_exist`.
  8. `a_client_id_cannot_be_saved_twice`: the second `save` raises
     `DependencyUnavailable`, not `EmailTaken`.

#### 3. `tests/unit/test_repositories.py` (new)

Against the loopback server, through `build_opensearch(settings_for(url))`.
The handler records each request's method, decoded path, raw path, query
and JSON body, and answers from a script (status, body). Tests (count in
brackets):

1. `test_each_repository_uses_an_alias` [2]: `CLIENTS` and `CLIENT_EMAILS`
   are aliases in `MAPPINGS`, not an index name.
2. `test_reserve_creates_the_key_with_the_client_id` [1]: one `PUT
   /client-emails/_create/<key>`, no query, body `{"client_id": ...}`.
3. `test_an_existing_reservation_raises_email_taken` [1]: `409`
   `version_conflict_engine_exception` → `EmailTaken`, cause
   `ConflictError`.
4. `test_the_key_is_sent_as_one_opaque_path_segment` [6]: keys `a/b@x.com`,
   `a?b@x.com`, `a#b@x.com`, `a%2Fb@x.com`, `a b\c@x.com`,
   `zoë@bücher.de`; the decoded path is exactly `/client-emails/_create/` +
   the key, the query is empty, and the raw path holds no `?` or `#`.
5. `test_save_creates_the_client_and_waits_for_refresh` [1]: one `PUT
   /clients/_create/<id>`, query `refresh=wait_for`, body
   `client.model_dump()` (with `description` `null` and `social_links`
   `[]` for a minimal client).
6. `test_a_duplicate_client_id_is_unavailable_not_taken` [1]: `409` on
   `save` → `DependencyUnavailable`, not `EmailTaken`.
7. `test_exists_reads_the_client_without_its_source` [2]: `200`
   `found: true` → `True`; `404` `found: false` → `False`; both `GET
   /clients/_doc/<id>` with query `_source=false`.
8. `test_release_deletes_this_clients_reservation` [1]: `GET` answers
   `client_id` A, `_seq_no` 7, `_primary_term` 2; then one `DELETE` with
   `if_seq_no=7&if_primary_term=2`.
9. `test_release_leaves_a_missing_or_changed_reservation` [4]: `GET` `404`
   `found: false` (no `DELETE`); `GET` with another client ID (no
   `DELETE`); `DELETE` `409`; `DELETE` `404` `result: not_found`. None
   raises.
10. `test_an_error_answer_is_unavailable` [20]: each of `reserve`, `save`,
    `exists`, `release` × `400`, `404` `index_not_found_exception`, `429`,
    `500`, `503`: `DependencyUnavailable`, not `WriteOutcomeUnknown`,
    `dependency` `opensearch`, `__cause__` a `TransportError` with that
    status, one request (two for `release` only if the `GET` passed: the
    error is put on the `GET`).
11. `test_a_timed_out_write_is_outcome_unknown` [3]: `reserve`, `save`,
    and `release` with the `DELETE` slower than a 0.1 s timeout:
    `WriteOutcomeUnknown`, cause `ConnectionTimeout`.
12. `test_a_timed_out_read_is_unavailable` [2]: `exists`, and `release`
    with a slow `GET`: `DependencyUnavailable`, not `WriteOutcomeUnknown`.
13. `test_a_refused_connection_is_unavailable` [4]: each method against
    `closed_port()`: `DependencyUnavailable`, not `WriteOutcomeUnknown`,
    cause `ConnectionError`.
14. `test_an_unexpected_answer_is_unavailable` [4]: `200` `{}` to
    `reserve`, `save` and `exists`, and a `GET` without `_seq_no` to
    `release`: `DependencyUnavailable` with `reason` `unexpected response`.

52 tests.

#### 4. `tests/unit/test_fake_repositories.py` (new)

1. `test_the_fakes_pass_each_scenario` [8]: `SCENARIOS` on a fresh
   `FakeEmailReservations()` and `FakeClients()`.
2. `test_each_fake_call_can_be_made_to_fail` [4]: for `reserve`, `release`,
   `save`, `exists`, an `errors` entry is raised as given, and nothing is
   stored.

12 tests. The annotations `EmailReservations` / `Clients` on the fakes make
mypy check they satisfy the protocols.

#### 5. Other unit and component tests

- **`tests/unit/test_domain_errors.py`:**
  `test_a_write_outcome_unknown_is_unavailable` [1] (an instance of
  `DependencyUnavailable` and `DependencyError`, `dependency` kept); the
  no-HTTP test parametrised over `app.services` and `app.repositories` [+1],
  asserting `app.repositories.emails` and `app.repositories.clients` are
  found.
- **`tests/unit/test_dependencies.py`:**
  `test_the_repositories_use_the_startup_client` [2]: each dependency,
  given a `StartupContext`, returns the OpenSearch repository holding that
  context's `AsyncOpenSearch`.
- **`tests/component/test_domain_errors.py`:** an `outcome-unknown` entry
  in `ERRORS` (`WriteOutcomeUnknown("opensearch")`) and its row in
  `test_each_domain_error_becomes_its_problem` (`503`, one `ERROR` line)
  [1].

Unit: 52 + 12 + 2 + 2 = 68 new, 714 in all. Component: 114.

#### 6. `tests/integration/test_repositories.py` (new)

Each test calls `run_steps()` first, then builds the OpenSearch
repositories on the `opensearch` fixture.

1. `test_the_repositories_pass_each_scenario` [8]: `SCENARIOS` on
   `nevis-test`.
2. `test_a_key_is_stored_as_exactly_that_id` [3]: for `a/b@x.com`,
   `a?b@x.com`, `a#b@x.com` (with a random prefix, through `email_key`):
   after `reserve`, `GET client-emails/_doc/<key>` finds `_id` equal to the
   key and `_source == {"client_id": ...}`; an `ids` search for the key
   cut at the special character finds nothing.
3. `test_a_saved_client_is_found_by_a_term_search_at_once` [1]: after
   `save` returns, a `term` search on `id` (no explicit refresh) returns
   the client, its `_source` equal to `client.model_dump()`.
4. `test_exists_is_true_for_a_saved_client_and_false_for_an_unknown_id`
   is scenarios 6 and 7; no separate test.

12 tests: integration 55.

### Success Criteria

#### Automated Verification

- [x] `git status --porcelain` shows no change under `app/` and none to
  `tests/fakes.py` at the end of the phase.
- [x] **Red run** (validation, Phase 1):
  - `make test-unit` exits non-zero: the new files fail to collect
    (`ModuleNotFoundError: No module named 'app.repositories'`, or the
    missing fake names). Show the rest with `docker compose run --rm -T
    tools pytest -m unit --continue-on-collection-errors`: every other unit
    test passes (646, plus the moved `test_opensearch.py` tests unchanged).
  - `make test-component` exits non-zero on the missing
    `WriteOutcomeUnknown`; with `--continue-on-collection-errors`, if the
    file fails to collect, say so; the other component tests pass.
  - `docker compose run --rm -T tools pytest -m integration --collect-only
    -q` shows the new integration file failing to collect on the missing
    module and the other 43 collected. (A collection run in the `tools`
    container: no stack needed.)
  - `make lint` passes, or fails only on import order that depends on the
    missing modules (say so).
  - `make typecheck` fails only on the missing names.

#### Manual Verification

- [x] None.

---

## Phase 2: The code and the fakes

### Overview

Make Phase 1's tests pass.

### Changes Required

#### 1. Code

- **`app/services/errors.py`:** `WriteOutcomeUnknown`.
- **New `app/repositories/__init__.py`** (empty), **`opensearch.py`**,
  **`emails.py`**, **`clients.py`**, as sketched.
- **`app/api/dependencies.py`:** `get_email_reservations`, `get_clients`.

#### 2. Fakes

- **`tests/fakes.py`:** `FakeEmailReservations`, `FakeClients`, as
  sketched.

#### 3. Commands (validation, Phase 2)

- `make check` passes, coverage at least 90% (expected 100%).
- Counts (collection only): unit 714, component 114, integration 55.
- **STACK:** stop and return `STACK:` before this step. Then
  `make test-integration` passes (55), recorded in full.

### Success Criteria

#### Automated Verification

- [x] `make check` passes, coverage at least 90% (expected 100%).
- [x] Counts: unit 714, component 114, integration 55. If the
  implementation splits or merges cases, the validation states the new
  counts and why.
- [x] **STACK:** `make test-integration` passes (55), recorded in full.

#### Manual Verification

- [x] None. No route uses the repositories yet; 0040 checks them end to
  end.

---

## Phase 3: The documentation

### Overview

Bring the design, and ticket 0040's note, in line with the repositories.

### Changes Required

#### 1. Design (`meta/research/2026-12-01-search-api-architecture.md`)

- **2.3:** add a bullet: written and read only through
  `EmailReservations` (`app/repositories/emails.py`). `reserve` is a
  `_create` with no refresh (its conflict check is real time); a taken key
  raises `EmailTaken`. `release(key, client_id)` reads the reservation and
  deletes it only while it holds that client ID (`if_seq_no`,
  `if_primary_term`), so a retried release can't remove a reservation
  another request has made since; a missing one isn't an error.
- **3.1, step 5:** "delete the reservation (the compensating step)" →
  "release the reservation (2.3; the compensating step)".
- **5.4:** the reservation's `ConflictError` is raised as `EmailTaken`,
  which the service turns into `Conflict` (`409`); "An error that needs its
  own path, such as a timed-out write whose outcome is unknown (0039), may
  subclass one of these and keep its status" → a timed-out write
  (`reserve`, `save`, `release`'s delete) raises `WriteOutcomeUnknown`, a
  `DependencyUnavailable` (`503`), so a service can tell the write may have
  been applied; a timed-out read is plain `DependencyUnavailable`; a
  missing index's `404` and a `2xx` without what the call reads are
  `DependencyUnavailable` too.
- **6.1:** the `repositories/` line → "all OpenSearch access, behind
  protocols: `clients.py`, `emails.py` (later `documents.py`);
  `opensearch.py` turns the library's errors into domain errors".
- **6.2:** after "Repositories and the summariser sit behind
  `typing.Protocol` interfaces": they get the OpenSearch client from the
  startup context through `get_clients` and `get_email_reservations` in
  `app/api/dependencies.py`; tests use the fakes in `tests/fakes.py`.

#### 2. Ticket 0040 (`meta/tickets/0040-create-client-endpoint.md`)

- Technical Notes: "Retrying a delete is safe: it is idempotent" → "Retrying
  `release` is safe: it deletes the reservation only while it holds this
  client ID (0039)". A factual fix (CLAUDE.md rule 7, under `/orchestrate`);
  listed in the end summary.

#### 3. Commands (validation, Phase 3)

- `grep -n "EmailTaken\|WriteOutcomeUnknown\|release" meta/research/2026-12-01-search-api-architecture.md meta/tickets/0040-create-client-endpoint.md`
  lists 2.3, 3.1, 5.4, 6.2 and the 0040 note.
- `make check` passes (documentation only; confirms nothing else moved).
- `git status --porcelain` shows only this ticket's files: the plan, the
  validation, `app/repositories/*`, `app/services/errors.py`,
  `app/api/dependencies.py`, `tests/fakes.py`,
  `tests/repository_scenarios.py`, `tests/unit/loopback.py`,
  `tests/unit/conftest.py`, `tests/unit/test_opensearch.py`,
  `tests/unit/test_repositories.py`, `tests/unit/test_fake_repositories.py`,
  `tests/unit/test_domain_errors.py`, `tests/unit/test_dependencies.py`,
  `tests/component/test_domain_errors.py`,
  `tests/integration/test_repositories.py`, the design and ticket 0040.

### Success Criteria

#### Automated Verification

- [x] The `grep` lists the new text.
- [x] `make check` passes.
- [x] `git status --porcelain` shows only this ticket's files.

#### Manual Verification

- [x] None.

---

## Testing Strategy

### Unit Tests

- Each method's request: method, path through the alias, the key as one
  opaque segment, the query (`refresh=wait_for`, `_source=false`,
  `if_seq_no`/`if_primary_term`) and the body.
- Each OpenSearch answer: `409` on each index, both kinds of `404`, error
  statuses, a timeout on a write and on a read, a refused connection, an
  unexpected `2xx`.
- The fakes run the same scenarios as the repositories, and each fake call
  can fail.
- `WriteOutcomeUnknown` is a `DependencyUnavailable`; the dependencies
  build the repositories on the context's client; `app.repositories`
  imports nothing from FastAPI.

### Component Tests

- `WriteOutcomeUnknown` becomes the `503` problem with one `ERROR` line.
  0040 adds the route-level tests with the fakes.

### Integration Tests

- The shared scenarios on `nevis-test`; keys with `/`, `?`, `#` stored as
  exactly that `_id`; a saved client found by a `term` search straight
  after `save` (**STACK**).

### Manual Testing Steps

- None.

## Performance Considerations

- One request per call, bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`.
  `save` waits for a refresh (about 1 s, 0032); `release` costs a `GET` and
  a `DELETE`, only on the compensation path.

## Migration Notes

- None. No mapping, setting or stored data changes. From here on
  `client-emails` holds keys from `email_key`; changing the key means
  re-keying it (design 3.1).

## References

- Ticket: `meta/tickets/0039-client-and-email-repositories.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md`
- Next: `meta/tickets/0040-create-client-endpoint.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 2.0,
  2.3, 3.1, 3.2, 3.4, 4.1, 5.4, 5.6, 6.1, 6.2, 7.1–7.3, 8.7)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Notes: `meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md`
  (create and `wait_for`, `409`, encoded IDs, the timed-out create, the
  exception types); `meta/notes/unattended-run-log.md`
- PR docs: `meta/prs/0035-opensearch-request-timeout-and-retry-policy.md`,
  `meta/prs/0037-domain-errors-as-problem-details.md`,
  `meta/prs/0038-client-schemas.md`
- Code: `app/bootstrap/opensearch.py:8-14`, `app/bootstrap/context.py`,
  `app/api/dependencies.py:18-20`, `app/api/errors.py:109-119`,
  `app/services/errors.py`, `app/schemas/clients.py:75-118`,
  `app/bootstrap/indices.py:51`, `tests/fakes.py:56-62`,
  `tests/unit/test_opensearch.py`, `tests/integration/conftest.py`
- Library, in the `tools` image: opensearch-py 3.2.0
