---
date: "2026-12-08T23:59:45+00:00"
type: pr-description
skill: describe-pr
pr_number: "0037"
pr_title: "Domain Errors as Problem Details"
status: complete
---

# 0037: Domain Errors as Problem Details

**Stacked branch.**
`ticket/0037-domain-errors-as-problem-details` is based on
`base/after-0028`, not `master`, and merges into `base/after-0028`.
Tickets 0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`). Step 3 of epic 0031, after 0036.

**A tooling commit rides on this branch.** `ba3b361` ("Add lanes to
/orchestrate: two tickets at once in worktrees") changes only
`.claude/skills/orchestrate/SKILL.md`. Tooling edits go in directly with no
ticket, so it is allowed, but it merges with 0037.

## Summary

- **Five domain errors** in `app/services/errors.py`, which imports only
  from the standard library:
  - `NotFound(detail)` → `404`
  - `Conflict(detail)` → `409`
  - `DependencyUnavailable(dependency)` → `503`
  - `DependencyTimeout(dependency)` → `504`
  - `DependencyFailed(dependency)` → `502`

  The three dependency errors share `DependencyError`, which carries the
  dependency's name, an optional `reason` and optional log `fields`. A bare
  `DependencyError`, or a direct subclass, is `503`.
- **Handlers in `ERROR_HANDLERS`** build each body with `problem_response`.
  `NotFound` and `Conflict` send the constant detail the service gave. The
  dependency errors send a fixed, generic detail (`A dependency is
  unavailable`, `A dependency timed out`, `A dependency failed`) and are
  logged once, at `ERROR` as `Dependency error`, with `dependency`,
  `status`, `cause` (`Type: message`), `reason` and the fields nested as
  `context`, through redaction and with the request's `request_id`.
- **The status lives only in `app/api/errors.py`.** Services carry no HTTP
  knowledge, and a unit test fails if any module in `app/services`,
  subpackages included, pulls in `fastapi` or `starlette`.
- **Which failure becomes which error** is in design 5.4: every OpenSearch
  failure is `503` (except the reservation's `409`); Ollama's are `503`
  unreachable, `504` timed out, `502` an error.
- **Known limits, documented:** only `context` keys named in
  `LOG_REDACT_FIELDS`, or credential names, are redacted by key; any other
  key is only pattern-scrubbed. A domain error raised after the response
  has started bypasses the handlers.
- **Deviation from the plan:** a per-file `S603` ignore in `pyproject.toml`
  for `tests/unit/test_domain_errors.py`, whose no-HTTP test runs
  `sys.executable -c` with a constant script. The plan's file list didn't
  name `pyproject.toml`; the validation explains it.

## Changes

### 1. The domain errors

`app/services/errors.py` (new)

- **What:** `NotFound` and `Conflict` keep a `detail`. `DependencyError`
  keeps `dependency`, `reason` (default `None`) and `fields` (a copy of the
  mapping, default `{}`); `str()` is the dependency's name.
  `DependencyUnavailable`, `DependencyTimeout` and `DependencyFailed`
  subclass it with no body.
- **Why:** the 0028 review asked how services signal `502`/`503`/`504`
  without `HTTPException`. `reason` and `fields` (review round 1) carry what
  has no exception to chain: Ollama's `error`, a failed reply check (0041),
  a client ID (0040).
- **Effect:** 0039 (repositories), 0040 and 0043 (endpoints) and 0041 (the
  summariser) raise these. A later subclass of one of the three, such as
  0039's outcome-unknown write under `DependencyUnavailable`, keeps its
  parent's status with no new entry.

### 2. The handlers

`app/api/errors.py`

- **What:** a `Handler` alias and a module `logger`. `refusal(status)`
  returns the error's detail; `dependency_error(status, detail)` logs the
  `Dependency error` line and returns the fixed detail. The cause is
  `exc.__cause__`, else `exc.__context__`, else `null`. `fields` is logged
  as one `context` object. `dependency_unavailable` is bound once and used
  for both `DependencyUnavailable` and `DependencyError`. Six new
  `ERROR_HANDLERS` entries; the dict's type uses `Handler`.
- **Why:** one entry per class lets Starlette's MRO lookup find a
  subclass's parent handler. A fixed detail keeps hosts, emails and
  exception text out of the body (principle 6); the text goes to the log,
  through the redaction filter. Nesting `fields` under `context` (review
  round 2) stops a key such as `name` or `message` from turning the `503`
  into a `500` (`makeRecord` raises), and stops any key from replacing
  `request_id`, `event` or the line's own keys.
- **Effect:** the handlers run in `ExceptionMiddleware`, inside
  `RequestIdMiddleware`, so the response keeps `X-Request-ID` and the
  request line logs the real status after the `Dependency error` line.
  `NotFound` and `Conflict` are not logged beyond the request line. A
  domain error raised after the response has started (a streaming body, a
  background task) bypasses the handlers and is logged as `Unhandled
  error`; no planned route does that.

### 3. Lint configuration

`pyproject.toml`

- **What:** `"tests/unit/test_domain_errors.py" = ["S603"]` under
  `per-file-ignores`.
- **Why:** the no-HTTP test needs a fresh interpreter (the test process
  already has `fastapi` loaded), and `S603` flags any `subprocess` call. The
  project has no `noqa` comments and CLAUDE.md rule 1 rules them out, so a
  per-file ignore is the narrowest tool.
- **Effect:** one rule, one file. A later subprocess added to the same file
  wouldn't be flagged (review round 1, finding 19).

### 4. Tests

`tests/unit/test_domain_errors.py` (new, 8),
`tests/component/test_domain_errors.py` (new, 11)

- **What:**
  - Unit: each error keeps what it was given; the dependency errors are
    `DependencyError`s with `reason` `None` and `fields` `{}` by default,
    and keep a given `reason` and `fields`. The no-HTTP test imports every
    module of `app.services` through `walk_packages` in a subprocess,
    asserts `app.services.errors` and `app.services.health` were found and
    no `fastapi`/`starlette` module was loaded. A second test runs the same
    script on a temporary package whose `sub.leaf` imports `fastapi`, and
    expects it found.
  - Component: each of six routes (the five errors and a bare
    `DependencyError`) gives the exact problem body, `X-Request-ID`, and
    exactly one `ERROR` line for a dependency error (none for `404`/`409`),
    with the response's `request_id`; a cause holding a host and an email
    stays out of the body, and its log line holds the host and the masked
    email; a cause raised without `from`, and one raised `from` an exception
    other than the one being handled; `reason` and `fields` logged redacted
    and kept out of the body; colliding `fields` keys (`name`, `message`,
    `request_id`, `event`, `dependency`, `status`, `email`) can't replace
    the line's keys.
- **Why:** the acceptance criteria, and the review rounds' findings, each
  written first and run red.
- **Effect:** unit 502 → 510, component 102 → 113, integration 43.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** design 5.4 says how services signal errors, the mapping, the
  constant-details rule, the `Dependency error` line, `reason` and
  `context`, and which failure becomes which error. 1.3, 5.3 (the row split
  by dependency), 6.1, 6.2 and 6.5 follow. The README's Errors section has
  two rows (OpenSearch `503`; Ollama `503`/`504`/`502`) and a paragraph on
  the log line, scoped to business endpoints.
- **Why:** the ticket's documentation requirement and the review rounds.
- **Effect:** 0039, 0040, 0041 and 0043 look up the mapping and the
  `context` rule in 5.4. A client value must go in `context` under a key
  `LOG_REDACT_FIELDS` lists, or a credential name, to be redacted by key.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`;
`meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md`
records each with its exit code. Every block is pasted from its own
never-overwritten output file (`$S/out/NN-*.txt`, files 01–48).

| When | Result |
|---|---|
| Before | unit 502, component 102, integration 43; `make check` passed; no `fastapi`/`starlette` import in `app/services` |
| Phase 1 red | `make test-unit` and `make test-component` exit 2 on `ModuleNotFoundError: app.services.errors`; every other test passes; `make lint` showed `S603` (fixed with the per-file ignore) and red-state `I001`; mypy fails only on the missing module; `app/` unchanged |
| Phase 2 | `make check` 617 passed, 100%; `make test-integration` 43 passed, in full; unit 508, component 109 (the plan's 110 was an arithmetic slip) |
| Round 1 fixes | red runs (`AttributeError` on `.reason`, `TypeError` on `reason=`, `500 == 503` for the bare base), then green: `make check` 621 passed, 100%; integration 43 |
| Round 2 fixes | red run (`KeyError: 'context'`; `500` from `Attempt to overwrite 'name' in LogRecord`); a recorded `iter_modules` mutation fails the recursion test; green: `make check` 623 passed, 100%; integration 43, in full |
| Close-out | `make check`: 623 passed, 100%, exit 0 |

The validation records no separate simplify run. `.env` was neither read
nor changed.

## Review

Three rounds.

### Round 1: COMMENT, no critical, 2 major, 12 minor, 8 suggestions

`meta/reviews/prs/0037-domain-errors-as-problem-details-review-1.md`

The code was found small and correct, the no-HTTP test sound, and the
`S603` ignore correctly scoped. Fixed in `ab66db7`:

- **The README row and design 5.3's table read as if any dependency's
  timeout were `504` and any error `502`** (major): both split by
  dependency, OpenSearch `503` and Ollama `503`/`504`/`502`.
- **The validation said no `make` test run was piped, but block 05 was**
  (major): the Recording paragraph names block 05 and why its exit holds.
- **`DependencyError` had nowhere to carry a reason or context** (finding
  3): optional `reason` and `fields`, logged by the handler.
- **A bare `DependencyError` was a `500`** (finding 5): mapped to `503`.
- **5.4 left out the reservation's `409`, the outcome-unknown subclass,
  the `__context__` fallback and `null`** (findings 6, 7): added.
- **The `__cause__` branch was never tested on its own** (finding 9): a
  route raises `from` an exception other than the one being handled.
- **`iter_modules` isn't recursive** (finding 11): `walk_packages`.

Left as comments: `from None` and nested domain errors in the cause
(finding 4); free text in the cause isn't scrubbed beyond patterns (8);
refusals checked only at `ERROR` (10); the errors' package sits in
services while repositories and the summariser raise them (12); `cause`
vs `/health`'s `reason` (13); domain errors after the response starts
(14); and suggestions 15–22 (naming, the `S603` file, enforcing constant
details, subclass dispatch untested).

### Round 2: COMMENT, no critical, 1 major, 6 minor, 3 suggestions

`meta/reviews/prs/0037-domain-errors-as-problem-details-review-2.md`

Both round 1 majors were confirmed fixed. Fixed in `a25f1d9`:

- **The plan wasn't updated for round 1** (major): a "Changes After
  Review" section, and its sketches, end state and README rows corrected.
- **`**exc.fields` spread into `extra`** (findings 2, 4): a reserved key
  such as `name` turned the `503` into a `500`, and `request_id` or `event`
  could be replaced. `fields` is now nested as `context`, with a test of
  colliding keys.
- **5.4 set no rule on field names, and `reason` bypassed key redaction**
  (findings 3, 6): 5.4 and the README describe `context` and the `reason`
  rule.
- **Nothing showed the import check recursing** (finding 5): a test on a
  temporary package, and a recorded `iter_modules` mutation.
- **Block 31's trim note** (7), **the context and chained tests' body and
  mask checks** (8), **"logged once" scope** (10) and **the duplicated
  `503` handler** (11): fixed.

Left as a comment: the optional chained-cause mutation run (finding 9).

### Round 3: COMMENT, no critical or major, 4 minor, 3 suggestions

`meta/reviews/prs/0037-domain-errors-as-problem-details-review-3.md`

The `context` nesting was traced as collision-free and safe, the new tests
fail for every plausible regression, and blocks 35–46 match their raw
files. Fixed in the closing change (documentation only):

- **What `fields` protects** (finding 1): design 5.4 and the README now say
  only keys named in `LOG_REDACT_FIELDS`, or credential names, are
  redacted by key; any other key is only pattern-scrubbed.
- **Block 37's trim note** (finding 2) and **"edited before the run"**
  under block 46 (finding 4): corrected.
- **Two plan leftovers** (finding 3): the qualified module names and the
  six parametrised names, `base` included.

Left as comments:

- **No credential-named key in `COLLIDING`** (finding 5) and the
  `"name": "Jane Doe"` value logged in clear there (finding 1's optional
  part): test changes, out of scope for a documentation-only close;
  `tests/unit/test_redaction.py` covers credentials in a nested mapping.
- **The tooling commit and the `S603` ignore** (finding 6): named in this
  document.
- **The chained-cause mutation run** (finding 7): not done; the test reads
  correctly.

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `5920edf` | Add approved plan for ticket 0037 |
| `adb9bea` | Map domain errors to problem details (ticket 0037) |
| `69c77ff` | Document domain errors, tick 0037 plan |
| `c1a45aa` | Add round 1 review of ticket 0037 |
| `ab66db7` | Address round 1 review of ticket 0037 |
| `ba3b361` | Add lanes to /orchestrate: two tickets at once in worktrees (tooling, not 0037) |
| `b9f4bfb` | Add round 2 review of ticket 0037 |
| `a25f1d9` | Address round 2 review of ticket 0037 |
| `55a9d62` | Add round 3 review of ticket 0037 |

The closing commit adds this document and the run log entry, makes the
round 3 documentation fixes, records `make check` in the validation, and
closes the ticket and the plan.
