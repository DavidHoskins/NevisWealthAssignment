---
date: "2026-12-08T09:00:00+00:00"
type: plan
skill: create-plan
ticket: "0042"
status: approved
---

# 0042: Document Schemas and Repository Implementation Plan

## Overview

The document upload (0043) needs a request schema, a response schema and a
way to save a document. This ticket adds them, the content cap setting, and
the `documents` mapping setting that lets every accepted document be
stored. It adds nothing that calls them:

- **`app/schemas/documents.py`:**
  - `DocumentCreate`, built for a given cap by
    `document_create_model(max_content_chars)`, with `title` (1–200) and
    `content` (1–cap). Both are trimmed, NFC-normalised and not blank, and
    unknown fields are refused. The cap is checked on the text as sent and
    again after NFC, and its message names the limit, never the text.
  - `Document`: `id`, `client_id`, `title`, `content`, `created_at` (UTC,
    ISO 8601) and `summary`.
- **`DOCUMENT_CONTENT_MAX_CHARS`** (default 20000), checked at startup
  against two limits:
  - `REQUEST_BODY_MAX_BYTES` must hold the largest compact valid body;
  - the mapping's analyser token limit must hold `title` and `content` at
    their maximums, at one token per character.
- **`index.analyze.max_token_count: 25000`** in `documents.v1.json`. The
  planning probe found the real worst case: one analyser token per
  character (CJK, emoji), not one-letter words. At the cap that is 20,200
  tokens, so the ticket's example value of 20000 refuses it.
- **`app/repositories/documents.py`:** a `Documents` protocol and
  `OpenSearchDocuments.save(document)`. It calls `documents/_create/{id}`
  through the alias, with `refresh=wait_for`, and sends only the six 2.2
  fields. Every OpenSearch failure is `DependencyUnavailable("opensearch")`
  (`503`), with the cause chained. That covers a failed ingest pipeline,
  the ML memory breaker's `429`, a conflict and a timeout; a timeout says
  the document may still be stored.
- **`FakeDocuments`** in `tests/fakes.py`, for 0043.
- **Documentation:** `.env.example`, the README, design 2.2, 2.4, 3.2,
  5.2, 6.7 and 8.7, and the epic's out-of-date assumption.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent records the baseline and the
  planning probes, writes the failing unit tests and the integration tests,
  and runs the unit tests red through `make`. No file under `app/` and no
  `.env.example` line changes in this phase.
- **Phase 2** is the code, the settings and the mapping setting, worked on
  until `make check` passes. Then comes one `make test-integration` run
  (**STACK**).
- **Phase 3** is the documentation, checked by `grep`, then a final
  `make check`.
- **No phase is configuration checked by commands alone.** The mapping
  setting is checked by the integration tests (written in Phase 1, run in
  Phase 2). `.env.example` is checked by the existing
  `test_env_example_lists_every_setting_with_its_default`.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-08-0042-document-schemas-and-repository.md`.

**Recording rule.**

- Save each command's output, stdout and stderr merged, to its own new file
  under the lane's scratchpad,
  `C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneB\out42\NN-<name>.txt`
  (in WSL,
  `/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneB/out42/`),
  with `NN` a running number.
  - Never overwrite or append to an earlier file. A helper (`lib.sh` in the
    same folder) writes `$ cmd`, the merged output and `(exit N)`, and
    refuses to write to a file that exists. A rerun gets a new number.
- Paste a validation block only from one of these files (or from the
  planning probe files named below), unchanged, or trimmed with a note
  saying where. Name each block's file in the validation, so a reviewer can
  compare the two.
- Record integration runs in full. Never shorten them with `tail`. If a
  long output must be shortened, filter it with `grep -v` and say so.
- Run `make` and `docker` only in WSL Ubuntu, through a script file
  (`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`), after
  `cd /mnt/f/Nevis-lanes/laneB`.
  - Git doesn't work inside WSL in this worktree, so `git status` and
    `git diff` run on the host as read-only
    `git -C F:/Nevis-lanes/laneB ...`.
  - Nothing else runs on the host: use the Read, Grep, Glob, Edit and
    Write tools.
- The Write and Edit tools turn `\u` escapes into literal characters. Write
  test data with `\N{...}` names or `chr(...)`, or fix escapes with `sed`
  in WSL.

**STACK steps.** The `nevis` dev stack and the `nevis-test` project are
shared with the other lane.

- A step marked **STACK** needs them. The implementer stops there and
  returns `STACK:` with what it needs, and is continued when the stack is
  free.
- Only one step in this plan is marked: Phase 2's `make test-integration`.
- Nothing in this plan touches the dev stack. Its `documents-v1` keeps the
  old token limit until the user acts (Migration Notes).
- `make check`, `make lint`, `make typecheck`, `make test-unit`,
  `make test-component` and `docker compose run --rm tools ...` use only
  the `tools` container and run freely.
- The WSL VM shuts down after about 60 s idle and takes the containers with
  it (run log, 0026), as it did twice during planning. So a STACK step runs
  its commands in one WSL call.

**Lane coordination (0039 in lane A, unmerged).**

- 0039 adds `app/repositories/` with an error-translation helper in
  `app/repositories/opensearch.py`, `WriteOutcomeUnknown(DependencyUnavailable)`
  in `app/services/errors.py`, and repository fakes in `tests/fakes.py`.
- This plan depends on none of it:
  - The documents repository is its own module,
    `app/repositories/documents.py`, with its own `try`/`except`.
  - `app/repositories/__init__.py` is created **empty**. Both lanes adding
    the same empty file merges cleanly.
  - `app/services/errors.py` is not changed.
  - `FakeDocuments` goes in its own block directly after `FakeSummarizer`
    in `tests/fakes.py`, not at the end of the file. Its two imports go in
    the existing import block.
- **Once 0039 merges,** `OpenSearchDocuments.save` should use 0039's
  translation helper in `app/repositories/opensearch.py` instead of its own
  `except` clauses. The timeout case can then raise 0039's
  `WriteOutcomeUnknown`, still a `DependencyUnavailable` and still `503`.
  That is a follow-up for 0043 or a tidy, not this ticket.

## Current State Analysis

- **No document schema, setting or repository exists.** `app/schemas/` holds
  `clients.py` (0038). Its private helpers `_is_invisible` and `_text`
  apply NFC and treat text made only of whitespace and format characters
  as blank. `app/repositories/` doesn't exist.
- **Settings** (`app/config.py`): `request_body_max_bytes: PositiveInt =
  262144` (0036), and one cross-field check in the same style this plan
  uses: `_tokens_fit_the_context` reads `info.data` (0041).
  `tests/unit/test_config.py` checks every default against `DEFAULTS` and
  `.env.example` against the settings.
- **The `documents` mapping** (`app/bootstrap/resources/mappings/documents.v1.json`)
  sets shards, replicas, `knn` and both default pipelines. It has no
  `analyze` setting, so the limit is OpenSearch's default of 10,000.
- **The startup check** (`app/bootstrap/steps/indices.py`) creates a
  missing index from its mapping file. It checks an existing one only for
  its alias and `_meta.schema_version`, never its settings (0032's
  validation follow-up). A mapping change reaches only new indices. The
  existing rule is `make clean` in development (1.2, "no migrations yet").
- **The pipeline** (`documents-ingest.v1.json`): `fixed_token_length`,
  `token_limit` 150, `overlap_rate` 0.2 (a step of 120 tokens). It doesn't
  set `max_chunk_limit`, so OpenSearch's default of 100 applies.
- **Domain errors** (`app/services/errors.py`, 0037):
  - `DependencyUnavailable(dependency, reason, fields)` maps to `503`.
  - The handler logs `reason` and `fields` under `context`. `reason` is
    free text with only pattern scrubbing, so neither may hold document
    text.
- **Integration fixtures** (`tests/integration/conftest.py`):
  - `opensearch` is `build_opensearch(Settings())`;
  - `run_steps` runs the OpenSearch startup steps;
  - `without_the_indices` drops the indices, so the next `run_steps`
    recreates them from the mapping files.
  - `tests/integration/test_indices.py` already saves a document with
    `opensearch.create(..., params={"refresh": "wait_for"})` and checks
    chunks and vectors.
- **Routers are module-level** (`BUSINESS_ROUTERS` in `app/main.py`), while
  `create_app(settings)` builds the app. A body schema whose cap comes from
  the settings has to be built per app (0043's wiring).

### Key Discoveries

**Planning probes** (dev stack, OpenSearch 3.10.1, scratch `spike42-*`
resources only, all deleted at the end of each run). Files in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneB\p42\`.
The implementer pastes them into the validation's "Planning probes"
section, naming each file.

- `out-01.txt` (`probe.sh`, curl):
  - **The standard analyser gives one token per character for CJK
    ideographs (`<IDEOGRAPHIC>`) and emoji (`<EMOJI>`)**, and one per two
    characters for one-letter words: 1,000, 1,000 and 500 tokens for 1,000
    characters.
  - On an index with `max_token_count` 25000 and the real pipeline, every
    shape at the cap is stored: one-letter words, 200 + 20,000 CJK, and
    200 + 20,000 emoji.
  - The words get 84 chunks of at most 150 words, in 2.8–4.0 s.
  - **CJK and emoji get exactly 100 chunks, the last one 8,320 characters
    long** (3.7–3.9 s for CJK, 0.8–1.6 s for emoji). Past
    `max_chunk_limit` (default 100), `text_chunking` folds the rest of the
    text into the last chunk. MiniLM embeds only its first ~256 subwords,
    so about 40% of such a document is silently invisible to semantic
    search.
  - The probe's "no limit" pipeline put `max_chunk_limit` at the processor
    level and was refused (`parse_exception`). It belongs inside
    `fixed_token_length`.
- `out-08.txt` (`probe3.py`, run in the `nevis-search-api:dev` image on
  `nevis_search`, because the published port gave empty replies after the
  VM restarted; files 02–07 record that):
  - With `max_token_count` 20000, CJK at the cap is refused: **`500`
    `illegal_state_exception`, "exceeded the allowed maximum of [20000]"**.
    So 20000 is too low.
  - With `max_chunk_limit: -1` (correctly placed), CJK at the cap is stored
    with **169 chunks**, none over 152 characters, in 6.95 s.
  - **Every create after it, on any index, got `429`
    `circuit_breaking_exception` "Memory Circuit Breaker is open"**.
- `out-12.txt` (`probe4.py`, after `make up` from the main checkout in the
  same WSL call):
  - The 169-chunk create took the JVM heap **from 49% to 84%** of its
    2 GiB. Heap use then stayed at 86–90% for the next ~75 s, and ML
    Commons (`jvm_heap_memory_threshold` 85) refused every embedding with
    `429`.
  - It fell back to 25% later (file 09 shows a quiet heap at 25–33%).
  - The first create in that run got `400` "Model not ready yet" while the
    model was `DEPLOYING` after the restart, as in 0032.
  - So **raising `max_chunk_limit` isn't safe on this heap**: one dense
    document could block all embeddings, uploads and searches for a
    minute or more.
- `out-13.txt` (`nfc.py`, offline in the dev image, no network):
  - **NFC can shrink input four to one.** U+1FAF and its siblings
    decompose to 4 BMP code points, 24 escaped JSON bytes per final
    character, and pydantic counts the length after the `BeforeValidator`
    NFC.
  - With the length counted only after NFC, the largest compact valid body
    at the defaults would be 24 × 20,200 + 25 = 484,825 bytes, over the
    262,144 limit.
  - A plain emoji is 12 escaped bytes.
  - So the cap is also checked on the text as sent, which brings the bound
    back to 12 bytes per character (decision below).

**Arithmetic used below.**

- A document of `t` analyser tokens needs `ceil((t − 150) / 120) + 1`
  chunks.
- 100 chunks cover 12,030 tokens, so the fold starts above 12,030 tokens.
  That takes more than about 0.6 tokens per character at the cap.
- English prose at the cap is about 3,400 tokens, 28 chunks (0032). The
  summary's 8192-token context (0033) refuses most text that dense with
  `502` before the save: CJK at the cap, emoji over about 6,800
  characters, one-letter words at the cap.
- The largest compact valid body at the limits is
  `12 × (200 + cap) + 25` bytes: every character a JSON `\uXXXX` surrogate
  pair, plus `{"title":"","content":""}`. That is 242,425 bytes at the
  defaults. The largest cap that fits 262,144 is 21,643.

## Desired End State

- `document_create_model(20000).model_validate({"title": ..., "content": ...})`:
  - accepts a title of 200 and content of 20,000 characters after trimming
    and NFC;
  - refuses one more, blank or invisible-only text, missing fields and
    unknown fields, with no message or error text holding the input;
  - refuses content over the cap as sent, even if NFC would shrink it.
- `Document` dumps (`mode="json"`) to exactly `id`, `client_id`, `title`,
  `content`, `created_at` (UTC, `...Z`) and `summary`. Every key is
  required in its OpenAPI schema.
- `Settings()` has `document_content_max_chars` 20000.
  - A cap whose largest compact body exceeds `REQUEST_BODY_MAX_BYTES` is
    refused, naming both.
  - So is a cap whose worst-case tokens (200 + cap) exceed the `documents`
    mapping's `index.analyze.max_token_count`, naming both.
- `OpenSearchDocuments(opensearch).save(document)` creates the document
  through the `documents` alias with `refresh=wait_for`. Any
  `TransportError` (including the timeout, `429`, `409`, `400` and `500`)
  becomes `DependencyUnavailable("opensearch")`, raised `from` it, carrying
  only the status and the OpenSearch error type.
- On `nevis-test`:
  - a saved document has chunks and vectors and is found by a search
    straight after `save` returns;
  - title and content at their maximums are stored, as one-letter words
    (84 chunks) and as CJK (100 chunks: stored, with the known fold);
  - a document over the token limit is refused with
    `DependencyUnavailable` and isn't stored.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- **No endpoint, service or dependency wiring.** No `get_documents`
  dependency, no route, no `created_at` or ID generation. 0043 builds
  `DocumentCreate` from the settings, the repository from the startup
  context, and the router per app.
- **No change to `max_chunk_limit`** or to the pipeline file. Raising it
  trips the ML memory breaker (probe, file 12). Content over 12,030
  analyser tokens keeps the fold, recorded as a known limitation (2.4,
  8.7, **REVIEW**).
- **No `422` for content that would fold.** An exact check needs a
  `_analyze` call in the upload flow (0043) or a token estimator in
  Python. That is a design decision for the user (see the report's
  question).
- **No change to the startup check.** An existing `documents-v1` keeps
  OpenSearch's default limit (10,000) until `make clean` or a one-line
  `PUT documents-v1/_settings` (Migration Notes). Checking or applying
  index settings at startup is a possible later tidy. The existing rule
  for a mapping change is `make clean` (1.2).
- **No `make clean` or `PUT _settings` on the shared dev stack** in this
  ticket. No acceptance criterion needs the dev stack.
- **No `DocumentSummary`** (step 4).
- **No change to `app/services/errors.py`,** and no dependency on 0039's
  helper or `WriteOutcomeUnknown` (Lane coordination).
- **No control-character rule for `title` or `content`.** The ticket
  doesn't ask for one, and content needs newlines and tabs.
- **No simplify, review or ticket-closing steps** in this plan. The
  orchestrator runs those.

## Implementation Approach

Three phases:

1. **Tests first.** Record the baseline and the planning probes. Write the
   unit tests (schemas, settings, repository and fake) and the integration
   tests, then run the unit tests red through `make`.
2. **The code.**
   - Move the shared text helper to `app/schemas/text.py`.
   - Add `app/schemas/documents.py`, the settings and their checks,
     `.env.example`, the mapping setting, `app/repositories/` and the fake.
   - Work until `make check` passes, then run `make test-integration`
     (**STACK**).
3. **The documentation.** Design, README and epic; a final `make check`.

### Sketches

`app/schemas/text.py` (moved from `clients.py`, unchanged behaviour;
`clients.py` imports them):

```python
import unicodedata


def is_control(char: str) -> bool:
    return unicodedata.category(char) == "Cc"


def is_invisible(char: str) -> bool:
    return char.isspace() or unicodedata.category(char) == "Cf"


def nfc_text(value: object) -> object:
    if not isinstance(value, str):
        return value
    value = unicodedata.normalize("NFC", value)
    return "" if all(map(is_invisible, value)) else value
```

`app/schemas/documents.py`:

```python
from datetime import UTC, datetime
from typing import Annotated

from pydantic import (
    AfterValidator, AwareDatetime, BaseModel, BeforeValidator, ConfigDict,
    StringConstraints, create_model,
)
from pydantic_core import PydanticCustomError

from app.schemas.text import nfc_text

TITLE_MAX_CHARS = 200


def at_most_as_sent(limit: int):
    def check(value: object) -> object:
        if isinstance(value, str) and len(value.strip()) > limit:
            raise PydanticCustomError(
                "string_too_long",
                "String should have at most {max_length} characters",
                {"max_length": limit},
            )
        return value
    return check


def text(limit: int):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=limit),
        BeforeValidator(nfc_text),
        BeforeValidator(at_most_as_sent(limit)),
    ]


class DocumentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    title: text(TITLE_MAX_CHARS)
    content: str


def document_create_model(max_content_chars: int) -> type[DocumentCreate]:
    return create_model(
        "DocumentCreate", __base__=DocumentCreate, content=(text(max_content_chars), ...)
    )


def _utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


class Document(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)

    id: str
    client_id: str
    title: str
    content: str
    created_at: Annotated[AwareDatetime, AfterValidator(_utc)]
    summary: str
```

The base class's `content: str` is never used to validate a request. 0043
validates with `document_create_model(settings.document_content_max_chars)`,
and the services take a `DocumentCreate`. Pydantic runs `BeforeValidator`s
last-listed first, so the as-sent check runs before NFC. The implementer
confirms the order with the "shrinks under NFC" test, and the generated
type with mypy. If `text(...)` as an annotation upsets mypy, use a module
constant (`Title = text(TITLE_MAX_CHARS)`) and a `cast` in the factory.

`app/config.py` additions:

```python
from app.bootstrap.indices import MAPPINGS
from app.schemas.documents import TITLE_MAX_CHARS

COMPACT_BODY_FRAME = len('{"title":"","content":""}')
ESCAPED_CHAR_BYTES = 12


def documents_token_limit() -> int:
    mapping = next(mapping for mapping in MAPPINGS if mapping.alias == "documents")
    return int(mapping.template()["settings"]["index"]["analyze"]["max_token_count"])

    document_content_max_chars: PositiveInt = 20000

    @field_validator("document_content_max_chars")
    @classmethod
    def _cap_fits_the_limits(cls, value: int, info: ValidationInfo) -> int:
        body_limit = info.data.get("request_body_max_bytes")
        largest = ESCAPED_CHAR_BYTES * (TITLE_MAX_CHARS + value) + COMPACT_BODY_FRAME
        if body_limit is not None and largest > body_limit:
            raise ValueError(
                f"needs a request body of up to {largest} bytes, over REQUEST_BODY_MAX_BYTES"
            )
        if TITLE_MAX_CHARS + value > documents_token_limit():
            raise ValueError(
                "with the 200-character title, can exceed the documents index's "
                "index.analyze.max_token_count (one token per character)"
            )
        return value
```

The field goes after `summary_timeout_seconds`, after
`request_body_max_bytes` in declaration order as `info.data` requires. The
error's `loc` is `document_content_max_chars` and its message names
`REQUEST_BODY_MAX_BYTES` (or the mapping setting), so both are named.
`app.bootstrap.indices` imports only `app.bootstrap.versioned` (json,
pathlib), so there is no import cycle. The implementer confirms with
`make typecheck` and the unit suite.

`documents.v1.json`, inside `settings.index`:

```json
"analyze": {
  "max_token_count": 25000
}
```

`app/repositories/documents.py`:

```python
from typing import Protocol

from opensearchpy import AsyncOpenSearch, ConnectionTimeout, TransportError

from app.schemas.documents import Document
from app.services.errors import DependencyUnavailable

DOCUMENTS = "documents"
OPENSEARCH = "opensearch"


class Documents(Protocol):
    async def save(self, document: Document) -> None: ...


class OpenSearchDocuments:
    def __init__(self, opensearch: AsyncOpenSearch) -> None:
        self.opensearch = opensearch

    async def save(self, document: Document) -> None:
        try:
            await self.opensearch.create(
                index=DOCUMENTS,
                id=document.id,
                body=document.model_dump(mode="json"),
                params={"refresh": "wait_for"},
            )
        except ConnectionTimeout as error:
            raise DependencyUnavailable(
                OPENSEARCH, "The document save timed out; it may still be stored", fields(error)
            ) from error
        except TransportError as error:
            raise DependencyUnavailable(
                OPENSEARCH, "The document save failed", fields(error)
            ) from error


def fields(error: TransportError) -> dict[str, object]:
    return {"status_code": error.status_code, "opensearch_error": type_of(error)}
```

`type_of` returns `error.error` only if it is a `str` (the OpenSearch error
type, such as `illegal_argument_exception`), cut to 100 characters,
otherwise `None`. A refused connection's `error` is the aiohttp message
(host and port, no document text), so it is kept too. Never `info` or the
reason text: a `mapper_parsing_exception` reason can quote a field's value.

`tests/fakes.py`, directly after `FakeSummarizer`:

```python
class FakeDocuments:
    def __init__(self) -> None:
        self.saved: dict[str, Document] = {}
        self.error: BaseException | None = None
        self.calls: list[Document] = []

    async def save(self, document: Document) -> None:
        self.calls.append(document)
        if self.error is not None:
            raise self.error
        if document.id in self.saved:
            raise DependencyUnavailable("opensearch", "The document save failed")
        self.saved[document.id] = document
```

### Routine decisions

- **The analyser token limit is 25000.** The worst case is one token per
  character (probe: CJK and emoji), so `title` and `content` at their
  maximums are 20,200 tokens. 20000, the ticket's example, refuses CJK at
  the cap (`500`, file 08). 25000 is the next round number. The setting
  only bounds analysis and costs nothing.
- **A startup check ties the cap to the mapping's limit.** The cap is
  configurable but the token limit lives in the versioned mapping (6.7:
  schema values aren't environment variables). So `Settings` reads the
  value from `documents.v1.json` and refuses a cap whose worst case
  exceeds it. Otherwise raising the cap would make dense documents fail
  with `503` every time (ADR-0008: fail at startup).
- **`max_chunk_limit` stays at its default (100); the fold is a known
  limitation, marked REVIEW.**
  - `-1` stored a CJK document at the cap in 169 chunks, but pushed the
    JVM heap past ML Commons' 85% threshold. Every embedding was then
    refused with `429` for over a minute (files 08, 12).
  - That would let one upload block every upload and search. A silent
    partial embedding of one rare document is the smaller harm.
  - The summary's 8192-token context already refuses most content dense
    enough to fold (`502`, 0033).
  - Making it loud (a `422` from an `_analyze` count, or a lower cap) is
    offered to the user as a question, not decided here.
  - The orchestrator chose option 1 (keep the fold as a known limitation,
    REVIEW) for the user at plan approval.
- **The cap is counted on the text as sent and after NFC.**
  - NFC can shrink input four to one (file 13). Counted only after NFC, a
    valid body could be 485 KB and get `413`.
  - NFC can also lengthen text (U+FB2C is three characters after NFC), so
    the count after NFC stays.
  - The as-sent count is taken after trimming, so surrounding whitespace
    doesn't count. Both errors are `string_too_long` with the message
    `String should have at most N characters`.
  - The client schema (0038) keeps counting after NFC only. Its largest
    body is far below the limit.
- **The cap is a schema factory,** `document_create_model(max_content_chars)`.
  The cap is a setting, FastAPI needs the body type when the route is
  built, and pydantic validation context doesn't reach FastAPI's body
  parsing. The OpenAPI schema then shows the real `maxLength`. 0043 builds
  the router per app.
- **The shared text helpers move to `app/schemas/text.py`** (public names
  `is_control`, `is_invisible`, `nfc_text`). `clients.py` imports them and
  behaves the same, so the 0038 tests are unchanged. This avoids a private
  cross-module import.
- **`created_at` is an aware datetime converted to UTC.** A naive one is
  refused; `+02:00` is stored as the same instant in UTC and dumped with
  `Z`. The service (0043) sets it.
- **Every failure is `DependencyUnavailable`,** as the ticket and 0032
  say. That includes `409`, which can't be the caller's duplicate (the API
  generates the UUID), and the ML breaker's `429`, new in the planning
  probe.
  - The timeout gets its own `reason`, since it may still be stored
    (0032). It has no distinct class until 0039's `WriteOutcomeUnknown`
    is merged (Lane coordination).
  - `ConnectionTimeout` is caught before `TransportError` (it is a
    subclass).
  - `fields` hold only `status_code` and the error type, never OpenSearch's
    reason text.
- **The body sent is `document.model_dump(mode="json")`:** exactly the six
  2.2 fields. `dynamic: strict` refuses anything else anyway.
- **The alias name is a constant in the repository module,** like 0039's.
  6.2 keeps bootstrap internals out of request-time code.
- **Unit tests use a small in-module fake client** with an async `create`
  that records its arguments or raises a given exception, with the 0032
  error bodies. The shared `tests/fakes.py` gains only `FakeDocuments`.
- **The ingest-failure integration test uses the token limit:** a
  `Document` (which has no cap) with 26,000 CJK characters of content.
  0032's other cheap ways to cause it (undeploying the shared model) would
  disrupt the stack.

## Phase 1: Baseline, Probes and the Tests (tests first)

### Overview

Record the baseline and the planning probes, then write the tests and run
the unit tests red through `make`. No file under `app/` changes, and
`.env.example` doesn't either.

### Changes Required

#### 1. Validation: "Before" and "Planning probes"

- `git -C F:/Nevis-lanes/laneB status --porcelain` shows only this plan,
  and the branch is `ticket/0042-document-schemas-and-repository`.
- The counts: `docker compose run --rm -T tools pytest -m <suite>
  --collect-only -q`, recorded in full, for `unit`, `component` and
  `integration`.
- `make check` passes.
- `grep -rn "DOCUMENT_CONTENT_MAX_CHARS\|max_token_count" app .env.example`
  finds nothing (exit 1).
- "Planning probes": the files `out-01.txt`, `out-08.txt`, `out-09.txt`,
  `out-12.txt` and `out-13.txt` from the `p42` folder, pasted unchanged
  and named. `out-02.txt` to `out-07.txt` and `out-10.txt` and
  `out-11.txt` (the stack down, the port not answering) are named with a
  one-line note each. The scripts (`probe.sh`, `gen.py`, `stats.py`,
  `probe3.py`, `probe3_lib.py`, `probe4.py`, `heap.py`, `nfc.py`) are
  listed with their purpose.

#### 2. `tests/unit/test_config.py`

- `DEFAULTS` gains `"document_content_max_chars": 20000`. This makes
  `test_defaults_follow_the_design` and the `.env.example` test fail until
  the code changes.
- `test_values_come_from_the_environment` also sets
  `DOCUMENT_CONTENT_MAX_CHARS` 5000.
- New `test_rejects_a_content_cap_that_is_not_a_positive_integer`: `0`,
  `-1`, `1.5`, `abc` and the empty string, rejected naming
  `DOCUMENT_CONTENT_MAX_CHARS`.
- New `test_the_content_cap_must_fit_the_body_limit`:
  - with the default `REQUEST_BODY_MAX_BYTES`, a cap of 21643 is accepted
    and 21644 is refused;
  - the error's `loc` is `document_content_max_chars` and its text
    contains `REQUEST_BODY_MAX_BYTES` (acceptance criterion 2);
  - with `REQUEST_BODY_MAX_BYTES=1024` and the default cap, the same.
- New `test_the_content_cap_must_fit_the_token_limit`: with
  `REQUEST_BODY_MAX_BYTES=1000000`, 24800 is accepted and 24801 is refused,
  the text containing `index.analyze.max_token_count`.
- New `test_the_token_limit_is_read_from_the_documents_mapping`:
  `documents_token_limit() == 25000`.

#### 3. `tests/unit/test_document_schemas.py` (new)

A module constant `DocumentCreate = document_create_model(20000)`. Test
data with non-ASCII characters is built with `\N{...}` or `chr(...)`.

- `test_a_document_is_accepted_trimmed`: `"  Bill  "`, `"\nUsed 312 kWh.\n"`
  → `"Bill"`, `"Used 312 kWh."`.
- `test_each_limit_is_accepted_at_its_maximum`: title 200, content 20,000
  (`"t" * 200`, `"c" * 20000`), and both at once.
- `test_each_limit_is_refused_one_over`: title 201, content 20,001. The
  error type is `string_too_long`, its message names the limit (`200`,
  `20000`), and the text appears in neither `str(error)` nor
  `error.errors()` (acceptance criterion 1).
- `test_the_cap_comes_from_the_factory`: `document_create_model(10)`
  accepts 10 and refuses 11, and its JSON schema has `maxLength` 10 for
  `content` and 200 for `title`.
- `test_blank_text_is_refused`, parametrised over both fields: `""`,
  `"   "`, `"\n\t"`, a zero-width space, a zero-width space with a word
  joiner and spaces.
- `test_missing_fields_are_refused` and
  `test_an_unknown_field_is_refused` (`"titel"`), without the value in the
  error.
- `test_wrong_types_are_refused`: `None`, `42`, a list.
- `test_text_is_nfc_normalised`: decomposed `"Jose\N{COMBINING ACUTE ACCENT}"`
  → composed, in both fields.
- `test_the_cap_counts_the_text_as_sent`: 20,000 composed
  `\N{GREEK CAPITAL LETTER OMEGA WITH DASIA AND PERISPOMENI AND PROSGEGRAMMENI}`
  are accepted. The same 20,000 sent decomposed (80,000 code points)
  are refused with `string_too_long`, although NFC would make them 20,000.
- `test_the_cap_counts_the_text_after_nfc`: 7,000 × U+FB2C (21,000
  characters after NFC; the test asserts
  `len(unicodedata.normalize("NFC", chr(0xFB2C))) == 3` first) is
  refused.
- `test_surrounding_whitespace_is_not_counted`: 20,000 characters plus
  spaces and a newline around them are accepted.
- `test_the_largest_compact_body_fits_the_default_limit`:
  - a body of 200 + 20,000 emoji, serialised with
    `json.dumps(..., separators=(",", ":"))` (ASCII escapes), is
    242,425 bytes;
  - it equals `12 × (200 + 20000) + 25` and is under `262144`;
  - it validates.
- `test_document_dumps_the_six_fields`:
  - `Document(...).model_dump(mode="json")` has exactly the 2.2 keys;
  - a `created_at` of `2026-12-08T11:00:00+02:00` dumps as
    `2026-12-08T09:00:00Z`.
- `test_a_naive_created_at_is_refused`.
- `test_document_schema_requires_every_key` (serialisation schema, as
  0038's `Client` test).

#### 4. `tests/unit/test_documents_repository.py` (new)

An in-module `FakeOpenSearch` with `async create(*, index, id, body,
params)` that records the call and raises `self.error` if set. A helper
`document()` builds a `Document`.

- `test_save_creates_through_the_alias_with_wait_for`:
  - one call with `index="documents"`, `id=document.id`,
    `params={"refresh": "wait_for"}`;
  - `body` equal to the six fields as JSON values, with `created_at` as
    `...Z`.
- `test_every_opensearch_failure_is_dependency_unavailable`, parametrised
  with ids, each with 0032's recorded body:
  - `RequestError(400, "illegal_argument_exception", {"error": {...
    "Model not ready yet. Please deploy the model first."}})` (undeployed
    model);
  - `TransportError(500, "status_exception", ...)` (restart window);
  - `TransportError(500, "illegal_state_exception", ...)` (token limit);
  - `TransportError(429, "circuit_breaking_exception", ...)` (ML memory
    breaker, planning probe);
  - `ConflictError(409, "version_conflict_engine_exception", ...)`;
  - `ConnectionError("N/A", "Cannot connect to host opensearch:9200", ...)`;
  - `TransportError(503, ...)`.

  Each raises `DependencyUnavailable` with `dependency == "opensearch"`,
  `reason` "The document save failed", `fields == {"status_code": N,
  "opensearch_error": <type>}`, and `__cause__` the raised error
  (acceptance criterion 4, unit part).
- `test_a_timeout_says_the_document_may_be_stored`:
  `ConnectionTimeout("TIMEOUT", "timed out", ...)` raises
  `DependencyUnavailable` with the timeout reason and `status_code`
  `"TIMEOUT"`.
- `test_no_document_text_reaches_the_error`: a `mapper_parsing_exception`
  `RequestError` whose `info` quotes the title. Neither `reason`, `fields`
  nor `str(error)` holds the title or the content.
- `test_the_fake_and_the_repository_agree`, parametrised over
  `OpenSearchDocuments(FakeOpenSearch())` and `FakeDocuments()`, both
  typed as `Documents`:
  - a first save succeeds;
  - a failure set on each (`error` on the fake; on the fake client a
    `TransportError(500, ...)`) raises `DependencyUnavailable`;
  - the fake keeps the saved document and its calls.

#### 5. `tests/integration/test_documents_repository.py` (new; run in Phase 2)

Uses the `opensearch` and `run_steps` fixtures; `await run_steps()` first,
then `OpenSearchDocuments(opensearch)`. Each document has a fresh UUID and
client ID.

- `test_the_documents_index_takes_the_token_limit_from_the_mapping`:
  `opensearch.indices.get_settings(index="documents")` shows
  `index.analyze.max_token_count` `"25000"` on `documents-v1`.
  `nevis-test` is created fresh, so its index comes from the mapping file.
- `test_a_saved_document_has_chunks_and_vectors_and_is_found_at_once`:
  - after `save` returns, a `term` search on `client_id` finds exactly that
    ID;
  - `get` shows `embedding_chunks` and an equal number of 384-dimension
    vectors;
  - `_source` holds the six fields as sent plus the pipeline's
    (acceptance criterion 3).
- `test_title_and_content_at_their_maximums_in_one_letter_words_are_stored`:
  200 + 20,000 characters as `gen.py`'s `words` shape, stored with 84
  chunks of at most 150 words (acceptance criterion 5).
- `test_title_and_content_at_their_maximums_in_cjk_are_stored`:
  - 200 + 20,000 ideographs (one token per character) are stored, so the
    token limit covers the true worst case;
  - the test asserts exactly 100 chunks, the default `max_chunk_limit`;
  - its name and assertion message say the tail folds into the last chunk
    (known limitation, 2.4), so a change in OpenSearch's behaviour is
    noticed.
- `test_a_failed_ingest_pipeline_is_dependency_unavailable_and_stores_nothing`:
  - a `Document` with 26,000 ideographs of content (over 25,000 tokens)
    raises `DependencyUnavailable`, with `fields["status_code"] == 500`
    and `fields["opensearch_error"] == "illegal_state_exception"`;
  - `opensearch.exists(index="documents", id=...)` is false (acceptance
    criterion 4).
- `test_a_second_save_with_the_same_id_is_dependency_unavailable`: `409`,
  and the stored document is unchanged.

### Success Criteria

#### Automated Verification

- [ ] `git -C F:/Nevis-lanes/laneB status --porcelain app/ .env.example` is
      empty at the end of the phase.
- [ ] **Red run** (validation, Phase 1):
  - `make test-unit` exits non-zero:
    - the two new unit files fail to collect (`ModuleNotFoundError` for
      `app.schemas.documents` and `app.repositories`);
    - the changed config tests fail.
    - Show the rest with `docker compose run --rm -T tools pytest -m unit
      --continue-on-collection-errors`: only the new and changed tests
      fail.
  - `make test-component` result recorded. Nothing it imports changed,
    unless `tests/fakes.py` already imports the missing schema; then it
    fails to collect, as 0041's did. The validation says which.
  - `make lint` passes, or shows only red-state import findings; the
    validation says which.
  - `make typecheck` fails only on the missing modules, `FakeDocuments`
    and the new setting.
- [ ] The integration test file exists. It isn't run in this phase.

---

## Phase 2: The code

### Overview

Make Phase 1's tests pass, then run the integration tests once.

### Changes Required

#### 1. `app/schemas/text.py` (new) and `app/schemas/clients.py`

Move `_is_control`, `_is_invisible` and `_text` as `is_control`,
`is_invisible` and `nfc_text`; `clients.py` imports and uses them. No
other change to `clients.py`.

#### 2. `app/schemas/documents.py` (new)

As sketched.

#### 3. `app/config.py`

`document_content_max_chars`, `documents_token_limit` and
`_cap_fits_the_limits`, as sketched.

#### 4. `.env.example`

After `SUMMARY_TIMEOUT_SECONDS=110`: `DOCUMENT_CONTENT_MAX_CHARS=20000`.

#### 5. `app/bootstrap/resources/mappings/documents.v1.json`

`"analyze": {"max_token_count": 25000}` in `settings.index`, after
`search`. `_meta.schema_version` stays 1 (1.2: everything stays at
version 1 during development).

#### 6. `app/repositories/__init__.py` (new, empty) and `app/repositories/documents.py` (new)

As sketched.

#### 7. `tests/fakes.py`

`FakeDocuments` directly after `FakeSummarizer`. In the import block:
`from app.schemas.documents import Document` and
`from app.services.errors import DependencyUnavailable`.

### Success Criteria

#### Automated Verification

- [ ] `make check` passes, coverage at least 90% (expected 100%).
- [ ] The 0038 client schema tests pass unchanged.
- [ ] Counts: unit up by the new and parametrised cases, component
      unchanged, integration up by 6. The validation states how they add
      up.
- [ ] **STACK:** `make test-integration` passes, recorded in full, in one
      WSL call.
  - Before this step, the implementer returns `STACK:` with: "`make
    test-integration` for ticket 0042. The new tests save documents
    through the real ingest pipeline on `nevis-test`, two of them at the
    content cap (84 and 100 chunks). About 10 min."
  - It runs only once continued.
  - If the run hits `429` `circuit_breaking_exception`, record it and
    rerun once (a new file). If it recurs, stop and report.

#### Manual Verification

- [ ] None. 0043 checks an upload end to end.

---

## Phase 3: The documentation

### Overview

Bring the design, the README and the epic up to date, then run
`make check` once more. Each edit stays inside its own section, so lane A's
edits merge cleanly.

### Changes Required

#### 1. Design (`meta/research/2026-12-01-search-api-architecture.md`)

- **2.2, Settings:** add `index.analyze.max_token_count: 25000`. Every
  accepted document can be analysed: the worst case is one token per
  character (CJK, emoji), 200 + 20,000 at the defaults (0042).
- **2.4, Analyser token limit:**
  - replace "Not fixed yet …" with the fix: 25000 in the mapping, checked
    at startup against `DOCUMENT_CONTENT_MAX_CHARS` (0042);
  - add 0042's finding that the worst case is one token per character and
    that 20000 refuses CJK at the cap.
- **2.4, a new paragraph "Chunk limit (found in 0042)":**
  - `text_chunking`'s `max_chunk_limit` (default 100, inside
    `fixed_token_length`) folds everything past 12,030 tokens into the
    last chunk, whose embedding sees only its start;
  - CJK or emoji at the cap is stored in 100 chunks, the last 8,320
    characters long;
  - `-1` gives 169 chunks, but one such document pushed the 2 GiB heap
    past ML Commons' 85% `jvm_heap_memory_threshold`, and every embedding
    then got `429` for over a minute. So the limit stays, and the fold is a
    known limitation (8.7, REVIEW);
  - the summary's context refuses most such content first.
- **3.2, step 1:**
  - `title` 1–200; both fields NFC-normalised;
  - the cap is counted on the text as sent (trimmed) and after NFC, so
    neither a decomposed nor an expanding input gets past it, and the body
    bound holds.
  - Step 4: OpenSearch's `429` from the ML memory breaker is `503` too.
- **5.2:**
  - the `DocumentCreate` row: "Trimmed; NFC; blank → `422`; unknown
    fields → `422`; the cap counted as sent and after NFC; no error message
    holds a value";
  - the `Document` row: `created_at` UTC, ISO 8601; every key required in
    the OpenAPI schema.
- **6.7:**
  - `DOCUMENT_CONTENT_MAX_CHARS`: add "Checked at startup: the largest
    compact body (`12 × (200 + cap) + 25` bytes) must fit
    `REQUEST_BODY_MAX_BYTES`, and `200 + cap` must fit the `documents`
    mapping's `index.analyze.max_token_count` (25000)";
  - `REQUEST_BODY_MAX_BYTES`: "(0042 checks it)" becomes "(checked at
    startup)".
- **8.7:**
  - a bullet for the fold, with the numbers above and "REVIEW";
  - a bullet that a burst of large documents can trip ML Commons' memory
    breaker, so embeddings (uploads and searches) answer `503` until the
    heap recovers.

#### 2. README

- **Configuration:** a "Documents" paragraph after "Summaries":
  - a document's `title` is at most 200 characters and its `content` at
    most `DOCUMENT_CONTENT_MAX_CHARS` (20000), counted as sent and after
    NFC; longer content is refused with `422`, never cut;
  - the api refuses to start if `REQUEST_BODY_MAX_BYTES` can't hold the
    largest body at the cap, or if the cap with a full title can exceed
    the `documents` index's analyser token limit (25000).
- **Startup check:** one sentence. An index created before this change
  keeps OpenSearch's default limit of 10,000 tokens. `make clean`
  recreates it (deleting all data), or, to keep data:
  `curl -XPUT localhost:9200/documents-v1/_settings -H 'Content-Type: application/json' -d '{"index.analyze.max_token_count": 25000}'`.
- **Known limitations** (if the README has the 8.7 list): the fold and the
  memory breaker, as in 8.7.

#### 3. Epic (`meta/tickets/0031-step-3-write-flows.md`)

The Assumption "No mapping or pipeline changes, so no `make clean`" is
out of date: 0042 changes the `documents` mapping (0032's finding). It
becomes: "One mapping change, 0042's analyser token limit; an existing
dev stack needs `make clean` or a one-line `PUT _settings` (README)."
Listed in the end summary as a factual fix (rule 7).

### Success Criteria

#### Automated Verification

- [ ] `grep -n "max_token_count" meta/research/2026-12-01-search-api-architecture.md README.md app/bootstrap/resources/mappings/documents.v1.json`
      shows 25000 in 2.2, 2.4, 6.7, the README and the mapping, and "Not
      fixed yet" is gone.
- [ ] `grep -n "DOCUMENT_CONTENT_MAX_CHARS" README.md .env.example` lists
      it.
- [ ] `grep -n "max_chunk_limit" meta/research/2026-12-01-search-api-architecture.md`
      shows the 2.4 paragraph and the 8.7 bullet.
- [ ] `make check` passes.
- [ ] `git -C F:/Nevis-lanes/laneB status --porcelain` shows only this
      ticket's files:
  - the plan and the validation;
  - `app/schemas/text.py`, `app/schemas/clients.py` and
    `app/schemas/documents.py`;
  - `app/config.py` and `.env.example`;
  - the `documents` mapping;
  - `app/repositories/__init__.py` and `app/repositories/documents.py`;
  - `tests/fakes.py`, `tests/unit/test_config.py`,
    `tests/unit/test_document_schemas.py`,
    `tests/unit/test_documents_repository.py` and
    `tests/integration/test_documents_repository.py`;
  - the design, the README and the epic.

#### Manual Verification

- [ ] None.

---

## Testing Strategy

### Unit Tests

- **Schemas:**
  - each limit at its maximum and one over, the message naming the limit
    and not the text;
  - blank and invisible-only text, missing, unknown and wrongly typed
    fields;
  - NFC, the cap counted as sent and after NFC, and the largest compact
    body;
  - `Document`'s six keys, `created_at` in UTC, the OpenAPI schema.
- **Settings:** the default, environment values, invalid values, and the
  body and token checks at their boundaries, naming both settings.
- **Repository:**
  - the call's index, ID, body and `refresh`;
  - every recorded OpenSearch failure mapped to `DependencyUnavailable`,
    chained, with only safe fields;
  - the timeout's reason;
  - the fake agreeing with the repository.

### Integration Tests

On `nevis-test`:

- the mapping's token limit;
- a saved document chunked, embedded and found at once;
- both worst-case shapes at the cap stored (one-letter words 84 chunks;
  CJK 100, with the known fold);
- a real ingest failure (the token limit) refused and not stored;
- a duplicate ID refused.

### Manual Testing Steps

- None (0043).

## Performance Considerations

- A save at the cap took 2.8–4.0 s for one-letter words and 3.7–3.9 s for
  CJK (probe), inside `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (15).
- The ML memory breaker is the risk, not time. One 169-chunk document took
  the heap from 49% to 84%. The 100-chunk documents of probe 1 (six in a
  row) didn't trip it. Keeping `max_chunk_limit` at 100 caps the work per
  document at 100 embeddings.

## Migration Notes

- One new setting with a default; an existing `.env` needs no change.
- **The `documents` mapping changes without a schema version bump** (1.2:
  everything stays at version 1 during development).
  - A new `documents-v1` gets the limit.
  - An existing one, such as the dev stack's, keeps 10,000 until
    `make clean` or the `PUT documents-v1/_settings` in the README. The
    setting is dynamic (0032 validation follow-up).
  - The startup check doesn't notice the difference.
  - Not done to the shared dev stack in this ticket. The end summary asks
    the user to run one before 0043's checks on the dev stack.
- `nevis-test` is created fresh for each integration run, so it always has
  the limit.

## References

- Ticket: `meta/tickets/0042-document-schemas-and-repository.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md` (Drafting Notes: NFC on
  write; Assumptions)
- Spikes: `meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md`
  (question 5, the outcomes table, "What the follow-up tickets take"),
  `meta/validations/2026-12-08-0032-opensearch-write-path-behaviour.md`
  (the token-limit follow-up),
  `meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md`
  (Recommendation for 0041 and 0042)
- Planning probes: `C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneB\p42\`
  (`out-01.txt` to `out-13.txt` and the scripts)
- Run log: `meta/notes/unattended-run-log.md` (0026 WSL idle; 0035, 0036
  recording rules; 0038 email key and text rules; 0041 `\u` escapes)
- PRs: `meta/prs/0036-request-body-limit-and-route-guards.md`,
  `meta/prs/0037-domain-errors-as-problem-details.md`,
  `meta/prs/0038-client-schemas.md`, `meta/prs/0041-ollama-summariser.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 1.3,
  2.2, 2.4, 3.2, 3.3, 5.2, 6.2, 6.7, 7.1, 7.3, 8.7)
- Decisions: `meta/decisions/ADR-0005-unified-search-response.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Code: `app/schemas/clients.py`, `app/config.py:100-141`,
  `app/services/errors.py`, `app/main.py:20-66`,
  `app/bootstrap/indices.py`, `app/bootstrap/steps/indices.py`,
  `app/bootstrap/resources/mappings/documents.v1.json`,
  `app/bootstrap/resources/pipelines/documents-ingest.v1.json`,
  `tests/fakes.py:254-264`, `tests/integration/conftest.py`,
  `tests/integration/test_indices.py:88-107`, `tests/unit/test_config.py`
