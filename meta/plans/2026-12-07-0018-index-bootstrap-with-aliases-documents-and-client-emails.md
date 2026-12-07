---
date: "2026-12-07T18:00:00+00:00"
type: plan
skill: create-plan
ticket: "0018"
status: complete
---

# 0018: Index Bootstrap with Aliases (Documents and Client Emails) Implementation Plan

## Overview

Add startup step 6 of design 1.2, `ensure_indices`. It covers two indices:

- **`documents-v1`** behind the alias `documents` (2.2): `index.knn`, the
  two default pipelines from 0017, and the 2.2 fields, including the nested
  `knn_vector`.
- **`client-emails-v1`** behind the alias `client-emails` (2.3): only
  `client_id` (`keyword`).

Each mapping is a versioned JSON file in
`app/bootstrap/resources/mappings/<alias>.v<N>.json`. The step finds the
files itself, so 0019 adds `clients` by adding `clients.v1.json` and changes
no code (ticket requirement). For each index the step works like this:

- It reads the alias.
- If the alias is missing, it creates the index and its alias in one
  request.
- If the alias points at exactly the expected index and that index has the
  expected `_meta.schema_version`, it leaves both alone.
- Anything else stops startup with an error that says what it found and
  what fixes it.
- If a racing start already created the index ("already exists"), the step
  reads it again and checks it.

Step 2 (cluster settings, design 1.2 row 2) also gets a second setting,
`action.auto_create_index`, restricted so that a stray write can't create
our alias or index names. The step becomes `ensure_cluster_settings`, which
runs:

- the unchanged `ML_NODE_SETTING` check;
- the same check for `action.auto_create_index`.

The expected value is built from the mapping files: `-<alias>*` for each,
then `+*`. Today that is `-client-emails*,-documents*,+*`. 0019's
`clients.v1.json` adds `-clients*` with no code change.

For each setting the step follows one rule:

- missing → set it (persistent);
- equal → leave it;
- anything else, transient or persistent → stop startup with the fix.

There is one exception, for auto-create only: a value in the app's own form
that differs from the expected list is rewritten. The app's own form is a
comma-separated list of only `-<name>*` entries followed by a final `+*`,
for example an older list from before 0019. The new list is written in the
same scope the old one was found in, and the step logs both values. So 0019
needs no manual step. Any other differing value (`true`, `false`, a foreign
pattern) still stops startup.

With the setting in place, a write to a missing `documents` gets a 404
instead of a new plain index in the alias's place.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first:** the agent writes the failing unit and
  integration tests and runs them through `make`, keeping the output. It
  does this before any production code, and also runs Phase 3's "before"
  commands.
- **Phase 2** is the code, worked on until `make check` and
  `make test-integration` pass, followed by the documentation.
- **Phase 3 is checked by commands on the dev stack:**
  - the first `make up` creates both indices and their aliases;
  - the first `make up` also sets `action.auto_create_index`, and a stray
    write to a missing `documents*` name is rejected;
  - the second `make up` finds the indices and the setting, with the UUIDs
    unchanged;
  - an index with another `_meta.schema_version` stops the api.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md`.

## Current State Analysis

- **`app/bootstrap/checks.py`** (0015–0017):
  - the framework: `StartupCheckError`, `NotReady`, `StartupContext`,
    `Step`, `poll_until`, `request(action, call, *, missing_ok=False)` and
    `run_startup_check`;
  - steps 1–5, with `STEPS` holding five steps.

  Step 2, `ensure_ml_node_setting`, reads `cluster.get_settings(flat_settings)`.
  It takes the transient value over the persistent one, and then:

  - if the value is missing, it writes `{"persistent": {ML_NODE_SETTING:
    False}}` and logs `Set cluster setting … to false`;
  - if it's `false`, it logs `… is already false`;
  - otherwise it fails, naming the setting.

  Its unit tests call it directly, and the integration tests check those
  two log lines.

  `request` turns every `TransportError` into a chained
  `StartupCheckError("OpenSearch failed to <action>: HTTP <status>: …")`.
  With `missing_ok`, a `NotFoundError` returns `None` instead.
- **`app/bootstrap/pipelines.py`:**
  - `RESOURCES = …/resources/pipelines`;
  - `Pipeline`, a frozen dataclass with the fields `name`, `kind`,
    `processors`, `processor`, `field` and `version: int = 1`. It gives
    `label`, `path`, `file` (`<name>.v<version>.json`), `template()` (the
    JSON file, read on each call), `definition(model_id)` and
    `model_ids(body)`;
  - `INGEST_PIPELINE` (`documents-ingest`) and `SEARCH_PIPELINE`
    (`documents-hybrid`).
- **`app/main.py`** uses `STEPS` and needs no change.
- **`tests/unit/fakes.py`:**
  - `FakeApi` gives the one `errors` dict, keyed by the client method's
    dotted name;
  - `FakeCluster` holds `ml`, `ingest` and `search_pipeline`;
  - there is no index fake yet.

  `tests/unit/conftest.py` patches each fake method onto a real
  `AsyncOpenSearch`.
- **`tests/unit/test_checks.py`:**
  - `test_the_steps_follow_the_design_order` pins `STEPS` to five steps;
  - the pipeline tests run for both pipelines through `PIPELINE_CASES`.
- **`tests/unit/test_main.py::test_create_app_runs_the_default_steps`** runs
  `STEPS` on the default fake and checks both pipeline writes.
- **`tests/integration/conftest.py`** has the fixtures `opensearch_url`,
  `opensearch` and `without_the_pipelines`.
  - `test_pipelines.py` checks the stored pipelines from first principles,
    without importing `app.bootstrap.pipelines`.
  - Integration files run in file order. `test_embedding_model.py` runs
    first and leaves the model deployed.
- **The dev stack (`nevis`)**, checked 2026-12-07 (scratchpad
  `s18/devstate.sh`):
  - status `green`;
  - no app indices, only `top_queries-*`;
  - no app aliases;
  - `documents-ingest` at version 1 with the model `s1MdTKIBsNrceW0Dntz3`.

### Key Discoveries

These come from a probe on 2026-12-07 in a throwaway compose project,
`nevis-probe18` (`docker-compose.yml` plus `docker-compose.test.yml`,
removed with `down -v`). It ran the app's own `STEPS` (1–5), then
opensearch-py calls from the `tools` image. The script is in the session
scratchpad (`s18/probe.py`, output `s18/probe.out`), not in the repo. The
mapping bodies used were exactly the files planned below.

- **A create-index request can name the alias.**
  `PUT documents-v1 {settings, mappings, "aliases": {"documents": {}}}`
  answered `{"acknowledged": true, "shards_acknowledged": true}`. The index
  and its alias appear together, so no start can leave an index without its
  alias.
- **Creating an index that already exists is `RequestError` (400)** with
  `error.error == "resource_already_exists_exception"`. That holds whether
  or not the body names an alias. This is the "already exists" response the
  ticket means.
- **`GET <alias>` (`indices.get(index=alias)`) answers everything in one
  call.** It returns `{"documents-v1": {"aliases": {"documents": {}},
  "mappings": {…, "_meta": {"schema_version": 1}}, "settings": {"index":
  {…, "uuid": …}}}}`.
  - `schema_version` reads back as an `int`.
  - `dynamic` reads back as `"strict"`.
  - When the alias points at two indices, the response has both keys
    (`["documents-v1", "documents-v2"]`).
  - When the name is a plain index with no alias (`clients`), the key is
    that index and its `aliases` is `{}`.
  - A missing name gives `NotFoundError` (404,
    `index_not_found_exception`), whether nothing exists or only
    `<alias>-v1` exists without the alias.
- **A stored mapping isn't byte-for-byte the file.** The `knn_vector`
  method gains `"parameters": {}`, and settings come back as strings
  (`"1"`, `"true"`). So the step checks the alias and `_meta.schema_version`
  (the ticket's contract), not the whole mapping.
- **An index named like an alias blocks the alias.** Creating `clients-v1`
  with the alias `clients` while an index `clients` exists gives 400
  `invalid_alias_name_exception`. The step's first read catches this case
  ("resolves to `clients`, expected `clients-v1`") before it tries a create.
- **The cluster stays `green`** after both creates (single node, 0
  replicas, 7 active shards, 0 unassigned).
- **`index.default_pipeline` takes effect.** A document saved with
  `create(index="documents", …)` was stored in `documents-v1` with
  `embedding_chunks` (1 chunk) and `embedding_chunks_vector` (one
  384-float `knn`).
- **`index.search.default_pipeline` takes effect.** A `hybrid` query
  through `documents` worked without naming a pipeline or a model. Its
  `neural` sub-query had no `model_id`, so the enricher supplied it. The
  score was normalised to `1.0`. With `search_pipeline=_none` the score was
  raw (`-9549512000.0`).
- **`dynamic: strict` rejects an unknown field through either alias** with
  400 `strict_dynamic_mapping_exception`. For `documents`, this happens
  after the ingest pipeline runs.
- **`_create` on `client-emails` with an ID that exists gives
  `ConflictError` (409, `version_conflict_engine_exception`).**
  `index(…, op_type=create)` gives the same.
- **Writing to an alias with two indices fails** (400, "no write index is
  defined"). The step's alias check rules this state out.
- **`_meta` can be changed in place:**
  `PUT client-emails-v1/_mapping {"_meta": {"schema_version": 2}}` is
  acknowledged and reads back as 2. Phase 3 uses this to create a mismatch
  and then restore the index without losing data.
- **A pipeline can be deleted while an index names it as a default**
  (both kinds were acknowledged). So 0017's `without_the_pipelines` fixture
  keeps working once the indices exist.
- **Writing to a missing name creates an index on the fly**
  (`action.auto_create_index` is on by default). The integration tests
  check the alias before they write. Otherwise a red run would create a
  plain `client-emails` index, and its conflict test would pass for the
  wrong reason.

**`action.auto_create_index`**, probed on 2026-12-07 with a second run on a
fresh `nevis-probe18`, removed with `down -v`. The script is
`s18/probe_auto.py` and its output `s18/probe_auto.out` (scratchpad).

- **The value parses as intended.** `-client-emails*,-clients*,-documents*,+*`
  was acknowledged and reads back unchanged under `persistent`. A malformed
  list (`-documents*,,+*`) is refused with 400 `illegal_argument_exception`
  ("must be either [true, false, or a comma separated list of index
  patterns]").
- **The app's `STEPS` (1–5) pass from an empty cluster with the setting
  applied first.** ML Commons registered and deployed the model, and both
  pipelines were created. The system indices `.plugins-ml-config`,
  `-model`, `-model-group` and `-task` were created alongside the existing
  `.opensearch-sap-log-types-config`.
- **Explicit creates aren't affected.** `indices.create` of `documents-v1`
  and `client-emails-v1`, each with its alias, worked as before.
- **Stray writes to a denied missing name are rejected.** `index` or
  `create` to `documents`, `documents-v1`, `client-emails`,
  `client-emails-v1` or `clients` each gave `NotFoundError` (404,
  `index_not_found_exception`), with the reason `no such index [documents]
  and [action.auto_create_index] contains [-documents*] which forbids
  automatic creation of the index`. Nothing was created.
- **Other names keep auto-creation.** A write to a missing `scratch-probe`
  or `.probe-system` created the index. So `+*` keeps plugin and system
  indices working (for example the dev stack's `top_queries-*`).
- **`clients*` doesn't match `client-emails`.** Each alias needs its own
  pattern, and the derived list gives each one.
- **A transient value overrides a persistent one.** Both scopes read back
  separately in `get_settings(flat_settings)`, as for the ML setting. Each
  scope is cleared by putting `null`.

### 0017 review comments left for 0018

| Item | Decision |
|---|---|
| 3. The version is declared in three places | **In scope.** The new `VersionedResource` base requires `version` (no default), so each pipeline constant says `version=1`. For indices, the version comes from the file name only. A unit test pins `_meta.schema_version` in each file to it, and the index name derives from it. |
| 17. No single source for pipeline and mapping contracts | **In scope.** `VersionedResource` in `app/bootstrap/versioned.py` shares the file naming and loading for pipelines and mappings. A unit test checks the documents mapping against the pipelines: the default pipeline names, and the fields the ingest pipeline writes. |
| 2. The default `missing_ok=False` isn't pinned | **In scope**, since `request` gains `exists_ok`. Direct tests pin both defaults. |
| 12. The message hard-codes "step 3" | **Not changed.** Step 6 goes at the end, so step 3 is still step 3 and the message is still right. |
| 1, 4, 5, 8, 9, 10, 11, 13, 15, 16 | **Not here.** They're about pipeline internals that 0018 doesn't touch. |

## Desired End State

```
app/bootstrap/resources/mappings/documents.v1.json       new: 2.0 + 2.2
app/bootstrap/resources/mappings/client-emails.v1.json   new: 2.0 + 2.3
app/bootstrap/versioned.py        new: VersionedResource (file naming, loading)
app/bootstrap/pipelines.py        Pipeline extends VersionedResource; version explicit
app/bootstrap/indices.py          new: IndexMapping, find_mappings, MAPPINGS,
                                  auto_create_index_value, APP_AUTO_CREATE_FORM
app/bootstrap/checks.py           + AUTO_CREATE_SETTING, ensure_cluster_setting,
                                  ensure_auto_create_setting, ensure_cluster_settings
                                  (step 2, replaces ensure_ml_node_setting in STEPS);
                                  + request(exists_ok=), ensure_index, ensure_indices;
                                  STEPS has 6 steps
tests/unit/fakes.py               + FakeIndices
tests/unit/conftest.py            patches indices.get and indices.create
tests/unit/test_indices.py        new: the files, discovery, definition, cross-check
tests/unit/test_checks.py         + step 6, request defaults, order test
tests/unit/test_main.py           the default steps also set auto-create and create both indices
tests/integration/conftest.py     + without_the_indices, without_the_auto_create_setting
tests/integration/test_indices.py new: empty cluster, second run, alias writes, conflict,
                                  stray write rejected
README.md                         Startup check: step 2 (auto-create), step 6
meta/research/2026-12-01-search-api-architecture.md   1.2 rows 2 and 6, Concurrent
                                  starts, a line on why auto-create is restricted; 6.1; 8.5
```

- **On an empty cluster, step 2 also sets `action.auto_create_index` to
  `-client-emails*,-documents*,+*` (persistent).**
  - It logs `Set cluster setting action.auto_create_index to
    -client-emails*,-documents*,+*`.
  - A second start logs `Cluster setting action.auto_create_index is
    already -client-emails*,-documents*,+*`.
  - A differing value in the app's own form (only `-<name>*` entries, then
    `+*`) is rewritten to the expected list, in the scope it was found in.
    The step logs `Rewrote cluster setting action.auto_create_index
    (<scope>) from <old> to <new>`.
  - Any other value stops startup: `true`, `false`, or a foreign pattern.
    The error names the setting, the value found and the value expected,
    and says to set it or remove it.
  - A write to a missing `documents*` or `client-emails*` name answers 404,
    and no index is created.

- On an empty cluster, the api creates `client-emails-v1` with the alias
  `client-emails`, and `documents-v1` with the alias `documents`, in that
  order. For each it logs `Created index <index> with alias <alias> at
  schema version 1`. The cluster is `green`.
- On a second start it writes nothing. For each index it logs `Found index
  <index> behind alias <alias> at schema version 1`, and the UUIDs don't
  change.
- These stop startup with a `StartupCheckError` that names what was found,
  what was expected, and the fix:
  - an alias that resolves to anything but exactly `<alias>-v1`;
  - another `_meta.schema_version`, or none;
  - an index that exists without its alias.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- **The `clients` mapping and its analyzers (0019).** 0019 adds
  `clients.v1.json`, plus `clients-v1` in the `without_the_indices` fixture.
- **Comparing the whole stored mapping or settings.** The ticket and 1.2
  make the alias target plus `_meta.schema_version` the contract, and the
  stored form differs from the file anyway (Key Discoveries).
- **Migrations, reindexing and alias swaps.** A mismatch fails, and the
  error points at `make clean` in development (1.2, "During development").
- **Adding a missing alias to an index that exists, or deleting or
  updating anything.** Each of these states fails with the fix (ADR-0008).
  The step's own create never leaves one behind.
- **Turning auto-creation off for every name (`false`).** Only our alias
  and index names are denied, so plugins that auto-create their own indices
  keep working.
- **Accepting a different `action.auto_create_index` value that happens to
  deny our names too** (for example `false`). Doing so would mean copying
  OpenSearch's first-match pattern rules into the app. Only the app's own
  form is recognised, and it's rewritten. A deployment that presets another
  value gets a clear error with the fix.
- **Checking `shards_acknowledged` on create.** With one shard and no
  replicas, the probe and the integration test show `green` straight away.
- **Repositories, `refresh=wait_for` and the email uniqueness flow (3.1).**
  Those come in later steps. Here, the conflict is shown with the raw
  client.
- **A search test through `documents` (0021).** The probe showed the
  default search pipeline takes effect. 0021 adds the lasting test.
- **Security (8.5).** `nevis_app` already lists creating indices, managing
  aliases and viewing them.
- **The 0017 comments marked "not here" above.**

## Implementation Approach

### Shared versioned files

`app/bootstrap/versioned.py` (pure):

```python
RESOURCES = Path(__file__).parent / "resources"


@dataclass(frozen=True)
class VersionedResource:
    folder: ClassVar[str]
    name: str
    version: int

    @property
    def file(self) -> Path:
        return RESOURCES / self.folder / f"{self.name}.v{self.version}.json"

    def template(self) -> dict[str, Any]: ...
```

The module isn't called `resources.py`, because that name would sit next
to the `resources/` folder.

`Pipeline(VersionedResource)` gets `folder = "pipelines"`. It drops its own
`RESOURCES`, `file`, `template` and the `version` default. Both constants
pass `version=1`. Nothing else in `pipelines.py` changes.

### The index mappings

`app/bootstrap/indices.py` (pure):

```python
MAPPING_FILE = re.compile(r"(?P<name>[a-z0-9-]+)\.v(?P<version>[1-9][0-9]*)\.json")


@dataclass(frozen=True)
class IndexMapping(VersionedResource):
    folder: ClassVar[str] = "mappings"

    @property
    def alias(self) -> str:
        return self.name

    @property
    def index(self) -> str:
        return f"{self.name}-v{self.version}"

    def definition(self) -> dict[str, Any]:
        return self.template() | {"aliases": {self.alias: {}}}


def find_mappings(folder: Path) -> tuple[IndexMapping, ...]:
    ...  # every file matching MAPPING_FILE, sorted by name


MAPPINGS = find_mappings(RESOURCES / IndexMapping.folder)
```

- **The version lives in the file name only.** The index name derives from
  it, and a unit test pins each file's `_meta.schema_version` to it.
- **0019 adds `clients.v1.json` and nothing else under `app/`.**
  `find_mappings` picks the file up, and the generic unit tests (common
  settings, version, alias) cover it automatically.
- **The order is by alias** (`client-emails`, then `documents`), so it's
  the same on every start.

### Step 2: the auto-create setting

`app/bootstrap/indices.py` also gets a pure function:

```python
def auto_create_index_value(mappings: Iterable[IndexMapping]) -> str:
    return ",".join([*(f"-{mapping.alias}*" for mapping in mappings), "+*"])
```

`auto_create_index_value(MAPPINGS)` gives `-client-emails*,-documents*,+*`.
OpenSearch reads the list in order and stops at the first match. So each
`-<alias>*` denies the alias, its versioned indices (`<alias>-v1`, …) and
any other name that starts with it. The final `+*` allows every other name.

It also gets the app's own form, to recognise a list the app wrote earlier:

```python
APP_AUTO_CREATE_FORM = re.compile(r"(?:-[a-z0-9][a-z0-9-]*\*,)*\+\*")
```

The pattern is matched against the whole value with `fullmatch`. `+*`
alone matches (a list with no aliases). `true`, `false`, and any list with
a `+` entry before the end or another kind of pattern don't.

In `app/bootstrap/checks.py`, step 2's logic becomes one generic helper,
and the step runs it once for each setting:

```python
AUTO_CREATE_SETTING = "action.auto_create_index"


async def ensure_cluster_setting(
    context: StartupContext,
    name: str,
    expected: bool | str,
    reason: str,
    rewritable: Callable[[str], bool] = lambda _: False,
) -> None:
    settings = await request("read the cluster settings", cluster.get_settings(params={"flat_settings": "true"}))
    scope = "transient" if name in transient else "persistent"
    value = settings[scope].get(name)
    wanted = str(expected).lower()
    if value is None:
        await request(f"set {name}", cluster.put_settings(body={"persistent": {name: expected}}))
        logger.info("Set cluster setting %s to %s", name, wanted)
    elif str(value).lower() == wanted:
        logger.info("Cluster setting %s is already %s", name, wanted)
    elif rewritable(str(value)):
        await request(f"update {name}", cluster.put_settings(body={scope: {name: expected}}))
        logger.info("Rewrote cluster setting %s (%s) from %s to %s", name, scope, value, wanted)
    else:
        raise StartupCheckError(
            f"Cluster setting {name} is {value}; expected {wanted}: {reason}. "
            f"Set it to {wanted}, or remove it so the next start sets it, and restart."
        )


async def ensure_ml_node_setting(context):
    await ensure_cluster_setting(context, ML_NODE_SETTING, False, "this single-node cluster has no dedicated ML node")


async def ensure_auto_create_setting(context):
    await ensure_cluster_setting(
        context, AUTO_CREATE_SETTING, auto_create_index_value(MAPPINGS),
        "a write to a missing alias must fail, not create an index in its place",
        rewritable=APP_AUTO_CREATE_FORM.fullmatch,
    )


async def ensure_cluster_settings(context):
    await ensure_ml_node_setting(context)
    await ensure_auto_create_setting(context)
```

- **`STEPS[1]` becomes `ensure_cluster_settings`.** It's still one step
  (row 2), not a new one.
- **The ML setting's behaviour, writes and log lines don't change**
  (`Set … to false`, `… is already false`). Only its error text becomes the
  generic one, and that still names the setting, which is all its tests pin.
  `ensure_ml_node_setting` stays as a function, so its tests keep calling it
  alone.
- **Lower-casing both sides matches today's ML comparison.** It's harmless
  for the pattern list, whose aliases are lower case.
- **The rewrite goes to the scope that holds the value in force.** A
  transient value is rewritten as transient, and a persistent one as
  persistent. The other scope is left untouched. The ML setting has no
  rewritable form, so its behaviour doesn't change.

### The step

In `app/bootstrap/checks.py`, `request` gains `exists_ok`:

```python
async def request(action, call, *, missing_ok=False, exists_ok=False) -> Any:
    try:
        return await call
    except TransportError as error:
        if missing_ok and isinstance(error, NotFoundError):
            return None
        if exists_ok and error.error == ALREADY_EXISTS:   # "resource_already_exists_exception"
            return None
        raise StartupCheckError(...) from error
```

`ensure_indices(context)` calls `ensure_index(context, mapping)` for each
of `MAPPINGS`. `ensure_index(context, mapping)` runs these steps:

1. `found = await request(f"read the alias {alias}",
   indices.get(index=alias), missing_ok=True)`.
2. If `found` is `None`:
   - `created = await request(f"create index {index}",
     indices.create(index=index, body=mapping.definition()),
     exists_ok=True)`.
   - If it was created, log at `INFO` `Created index <index> with alias
     <alias> at schema version <v>`, and stop here.
   - Otherwise (a racing start), log at `INFO` `Index <index> already
     exists (another start created it); reading it again`, and read the
     alias again as in 1.
   - If that read also finds nothing, fail: `Index <index> exists without
     its alias <alias>. Add the alias with POST _aliases, or in
     development run make clean, which deletes all data.`
3. Check what was found:
   - **`list(found) != [index]` or `alias not in found[index]["aliases"]`:**
     fail with `<alias> resolves to <found names>, expected the alias
     <alias> on <index> alone (schema version <v>).` and the
     no-migrations line.
   - **`found[index]["mappings"].get("_meta", {}).get("schema_version") !=
     v`:** fail with `Index <index> is at schema version <found, or "no
     schema version">, expected <v>.` and the no-migrations line.
   - **Otherwise**, log at `INFO` `Found index <index> behind alias <alias>
     at schema version <v>`.

The no-migrations line: `There are no migrations yet (design 1.2): in
development, run make clean, which deletes all data.`

`STEPS` gains `ensure_indices` as the sixth step, after the pipelines that
`documents-v1` names. The wording is a guide. The tests pin the names, the
versions, the log lines, `_aliases` and `make clean`.

### The files

`documents.v1.json` (0012's working definition, which 0022 also used; the
pipelines are the real names, and the settings are written nested, as
probed):

```json
{
  "settings": {
    "index": {
      "number_of_shards": 1,
      "number_of_replicas": 0,
      "knn": true,
      "default_pipeline": "documents-ingest",
      "search": {"default_pipeline": "documents-hybrid"}
    }
  },
  "mappings": {
    "dynamic": "strict",
    "_meta": {"schema_version": 1},
    "properties": {
      "id": {"type": "keyword"},
      "client_id": {"type": "keyword"},
      "title": {"type": "text", "analyzer": "english"},
      "content": {"type": "text", "analyzer": "english"},
      "summary": {"type": "text", "index": false},
      "created_at": {"type": "date"},
      "embedding_chunks": {"type": "text", "index": false},
      "embedding_chunks_vector": {
        "type": "nested",
        "properties": {
          "knn": {
            "type": "knn_vector",
            "dimension": 384,
            "method": {"name": "hnsw", "engine": "lucene", "space_type": "cosinesimil"}
          }
        }
      }
    }
  }
}
```

`client-emails.v1.json`:

```json
{
  "settings": {"index": {"number_of_shards": 1, "number_of_replicas": 0}},
  "mappings": {
    "dynamic": "strict",
    "_meta": {"schema_version": 1},
    "properties": {"client_id": {"type": "keyword"}}
  }
}
```

Both files are pretty-printed in the style of the pipeline files, with LF
line endings.

---

## Phase 1: Failing Tests (tested first)

### Overview

Write every test below, run them through `make` and record the failures,
all before any production code. Also run Phase 3's "before" commands.

### Changes Required

#### 1. Fakes

**File**: `tests/unit/fakes.py`, `tests/unit/conftest.py`

`FakeIndices(FakeApi)` holds:

- `indices: dict[str, dict[str, Any]]`, from index name to `{"aliases",
  "mappings", "settings"}`. It starts **empty**, as on a fresh cluster, so
  `fakes.py` doesn't import `app.bootstrap.indices`;
- `reads: list[str]` and `created: list[tuple[str, dict]]`;
- `created_elsewhere: dict[str, dict]`, the bodies a racing start creates
  just before this start's create.

It has three methods:

- `add(index, body)` stores deep copies of the body's `aliases` (default
  `{}`), `mappings` and `settings`.
- `get(*, index)` starts with `fail_if_set("indices.get")` and records the
  read. It returns every stored index whose name is `index` or whose
  aliases include it, keyed by name. If there are none, it raises
  `NotFoundError(404, "index_not_found_exception", {})`.
- `create(*, index, body)` starts with `fail_if_set("indices.create")`.
  - If `index` is in `created_elsewhere`, it `add`s that body first.
  - If `index` exists, it raises `RequestError(400,
    "resource_already_exists_exception", {})`.
  - Otherwise it records `(index, deepcopy(body))`, `add`s it, and returns
    `{"acknowledged": True, "shards_acknowledged": True, "index": index}`.

`FakeCluster` gains `self.indices = FakeIndices(self.errors)`, and
`conftest.py` patches `client.indices.get` and `client.indices.create`.

The default fake's cluster settings stay as they are, with only the ML
setting. So the default steps write the auto-create setting, which
`test_main.py` checks. `fakes.py` imports nothing new from `checks.py`, so
the unit conftest still loads in the red run.

#### 2. The mapping resources

**File**: `tests/unit/test_indices.py` (new)

- `test_the_documents_mapping_follows_the_design`:
  `IndexMapping("documents", 1).template()` equals the literal above.
- `test_the_client_emails_mapping_follows_the_design`: the same for
  `client-emails`.
- `test_the_mappings_are_found_from_their_files`: `MAPPINGS ==
  (IndexMapping("client-emails", 1), IndexMapping("documents", 1))`.
- `test_find_mappings_reads_name_and_version_from_each_file_name`
  (`tmp_path`). Given `b.v1.json`, `a-b.v12.json` and `notes.txt`, it
  returns `(IndexMapping("a-b", 12), IndexMapping("b", 1))`.
- `test_each_alias_has_one_mapping_file`: the aliases in `MAPPINGS` are
  unique.
- `test_each_mapping_has_the_common_settings_and_its_version`, over
  `MAPPINGS`:
  - `number_of_shards` 1 and `number_of_replicas` 0;
  - `dynamic` `"strict"`;
  - `_meta.schema_version == version`;
  - `file.name == f"{alias}.v{version}.json"`.

  **2.0.** This covers 0019's file automatically.
- `test_the_index_is_named_after_its_alias_and_version`:
  `IndexMapping("documents", 1).index == "documents-v1"` and `.alias ==
  "documents"`.
- `test_the_definition_is_the_template_with_its_alias`, over `MAPPINGS`:
  `definition() == template() | {"aliases": {alias: {}}}`.
- `test_the_documents_mapping_uses_the_pipelines_and_maps_their_fields`
  (0017 comment 17):
  - `index.default_pipeline == INGEST_PIPELINE.name`;
  - `index.search.default_pipeline == SEARCH_PIPELINE.name`;
  - every `field_map` target in the ingest template (`embedding_chunks`,
    `embedding_chunks_vector`) is a mapped property;
  - the field the `remove` processor drops isn't mapped.

- `test_the_auto_create_value_denies_each_alias_then_allows_the_rest`:
  - `auto_create_index_value(MAPPINGS) == "-client-emails*,-documents*,+*"`;
  - for `(IndexMapping("client-emails", 1), IndexMapping("clients", 1),
    IndexMapping("documents", 1))`, it gives
    `"-client-emails*,-clients*,-documents*,+*"`, which is what 0019 will
    produce.
- `test_the_app_form_matches_only_deny_entries_then_allow_all`:
  - `APP_AUTO_CREATE_FORM.fullmatch` accepts `"+*"`,
    `"-documents*,+*"` and `"-client-emails*,-clients*,-documents*,+*"`;
  - it rejects `"true"`, `"false"`, `"-documents*"`, `"+*,-documents*"`,
    `"-documents*,+logs-*"`, `"-documents,+*"` (no `*`) and
    `"-Documents*,+*"`.

**File**: `tests/unit/test_pipelines.py`: no change. Its tests already pin
`file` and `template()` through the new base.

#### 3. The step

**File**: `tests/unit/test_checks.py`

The conventions are the same as 0017's. `INDEX_CASES` parametrizes over
`MAPPINGS`, with ids `client-emails` and `documents`. A helper builds a
fake entry from `mapping.definition()`, with `_meta.schema_version`
overridden where a test needs it.

- `test_missing_indices_are_created_with_their_aliases`:
  - the fake starts empty;
  - after `ensure_indices`, `cluster.indices.created == [(m.index,
    m.definition()) for m in MAPPINGS]`;
  - there is one `INFO` record `Created index <index> with alias <alias>
    at schema version 1` for each.

  **AC1, unit side.**
- `test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched`:
  - the fake holds both definitions;
  - nothing is created;
  - `reads == ["client-emails", "documents"]`;
  - there is one `INFO` record `Found index <index> behind alias <alias>
    at schema version 1` for each.

  **AC2, unit side.**
- `test_an_alias_that_resolves_elsewhere_stops_startup`, over
  [client-emails, documents] × three states:
  - the alias on `<alias>-v2` only;
  - the alias on both `<alias>-v1` and `<alias>-v2`;
  - a plain index named `<alias>` with no aliases.

  It calls `ensure_index`. The error names the alias, every name found,
  `<alias>-v1` and `make clean`. Nothing is created. **AC3.**
- `test_an_index_at_another_schema_version_stops_startup`, over
  [client-emails, documents] × [`2`, no `_meta`]. The error names
  `<alias>-v1`, `schema version 2` or `no schema version`, `expected 1` and
  `make clean`. Nothing is created. **AC3.**
- `test_an_index_created_by_a_racing_start_is_read_again_and_checked`
  (documents):
  - `created_elsewhere` holds the correct definition;
  - the step passes;
  - `created == []`;
  - `reads == ["documents", "documents"]`;
  - the logs hold the "already exists … reading it again" line and then
    the `Found …` line.

  **Requirement "already exists → re-read and check".**
- `test_an_index_created_by_a_racing_start_at_another_version_stops_startup`:
  the same, with `schema_version` 2 in `created_elsewhere`. The step fails
  with the schema-version error.
- `test_an_index_that_exists_without_its_alias_stops_startup`: the fake
  holds `documents-v1` with no aliases. The error names `documents-v1`,
  `documents` and `_aliases`. `reads` has two entries, and `created ==
  []`.
- `test_an_opensearch_error_while_reading_an_alias_stops_startup`:
  `errors["indices.get"] = TransportError(500, …)` gives a
  `StartupCheckError` matching `read the alias client-emails.*500`, chained.
- `test_an_opensearch_error_while_creating_an_index_stops_startup`:
  `errors["indices.create"] = RequestError(400, "mapper_parsing_exception",
  {})` gives one matching `create index client-emails-v1.*400`, chained.
  This shows `exists_ok` only lets "already exists" through.
- `test_request_fails_on_a_404_unless_missing_ok`, over `missing_ok`
  [False, True]. A call raising `NotFoundError(404, …)` either raises a
  `StartupCheckError` matching `HTTP 404` or returns `None`. (0017 comment
  2.)
- `test_request_fails_on_already_exists_unless_exists_ok`, the same with
  `RequestError(400, "resource_already_exists_exception", {})` and
  `exists_ok`.
- **Step 2, `action.auto_create_index`.** These tests call
  `ensure_auto_create_setting`, with `EXPECTED =
  "-client-emails*,-documents*,+*"` written out:
  - `test_the_auto_create_setting_is_set_when_missing`:
    - the settings are empty;
    - `settings_writes == [{"persistent": {AUTO_CREATE_SETTING:
      EXPECTED}}]`;
    - there is an `INFO` record `Set cluster setting
      action.auto_create_index to <EXPECTED>`.
  - `test_the_auto_create_setting_already_expected_is_not_written`, over
    [persistent, transient]: no write, and an `INFO` record `Cluster
    setting action.auto_create_index is already <EXPECTED>`.
  - `test_an_older_app_list_is_rewritten_in_its_scope_and_logged`, over
    three cases:
    - persistent `"-client-emails*,+*"`;
    - transient `"-documents*,+*"`;
    - persistent `"+*"`.

    The test checks:
    - `settings_writes == [{<scope>: {AUTO_CREATE_SETTING: EXPECTED}}]`,
      in the scope the old value was in;
    - the fake now holds `EXPECTED` there;
    - the other scope is untouched;
    - there is an `INFO` record `Rewrote cluster setting
      action.auto_create_index (<scope>) from <old> to <EXPECTED>`.
  - `test_another_auto_create_setting_stops_startup`, over six cases:
    - persistent `"true"`;
    - transient `"false"`;
    - the foreign patterns `"-documents*,+logs-*"`, `"+*,-documents*"`
      and `"-documents*"` (no final `+*`);
    - persistent `EXPECTED` with transient `"true"` (transient wins).

    The error names the setting, the value found and `EXPECTED`. Nothing is
    written.
- `test_the_cluster_settings_step_sets_both_settings_when_missing`: with
  empty settings, `ensure_cluster_settings` writes `[{"persistent":
  {ML_NODE_SETTING: False}}, {"persistent": {AUTO_CREATE_SETTING:
  EXPECTED}}]`, in that order.
- The four existing ML-setting tests are unchanged. They still call
  `ensure_ml_node_setting` alone.
- `test_the_steps_follow_the_design_order`: `STEPS == (wait_for_cluster_health,
  ensure_cluster_settings, ensure_embedding_model, ensure_ingest_pipeline,
  ensure_search_pipeline, ensure_indices)`.

#### 4. The lifespan

**File**: `tests/unit/test_main.py`

`test_create_app_runs_the_default_steps`:

- its `settings_writes == []` becomes `== [{"persistent":
  {"action.auto_create_index": "-client-emails*,-documents*,+*"}}]` (the ML
  setting is already `false` in the default fake);
- it also asserts that
`[(name, body["aliases"]) for name, body in cluster.indices.created] ==
[("client-emails-v1", {"client-emails": {}}), ("documents-v1",
{"documents": {}})]`. The names are written out, not imported, so the test
fails today on its assertion rather than on an import.

#### 5. Integration

**File**: `tests/integration/conftest.py`

`without_the_indices` deletes `documents-v1` and `client-emails-v1`,
ignoring `NotFoundError`. Their aliases go with them.

`without_the_auto_create_setting` puts `action.auto_create_index: null` in
both scopes, as `without_the_embedding_model` already does for the ML
setting.

**File**: `tests/integration/test_indices.py` (new). It imports only
`STEPS`, `StartupContext` and `run_startup_check`. It checks the cluster
from first principles, with the literal names `{"client-emails":
"client-emails-v1", "documents": "documents-v1"}`. Each test runs `STEPS`
first, so it passes on its own. A helper `alias_targets(alias)` returns
`sorted(await opensearch.indices.get_alias(name=alias))`. In the red run it
raises `NotFoundError`, so no test writes to a missing alias (Key
Discoveries: an index would be created on the fly).

- `test_an_empty_cluster_gets_both_indices_behind_their_aliases_and_is_green`
  uses `without_the_indices`. After `STEPS`:
  - `alias_targets` is `[<alias>-v1]` for both aliases;
  - both mappings have `dynamic` `strict` and `_meta.schema_version` 1;
  - `documents-v1`'s settings have `number_of_shards` `"1"`,
    `number_of_replicas` `"0"`, `knn` `"true"`, `default_pipeline`
    `documents-ingest` and `search.default_pipeline` `documents-hybrid`;
  - its `embedding_chunks_vector.knn` is a `knn_vector` of dimension 384
    with `hnsw`, `lucene` and `cosinesimil`;
  - `client-emails-v1`'s properties are exactly `{"client_id": {"type":
    "keyword"}}`;
  - `cluster.health()["status"] == "green"`;
  - the logs hold both `Created index …` lines.

  **AC1.**
- `test_a_second_run_creates_nothing_and_keeps_the_index_uuids`:
  - runs `STEPS` and reads `{index: settings.index.uuid}` for both indices;
  - runs `STEPS` again with a new context;
  - the UUIDs are equal;
  - the logs hold both `Found index …` lines and no `Created index`.

  **AC2.**
- `test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors`:
  - `create(index="documents", id=<uuid4>, body=<all six API fields>,
    params={"refresh": "wait_for"})`;
  - then `get(index="documents", id=…)`;
  - `_index` is `documents-v1`;
  - `embedding_chunks` is a non-empty list;
  - `embedding_chunks_vector` has one `{"knn": [384 floats]}` per chunk;
  - there is no `embedding_source`.

  **AC4, first half.**
- `test_a_field_outside_the_mapping_is_rejected`, over [documents,
  client-emails]. A valid body plus `"unexpected": "x"`, saved through the
  alias, raises `RequestError` with status 400 and `error ==
  "strict_dynamic_mapping_exception"`. **AC4, second half.**
- `test_a_second_create_with_the_same_client_email_id_conflicts`:
  - the ID is `f"{uuid4().hex}@example.com"`;
  - the first `create(index="client-emails", id=…, body={"client_id": …})`
    gives `result` `created`;
  - the second raises `ConflictError` (409).

  **AC5.**
- `test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected`
  uses `without_the_auto_create_setting`. After `STEPS`:
  - `get_settings(flat_settings)["persistent"]["action.auto_create_index"]
    == "-client-emails*,-documents*,+*"`;
  - the logs hold `Set cluster setting action.auto_create_index to
    -client-emails*,-documents*,+*`.

  The red run fails at this first assertion, before anything is written.
  Then the test:
  - deletes `documents-v1`, so the `documents` alias is gone;
  - `index(index="documents", body={"client_id": "x"})` raises
    `NotFoundError` (404), whose message contains `auto_create_index`;
  - `indices.exists(index="documents")` is `False`.

  Later tests recreate `documents-v1` through `STEPS`. **The user's
  addition: a stray write can't create our names.**

### Tests → acceptance criteria

| Test | Criterion |
|---|---|
| `test_an_empty_cluster_gets_both_indices_behind_their_aliases_and_is_green` (integration) | AC1 |
| `test_missing_indices_are_created_with_their_aliases`, `test_create_app_runs_the_default_steps` | AC1, unit side |
| `test_a_second_run_creates_nothing_and_keeps_the_index_uuids` (integration) | AC2 |
| `test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched` | AC2, unit side (no create) |
| `test_an_alias_that_resolves_elsewhere_stops_startup`, `test_an_index_at_another_schema_version_stops_startup` | AC3 |
| `test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors`, `test_a_field_outside_the_mapping_is_rejected` (integration) | AC4 |
| `test_a_second_create_with_the_same_client_email_id_conflicts` (integration) | AC5 |
| `test_an_index_created_by_a_racing_start_is_read_again_and_checked`, `…_at_another_version_stops_startup`, `test_request_fails_on_already_exists_unless_exists_ok` | requirement: "already exists" → re-read and check |
| `test_the_documents_mapping_follows_the_design`, `test_the_client_emails_mapping_follows_the_design`, `test_each_mapping_has_the_common_settings_and_its_version` | requirements: 2.0, 2.2, 2.3 |
| `test_the_mappings_are_found_from_their_files`, `test_find_mappings_reads_name_and_version_from_each_file_name`, `test_each_alias_has_one_mapping_file` | requirement: generic, so 0019 adds only a file |
| `test_the_documents_mapping_uses_the_pipelines_and_maps_their_fields` | 0017 comment 17 |
| `test_an_index_that_exists_without_its_alias_stops_startup`, the two error tests, `test_request_fails_on_a_404_unless_missing_ok` | ADR-0008 clear errors; 0017 comment 2 |
| `test_the_steps_follow_the_design_order` | 1.2 order |
| `test_the_auto_create_setting_is_set_when_missing`, `…_already_expected_is_not_written`, `test_an_older_app_list_is_rewritten_in_its_scope_and_logged`, `test_another_auto_create_setting_stops_startup`, `test_the_cluster_settings_step_sets_both_settings_when_missing`, `test_the_auto_create_value_denies_each_alias_then_allows_the_rest`, `test_the_app_form_matches_only_deny_entries_then_allow_all` | the user's addition: restricted auto-create (missing → set; equal → left; an older app-form list → rewritten and logged; anything else → stops), derived from the mappings |
| `test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected` (integration) | the user's addition: a stray write to a missing alias is rejected |
| Phase 3 commands | the epic's `make up` criteria for steps 2 and 6 |

### Commands (agent runs, records)

```bash
make test-unit
make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools'
printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0018-addopts.yml
make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0018-addopts.yml'
rm /tmp/nevis-0018-addopts.yml
make lint
```

The integration override works as in 0015–0017. The order test keeps the
form `assert (...) == checks.STEPS` (`SIM300`).

Expected:

- `make test-unit` is interrupted at collection (exit 2):
  - `test_checks.py`: `ImportError: cannot import name …`, for the first
    of `AUTO_CREATE_SETTING`, `ensure_auto_create_setting`,
    `ensure_cluster_settings` and `ensure_indices` in import order;
  - `test_indices.py`: `ModuleNotFoundError: No module named
    'app.bootstrap.indices'`.
- The second run (exit 1):
  - the same two collection errors;
  - `test_main.py::test_create_app_runs_the_default_steps` fails (no
    setting written, nothing created);
  - every other unit test passes.
- The integration red run (exit 1 or 2, recorded either way):
  - the same unit collection errors;
  - every `test_indices.py` test fails before writing anything:
    - the alias tests fail with `NotFoundError` (404) from `alias_targets`;
    - the auto-create test fails at its first assertion, a `KeyError`
      because the setting is absent;
  - the eight existing integration tests pass.
- `make lint` may fail only on `I001` for the missing imports (as in
  0014–0017). It's recorded either way.

### Success Criteria

#### Automated Verification:

- [x] The red runs above are recorded with their output and exit codes.
- [x] `git status --porcelain app/` is empty (no production code yet).

#### Before state for Phase 3 (agent runs, records)

- [x] Phase 3's "before" block, run now:
  - the api log has no index line and no auto-create line;
  - `_cluster/settings` has no `action.auto_create_index`;
  - `_cat/indices/documents-v1,client-emails-v1` answers 404;
  - `_cat/aliases/documents,client-emails` is empty.

---

## Phase 2: Step 6, Mapping Files and Documentation (implementation)

### Overview

Write the code until every Phase 1 test passes, then run `make check` and
`make test-integration`. Then update the documentation.

### Changes Required

#### 1. Mapping files

**Files**: `app/bootstrap/resources/mappings/documents.v1.json` and
`app/bootstrap/resources/mappings/client-emails.v1.json`, as in the
Implementation Approach.

#### 2. Resource modules

**Files**: `app/bootstrap/versioned.py` (new), `app/bootstrap/pipelines.py`
(it extends the base, and both constants pass `version=1`), and
`app/bootstrap/indices.py` (new), as in the Implementation Approach.

#### 3. Step

**File**: `app/bootstrap/indices.py`: also `auto_create_index_value` and `APP_AUTO_CREATE_FORM`.

**File**: `app/bootstrap/checks.py`:

- `AUTO_CREATE_SETTING`, `ensure_cluster_setting`,
  `ensure_auto_create_setting` and `ensure_cluster_settings`;
  `ensure_ml_node_setting` becomes a call to `ensure_cluster_setting`;
- the `ALREADY_EXISTS` constant;
- `request(..., exists_ok=False)`;
- `ensure_index` and `ensure_indices`;
- `STEPS` with six steps.

Strict mypy stays clean.

#### 4. README

In the "Startup check" section, extend step 2:

> 2. It sets the cluster setting `plugins.ml_commons.only_run_on_ml_node`
>    to `false`, and `action.auto_create_index` to
>    `-client-emails*,-documents*,+*`, if either is missing. The second
>    setting means a write to one of the api's alias or index names that
>    doesn't exist fails, instead of quietly creating an index in its
>    place. Every other name, such as plugin indices, can still be created
>    on first write. The list is built from the mapping files. If the
>    cluster holds an older list in the same form (only `-<name>*` entries,
>    then `+*`), for example after a mapping file was added, it's rewritten
>    to the new list and the log shows both. Any other value of either
>    setting stops the api, and the error says what to set.

Then add after step 5:

> 6. It creates the indices `client-emails-v1` and `documents-v1` (with
>    the two pipelines above as defaults) from the versioned mappings in
>    `app/bootstrap/resources/mappings/`. Each is created together with its
>    alias, `client-emails` or `documents`, which is the only name the api
>    uses. An index that exists is checked, not rewritten. If its alias
>    points elsewhere, or its `_meta.schema_version` differs, the api stops.
>    There are no migrations yet, so in development the fix is `make
>    clean`, which deletes all data.

#### 5. Design

**File**: `meta/research/2026-12-01-search-api-architecture.md` (listed in
the end summary under `/orchestrate`)

- **1.2 row 2**, as built:
  - Resource: `Cluster settings: ML Commons only_run_on_ml_node=false;
    action.auto_create_index denying our names (-<alias>* for each mapping
    file, then +*)`.
  - Missing: `set it`.
  - Exists: `leave it as-is when it has the expected value`.
  - Unexpected: `auto-create: an older list in the app's own form (only
    -<name>* entries, then +*) is rewritten to the expected list in the
    same scope, logging both; any other value of either setting (transient
    or persistent): fail; the app doesn't overwrite it; the error gives the
    value to set`.
- **1.2, a new bullet under the table, "Why auto-create is restricted":**
  "A write to an alias that doesn't exist yet would otherwise create a
  plain index with dynamic mappings in its place. That index then blocks
  the alias (`invalid_alias_name_exception`), and the data skips the
  pipelines. Denying our names makes that write fail with 404 instead
  (ADR-0008). Other names, including system and plugin indices, keep
  auto-creation. When a mapping file is added (0019's `clients`), the
  expected list changes. A cluster holding the old list, which is in the
  app's own form, has it rewritten at the next start with a log line, so no
  manual step is needed. A value in any other form (`true`, `false`, a
  foreign pattern) was set by someone else, and it stops startup instead.
  Checked in 0018."
- **8.5 `nevis_app` cluster permissions:** "reading and updating the ML
  Commons setting it applies (1.2, row 2)" becomes "reading and updating
  the cluster settings it applies (1.2, row 2)".
- **1.2 row 6**, as built:
  - Missing: `create the index from its versioned mapping, with its alias
    in the same request`.
  - Exists: `check that the alias points at exactly the expected index and
    _meta.schema_version matches; leave both untouched`.
  - Unexpected: `the alias on another index (or on more than one), another
    schema version, or the index without its alias: fail; no migrations
    yet, so make clean in development`.
- **1.2 Concurrent starts:** after "An index-create race is resolved by
  re-reading and checking the version", add: "(creating an index that
  exists answers 400 `resource_already_exists_exception`; the index and its
  alias are created in one request, so the re-read finds both; checked in
  0018)".
- **6.1 layout:** under `bootstrap/`, add `indices.py # the mapping files:
  found by name and version, index and alias names` and `versioned.py #
  shared naming and loading of the versioned JSON files`.

### Success Criteria

#### Automated Verification:

- [x] `make test-unit` passes (exit 0).
- [x] `make check` passes: lint, strict mypy, unit and component tests,
      coverage at least 90% (exit 0).
- [x] `make test-integration` passes: the seven new tests and the eight
      existing ones (exit 0). AC1, AC2, AC4, AC5 and the stray-write
      check.
- [x] `git diff --stat -- app/` touches only the files in "Desired End
      State".

---

## Phase 3: `make up` Sets Auto-Create and Creates, Then Finds, Both Indices; a Schema Mismatch Stops the api (commands)

### Overview

This is the dev-stack behaviour the epic asks for: indices and aliases
created on the first start, found on the next with the same UUIDs, and a
mismatch stopping the api. Each block runs as one script in one `wsl` call,
starting with `make up`. `wait_api` waits until the api container logs
either outcome.

### Before (in Phase 1)

```bash
OS=http://127.0.0.1:9200
wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose logs api 2>&1 | grep -E 'index|Startup check passed|Application startup'
curl -s "$OS/_cluster/settings?flat_settings=true"; echo
curl -s -o /dev/null -w 'indices HTTP %{http_code}\n' "$OS/_cat/indices/documents-v1,client-emails-v1"
curl -s "$OS/_cat/aliases/documents,client-emails?h=alias,index"; echo "(aliases end)"
```

Expected:

- `Startup check passed`, with no index or auto-create line;
- no `action.auto_create_index` in the settings;
- `indices HTTP 404`;
- no aliases.

No stray write is tried here: it would create an index on the dev stack.

### After (Phase 2 done)

```bash
OS=http://127.0.0.1:9200
wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }
uuids() { curl -s "$OS/_cat/indices/documents-v1,client-emails-v1?h=index,uuid,health&s=index"; }
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose logs api 2>&1 | grep -E 'index|Startup check passed|Application startup'
curl -s "$OS/_cat/aliases/documents,client-emails?h=alias,index&s=alias"
uuids | tee /tmp/nevis-0018-uuids.txt
curl -s "$OS/_cluster/health?filter_path=status"; echo
curl -s "$OS/documents/_mapping?filter_path=*.mappings._meta,*.mappings.dynamic"; echo
curl -s "$OS/_cluster/settings?flat_settings=true"; echo
curl -s -XPOST "$OS/documents-stray/_doc" -H 'Content-Type: application/json' -d '{"client_id":"x"}'; echo
curl -s -o /dev/null -w 'documents-stray HTTP %{http_code}\n' "$OS/documents-stray"

make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose logs api 2>&1 | grep -E 'index|Startup check passed|Application startup'
uuids | diff - /tmp/nevis-0018-uuids.txt && echo "uuids unchanged"

curl -s -XPUT "$OS/client-emails-v1/_mapping" -H 'Content-Type: application/json' -d '{"_meta":{"schema_version":2}}'; echo
docker compose up -d --no-deps --force-recreate api; echo "exit $?"
wait_api; echo "exit $?"
docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
docker compose logs api 2>&1 | grep -E 'StartupCheckError|Application startup'

curl -s -XPUT "$OS/client-emails-v1/_mapping" -H 'Content-Type: application/json' -d '{"_meta":{"schema_version":1}}'; echo
make up; echo "exit $?"
wait_api; echo "exit $?"
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | grep -E 'index|Startup check passed'
uuids | diff - /tmp/nevis-0018-uuids.txt && echo "uuids unchanged after restore"
rm /tmp/nevis-0018-uuids.txt
git status --porcelain
```

### Success Criteria

#### Automated Verification (agent runs, results recorded):

- [x] Before (Phase 1): no index or auto-create line, no
      `action.auto_create_index` setting, `indices HTTP 404`, no aliases.
- [x] After, first `make up`:
  - the log shows `Set cluster setting action.auto_create_index to
    -client-emails*,-documents*,+*`, then `Created index client-emails-v1
    with alias client-emails at schema version 1`, then the same for
    `documents-v1`, then `Startup check passed`;
  - the persistent settings hold `"action.auto_create_index":
    "-client-emails*,-documents*,+*"`;
  - the stray write to `documents-stray` answers `index_not_found_exception`,
    naming `[-documents*]`, and `documents-stray HTTP 404` shows no index
    was created;
  - the aliases list `client-emails client-emails-v1` and `documents
    documents-v1`;
  - both indices are `green`, and the cluster is `green`;
  - the documents mapping shows `_meta.schema_version` 1 and `dynamic`
    `strict`.
- [x] After, second `make up`:
  - `Cluster setting action.auto_create_index is already
    -client-emails*,-documents*,+*`;
  - both `Found index … behind alias … at schema version 1` lines;
  - no `Created index`;
  - `uuids unchanged`.
- [x] With `client-emails-v1` at schema version 2:
  - the api is `exited` with code 3;
  - the log shows a `StartupCheckError` naming `client-emails-v1`, `schema
    version 2`, `expected 1` and `make clean`, then `Application startup
    failed`.
- [x] After restoring `_meta` and running `make up`:
  - the api is `running`;
  - the log shows both `Found index …` lines;
  - `uuids unchanged after restore`.

  The dev stack is left this way.
- [x] `git status --porcelain` lists only the files in "Desired End State",
      this plan and the validation file.

#### Manual Verification:

- [x] The user sees the decisions and the design edits in the end-of-ticket
      summary.

---

## Testing Strategy

### Unit tests

- **`indices.py` without fakes:**
  - both files against the design;
  - discovery from file names;
  - the common settings and version for every file (0019's included);
  - the definition's alias;
  - the documents mapping checked against the pipelines.
- **Step 6 against `FakeIndices`, per index:**
  - missing;
  - matching;
  - the alias resolving elsewhere (another version, two indices, a plain
    index);
  - another schema version, or none;
  - a racing create, matching or not;
  - an index without its alias;
  - read and create errors.
- **`request`:** its `missing_ok` and `exists_ok` defaults.
- **Step 2's auto-create setting:**
  - missing → set;
  - expected, in either scope → left;
  - an older list in the app's own form → rewritten in its scope and
    logged;
  - any other value (`true`, `false`, a foreign pattern, a transient
    override) → stops;
  - the app form's pattern itself;
  - both settings written in order;
  - the value derived from the mappings, including 0019's.
- **The order of `STEPS`, and the lifespan on the default fake.**

### Integration tests

- An empty cluster gets both indices behind their aliases and stays
  `green`, and a second run keeps the UUIDs.
- A document saved through `documents` is chunked and embedded, and an
  unknown field is rejected through either alias.
- A second `_create` of the same email ID conflicts.
- From a cleared setting, the startup check sets auto-create, and a write
  to the missing `documents` alias is rejected with no index created.

### Manual testing steps

None beyond Phase 3's commands.

## Performance Considerations

Each start makes two `GET`s, and the first start also makes two creates.
That's negligible. The integration suite adds one document through the
ingest pipeline (about a second) and a few small writes.

## Migration Notes

None. The dev stack has no app indices yet, so the first `make up` creates
them. Later mapping changes mean a new `.v2.json` and `make clean` (1.2).

## Decisions Made in Planning

1. **The index and its alias are created in one request** (the
   create-index body's `aliases`). The ticket says "create the index, then
   the alias". One request does both, and no start can leave an index
   without its alias. The probe confirmed it works.
2. **The step reads with `GET <alias>`.** One call gives the indices the
   alias resolves to, their aliases, `_meta` and settings. It also catches
   a plain index named like the alias.
3. **"Already exists" is the 400 `resource_already_exists_exception`**,
   which `request(exists_ok=True)` turns into `None`. The step then reads
   again and checks, as the ticket asks. Any other 400 still fails.
4. **An index without its alias fails** with the fix (`POST _aliases`, or
   `make clean`). The alias isn't added automatically. It's an unexpected
   state that the step's own create can't produce (ADR-0008).
5. **The mismatch errors point at `make clean`.** There are no migrations
   (1.2, ticket assumption).
6. **Mappings are found from their file names**
   (`resources/mappings/<alias>.v<N>.json`). That makes the step generic,
   so 0019 adds only `clients.v1.json`. The version lives in the file name.
   A test pins `_meta.schema_version` to it, and another rules out two
   files for one alias.
7. **A `VersionedResource` base in `app/bootstrap/versioned.py`** shares
   the file naming and loading between pipelines and mappings, and
   `Pipeline` loses its `version` default (0017 comments 3 and 17).
8. **One step, `ensure_indices`, for row 6.** It goes after the pipelines,
   which `documents-v1` names. It works through the indices in alias order.
9. **The settings are written nested** (`"index": {…}`) instead of 0012's
   mixed flat keys. The probe applied exactly this form.
10. **A unit test checks the documents mapping against the pipelines**
    (0017 comment 17). It doesn't import anything at runtime.
11. **The "step 3" wording stays** (0017 comment 12). Step 6 is added at
    the end, so the number is still right.
12. **The integration tests check each alias before they write.** A write
    to a missing alias creates an index on the fly. That would make the red
    run's conflict test pass for the wrong reason and leave a plain index
    in the way.
13. **The Phase 3 mismatch uses `_meta.schema_version` on
    `client-emails-v1`**, changed with `PUT _mapping` and then restored. No
    data is lost, and the dev stack ends as it started, with the same UUIDs.
14. **`action.auto_create_index` is restricted in step 2** (the user's
    addition), not in a new step. It's a cluster setting like row 2's, it
    reads the same `_cluster/settings`, and it has to be in place before
    step 6 and before any write. The step shares one helper with the ML
    setting.
15. **The value is `-<alias>*` for each mapping file, then `+*`**, built
    from `MAPPINGS`. `<alias>*` covers the alias and its versioned indices.
    The final `+*` keeps plugin and system indices auto-creating, as the
    probe showed. 0019's `clients` is added without code changes.
16. **The existing-value rule is step 2's, with one exception (the
    user's decision).**
    - missing → set (persistent);
    - equal → leave;
    - a differing value in the app's own form (a comma-separated list of
      only `-<name>*` entries followed by a final `+*`,
      `APP_AUTO_CREATE_FORM`) → rewritten to the expected list, in the
      scope it was found in, with an `INFO` line giving the old and new
      values;
    - anything else (`true`, `false`, a foreign pattern), in either scope
      → fail with the value to set.

    A value in the app's form can only have come from the app, so
    rewriting it isn't overwriting someone else's choice (ADR-0008).
    Accepting other values that happen to deny our names (such as
    `false`) would mean copying OpenSearch's pattern rules into the app,
    so they still fail.
17. **`ensure_ml_node_setting` keeps its behaviour, writes and log lines.**
    Its error text becomes the generic one, which still names the setting.
    It stays callable on its own, so its four tests don't change.
18. **The stray-write integration test clears the setting first, then
    deletes `documents-v1`** to get a missing alias. It checks the setting
    before writing, so its red run can't create a plain index.
19. **Consequence for 0019, recorded in design 1.2.** Adding
    `clients.v1.json` changes the expected list. A cluster that already
    holds `-client-emails*,-documents*,+*` (the dev stack) has it rewritten
    at the next start. The log shows `Rewrote cluster setting
    action.auto_create_index (persistent) from -client-emails*,-documents*,+*
    to -client-emails*,-clients*,-documents*,+*`. 0019 needs no manual step
    and no `make clean`. Its dev-stack check can show that line. The
    integration stack starts empty each run, so it isn't affected.

## References

- Ticket: `meta/tickets/0018-index-bootstrap-with-aliases-documents-and-client-emails.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2 rows
  2 and 6, Versioning, Concurrent starts; 2.0, 2.2, 2.3, 6.1, 6.7, 8.5)
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Definitions: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  ("Definitions that worked", `index.json`),
  `meta/notes/2026-12-06-0022-brief-address-proof-example.md` (the same
  `index.json`)
- 0017: `meta/prs/0017-ingest-and-search-pipelines.md`,
  `meta/reviews/prs/0017-ingest-and-search-pipelines-review-1.md`
  (comments 2, 3, 12, 17)
- Code: `app/bootstrap/checks.py` (`request`, `ensure_pipeline`, `STEPS`),
  `app/bootstrap/pipelines.py`, `tests/unit/fakes.py`,
  `tests/integration/conftest.py`, `tests/integration/test_pipelines.py`
