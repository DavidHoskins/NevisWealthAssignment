---
date: "2026-12-07T15:00:00+00:00"
type: plan
skill: create-plan
ticket: "0017"
status: complete
---

# 0017: Ingest and Search Pipelines Implementation Plan

## Overview

Add startup steps 4 and 5 of design 1.2:

- **Step 4, `ensure_ingest_pipeline`:** `documents-ingest` (2.4): script,
  `text_chunking`, `text_embedding`, `remove`.
- **Step 5, `ensure_search_pipeline`:** `documents-hybrid` (2.5):
  `neural_query_enricher`, then `normalization-processor`.

Both pipelines are versioned JSON files in
`app/bootstrap/resources/pipelines/`. Each has `"version": 1` and a
`<MODEL_ID>` placeholder, which the step replaces with the model ID that
step 3 left on `StartupContext`. Each step:

- reads the pipeline;
- if it's missing, creates it;
- if it's at version 1 with the deployed model ID, leaves it alone;
- otherwise stops startup with an error that gives the fix.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first:** the agent writes the failing unit and
  integration tests, runs them through `make` and keeps the output, all
  before any production code. It also runs Phase 3's "before" commands.
- **Phase 2** is the code, until `make check` and `make test-integration`
  pass, and then the documentation.
- **Phase 3 is checked by commands:** on the dev stack, `make up` creates
  both pipelines, and a second `make up` finds them unchanged. A search
  pipeline at version 2 stops the api.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0017-ingest-and-search-pipelines.md`.

## Current State Analysis

- `app/bootstrap/checks.py` (0015, 0016) holds the framework and steps 1–3:
  - the framework: `StartupCheckError`, `NotReady`, `StartupContext`
    (mutable, with `embedding_model_id: str | None = None`), `Step`,
    `poll_until`, `request(action, call)`, `run_startup_check`;
  - steps 1–3: `wait_for_cluster_health`, `ensure_ml_node_setting`,
    `ensure_embedding_model`;
  - `STEPS = (wait_for_cluster_health, ensure_ml_node_setting,
    ensure_embedding_model)`.

  `request` turns any `TransportError`, including 404, into a chained
  `StartupCheckError("OpenSearch failed to <action>: HTTP <status>: …")`.
- `app/main.py` imports `STEPS` from `checks`. It needs no change.
- `app/bootstrap/resources/` doesn't exist yet. The runtime image copies
  `app/` whole (`COPY app ./app`), and `.dockerignore` doesn't exclude it.
- `tests/unit/fakes.py`: `FakeCluster` is patched onto a real
  `AsyncOpenSearch` by the `fake_cluster` fixture in
  `tests/unit/conftest.py`. It has scripted `health`, a settings dict, and
  `FakeMLCommons`. Errors are injected in three ways: `Script` replies,
  `ml.errors[...]` (checked only by search, register and deploy), and
  `settings_error` (0016 review 1, comment 22).
- `tests/unit/test_checks.py::test_the_steps_follow_the_design_order` pins
  `STEPS` to three steps.
- `tests/unit/test_main.py::test_create_app_runs_the_default_steps` runs
  `STEPS` against the default fake and asserts that nothing is written.
- `tests/integration/test_embedding_model.py`:
  - has its own `opensearch` client fixture (comment 11: move it to the
    conftest when 0017 needs it);
  - `without_the_embedding_model` undeploys and deletes the model and
    clears the setting;
  - both tests run the full `STEPS`.

  `tests/integration/test_startup_check.py` runs the lifespan with `STEPS`.
- The dev stack (`nevis`) has no ingest or search pipelines (checked
  2026-12-07: `GET _ingest/pipeline` and `GET _search/pipeline` are both
  `{}`). The 0009 MiniLM `s1MdTKIBsNrceW0Dntz3` is deployed.

### Key Discoveries

Probed on 2026-12-07 in a throwaway compose project (`nevis-probe17`,
`docker-compose.yml` plus `docker-compose.test.yml`, removed with
`down -v`). The probe ran the app's own `STEPS` for a model ID, then used
opensearch-py from the `tools` image. The scripts are in the session
scratchpad (`s17/probe.py`, `s17/probe2.py`), not the repo.

- **A search pipeline's `version` is stored and read back (0012's open
  point).**
  - `GET _search/pipeline/documents-hybrid` returned `"version": 1` as an
    integer, and a pipeline put with `version` 2 reads back 2.
  - Without `version`, the GET has no `version` key.
  - A non-integer is rejected: `400 parse_exception "[version] property
    cannot be converted to an int [one]"`.
  - Ingest pipelines behave the same.
  - So both pipelines carry the version in `version`, not in
    `description` (the ticket's assumption).
- **GET returns exactly what was PUT:**
  `get_pipeline(id=…)["documents-ingest"] == body` and
  `search_pipeline.get(id=…)["documents-hybrid"] == body`, both `True`.
- **A missing pipeline is `NotFoundError` (404)** for both `GET`s. `DELETE`
  of a missing pipeline is 404 too.
- **PUT is an unchecked upsert.**
  - It overwrites an existing pipeline without complaint.
  - It accepts a `model_id` that doesn't exist (`"no-such-model"`, for both
    kinds).
  - So only the step's own check catches a stale or wrong model ID.
- **Deleting a model isn't blocked by pipelines that reference it.**
  `DELETE _plugins/_ml/models/<id>` answered `deleted` while both
  pipelines named it. So the integration fixture that removes the model
  must remove the pipelines too, or the next run finds them with a stale ID.
- **`_simulate` of the ingest pipeline** worked on a 403-word document
  (title "Quarterly energy statement" plus 400 words of plain words without
  punctuation). The result:
  - 4 chunks, of 150, 150, 150 and 43 words (whitespace split). The stride
    is 120: 150 tokens less the 20% overlap.
  - The first chunk starts with the title, then `"\n\n"`.
  - `embedding_chunks_vector` holds 4 objects `{"knn": [384 floats]}`.
  - `_source` keys: `content`, `embedding_chunks`,
    `embedding_chunks_vector`, `title`. There is no `embedding_source`.
- **The client API** (opensearch-py 3.2):
  - `client.ingest.get_pipeline(id=)`, `put_pipeline(id=, body=)`,
    `delete_pipeline(id=)`, `simulate(body=, id=)`;
  - `client.search_pipeline.get(id=)`, `put(id=, body=)`, `delete(id=)`.
- **The `script` line:** in the JSON file it's
  `"ctx.embedding_source = ctx.title + '\n\n' + ctx.content"`. The JSON
  escape `\n` puts real newline characters inside Painless's single
  quotes, which Painless accepts. The 0012 note's `'\\n\\n'` fails to
  compile (corrected in 0013).

### 0016 review comments left for 0017+

| Item | Decision |
|---|---|
| 11. The integration test bypasses the `opensearch_url` fixture | **In scope.** The `opensearch` client fixture moves to `tests/integration/conftest.py` and takes `opensearch_url`. Both integration files use it. |
| 17. `checks.py` holds every resource | **Partly.** The pipeline resources (names, files, where the model ID sits, filling it in and reading it back) go in a new pure module, `app/bootstrap/pipelines.py`. The two steps, which do the I/O, stay in `checks.py` next to `STEPS`. A module per step, importing the framework from `checks.py` while `checks.py`'s `STEPS` imports the steps, would be an import cycle. Fixing that means moving `STEPS` and the runner, a refactor of 0015–0016 code that isn't this ticket's subject. |
| 22. The fakes script errors and replies three ways | **In scope**, since 0017 extends the fakes. One `FakeCluster.errors` dict, keyed by the client method's dotted name (`"cluster.get_settings"`, `"plugins.ml.register_model"`, `"ingest.get_pipeline"`, `"search_pipeline.put"`, …), is checked first by every fake method. `settings_error` and `ml.errors` go. `Script` stays for replies over time (health, tasks, model states). |
| 7, 9, 18, 24 (and round 2's 8) | **Not here.** None is touched by pipelines. |
| 20. The integration tests run the full `STEPS` | **Unchanged** (on purpose, `c2d1c11`). The full `STEPS` now includes steps 4–5, so `without_the_embedding_model` also removes the pipelines (see Key Discoveries). |

## Desired End State

```
app/bootstrap/resources/pipelines/documents-ingest.v1.json   new: 2.4, version 1, <MODEL_ID>
app/bootstrap/resources/pipelines/documents-hybrid.v1.json   new: 2.5, version 1, <MODEL_ID>
app/bootstrap/pipelines.py                    new: Pipeline, INGEST_PIPELINE, SEARCH_PIPELINE
app/bootstrap/checks.py                       + request(missing_ok=), ensure_pipeline,
                                              ensure_ingest_pipeline, ensure_search_pipeline;
                                              STEPS has 5 steps
tests/unit/fakes.py                           + FakePipelines (ingest, search); one errors dict
tests/unit/conftest.py                        patches the four pipeline methods
tests/unit/test_pipelines.py                  new: the files and Pipeline
tests/unit/test_checks.py                     + steps 4–5; order test; errors dict
tests/unit/test_main.py                       default steps create both pipelines
tests/integration/conftest.py                 + opensearch, without_the_pipelines fixtures
tests/integration/test_embedding_model.py     shared fixtures; also removes the pipelines
tests/integration/test_pipelines.py           new: empty cluster, second run, _simulate
README.md                                     Startup check: steps 4–5
meta/research/2026-12-01-search-api-architecture.md   1.2 rows 4–5, Versioning,
                                              Concurrent starts; 6.1 layout
```

- On an empty cluster, the api creates `documents-ingest` and
  `documents-hybrid` at version 1, with the deployed model ID, and logs
  `Created ingest pipeline documents-ingest version 1 with model <id>` (and
  the same for the search pipeline).
- On a second start it writes nothing. It logs `Found ingest pipeline
  documents-ingest at version 1 with model <id>` (and the same for the
  search pipeline).
- These stop startup with a `StartupCheckError` that names the pipeline,
  what was found, what was expected, and the `DELETE` that fixes it:
  - another version, or none;
  - another model ID, or none;
  - a missing model ID on the context.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- Indices and aliases, and the `default_pipeline` settings that tie the
  pipelines to `documents-v1` (0018).
- Comparing the whole stored definition. The ticket and 1.2 make the
  version (plus the model ID) the contract. During development, a changed
  file means a wiped cluster or a deleted pipeline (1.2).
- Updating a pipeline in place on a mismatch, or deleting it. The error
  says what to run (ADR-0008, ticket).
- Reindexing after a pipeline change (future migrations, 1.2).
- Moving steps 1–3 out of `checks.py` (comment 17, above).
- The 0016 comments marked "not here" above.
- Security: `nevis_app` already lists getting and putting pipelines (8.5).

## Implementation Approach

### The resource module

`app/bootstrap/pipelines.py` (pure, no I/O but reading its own file):

```python
RESOURCES = Path(__file__).parent / "resources" / "pipelines"


@dataclass(frozen=True)
class Pipeline:
    name: str
    kind: str
    processors: str
    processor: str
    field: str
    version: int = 1

    @property
    def label(self) -> str:
        return f"{self.kind} pipeline {self.name}"

    @property
    def path(self) -> str:
        return f"_{self.kind}/pipeline/{self.name}"

    @property
    def file(self) -> Path:
        return RESOURCES / f"{self.name}.v{self.version}.json"

    def template(self) -> dict[str, Any]: ...
    def definition(self, model_id: str) -> dict[str, Any]: ...
    def model_ids(self, body: dict[str, Any]) -> list[str]: ...


INGEST_PIPELINE = Pipeline(
    name="documents-ingest",
    kind="ingest",
    processors="processors",
    processor="text_embedding",
    field="model_id",
)
SEARCH_PIPELINE = Pipeline(
    name="documents-hybrid",
    kind="search",
    processors="request_processors",
    processor="neural_query_enricher",
    field="default_model_id",
)
```

- `template()` reads the file (UTF-8) on each call. That's cheap, and the
  template can never be mutated between calls.
- `definition(model_id)`: the template, with `field` set to `model_id` in
  every `processor` entry of the `processors` list.
- `model_ids(body)`: `[entry[processor][field] for entry in
  body.get(processors, []) if processor in entry]`. It reads both the
  file's template and a pipeline read back from the cluster.

### The steps

In `app/bootstrap/checks.py`:

```python
async def request(action: str, call: Awaitable[Any], *, missing_ok: bool = False) -> Any:
    try:
        return await call
    except NotFoundError:
        if missing_ok:
            return None
        raise ...
    except TransportError as error:
        raise StartupCheckError(...) from error
```

`missing_ok` returns `None` on a 404 instead of failing. Every other
error, and a 404 without `missing_ok`, keeps today's message.

```python
async def ensure_ingest_pipeline(context: StartupContext) -> None:
    ingest = context.opensearch.ingest
    await ensure_pipeline(context, INGEST_PIPELINE, ingest.get_pipeline, ingest.put_pipeline)


async def ensure_search_pipeline(context: StartupContext) -> None:
    pipelines = context.opensearch.search_pipeline
    await ensure_pipeline(context, SEARCH_PIPELINE, pipelines.get, pipelines.put)
```

`ensure_pipeline(context, pipeline, get, put)`:

1. `context.embedding_model_id` is `None`: fail with `<Label> needs the
   embedding model ID, which step 3 sets`. Nothing is read.
2. `found = await request(f"read the {label}", get(id=name),
   missing_ok=True)`.
3. If it's `None`: `await request(f"create the {label}", put(id=name,
   body=pipeline.definition(model_id)))`, then log at `INFO`: `Created
   <label> version <v> with model <id>`.
4. Otherwise take `body = found[name]`:
   - `body.get("version") != pipeline.version`: fail with `<Label> is at
     version <found or "no version">, expected <v>. Delete it with DELETE
     <path> and restart to create version <v>.`
   - `pipeline.model_ids(body) != [model_id]`: fail with `<Label> uses
     model <found, or "none">, expected the deployed embedding model <id>
     (it was registered again). Delete it with DELETE <path> and restart
     to recreate it.`
   - Otherwise log at `INFO`: `Found <label> at version <v> with model <id>`.

`STEPS` gains `ensure_ingest_pipeline, ensure_search_pipeline`, in the
order of 1.2. The wording is a guide. The tests pin the names, the
versions, the IDs, the `DELETE` path and the log lines.

A race between two first starts writes the same body twice (PUT is an
upsert). The result is the same, so no "already exists" handling is
needed. 1.2's "Concurrent starts" records this.

### The files

`documents-ingest.v1.json` (0012 and 0022's working definition; only the
model ID becomes the placeholder):

```json
{
  "description": "documents-ingest v1",
  "version": 1,
  "processors": [
    {"script": {"source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}},
    {"text_chunking": {
      "algorithm": {"fixed_token_length": {"token_limit": 150, "overlap_rate": 0.2}},
      "field_map": {"embedding_source": "embedding_chunks"}}},
    {"text_embedding": {
      "model_id": "<MODEL_ID>",
      "field_map": {"embedding_chunks": "embedding_chunks_vector"}}},
    {"remove": {"field": "embedding_source"}}
  ]
}
```

`documents-hybrid.v1.json`:

```json
{
  "description": "documents-hybrid v1",
  "version": 1,
  "request_processors": [
    {"neural_query_enricher": {"default_model_id": "<MODEL_ID>"}}
  ],
  "phase_results_processors": [
    {"normalization-processor": {
      "normalization": {"technique": "min_max"},
      "combination": {"technique": "arithmetic_mean",
                      "parameters": {"weights": [0.3, 0.7]}}}}
  ]
}
```

The weights follow the `hybrid` sub-queries: lexical first, semantic second
(4.3). The `description` is for readers. The step checks `version`.

---

## Phase 1: Failing Tests (tested first)

### Overview

Write every test below, run them through `make` and record the failures,
all before any production code. Also run Phase 3's "before" commands.

### Changes Required

#### 1. Fakes

**File**: `tests/unit/fakes.py`, `tests/unit/conftest.py`

- **`FakePipelines`:**
  - a `pipelines: dict[str, dict]`, a `reads: list[str]` and a
    `writes: list[tuple[str, dict]]`;
  - `get(*, id)` records the read and returns `{id: copy}`, or raises
    `NotFoundError(404, "resource_not_found_exception", {})`;
  - `put(*, id, body)` records the write and stores a copy.
- **`FakeCluster` gains `ingest` and `search_pipeline`**, both
  `FakePipelines`. They start **empty**, as on a fresh cluster. So
  `fakes.py` doesn't import `app.bootstrap.pipelines`, and the unit
  conftest still loads before that module exists (a useful red run, see
  below).
- **One `errors` dict on `FakeCluster`** (comment 22). Every fake method,
  scripted or not, starts with `self.fail_if_set("<dotted name>")`.
  `FakeMLCommons` and `FakePipelines` share the dict.
  - `settings_error` is replaced by `errors["cluster.get_settings"]`.
  - `ml.errors["register_model"]` is replaced by
    `errors["plugins.ml.register_model"]`.
- **`conftest.py`** patches `client.ingest.get_pipeline` and
  `put_pipeline`, and `client.search_pipeline.get` and `put`, with the
  fake's methods.

#### 2. The pipeline resources

**File**: `tests/unit/test_pipelines.py` (new)

- `test_the_ingest_pipeline_file_follows_the_design`: `INGEST_PIPELINE.template()`
  equals the literal above (script line, `fixed_token_length` 150 / 0.2 →
  `embedding_chunks`, `text_embedding` → `embedding_chunks_vector` with
  `<MODEL_ID>`, `remove` `embedding_source`). The Python literal for the
  script is `"ctx.embedding_source = ctx.title + '\n\n' + ctx.content"`.
- `test_the_search_pipeline_file_follows_the_design`: `SEARCH_PIPELINE.template()`
  equals the literal above (`neural_query_enricher` with `<MODEL_ID>`,
  `min_max`, `arithmetic_mean`, weights `[0.3, 0.7]`).
- `test_each_pipeline_file_is_named_after_its_version`, parametrized over
  both: `file.name == f"{name}.v1.json"`, `template()["version"] ==
  version == 1`.
- `test_the_definition_fills_in_the_model_id`, parametrized:
  - `model_ids(definition("model-a")) == ["model-a"]`;
  - `model_ids(template()) == ["<MODEL_ID>"]`;
  - the definition equals the template except at that one field;
  - a second call with `"model-b"` isn't affected by the first.
- `test_model_ids_of_a_body_without_the_processor_is_empty`, parametrized:
  `model_ids({"version": 1}) == []`.
- `test_the_label_and_path_name_the_pipeline`: `"ingest pipeline
  documents-ingest"`, `"_ingest/pipeline/documents-ingest"`, `"search
  pipeline documents-hybrid"`, `"_search/pipeline/documents-hybrid"`.

#### 3. The steps

**File**: `tests/unit/test_checks.py` (same conventions as 0016: short
delays, `short_timeout`, logs from `app.bootstrap.checks`). A
`PIPELINE_CASES` parametrization runs each test for `(ensure_ingest_pipeline,
INGEST_PIPELINE, "ingest")` and `(ensure_search_pipeline, SEARCH_PIPELINE,
"search_pipeline")`, ids `ingest` and `search`. The context is built with
`embedding_model_id=DEPLOYED_MODEL_ID`.

- `test_a_missing_pipeline_is_created_with_the_deployed_model_id`
  [ingest, search]:
  - the fake has no pipeline;
  - one write: `(name, definition(DEPLOYED_MODEL_ID))`;
  - an `INFO` record `Created <label> version 1 with model
    minilm-deployed`;
  - the other kind's fake has no writes.

  **AC1, unit side.**
- `test_a_pipeline_at_version_1_with_the_deployed_model_is_left_untouched`
  [ingest, search]: the fake holds `definition(DEPLOYED_MODEL_ID)`. No
  write, and an `INFO` record `Found <label> at version 1 with model
  minilm-deployed`. **AC2, unit side.**
- `test_a_pipeline_at_another_version_stops_startup`, over [ingest,
  search] × [`2`, no `version` key]. The error names the label, the found
  version (`2` or `no version`), the expected 1, and `DELETE <path>`. No
  write. **AC3.**
- `test_a_pipeline_with_another_model_id_stops_startup`, over [ingest,
  search] × [`definition("old-model")`, the definition without its model
  processor]:
  - the error names the label, `old-model` (or `none`),
    `minilm-deployed`, and `DELETE <path>`;
  - no write.

  **AC3.**
- `test_a_pipeline_step_without_the_model_id_stops_startup`
  [ingest, search]: `embedding_model_id=None`. The error names the label
  and step 3. Nothing is read or written (`reads` and `writes` empty).
- `test_an_opensearch_error_while_reading_a_pipeline_stops_startup`
  [ingest, search]: `errors["<kind>.get…"] = TransportError(500, …)` gives
  a `StartupCheckError` matching `read the <label>.*500`, chained.
- `test_an_opensearch_error_while_creating_a_pipeline_stops_startup`
  [ingest]: `errors["ingest.put_pipeline"] = RequestError(400, …)` gives a
  `StartupCheckError` matching `create the ingest pipeline.*400`, chained.
- `test_the_steps_follow_the_design_order`: `STEPS ==
  (wait_for_cluster_health, ensure_ml_node_setting,
  ensure_embedding_model, ensure_ingest_pipeline, ensure_search_pipeline)`.
- `test_an_opensearch_error_while_reading_the_setting_stops_startup` and
  `test_an_opensearch_error_while_registering_stops_startup` switch to the
  `errors` dict. Their assertions don't change.

#### 4. The lifespan

**File**: `tests/unit/test_main.py`

`test_create_app_runs_the_default_steps`:

- with the default fake, health is called once;
- no setting, register or deploy is written;
- each pipeline fake has exactly one write, of its name, holding the
  model ID `minilm-deployed`.

It's checked through `writes` and the processor field directly, not
through `app.bootstrap.pipelines`, so it fails today on its assertion
rather than on an import.

#### 5. Integration

**File**: `tests/integration/conftest.py`

- `opensearch` (moved from `test_embedding_model.py`) opens
  `AsyncOpenSearch(hosts=[opensearch_url])` with `async with`.
- `without_the_pipelines` deletes `documents-ingest` and
  `documents-hybrid`, ignoring `NotFoundError`.

**File**: `tests/integration/test_embedding_model.py`

- It uses the shared `opensearch` fixture.
- `without_the_embedding_model` depends on `without_the_pipelines`, since
  pipelines left with the deleted model's ID would fail the next run
  (deleting the model isn't blocked by them; Key Discoveries).

**File**: `tests/integration/test_pipelines.py` (new). It imports only
`STEPS`, `StartupContext` and `run_startup_check`, not
`app.bootstrap.pipelines`. It checks the stored pipelines from first
principles, as `test_embedding_model.py` keeps its model query
independent. It runs after `test_embedding_model.py` (file order), so the
model is already deployed.

- `test_an_empty_cluster_gets_both_pipelines_at_version_1_with_the_deployed_model`
  uses `without_the_pipelines`. After `STEPS`:
  - `GET _ingest/pipeline/documents-ingest` has `version` 1 and exactly
    one `text_embedding` processor, whose `model_id` is
    `context.embedding_model_id`;
  - `GET _search/pipeline/documents-hybrid` has `version` 1 and exactly
    one `neural_query_enricher`, whose `default_model_id` is that ID;
  - its `normalization-processor` weights are `[0.3, 0.7]`;
  - the logs hold both `Created … version 1 with model <id>` lines.

  **AC1.**
- `test_a_second_run_leaves_both_pipelines_untouched`:
  - runs `STEPS` (so it passes alone too) and keeps both `GET` responses;
  - runs `STEPS` again with a new context;
  - both responses are equal before and after;
  - the second run's logs hold both `Found … at version 1 with model <id>`
    lines and no `Created`.

  **AC2.**
- `test_simulating_the_ingest_pipeline_on_a_400_word_document_gives_chunks_and_vectors`:
  - runs `STEPS`, then `ingest.simulate(id="documents-ingest", body=…)` on
    one document: title `Quarterly energy statement`, and a `content` of
    400 plain words (a fixed word list cycled; no punctuation, so the
    standard tokenizer and `split()` agree);
  - from `_source`, asserts:
    - every chunk has at most 150 words;
    - the word counts are exactly `[150, 150, 150, 43]` (pins
      `token_limit` and the 20% overlap);
    - chunk 2's first 30 words are chunk 1's last 30;
    - chunk 1 starts with `"Quarterly energy statement\n\n"` (the script);
    - `embedding_chunks_vector` has one `{"knn": …}` per chunk, each of
      384 floats;
    - there is no `embedding_source`.

  **AC4.**

### Tests → acceptance criteria

| Test | Criterion |
|---|---|
| `test_an_empty_cluster_gets_both_pipelines_at_version_1_with_the_deployed_model` (integration) | AC1 |
| `test_a_missing_pipeline_is_created_with_the_deployed_model_id[ingest, search]`, `test_create_app_runs_the_default_steps` | AC1, unit side |
| `test_a_second_run_leaves_both_pipelines_untouched` (integration) | AC2 |
| `test_a_pipeline_at_version_1_with_the_deployed_model_is_left_untouched[ingest, search]` | AC2, unit side (no write) |
| `test_a_pipeline_at_another_version_stops_startup`, `test_a_pipeline_with_another_model_id_stops_startup` | AC3 |
| `test_simulating_the_ingest_pipeline_on_a_400_word_document_gives_chunks_and_vectors` (integration) | AC4 |
| `test_the_ingest_pipeline_file_follows_the_design`, `test_the_search_pipeline_file_follows_the_design` | requirements: the two files' processors, weights |
| `test_each_pipeline_file_is_named_after_its_version`, `test_the_definition_fills_in_the_model_id`, `test_model_ids_of_a_body_without_the_processor_is_empty`, `test_the_label_and_path_name_the_pipeline` | requirement "version 1, model ID filled in at startup" |
| `test_a_pipeline_step_without_the_model_id_stops_startup`, `test_an_opensearch_error_while_reading_a_pipeline_stops_startup`, `test_an_opensearch_error_while_creating_a_pipeline_stops_startup` | ADR-0008 clear error |
| `test_the_steps_follow_the_design_order` | 1.2 order |
| Phase 3 commands | the epic's `make up` criteria for steps 4–5 |

### Commands (agent runs, records)

```bash
make test-unit
make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools'
printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0017-addopts.yml
make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0017-addopts.yml'
rm /tmp/nevis-0017-addopts.yml
make lint
```

`TOOLS=` doesn't reach `make test-integration`, which runs pytest through
`TEST_COMPOSE`. So the flag goes in a throwaway compose override, as in
0015 and 0016. The `STEPS` order test keeps the form
`assert (...) == checks.STEPS` (0016's `SIM300`).

Expected:

- `make test-unit` is interrupted at collection (exit 2):
  - `test_checks.py`: `ImportError: cannot import name
    'ensure_ingest_pipeline'`;
  - `test_pipelines.py`: `ModuleNotFoundError: No module named
    'app.bootstrap.pipelines'`.
- The second run (exit 1):
  - the same two collection errors;
  - `test_main.py::test_create_app_runs_the_default_steps` fails (no
    pipeline writes);
  - every other unit test passes, including the 0016 tests on the `errors`
    dict.
- The integration red run (exit 1 or 2, recorded either way):
  - the same unit collection errors;
  - `test_pipelines.py`'s three tests fail with `NotFoundError` (404),
    since no step creates the pipelines;
  - `test_embedding_model.py`, `test_stack.py` and `test_startup_check.py`
    pass.
- `make lint` may fail only on `I001` for the missing imports (as in
  0014–0016). It's recorded either way.

### Success Criteria

#### Automated Verification:

- [x] The red runs above are recorded with their output and exit codes.
- [x] `git status --porcelain app/` is empty (no production code yet).

#### Before state for Phase 3 (agent runs, records)

- [x] Phase 3's "before" block, run now:
  - the api log has no pipeline line;
  - both `GET`s answer 404.

---

## Phase 2: Steps 4 and 5, Files and Documentation (implementation)

### Overview

Write the code until every Phase 1 test passes, then run `make check` and
`make test-integration`. Then update the documentation.

### Changes Required

#### 1. Pipeline files

**Files**: `app/bootstrap/resources/pipelines/documents-ingest.v1.json`,
`app/bootstrap/resources/pipelines/documents-hybrid.v1.json`, as in the
Implementation Approach. LF line endings (`.gitattributes`).

#### 2. Resource module

**File**: `app/bootstrap/pipelines.py`: `Pipeline`, `INGEST_PIPELINE`,
`SEARCH_PIPELINE`, as in the Implementation Approach.

#### 3. Steps

**File**: `app/bootstrap/checks.py`:

- `request(..., missing_ok=False)`;
- `ensure_pipeline`, `ensure_ingest_pipeline`, `ensure_search_pipeline`;
- `STEPS` with five steps.

The client methods are typed `Callable[..., Awaitable[Any]]`. Strict mypy
stays clean.

#### 4. README

In the "Startup check" section, add:

> 4. It creates the ingest pipeline `documents-ingest` (chunks of 150
>    words with 20% overlap, each embedded) if it's missing, with the
>    embedding model's ID filled in.
> 5. It creates the search pipeline `documents-hybrid` (sets the model for
>    `neural` queries, then combines lexical and semantic scores 0.3 /
>    0.7) the same way.
>
> Both are versioned files in `app/bootstrap/resources/pipelines/`. A
> pipeline that exists is checked, not rewritten. If its version or its
> model ID differs, the api stops, and the error gives the `DELETE` that
> lets the next start recreate it. That happens, for example, after the
> embedding model was removed and registered again.

#### 5. Design

**File**: `meta/research/2026-12-01-search-api-architecture.md` (listed in
the end summary under `/orchestrate`)

- **1.2 rows 4–5**, as the ticket's requirements read:
  - Missing: `create, with the deployed model ID filled in`.
  - Exists: `check the version and the model ID; leave it untouched`.
  - Unexpected: `another version, or another model ID (the model was
    registered again): fail; the error gives the DELETE that lets the next
    start recreate it`.
- **1.2 Versioning:** "pipelines in a version tag in their `description` or
  `version` field" becomes "pipelines in their `version` field (both kinds
  store and return it; checked in 0017)".
- **1.2 Concurrent starts:** add "Pipelines have no create-only call: a
  race writes the same definition twice, with the same result."
- **6.1 layout:** under `bootstrap/`, add
  `pipelines.py # the pipeline files: fill in the model ID, read back version and model ID`.

### Success Criteria

#### Automated Verification:

- [x] `make test-unit` passes (exit 0).
- [x] `make check` passes: lint, strict mypy, unit and component tests,
      coverage at least 90% (exit 0).
- [x] `make test-integration` passes: the three new tests and the five
      existing ones (exit 0). AC1, AC2, AC4.
- [x] `grep -n "version tag" meta/research/2026-12-01-search-api-architecture.md`
      finds no row 4 or 5 line and no Versioning line.

---

## Phase 3: `make up` Creates, Then Finds, Both Pipelines; a Mismatch Stops the api (commands)

### Overview

This is the dev-stack behaviour the epic asks for: pipelines created on
the first start, found on the next, and a mismatch stopping the api. Each
block runs as one script in one `wsl` call, starting with `make up`.
`wait_api` waits until the api container logs either outcome.

### Before (in Phase 1)

```bash
OS=http://127.0.0.1:9200
wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose logs api 2>&1 | grep -E 'app.bootstrap|Application startup'
curl -s -o /dev/null -w 'ingest HTTP %{http_code}\n' $OS/_ingest/pipeline/documents-ingest
curl -s -o /dev/null -w 'search HTTP %{http_code}\n' $OS/_search/pipeline/documents-hybrid
```

Expected: `Startup check passed`, no pipeline line, and both 404.

### After (Phase 2 done)

```bash
OS=http://127.0.0.1:9200
MODEL=s1MdTKIBsNrceW0Dntz3
wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed|Application startup'
curl -s $OS/_ingest/pipeline/documents-ingest | tee /tmp/nevis-0017-ingest.json; echo
curl -s $OS/_search/pipeline/documents-hybrid | tee /tmp/nevis-0017-search.json; echo
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed|Application startup'
curl -s $OS/_ingest/pipeline/documents-ingest | diff - /tmp/nevis-0017-ingest.json && echo "ingest unchanged"
curl -s $OS/_search/pipeline/documents-hybrid | diff - /tmp/nevis-0017-search.json && echo "search unchanged"

python3 -c 'import json; b = json.load(open("/tmp/nevis-0017-search.json"))["documents-hybrid"]; b["version"] = 2; print(json.dumps(b))' \
  | curl -s -XPUT $OS/_search/pipeline/documents-hybrid -H 'Content-Type: application/json' -d @-; echo
docker compose up -d --no-deps --force-recreate api; echo "exit $?"
wait_api; echo "exit $?"
docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
docker compose logs api 2>&1 | grep -E 'StartupCheckError|Application startup'

curl -s -XDELETE $OS/_search/pipeline/documents-hybrid; echo
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed'
curl -s $OS/_search/pipeline/documents-hybrid | diff - /tmp/nevis-0017-search.json && echo "search recreated as before"
rm /tmp/nevis-0017-ingest.json /tmp/nevis-0017-search.json
git status --porcelain
```

### Success Criteria

#### Automated Verification (agent runs, results recorded):

- [x] Before (Phase 1): no pipeline line, both `GET`s 404.
- [x] After, first `make up`: the log shows `Created ingest pipeline
      documents-ingest version 1 with model s1MdTKIBsNrceW0Dntz3`, then the
      same for `search pipeline documents-hybrid`, then `Startup check
      passed`. Both `GET`s show `"version":1` and the model ID.
- [x] After, second `make up`: both `Found … at version 1 with model
      s1MdTKIBsNrceW0Dntz3` lines, no `Created`, and both definitions are
      unchanged (`diff` silent).
- [x] With the search pipeline at version 2: the api is `exited` with code
      3, and the log shows a `StartupCheckError` naming `search pipeline
      documents-hybrid`, version 2, expected 1 and `DELETE
      _search/pipeline/documents-hybrid`, then `Application startup
      failed`.
- [x] After the `DELETE` and `make up`: the api is `running`, the log shows
      `Created search pipeline documents-hybrid …`, and the definition
      equals the first one. The dev stack is left this way.
- [x] `git status --porcelain` lists only the files in "Desired End State",
      this plan and the validation file.

#### Manual Verification:

- [x] The user sees the decisions and the design edits in the end-of-ticket
      summary.

---

## Testing Strategy

### Unit tests

- `pipelines.py` without fakes: both files against the design, the
  version in the name, filling in and reading back the model ID.
- Steps 4–5 against `FakePipelines`, each for both pipelines: missing,
  matching, another version (or none), another model ID (or none), no
  model ID on the context, read and create errors.
- The order of `STEPS`, and the lifespan on the default fake.

### Integration tests

- An empty cluster gets both pipelines, a second run changes nothing, and
  `_simulate` on a 400-word document gives the designed chunks and
  vectors.
- The existing model tests keep passing with the pipeline cleanup added to
  their fixture.

### Manual testing steps

None beyond Phase 3's commands.

## Performance Considerations

Two `GET`s on each start, and two `PUT`s on the first. Each pipeline file
is read on each start. All of this is negligible. The integration suite
adds one `_simulate` (under a second).

## Migration Notes

None. The dev stack has no pipelines yet, so the first `make up` creates
them. Later changes to a pipeline file bump the version and need the
pipeline deleted (or `make clean`), as 1.2 says.

## Decisions Made in Planning

1. **The version goes in `version` for both pipelines.** The probe shows
   search pipelines store it and return it as an integer. The
   `description` keeps `documents-… v1` for readers and isn't checked.
2. **An existing pipeline is checked on its version and model ID only**,
   as the ticket and 1.2 say, not on its whole definition. GET returns the
   body exactly as sent, so a full comparison could be added later.
3. **A mismatch fails, and the error gives `DELETE <path>` and a
   restart.** Nothing is updated in place (ADR-0008).
4. **A model-ID mismatch has its own error.** It's the likely case after
   0016's fix for two models (remove one, register again). The probe shows
   ML Commons doesn't stop a model being deleted while pipelines use it.
5. **The files hold a `<MODEL_ID>` placeholder.** Code sets the one known
   field (`text_embedding.model_id`, `neural_query_enricher.default_model_id`)
   and reads it back the same way. There's no string templating.
6. **The resource knowledge goes in `app/bootstrap/pipelines.py`; the
   steps stay in `checks.py`** (comment 17, partly; reason in the table
   above).
7. **`request` gains `missing_ok`** for the 404 that means "missing", and
   keeps one error format.
8. **There are two steps (rows 4 and 5) sharing `ensure_pipeline`.**
9. **A missing model ID on the context fails the step** (as 0016 planned).
   It only happens if `STEPS` is misordered.
10. **The fakes get one `errors` dict** (comment 22). The pipeline fakes
    start empty, so the unit conftest loads before the new module exists.
11. **The integration conftest gets `opensearch` and
    `without_the_pipelines`** (comment 11). The model fixture also clears
    the pipelines.
12. **The integration tests don't import `app.bootstrap.pipelines`.** They
    check the stored pipelines from first principles, and their red run
    fails on behaviour (404), not on an import.
13. **The `_simulate` test pins `[150, 150, 150, 43]` and the 30-word
    overlap.** Both are measured in the probe, and they prove
    `token_limit` and `overlap_rate`, not just "several chunks".
14. **The Phase 3 check includes the mismatch path on the dev stack.** It
    sets the search pipeline to version 2, restarts the api, then
    restores the pipeline. The epic asks for a non-zero exit on a version
    mismatch, and the pipeline is the app's own and is recreated
    afterwards.

## References

- Ticket: `meta/tickets/0017-ingest-and-search-pipelines.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2 rows
  4–5, 2.4, 2.5, 4.3, 6.1, 6.7)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Definitions: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  ("Definitions that worked"), `meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
  (section 1, the script line), `meta/notes/2026-12-06-0022-brief-address-proof-example.md`
  ("Definitions as applied")
- 0016: `meta/prs/0016-cluster-settings-and-embedding-model.md`,
  `meta/reviews/prs/0016-cluster-settings-and-embedding-model-review-1.md`
- Code: `app/bootstrap/checks.py` (`request`, `STEPS`,
  `StartupContext.embedding_model_id`), `tests/unit/fakes.py`,
  `tests/integration/test_embedding_model.py`
