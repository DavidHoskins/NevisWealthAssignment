---
date: "2026-12-06T00:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0014"
pr_title: "Settings and Configuration Validation"
status: complete
---

# 0014: Settings and Configuration Validation

## Summary

The first production code of step 1. `app/config.py` adds a
pydantic-settings `Settings` class with the eight variables the startup
check will read (0015, 0016, 0020): `OPENSEARCH_URL`,
`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`, `EMBEDDING_MODEL_NAME`,
`EMBEDDING_MODEL_VERSION`, `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`,
`OLLAMA_URL`, `SUMMARY_MODEL` and `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`. Each
has its design 6.7 default. URLs must be `http://` or `https://` with a host,
timeouts positive and finite, and names not blank.

An invalid value stops startup (ADR-0008). The api now runs
`uvicorn app.asgi:app`. The new `app/asgi.py` builds `Settings()` from the
environment when uvicorn imports it, so a bad value raises a
`ValidationError` before the api serves anything. The container exits 1 and
`make logs` names the variable (in lower case). `create_app(settings)` takes
its settings as an argument, so tests pass their own and importing
`app.main` reads nothing from the environment.

`.env.example` lists each variable with its default, the integration
fixtures read their URLs from `Settings`, and the README has a new
Configuration section.

## Changes

### 1. Settings

`app/config.py` (new)

- **What:** `Settings(BaseSettings)` with the eight fields, named as the
  variables in lower case, and three `Annotated` types:
  - `HttpUrlText`: a `str` checked by `_require_http_url`, which uses
    `urlsplit` and requires scheme `http` or `https` and a host.
  - `Timeout`: `float` with `Field(gt=0, allow_inf_nan=False)`.
  - `Name`: `str` with `StringConstraints(strip_whitespace=True,
    min_length=1)`.

  No `env_file`, prefix or case setting: the pydantic-settings defaults
  (environment only, no prefix, case-insensitive) are what the design needs.
- **Why:**
  - The URLs stay `str` because pydantic's `HttpUrl` adds a trailing slash.
    The value would then differ from the 6.7 default, and `f"{url}/path"`
    joins would get `//`.
  - `Timeout` replaced `PositiveFloat` in round 1, because `inf` passed and
    would make the 0015/0016/0020 startup waits never end.
  - Lower-case fields keep keyword construction (`Settings(opensearch_url=...)`)
    and the mypy plugin working. The cost is that errors name the field in
    lower case (`opensearch_startup_timeout_seconds`), which the README says.
- **Effect:** the one place runtime settings are declared and validated.
  0015's lifespan reads them, and each later ticket that reads a variable
  (`API_KEYS`, logging, search, summary, deployment) adds its field here.
  `BaseSettings` ignores variables it doesn't declare, so `API_KEYS` in
  `.env` is harmless until then.

### 2. The app factory

`app/main.py`

- **What:** `create_app(settings: Settings) -> FastAPI` keeps the settings on
  `app.state.settings`. The module-level `app` is gone.
- **Why:** `settings` is required, so nothing reads the environment by
  accident, and tests pass their own (ticket requirement). The module-level
  `app` moved out in round 1 (major 1): building `Settings()` at import made
  every test that imported `create_app` depend on the `tools` container's
  environment. Once the auth ticket makes `API_KEYS` required, that would
  break test collection.
- **Effect:** 0015's lifespan reads `app.state.settings`. Importing
  `app.main` has no side effects, and a test checks that.

### 3. The uvicorn entrypoint

`app/asgi.py` (new) and `Dockerfile`

- **What:** `app/asgi.py` is three lines: `app = create_app(Settings())`.
  The Dockerfile `CMD` serves `app.asgi:app` instead of `app.main:app`.
- **Why:** the composition root is the only code that reads the
  environment, and it's only imported by uvicorn and by the tests that load
  it on purpose. Fail-fast startup is the same: the `ValidationError` is
  raised while uvicorn imports the module, so uvicorn exits non-zero.
- **Effect:** the api container runs `uvicorn app.asgi:app`. The validation
  record shows this from `/proc/1/cmdline`. Design 6.1 lists the file (see 8).

### 4. `.env.example`

- **What:** the eight variables with their defaults, in 6.7 order, after the
  existing `API_KEYS` line.
- **Why:** the design and 0007 say `.env.example` lists the variables
  something reads, and now `Settings` reads these.
- **Effect:** `make env` copies them into a new `.env`. Its `sed` replaces
  only the `API_KEYS` line, so the Makefile is unchanged. An existing `.env`
  is never overwritten and keeps working, since every variable has a
  default. A test keeps `.env.example` and `Settings` in step (see 5).

### 5. Tests

**Unit: `tests/unit/test_config.py` (new).** 30 tests, all run with
`empty_environment`:

- `test_defaults_follow_the_design`: `DEFAULTS` is copied from 6.7, not from
  the code, so the code is checked against the design.
- `test_values_come_from_the_environment`: an `https://` URL, a fractional
  timeout and another summary model.
- `test_whitespace_around_a_name_is_removed`.
- Rejection tests through `assert_rejected`, which requires exactly one
  error, located at the variable's lower-case name:
  - each URL with `ftp://...`, `opensearch:9200`, `http://` and `""`
  - each timeout with `0`, `-1`, `inf` and `nan`
  - each name with `""` and `"   "`
- `test_env_example_lists_every_setting_with_its_default`: `.env.example`
  and `Settings` list the same variables (apart from `API_KEYS`), and the
  listed values load as the defaults.

**Unit: `tests/unit/test_main.py`.**

- `create_app` returns a new app each call, and keeps the settings it's
  given.
- `test_importing_the_module_does_not_read_the_environment`: with
  `OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0` set, a fresh import of `app.main`
  succeeds and has no `app`. It fails if `app = create_app(Settings())` is
  put back in `app.main`.

**Unit: `tests/unit/test_asgi.py` (new).**

- `test_module_builds_the_app_from_the_environment`: a URL set in the
  environment reaches `app.state.settings`.
- `test_module_stops_on_an_invalid_value`: importing `app.asgi` with a zero
  timeout raises `ValidationError`. This makes the fail-fast entrypoint an
  automated test, not only a recorded container run.
- Both import `app.asgi` inside the test, through `import_fresh`. Nothing
  imports it at collection time, so collection doesn't depend on the
  environment (round 2, major 1).

**Shared fixtures: `tests/conftest.py`.**

- `empty_environment` removes every variable in `Settings.model_fields`
  (upper case) with `monkeypatch.delenv`. It's built from the class, so it
  can't fall behind it. `docker-compose.test.yml` sets the two URLs in
  `tools`, and this fixture keeps them out of the unit tests.
- `settings` depends on `empty_environment` and returns `Settings()`. Tests
  that don't care about values build `Settings` in this one place, so a
  later required field means one change.
- `import_fresh(name)` imports a module again and puts things back when the
  test ends. It removes the module from its package and from
  `sys.modules`, then calls `importlib.import_module`. It does this with
  `monkeypatch.setattr(package, module, None, raising=False)` and
  `monkeypatch.setitem(sys.modules, name, None)` followed by
  `del sys.modules[name]`, rather than `delattr`/`delitem`:
  - monkeypatch records the value before `setattr`/`setitem`, *including
    that there was none*. On teardown it restores the old value, or removes
    the key or attribute if there wasn't one. So after the test, an
    `app.main` that was loaded before is put back, and an `app.asgi` that
    wasn't loaded before is removed again.
  - `monkeypatch.delitem(sys.modules, name, raising=False)` records nothing
    when the key is missing. A freshly imported `app.asgi` would then stay
    in `sys.modules` for the rest of the session, and every test would still
    pass. Round 3's suggestion asks for this reason to be on record; this is
    where it is.
  - The `del` that follows makes the import load the module from scratch,
    and the teardown still holds the recorded state. This works whether the
    import succeeds or raises.

**Component: `tests/component/conftest.py`.** The `client` fixture builds the
app with `create_app(settings)` from the shared fixture.

- **Effect:** 35 unit and 3 component tests (38 in `make check`), with 100%
  coverage. 0015 can reuse `settings`, `empty_environment` and
  `import_fresh`.

### 6. Integration fixtures

`tests/integration/conftest.py`

- **What:** `opensearch_url` and `ollama_url` return
  `Settings().opensearch_url` and `Settings().ollama_url` instead of reading
  `os.environ`.
- **Why:** the ticket's technical note. The integration tests read the same
  validated values as the app.
- **Effect:** `test_stack.py` is unchanged. If `docker-compose.test.yml`
  stopped setting a URL, the fixture would fall back to the default (the
  same host), not raise `KeyError`. That was accepted (round 1, suggestion
  10).

### 7. README

- **What:** a "Configuration" section between "Running the stack" and
  "Agent workflow". Settings are environment variables validated at startup
  (`app/config.py`), listed with their defaults in `.env.example`, changed
  in `.env` followed by `make up`. An invalid value stops the api, and
  `make logs` names the variable in lower case.
- **Why:** the user-facing side of the ticket. Round 1 (suggestion 9) added
  the lower-case note.
- **Effect:** none on code.

### 8. Design

`meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **6.7:** "Defaults are set in `docker-compose.yml` / `.env.example`"
    becomes "Defaults are set in `app/config.py` and listed in
    `.env.example`". The user approved this at the plan gate (CLAUDE.md
    rule 7).
  - **6.1:** the layout lists `app/asgi.py` ("`app = create_app(Settings())`,
    run by uvicorn"), added with the round 1 fix.
- **Why:** after this ticket `docker-compose.yml` sets no defaults, and the
  layout has a new file.
- **Effect:** the design matches the code.

### 9. Plan, validation and reviews

- **Plan** `meta/plans/2026-12-06-0014-settings-and-configuration-validation.md`:
  a "Changes After Review" note at the top (round 2, minor 2) lists the three
  design changes from the reviews. This commit sets it to `complete` and
  ticks its walkthrough item.
- **Validation** `meta/validations/2026-12-06-0014-settings-and-configuration-validation.md`:
  every command and its output (see "Tests and validation").
- **Reviews:** the three files under `meta/reviews/prs/`.
- **Ticket** 0014: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make`, recorded in the validation
file with their exit codes.

**Red run (Phase 1).** With the tests in place and no `app/config.py`,
`make test-unit` and `make test-component` stopped at collection with
`ModuleNotFoundError: No module named 'app.config'` in
`tests/unit/test_config.py`, `tests/unit/test_main.py` and
`tests/component/conftest.py` (exit 2). `make lint` failed only on `I001`
import order, because ruff couldn't see that the missing `app.config` is
first-party. It passed once the module existed.

**Green runs.**

| When | Unit | Component | `make check` | `make test-integration` |
|---|---|---|---|---|
| Phase 2 | 27 passed | 3 passed | 30 passed, 100% | 2 passed |
| Round 1 fixes | 34 passed | 3 passed | 37 passed, 100% | 2 passed |
| Round 2 fixes | 35 passed | | 38 passed, 100% | |
| This walkthrough | | | 38 passed, 100%, exit 0 | 2 passed, exit 0 |

Lint and strict mypy passed in every `make check` (17 source files at the
end).

**Each round's fixes were tested first:**

- **Round 1:** `make test-unit` failed on collection with `ImportError:
  cannot import name 'asgi' from 'app'`. Run past the collection error, the
  three `inf` cases and the `app.main` import test also failed (4 failed,
  1 error). The `nan` cases already passed, since `gt=0` rejects NaN; they
  stay as a guard.
- **Round 2:** the asgi test was first written against the default URL and
  failed with `'https://search.example:9200' == 'http://opensearch:9200'`,
  showing the environment value reaches the app.

**Container check, before and after (AC3).** A throwaway Compose override in
WSL's `/tmp` set `OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0` for `api`, started
with `--build --no-deps`:

- **Before:** `api running 0`, and the log shows `Uvicorn running`. The value
  was ignored.
- **After (Phase 2, and again after round 1's entrypoint change):**
  `api exited 1`, and `make logs` shows `1 validation error for Settings`,
  `opensearch_startup_timeout_seconds`, `Input should be greater than 0`.
- **Positive control:** `make up` exits 0, `api` is running again with its
  log ending at `Uvicorn running`. After round 1, `/proc/1/cmdline` shows
  `uvicorn app.asgi:app`.

**`make env` check (AC4).** With the user's `.env` copied aside and restored
byte for byte (`cmp`), `make env` created `.env` with one 64-hex `API_KEYS`
and the rest equal to `.env.example`: 1 line before, 9 lines after. The
second run printed `Nothing to be done for 'env'`.

**Collection doesn't depend on the environment.** `TOOLS` is overridden on
the `make` command line to pass an invalid value into `tools`:
`make test-unit TOOLS='docker compose run --rm -e OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0 tools'`.

- **Before the round 2 fix:** `Interrupted: 1 error during collection`,
  a `ValidationError` from `tests/unit/test_asgi.py` (exit 2).
- **After:** 35 passed (exit 0). Re-run for this walkthrough: 35 passed,
  exit 0.

A throwaway script, deleted afterwards, also ran the two test files and
checked that `app.main` was the original module afterwards and that
`app.asgi` was gone from `sys.modules`.

## Review

Three rounds, over the correctness, test-coverage, code-quality,
architecture, standards and documentation lenses (round 2 had no separate
standards lens). The simplify pass after round 1 moved `empty_environment`
from `test_config.py` to `tests/conftest.py` and built it from
`Settings.model_fields` (`961f3a0`).

### Round 1: COMMENT, 1 major, 6 minor, 5 suggestions

`meta/reviews/prs/0014-settings-and-configuration-validation-review-1.md`

Fixed (`1680d5b`):

- **Major 1:** `app.main` built `Settings()` on import, so every test
  importing `create_app` depended on the `tools` environment. The uvicorn
  `app` moved to `app/asgi.py` (Dockerfile `CMD`, design 6.1), and tests
  build `Settings` through the shared `settings` fixture.
- **Minor 3:** timeouts accepted `inf`. Now `Timeout`, positive and finite,
  with `inf` and `nan` cases in the tests.
- **Suggestion 9:** the README says the error names the variable in lower
  case.

**Deviation:** in round 1's red run, the collection error hid the other
failures. So one run used
`docker compose run --rm tools pytest -m 'unit or component' --continue-on-collection-errors`
directly rather than a `make` target. It still ran in Docker in WSL Ubuntu.
The `make test-unit` and `make test-component` red runs were recorded as
well.

Left as comments:

- **2. URL validator accepts a trailing slash, whitespace, a bad port or a
  query.** 0015 is the first code to join paths onto the URLs, so the
  tightening it needs belongs there, with its own tests.
- **4. Settings are on untyped `app.state`.** 0015 is the first reader. The
  review itself says a typed accessor or a lifespan closure can wait for it.
- **5. Fail-at-import had no automated test.** No longer open: round 2's
  `test_module_stops_on_an_invalid_value` covers it.
- **6. The `.env.example` parity test assumes every setting has a default.**
  It's true for all eight. The auth ticket (required `API_KEYS`) and the
  deployment variables decide how required and unset settings appear.
- **7. A `.env` from `make env` pins every default.** Listing each variable
  with its default is a ticket requirement. Whether to comment the lines out
  is decided with 6.
- **8. Rename `Name` to `NonBlankText`.** Style only. The alias is local to
  `app/config.py`.
- **10. Integration fixtures fall back to the defaults.** Accepted: the
  defaults are the stack's hostnames, and `docker-compose.test.yml` still
  sets both.
- **11. The `.env.example` parser breaks on comments or blank lines.** The
  file has neither. Revisit with 6.
- **12. Integration fixtures build the full `Settings`.** The auth ticket
  makes `API_KEYS` required, and has to give `tools` a value or narrow these
  fixtures then.

### Round 2: COMMENT, 1 major, 1 minor, 1 suggestion

`meta/reviews/prs/0014-settings-and-configuration-validation-review-2.md`

All three were fixed (`8fefcb6`):

- **Major 1:** `tests/unit/test_asgi.py` imported `app.asgi` at module
  level, so collection built `Settings()` from the environment again. It now
  imports inside each test through `import_fresh`, and gained the
  invalid-value test.
- **Minor 2:** the plan still described the design from before round 1. A
  "Changes After Review" note was added; the approved plan wasn't rewritten.
- **Suggestion 3:** the `app.main` import test had no assertion and left a
  new `app.main` behind. It now asserts `not hasattr(..., "app")`, and
  `import_fresh` restores the original module.

### Round 3: COMMENT, no critical, major or minor, 1 suggestion

`meta/reviews/prs/0014-settings-and-configuration-validation-review-3.md`

All round 2 fixes were confirmed. The reviewer's own run with an invalid
value in `tools` passed all 38 tests.

- **Suggestion 1: `import_fresh`'s `setitem`-then-`del` idiom could be
  "simplified" into `delitem` without any test noticing.** The reason is
  recorded in Changes 5 above (no code comments, rule 1). The optional test
  that `app.asgi` is gone from `sys.modules` after teardown wasn't added. The
  throwaway check in the validation record showed it once, and the
  suggestion was a record, not a code change.

## Commits on the branch

| Commit | Message |
|---|---|
| `88b1909` | Add plan for ticket 0014: settings and configuration validation |
| `a833165` | Add failing tests for settings and configuration validation (ticket 0014) |
| `22b26cd` | Add Settings with configuration validation (ticket 0014) |
| `1680d5b` | Address round 1 review of ticket 0014 |
| `961f3a0` | Share the environment-clearing test fixture (ticket 0014) |
| `8fefcb6` | Address round 2 review of ticket 0014 |

This walkthrough's commit adds this document and the round 3 review, and
closes the ticket and the plan.
