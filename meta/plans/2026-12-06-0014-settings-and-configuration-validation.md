---
date: "2026-12-06T21:00:00+00:00"
type: plan
skill: create-plan
ticket: "0014"
status: complete
---

# 0014: Settings and Configuration Validation Implementation Plan

## Changes After Review

The reviews changed the design below in three places. The "Review Round 1
Fixes" and "Review Round 2 Fixes" sections of
`meta/validations/2026-12-06-0014-settings-and-configuration-validation.md`
record them:

- The module-level `app` moved from `app/main.py` to `app/asgi.py`, and the
  Dockerfile `CMD` serves `app.asgi:app`. `app.main` no longer reads the
  environment on import.
- Timeouts use a `Timeout` type that must be positive and finite, not
  `PositiveFloat`.
- Tests share the `empty_environment`, `settings` and `import_fresh`
  fixtures in `tests/conftest.py`. `tests/unit/test_asgi.py` imports
  `app.asgi` inside its tests, after the environment is set.

## Overview

Add `app/config.py` with a pydantic-settings `Settings` class for the eight
variables the startup check will read (0015, 0016, 0020), with the 6.7
defaults and validation: URLs must be `http://` or `https://`, timeouts
positive, names not blank. `create_app()` takes a `Settings` and keeps it on
`app.state`; the module-level `app` loads it from the environment, so an
invalid value stops the api when uvicorn imports it. `.env.example` lists
each variable with its default, and the integration fixtures read their URLs
from `Settings`.

This is the first production-code ticket of step 1. Under CLAUDE.md rule 3
(as amended for `/orchestrate`):

- **Phase 1 is tested first:** the agent writes the failing tests and runs
  them through `make` before any production code, keeping the output.
- **Phase 2** is the code, until `make check` and `make test-integration`
  pass.
- **Phase 3 is checked by commands:** the api container stopping on an
  invalid value, and `make env`, run before and after the change.

Every command and its output goes in
`meta/validations/2026-12-06-0014-settings-and-configuration-validation.md`.

## Current State Analysis

- `app/main.py` is `create_app() -> FastAPI` returning a bare `FastAPI()`,
  and `app = create_app()`. The app reads no settings.
- `pydantic-settings~=2.16.3` and `pydantic~=2.14.4` are already runtime
  dependencies (`pyproject.toml`), so no lock change is needed.
- `tests/unit/test_main.py` and `tests/component/conftest.py` call
  `create_app()` with no arguments; both change with the new signature.
- `tests/integration/conftest.py` reads `OPENSEARCH_URL` and `OLLAMA_URL`
  from `os.environ` (0008). `docker-compose.test.yml` sets both for `tools`.
- `.env.example` has only `API_KEYS=replace-with-a-random-key` (0007).
  `make env` copies it to `.env`, replacing the `API_KEYS` line with a
  random key, and never overwrites `.env`.
- `api` loads `.env` through `env_file` (`required: false`) and runs
  `uvicorn app.main:app`. It has no `environment:` block.
- Checked in WSL Ubuntu on 2026-12-06: the dev stack is up (`nevis-api-1`
  running, `opensearch` and `ollama` healthy), and `.env` exists (74 bytes:
  the `API_KEYS` line from `make env`).
- **The design's 6.7 table agrees with the ticket's variable list**: the
  same eight variables, with `OPENSEARCH_URL=http://opensearch:9200`,
  `OPENSEARCH_STARTUP_TIMEOUT_SECONDS=120`,
  `EMBEDDING_MODEL_NAME=huggingface/sentence-transformers/all-MiniLM-L6-v2`,
  `EMBEDDING_MODEL_VERSION=1.0.2`,
  `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS=300`,
  `OLLAMA_URL=http://ollama:11434`, `SUMMARY_MODEL=qwen2.5:1.5b`,
  `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS=900`. 0022 chose no fix, so MiniLM
  `1.0.2` stands. `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.35) is a search
  variable and isn't part of this ticket.

### Key Discoveries:

- **Errors name the field in lower case.** Checked in the `tools`
  container: `Settings` with a field `timeout_seconds` and
  `TIMEOUT_SECONDS=0` in the environment fails with
  `timeout_seconds / Input should be greater than 0 [type=greater_than,
  input_value='0', input_type=str]`. pydantic-settings matches environment
  names case-insensitively, so `opensearch_url` is the `OPENSEARCH_URL`
  variable. An upper-case alias generator makes the error say
  `TIMEOUT_SECONDS`, but then later tickets can't build `Settings` with
  field names in tests, and the mypy plugin can't check those calls. Decided:
  plain lower-case fields; the tests assert the error's location is the
  variable's name in lower case.
- **A blank name is caught by `StringConstraints(strip_whitespace=True,
  min_length=1)`:** `"   "` fails with `String should have at least 1
  character` (checked in the same run). Surrounding whitespace is removed
  from valid names.
- **pydantic's `HttpUrl` adds a trailing slash** (`http://opensearch:9200/`),
  so the value wouldn't equal the 6.7 default, and paths joined onto it
  (`f"{url}/_cluster/health"`, as in the integration tests) would get `//`.
  Decided: keep the URL a `str`, checked by a small validator (scheme `http`
  or `https`, and a host).
- **The validators were tried while planning,** in a scratch script in the
  `tools` container (not in the repo): `ftp://opensearch:9200`,
  `opensearch:9200`, `http://` and `""` each fail at `('opensearch_url',)`
  with `Value error, must be an http:// or https:// URL`; `0` and `-1` fail
  with `Input should be greater than 0`; `""` and `" "` fail with `String
  should have at least 1 character`; `2.5` loads as `2.5`, `" q "` as `"q"`,
  and the defaults dump with `120.0` for the timeout.
- **`BaseSettings` validates defaults** (`validate_default=True` is its
  default), and ignores environment variables it doesn't declare, so
  `API_KEYS` in `.env` is harmless.
- **An invalid value stops uvicorn before it serves.** `app = create_app(
  Settings())` runs when uvicorn imports `app.main`. A `ValidationError`
  there is printed to stderr (the container log) and uvicorn exits non-zero;
  Phase 3 proves this on the real container.
- **The user's `.env` doesn't need the new variables:** every one has a
  default (ticket assumption). `make env` only creates `.env` when it is
  missing, so an existing `.env` keeps its single line.

## Desired End State

```
app/config.py                   new: Settings with the eight variables
app/main.py                     create_app(settings); app = create_app(Settings())
tests/unit/test_config.py       new: defaults, environment, validation, .env.example
tests/unit/test_main.py         create_app(settings); settings kept on app.state
tests/component/conftest.py     create_app(Settings())
tests/integration/conftest.py   URLs from Settings instead of os.environ
.env.example                    + the eight variables with their defaults
README.md                       + a "Configuration" section
meta/research/...architecture.md  6.7: where the defaults are set (approved fix)
```

- `Settings()` with no environment has the 6.7 defaults.
- A non-http(s) URL, a zero or negative timeout, or a blank name fails with
  an error whose location is the variable's name.
- With `OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0` in the `api` container's
  environment, the container exits non-zero and `make logs` shows the
  validation error naming `opensearch_startup_timeout_seconds`.
- `.env.example` lists each variable with its default; `make env` still
  creates `.env` from it with a random key.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- No `API_KEYS`, logging (`LOG_*`), search (`SEARCH_*`, including
  `SEARCH_DOCUMENT_MIN_SIMILARITY`) or summary request (`SUMMARY_NUM_CTX`,
  etc.) variables: the tickets that read them add them (ticket technical
  notes).
- No deployment variables (`OPENSEARCH_USERNAME`/`PASSWORD`/`CA_CERT`) and
  no `https://` rule (8.5).
- No lifespan hook, clients or startup check: 0015 reads `Settings` from
  `app.state`.
- No `.env` file reading in `Settings` (`env_file`): Compose passes `.env`
  to `api` as environment variables, and the tests stay independent of the
  developer's `.env` (the repo is mounted into `tools`).
- No changes to `docker-compose.yml`, and the `tools` environment in
  `docker-compose.test.yml` stays as it is (now equal to the defaults, but
  explicit).
- No change to the user's existing `.env`.
- No JSON logging of the startup error: uvicorn's traceback is the error
  until the logging ticket (epic, out of scope).

## Implementation Approach

Tests first: the unit tests describe `Settings` and the new `create_app()`
signature, and fail because `app.config` doesn't exist. Then the code, then
the container and `make env` checks by command. The agent runs everything in
WSL Ubuntu from `/mnt/f/Nevis - Backend Home Assignment` through a script
file (`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`), with
`set -o pipefail`, and records each command, its output and `(exit N)`.

**Plan commit** (on `ticket/0014-settings-and-configuration-validation`,
before any implementation): this plan only.

## Phase 1: Failing Tests (tested first)

### Overview

The unit tests for `Settings` and `create_app(settings)`, and the fixture
changes the new signature needs. Then the "before" state for Phase 3.

### Changes Required:

#### 1. Settings tests

**File**: `tests/unit/test_config.py` (new)

```python
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Settings

ENV_EXAMPLE = Path(__file__).parents[2] / ".env.example"

DEFAULTS = {
    "opensearch_url": "http://opensearch:9200",
    "opensearch_startup_timeout_seconds": 120,
    "embedding_model_name": "huggingface/sentence-transformers/all-MiniLM-L6-v2",
    "embedding_model_version": "1.0.2",
    "embedding_model_deploy_timeout_seconds": 300,
    "ollama_url": "http://ollama:11434",
    "summary_model": "qwen2.5:1.5b",
    "summary_model_pull_timeout_seconds": 900,
}


@pytest.fixture(autouse=True)
def empty_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in DEFAULTS:
        monkeypatch.delenv(name.upper(), raising=False)


def assert_rejected(variable: str) -> None:
    with pytest.raises(ValidationError) as caught:
        Settings()
    assert [error["loc"] for error in caught.value.errors()] == [(variable.lower(),)]


def test_defaults_follow_the_design() -> None:
    assert Settings().model_dump() == DEFAULTS


def test_values_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENSEARCH_URL", "https://search.example:9200")
    monkeypatch.setenv("OPENSEARCH_STARTUP_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("SUMMARY_MODEL", "llama3.2:1b")

    settings = Settings()

    assert settings.opensearch_url == "https://search.example:9200"
    assert settings.opensearch_startup_timeout_seconds == 2.5
    assert settings.summary_model == "llama3.2:1b"


def test_whitespace_around_a_name_is_removed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUMMARY_MODEL", " qwen2.5:1.5b ")

    assert Settings().summary_model == "qwen2.5:1.5b"


@pytest.mark.parametrize("variable", ["OPENSEARCH_URL", "OLLAMA_URL"])
@pytest.mark.parametrize("value", ["ftp://opensearch:9200", "opensearch:9200", "http://", ""])
def test_rejects_a_url_that_is_not_http_or_https(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize(
    "variable",
    [
        "OPENSEARCH_STARTUP_TIMEOUT_SECONDS",
        "EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS",
        "SUMMARY_MODEL_PULL_TIMEOUT_SECONDS",
    ],
)
@pytest.mark.parametrize("value", ["0", "-1"])
def test_rejects_a_timeout_that_is_not_positive(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize(
    "variable", ["EMBEDDING_MODEL_NAME", "EMBEDDING_MODEL_VERSION", "SUMMARY_MODEL"]
)
@pytest.mark.parametrize("value", ["", "   "])
def test_rejects_a_blank_name(monkeypatch: pytest.MonkeyPatch, variable: str, value: str) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


def test_env_example_lists_every_setting_with_its_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lines = ENV_EXAMPLE.read_text().splitlines()
    variables = {name: value for name, _, value in (line.partition("=") for line in lines)}
    del variables["API_KEYS"]

    assert {name.lower() for name in variables} == set(Settings.model_fields)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    assert Settings().model_dump() == DEFAULTS
```

Notes:

- **`empty_environment`** removes the eight variables, so a test sees only
  what it sets, wherever it runs (`docker-compose.test.yml` sets the two
  URLs in `tools`).
- **`assert_rejected`** checks that the one error is located at the
  variable's field name, which is how the error names the variable
  (Key Discoveries).
- **`DEFAULTS` is copied from 6.7**, not from the code, so the test checks
  the code against the design. `120 == 120.0`, so the timeouts compare
  equal as floats.
- **The `.env.example` test** checks both directions: every setting is
  listed and nothing else is (apart from `API_KEYS`, which the auth ticket
  adds to `Settings`), and the listed values load as the defaults. A
  variable added to `Settings` without `.env.example` fails it.
- The exact formatting is left to `ruff format`.

#### 2. `create_app` tests

**File**: `tests/unit/test_main.py`

```python
from fastapi import FastAPI

from app import main
from app.config import Settings


def test_create_app_returns_a_new_app_each_call() -> None:
    settings = Settings()

    assert main.create_app(settings) is not main.create_app(settings)


def test_create_app_keeps_the_settings_it_is_given() -> None:
    settings = Settings()

    assert main.create_app(settings).state.settings is settings


def test_module_exposes_an_app_for_uvicorn() -> None:
    assert isinstance(main.app, FastAPI)
    assert isinstance(main.app.state.settings, Settings)
```

#### 3. Component fixture

**File**: `tests/component/conftest.py`: `create_app()` becomes
`create_app(Settings())`, with `from app.config import Settings`.

### Tests → acceptance criteria

| Test | Covers |
|---|---|
| `test_defaults_follow_the_design` | AC1: no environment → the 6.7 defaults |
| `test_rejects_a_url_that_is_not_http_or_https` (8 cases) | AC2: non-http(s) URL fails, naming the variable |
| `test_rejects_a_timeout_that_is_not_positive` (6 cases) | AC2: zero or negative timeout fails, naming the variable |
| `test_rejects_a_blank_name` (6 cases) | AC2: blank model name fails, naming the variable |
| `test_values_come_from_the_environment` | Requirement: settings are environment variables; `https://` accepted (needed for 8.5) |
| `test_whitespace_around_a_name_is_removed` | Requirement: names not blank (the normalisation that goes with it) |
| `test_env_example_lists_every_setting_with_its_default` | AC4: `.env.example` lists each variable with its default |
| `test_create_app_keeps_the_settings_it_is_given` | Requirement: `create_app()` accepts `Settings` |
| `test_module_exposes_an_app_for_uvicorn` | Requirement: the module-level `app` loads `Settings` from the environment |
| `test_create_app_returns_a_new_app_each_call` (updated) | Existing behaviour, new signature |
| Phase 3 command check | AC3: invalid value in the `api` container → non-zero exit, error in `make logs` |
| Phase 3 command check | AC4: `make env` still works |
| `make check` | AC5 |

### Commands (agent runs, records)

```bash
make test-unit; echo "exit $?"
make test-component; echo "exit $?"
```

### Success Criteria:

#### Automated Verification:

- [x] `make test-unit` fails: `ModuleNotFoundError: No module named
      'app.config'` for `tests/unit/test_config.py` and
      `tests/unit/test_main.py` (and the component conftest, which pytest
      also loads), make exits non-zero. The exact output is recorded.
- [x] `make test-component` fails with the same `ModuleNotFoundError` from
      `tests/component/conftest.py`, make exits non-zero.
- [x] `make lint` passes on the new tests (`ruff format` applied if needed).
      Failed in Phase 1 with `I001` only because `app.config` was missing;
      passed once it existed (Phase 2 run).

#### Before state for Phase 3 (agent runs, records)

The Phase 3 commands are run once now, before any production code, so the
validation file shows the api ignoring the invalid value and `make env`'s
current behaviour (see Phase 3 for the commands).

---

## Phase 2: Settings and `create_app` (implementation)

### Overview

The code that makes the Phase 1 tests pass, `.env.example`, the integration
fixtures and the README.

### Changes Required:

#### 1. Settings

**File**: `app/config.py` (new)

```python
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import AfterValidator, PositiveFloat, StringConstraints
from pydantic_settings import BaseSettings


def _require_http_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("must be an http:// or https:// URL")
    return value


HttpUrlText = Annotated[str, AfterValidator(_require_http_url)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Settings(BaseSettings):
    opensearch_url: HttpUrlText = "http://opensearch:9200"
    opensearch_startup_timeout_seconds: PositiveFloat = 120
    embedding_model_name: Name = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_version: Name = "1.0.2"
    embedding_model_deploy_timeout_seconds: PositiveFloat = 300
    ollama_url: HttpUrlText = "http://ollama:11434"
    summary_model: Name = "qwen2.5:1.5b"
    summary_model_pull_timeout_seconds: PositiveFloat = 900
```

Notes (for the walkthrough; the file has no comments, rule 1):

- **Timeouts are `PositiveFloat`**, so 0015's unit tests can use a timeout
  below a second. The environment value `"120"` loads as `120.0`.
- **`urlsplit`** reads `opensearch:9200` as scheme `opensearch`, and `""`
  as no scheme, so the scheme check rejects both. `http://` has no host and
  is rejected.
- No `env_file`, `env_prefix` or `case_sensitive` settings: the defaults
  (environment only, no prefix, case-insensitive) are what the design
  needs.

#### 2. The app factory

**File**: `app/main.py`

```python
from fastapi import FastAPI

from app.config import Settings


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI()
    app.state.settings = settings
    return app


app = create_app(Settings())
```

- **`settings` is required,** so nothing reads the environment by accident;
  only the module-level `app` does. Tests pass their own (ticket
  requirement).
- **`app.state.settings`** is where 0015's lifespan hook reads the URLs and
  timeouts.

#### 3. `.env.example`

**File**: `.env.example`

```
API_KEYS=replace-with-a-random-key
OPENSEARCH_URL=http://opensearch:9200
OPENSEARCH_STARTUP_TIMEOUT_SECONDS=120
EMBEDDING_MODEL_NAME=huggingface/sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_MODEL_VERSION=1.0.2
EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS=300
OLLAMA_URL=http://ollama:11434
SUMMARY_MODEL=qwen2.5:1.5b
SUMMARY_MODEL_PULL_TIMEOUT_SECONDS=900
```

In the order of 6.7, with `API_KEYS` first as now. `make env`'s `sed` only
replaces the `API_KEYS` line, so it needs no change.

#### 4. Integration fixtures

**File**: `tests/integration/conftest.py`

```python
import pytest

from app.config import Settings


@pytest.fixture
def opensearch_url() -> str:
    return Settings().opensearch_url


@pytest.fixture
def ollama_url() -> str:
    return Settings().ollama_url
```

The tests read the same validated settings as the app (ticket technical
note). `test_stack.py` is unchanged.

#### 5. README

**File**: `README.md`, a new section between "Running the stack" and
"Agent workflow":

```markdown
## Configuration

The api is configured with environment variables, validated at startup
(`app/config.py`). `.env.example` lists each one with its default. To change
one, set it in `.env` and run `make up`. An invalid value stops the api;
`make logs` shows which variable is wrong.
```

### Success Criteria:

#### Automated Verification:

- [x] `make test-unit` passes (the new and updated tests).
- [x] `make test-component` passes (3 tests, unchanged).
- [x] `make check` passes: lint, strict mypy, unit and component tests,
      coverage at least 90% (`app/config.py` fully covered).
- [x] `make test-integration` passes (2 tests), with the fixtures reading
      `Settings`.

---

## Phase 3: Container and `make env` checks (commands)

### Overview

AC3 and the `make env` part of AC4 have no code to unit test; they are
proved with commands, run before Phase 2 (in Phase 1) and after it.

### Commands

The invalid value goes in through a throwaway Compose override written to
WSL's `/tmp`, not the repo or `.env`. `--no-deps` leaves `opensearch` and
`ollama` alone.

```bash
cat > /tmp/nevis-0014-invalid.yml <<'EOF'
services:
  api:
    environment:
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "0"
EOF

docker compose -f docker-compose.yml -f /tmp/nevis-0014-invalid.yml up -d --build --no-deps api; echo "exit $?"
sleep 10
docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
timeout 10 make logs 2>&1 | grep 'api-1' | grep -E 'validation error|opensearch_startup_timeout_seconds|greater than 0|Uvicorn running|startup complete'

make up; echo "exit $?"
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | tail -3
```

`make logs` follows the logs, so it is stopped by `timeout` (exit 124,
shown with `pipefail`); the grep shows the lines that matter.

`make env`, with the user's `.env` copied aside and restored:

```bash
cp .env /tmp/nevis-0014-env.bak && rm .env
make env; echo "exit $?"
grep -Ex 'API_KEYS=[0-9a-f]{64}' .env | wc -l
diff <(sed 's/^API_KEYS=.*/API_KEYS=KEY/' .env) <(sed 's/^API_KEYS=.*/API_KEYS=KEY/' .env.example) && echo same-apart-from-key
make env; echo "exit $?"
cp /tmp/nevis-0014-env.bak .env && cmp .env /tmp/nevis-0014-env.bak && echo restored
git status --porcelain
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before (Phase 1): the api with `OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0`
      is `running` and its log shows `Uvicorn running`: the value is
      ignored.
- [x] Before: `make env` creates `.env` with one 64-hex-character key, the
      rest equal to `.env.example` (one line), and the second run prints
      `Nothing to be done for 'env'`.
- [x] After: the api with the invalid value is `exited` with a non-zero
      exit code, and `make logs` shows `1 validation error for Settings`,
      `opensearch_startup_timeout_seconds` and `Input should be greater
      than 0`.
- [x] After: `make up` exits 0 and `api` is `running` again with the normal
      configuration (the positive control), its log ending with
      `Application startup complete` / `Uvicorn running`.
- [x] After: `make env` creates `.env` with one 64-hex-character key and
      the eight variables equal to `.env.example`; the second run does
      nothing; the user's `.env` is restored byte for byte.
- [x] `git status --porcelain` lists only the files in "Desired End State"
      and the validation file.

#### Manual Verification:

- [x] The user sees the tests, the code and the recorded results in the PR
      walkthrough.

---

## Documentation fix (approved by the user at the plan gate)

CLAUDE.md rule 7. Design 6.7 says "Defaults are set in `docker-compose.yml`
/ `.env.example`." After this ticket the defaults are in `app/config.py` and
listed in `.env.example`; `docker-compose.yml` sets none. New text:
"Defaults are set in `app/config.py` and listed in `.env.example`." The user
approved it; the edit to
`meta/research/2026-12-01-search-api-architecture.md` is made in Phase 2,
with the README.

## Testing Strategy

### Unit Tests:

- Defaults equal to 6.7 with an empty environment.
- Each URL variable: `ftp://`, no scheme, no host, empty.
- Each timeout: `0` and `-1`.
- Each name: empty and whitespace-only; surrounding whitespace removed.
- Values read from the environment, including `https://` and a fractional
  timeout.
- `.env.example` and `Settings` list the same variables, with the same
  defaults.
- `create_app(settings)` keeps the settings; the module-level `app` has
  `Settings`.

### Integration Tests:

- The two 0008 tests, with their URLs from `Settings`.

### Command checks:

- The `api` container with an invalid value exits non-zero, with the error
  in `make logs`; with the normal configuration it runs (positive control).
- `make env` still creates `.env` from `.env.example`.

## Performance Considerations

None: `Settings` is built once at import.

## Migration Notes

Existing `.env` files keep working: every new variable has a default.

## References

- Ticket: `meta/tickets/0014-settings-and-configuration-validation.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.4, 6.1,
  6.2, 6.6, 6.7, 7.1)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Previous plans: `meta/plans/2026-12-01-0007-full-stack-in-docker-compose.md`
  (`.env.example`, `make env`),
  `meta/plans/2026-12-06-0008-integration-test-harness.md` (fixtures)
