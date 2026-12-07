---
date: "2026-12-07T19:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0018"
pr_title: "Index Bootstrap with Aliases: Documents and Client Emails"
status: complete
---

# 0018: Index Bootstrap with Aliases: Documents and Client Emails

## Summary

The startup check gains step 6 of design 1.2, and step 2 gains a second
cluster setting. The user asked for both.

- **Step 6, `ensure_indices`:** the indices `client-emails-v1` (2.3) and
  `documents-v1` (2.2) behind their aliases `client-emails` and
  `documents`.
  - The mappings are versioned files,
    `app/bootstrap/resources/mappings/<alias>.v<N>.json`, found by file
    name. The alias comes from the name, the version from `v<N>`, and the
    index is `<alias>-v<N>`.
  - For each mapping the step reads `GET <alias>`. If the alias is
    missing, it creates the index together with its alias in one request.
    If the alias points at exactly the expected index and that index has
    the expected `_meta.schema_version`, it leaves both alone.
  - If a racing start already created the index (400
    `resource_already_exists_exception`), it reads the alias again and
    checks it.
  - Anything else stops startup: the alias on another index or on several,
    another schema version, or the index without its alias. Each error
    says what was found and points at `make clean` (no migrations yet).
- **Step 2, `action.auto_create_index`:** set to `-<alias>*` for each
  mapping file, then `+*`, so today `-client-emails*,-documents*,+*`. A
  write to one of the api's missing alias or index names then fails with
  404 instead of quietly creating a plain index that blocks the alias.
  Every other name, such as plugin and system indices, still auto-creates.
  The rule is step 2's (missing: set; equal: leave; other: stop), with one
  exception: a value in the app's own form (only `-<name>*` entries, then
  `+*`) is rewritten to the expected list in the scope it was found in,
  and the log gives both values.

Two probes on a throwaway cluster shaped the design:

- **A create-index request can name the alias**, so no start can leave an
  index without its alias. Creating an index that exists answers 400
  `resource_already_exists_exception`, with or without the alias in the
  body.
- **`GET <alias>` answers everything in one call:** the indices it resolves
  to (both keys when it points at two), their aliases, `_meta` (with
  `schema_version` as an `int`) and settings. A plain index named like the
  alias comes back under its own name with no aliases. A missing name is a
  404, even when only `<alias>-v1` exists without the alias.
- **A stored mapping isn't byte-for-byte the file** (`"parameters": {}` is
  added to the `knn_vector` method, settings come back as strings), so the
  step checks the alias and `_meta.schema_version`, the ticket's contract,
  not the whole mapping.
- **Both default pipelines take effect:** a document saved through
  `documents` got `embedding_chunks` and `embedding_chunks_vector`, and a
  `hybrid` query through `documents` got the model and the normalised score
  without naming either.
- **A write to a missing name creates an index on the fly by default**,
  and an index named like an alias blocks the alias
  (`invalid_alias_name_exception`). This led to the auto-create
  restriction.
- **The auto-create list parses as intended:** a denied missing name gives
  404 with `... contains [-documents*] which forbids automatic creation`,
  and nothing is created; other names (`scratch-probe`, `.probe-system`)
  still auto-create; explicit creates and the app's steps 1–5 are
  unaffected; `clients*` doesn't match `client-emails`, so each alias
  needs its own entry.
- **`_meta` can be changed in place** with `PUT <index>/_mapping`, which
  the dev-stack check uses to create and then undo a schema mismatch.

## Changes

### 1. The mapping files and resource modules

`app/bootstrap/resources/mappings/client-emails.v1.json`,
`app/bootstrap/resources/mappings/documents.v1.json`,
`app/bootstrap/versioned.py`, `app/bootstrap/indices.py` (all new),
`app/bootstrap/pipelines.py`

- **What:**
  - Both mappings have 1 shard, 0 replicas, `dynamic: strict` and
    `_meta.schema_version: 1`, with nested `settings.index`.
    `documents.v1.json` adds `index.knn`, `index.default_pipeline:
    documents-ingest`, `index.search.default_pipeline: documents-hybrid`
    and the 2.2 fields, including the nested `knn_vector` (384, HNSW,
    `lucene`, `cosinesimil`). `client-emails.v1.json` maps only
    `client_id` (`keyword`).
  - `VersionedResource` (frozen dataclass: `folder`, `name`, `version`)
    gives the `file` and `template()`. `Pipeline` now extends it, and its
    `version` has no default, so each pipeline constant says `version=1`.
  - `IndexMapping` extends it with `alias`, `index` and `definition()`
    (the template plus its alias). `find_mappings` builds one per file
    matching `<alias>.v<N>.json`, sorted by alias, into `MAPPINGS`.
    `auto_create_index_value` builds the deny list, and
    `APP_AUTO_CREATE_FORM` recognises a list in the app's form.
- **Why:** mappings are part of the schema, so they are versioned files
  (6.7), like the pipelines. The shared base answers 0017 review comments
  3 and 17 (the version declared in three places, no single source for the
  contracts).
- **Effect:** 0019 adds `clients` by adding `clients.v1.json`, with no code
  change: step 6 creates `clients-v1` behind `clients`, and the deny list
  becomes `-client-emails*,-clients*,-documents*,+*`. A cluster holding the
  current list (the dev stack) has it rewritten on the next start, with a
  `Rewrote cluster setting ...` line, and needs no manual step. A mapping
  change means a new `.v<N>.json` (and, today, `make clean`).

### 2. Step 2: the cluster settings

`app/bootstrap/checks.py`

- **What:** `ensure_cluster_setting(context, name, expected, reason,
  rewritable)` holds step 2's rule for any setting: it reads the value in
  force (transient over persistent), sets it persistent if missing, leaves
  it if equal, rewrites it in its own scope if `rewritable` accepts it, and
  otherwise stops with the value to set. `ensure_ml_node_setting` and the
  new `ensure_auto_create_setting` call it, and `ensure_cluster_settings`
  (now `STEPS[1]`) runs both.
- **Why:** the restriction must be in place before step 6 and before any
  write, and it reads the same `_cluster/settings` as row 2, so it belongs
  in step 2, not a new step. Only a list in the app's form is rewritten,
  because only the app writes that form (ADR-0008).
- **Effect:** the ML setting keeps its writes and log lines; only its
  error text is now the generic one, which still names the setting. Every
  start makes one more settings read, and the first start one more write.

### 3. Step 6: the indices

`app/bootstrap/checks.py`

- **What:** `request` gains `exists_ok`: a 400
  `resource_already_exists_exception` returns `None`, and any other error
  still becomes a chained `StartupCheckError`. `ensure_index(context,
  mapping)` reads, creates or re-reads, and checks, as in the summary, and
  logs `Created index <index> with alias <alias> at schema version <N>` or
  `Found index <index> behind alias <alias> at schema version <N>`.
  `ensure_indices` runs it for each of `MAPPINGS`, after the pipelines that
  `documents-v1` names. `STEPS` has six steps.
- **Why:** design 1.2 row 6, the ticket and ADR-0008: check before
  writing, never overwrite or delete, and fail with the fix. An index
  without its alias isn't repaired automatically, because the step's own
  create can't produce that state.
- **Effect:** every start reads each alias, and the first start creates
  each index. 0019's `clients` and 0021's search tests use these indices
  through their aliases, the only names the api uses.

### 4. Test fakes and fixtures

`tests/unit/fakes.py`, `tests/unit/conftest.py`,
`tests/integration/conftest.py`

- **What:** `FakeIndices` (on `FakeCluster`, sharing its `errors` dict)
  answers `indices.get` by index or alias and `indices.create` with the
  real "already exists" error, records reads and creates, and can simulate
  a racing start (`created_elsewhere`). The integration conftest adds
  `without_the_indices` (deletes each mapping's index, looping over
  `MAPPINGS`) and `without_the_auto_create_setting` (clears both scopes).
- **Why:** the unit tests need every state of step 6 without a cluster;
  the integration tests start from an empty cluster.
- **Effect:** a new mapping file is cleaned up by the fixture with no test
  change.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **README:** step 2 describes the auto-create setting, its list and the
    rewrite of an older list in the app's form; step 6 describes the
    indices, their aliases and the failures. The closing change (review)
    says that only `documents-v1` uses the pipelines, as its
    `index.default_pipeline` and `index.search.default_pipeline`, and adds
    the "index exists without its alias" failure.
  - **Design 1.2:** row 2 covers both settings and the rewrite rule; row 6
    says the alias is created in the same request and lists the three
    failures; a new "Why auto-create is restricted" note; the concurrent
    starts note covers the index race. **6.1:** `indices.py` and
    `versioned.py` in the layout. **8.5:** "the cluster settings it
    applies".
- **Why:** the design still said "then the alias" and named only the ML
  setting in row 2.
- **Effect:** none on code.

### 6. Plan, validation and review

- **Plan** `meta/plans/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md`:
  `complete`, its last item ticked.
- **Validation** `meta/validations/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md`:
  every command and its output.
- **Review** `meta/reviews/prs/0018-index-bootstrap-with-aliases-documents-and-client-emails-review-1.md`.
- **Ticket** 0018: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` (or `docker compose` and
`curl` for the dev-stack checks), recorded with exit codes in the
validation file, except this closing run, shown below.

**Red run (Phase 1).** Before any change under `app/`
(`git status --porcelain app/` empty):

- `make test-unit` stopped at collection (exit 2): `cannot import name
  'AUTO_CREATE_SETTING'` and `No module named 'app.bootstrap.indices'`.
- With `--continue-on-collection-errors`: the same two errors,
  `test_create_app_runs_the_default_steps` failed (no auto-create write),
  and the other 62 unit tests passed.
- Integration: all seven new `test_indices.py` items failed before writing
  anything (six with `NotFoundError` 404, the auto-create test with
  `KeyError: 'action.auto_create_index'`); the eight existing ones passed.
- `make lint`: two `I001` for the missing imports and one `SIM300` in a
  new test, fixed at once.

**Green runs.**

| When | Unit | `make check` | `make test-integration` |
|---|---|---|---|
| Phase 2 | 182 passed | 185 passed, 100%, exit 0 | 15 passed, exit 0 |
| Closing run, after the README fix | | 185 passed, 100%, exit 0 | 15 passed, exit 0 |

Lint and strict mypy (31 source files) passed in both. The closing run:

```
$ make check 2>&1 | grep -E 'All checks passed|files already formatted|Success: no issues|^tests/|^TOTAL|Required test coverage|passed|failed|error'
All checks passed!
31 files already formatted
Success: no issues found in 31 source files
tests/component/test_app.py ...                                          [  1%]
tests/unit/test_asgi.py ..                                               [  2%]
tests/unit/test_checks.py .............................................. [ 27%]
tests/unit/test_config.py .............................................  [ 79%]
tests/unit/test_indices.py ......................                        [ 91%]
tests/unit/test_main.py .......                                          [ 95%]
tests/unit/test_pipelines.py .........                                   [100%]
TOTAL     334      0     66      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 185 passed, 15 deselected in 11.56s ======================
make check exit 0
$ make test-integration 2>&1 | grep -E '^tests/integration|^(FAILED|ERROR)|passed|failed'
tests/integration/test_embedding_model.py ..                             [ 13%]
tests/integration/test_indices.py .......                                [ 60%]
tests/integration/test_pipelines.py ...                                  [ 80%]
tests/integration/test_stack.py ..                                       [ 93%]
tests/integration/test_startup_check.py .                                [100%]
===================== 15 passed, 185 deselected in 49.76s ======================
make test-integration exit 0
```

**Unit tests (AC3 and the requirements).** `test_indices.py` pins both
files against the design, the common settings and the version in each
file, the file-name discovery, one file per alias, the index name, the
definition, the documents mapping against the pipelines (default pipeline
names and the fields the ingest pipeline writes), the deny list, and which
values match the app's form. `test_checks.py` covers the auto-create
setting (missing, equal, an older app list rewritten in its scope and
logged, any other value in either scope stops), both `request` defaults,
and step 6: missing, left untouched, an alias elsewhere, another schema
version, a racing create read again (and stopping at another version), an
index without its alias, and read and create errors. `test_main.py` checks
the default steps write the setting and create both indices with their
aliases.

**Integration (AC1, AC2, AC4, AC5)**, on `nevis-test`:

- an empty cluster gets both indices behind their aliases, and the
  cluster is `green`;
- a second run creates nothing, and the index UUIDs are unchanged;
- a document saved through `documents` gets `embedding_chunks` and
  `embedding_chunks_vector`; a field outside the mapping is rejected;
- a second `_create` with the same `client-emails` ID gets a 409;
- an empty cluster gets the auto-create setting, and a stray write to the
  missing `documents` alias is rejected with 404.

**Dev stack before and after (Phase 3).**

- **Before:** `Startup check passed` with no index or auto-create line, no
  `action.auto_create_index`, `indices HTTP 404`, no aliases.
- **First `make up`:** `Set cluster setting action.auto_create_index to
  -client-emails*,-documents*,+*`, `Created index client-emails-v1 with
  alias client-emails at schema version 1`, the same for `documents-v1`,
  then `Startup check passed`. The persistent settings hold the list. A
  stray write to `documents-stray` answered `index_not_found_exception`
  (`... contains [-documents*] which forbids automatic creation of the
  index`), and `documents-stray HTTP 404` shows no index was created. Both
  aliases point at their `-v1` index; both indices and the cluster are
  `green`; the documents mapping has `schema_version` 1 and `dynamic`
  `strict`.
- **Second `make up`:** `Cluster setting action.auto_create_index is
  already ...`, both `Found index ...` lines, no `Created index`, `uuids
  unchanged`.
- **`client-emails-v1` at schema version 2** (`PUT _mapping` on `_meta`):
  the api `exited` with code 3:

  > Index client-emails-v1 is at schema version 2, expected 1. There are
  > no migrations yet (design 1.2): in development, run make clean, which
  > deletes all data.

- **`_meta` restored plus `make up`:** the api is `running`, both `Found
  index ...` lines, `uuids unchanged after restore`. The dev stack is left
  this way.

## Review

One round, over the correctness, test-coverage, code-quality, standards,
architecture, documentation and safety lenses.

### Round 1: COMMENT, no critical or major, 12 minor, 11 suggestions

`meta/reviews/prs/0018-index-bootstrap-with-aliases-documents-and-client-emails-review-1.md`

Fixed in the closing change (text only): README step 6 now says that only
`documents-v1` sets `index.default_pipeline` and
`index.search.default_pipeline` (minor, README.md:121-123), and lists the
"index exists without its alias" failure (suggestion, README.md:125-128).

**Two for the user to decide on:**

- **(a) The rewrite rule also applies in reverse** (minor,
  checks.py:169-176, architecture and safety). Any differing list in the
  app's form is rewritten to this build's list, so an older build (a
  rollback, or switching to an older branch on the dev stack) silently
  drops newer `-<alias>*` entries, logged only at INFO. Until the newer
  build starts again, a stray write to, say, a missing `clients` creates
  a plain index that blocks the alias. Rewriting only when the stored deny
  entries are a subset of the expected ones (and stopping or warning
  otherwise) would prevent it, at the cost of a manual step on a rollback.
- **(b) A second mapping file for the same alias makes startup fail**
  (minor, indices.py:29-36). Every `<alias>.v<N>.json` is a current
  mapping, so adding `documents.v2.json` next to v1 (the design's reindex
  path) makes step 6 check both against one alias and always stop, and
  the deny list names `-documents*` twice. Only a unit test rules it out
  today. The choice is to keep the highest version per alias, or to fail
  clearly at load time; it matters once a v2 mapping is planned.

Left as comments:

- **Mapping files with the wrong name are skipped silently** (minor). The
  names are the app's own, and a missed file shows at once (no index, no
  `Created` line); a warning can come with (b).
- **`None` has two meanings in `ensure_index`** (minor). Every path is
  tested; a helper is a refactor for a later change to the step.
- **`NO_MIGRATIONS` cites "design 1.2" and lacks "and restart"** (minor).
  Wording only; tested messages pin the facts, not the phrasing.
- **"Exists without its alias" rewords the `make clean` advice** (minor).
  Wording only; it also gives the `POST _aliases` fix, which the others
  don't.
- **The stray-write test deletes `documents-v1`** (minor). Later modules
  re-run `STEPS`, so it's restored; writing to `documents-v999` instead is
  a test tidy for later.
- **The `exists_ok` contract is checked only against hand-built errors**
  (minor). The probe saw the real error, and the racing-create path is
  shaped exactly like it; an integration test can follow.
- **The integration tests name the auto-create setting two ways** (minor).
  Test-only; a later tidy.
- **`without_the_indices` takes its names from app code** (minor). The
  simplify pass made it loop over `MAPPINGS` deliberately, so 0019 needs
  no fixture change.
- **The case-insensitive comparison** (minor, low confidence). The app
  writes lower case, and an upper-case list doesn't match the app's form,
  so it can only come from someone else; a fix belongs with (a).
- **The race-path log assumes another start** (suggestion). The stale
  index case it also covers then fails with its own clear error.
- **The predicate is typed `Callable[[str], object]`** (suggestion).
  Strict mypy is clean.
- **Node-level `opensearch.yml` values are ignored** (suggestion). The app
  owns the setting; the stack has no such node value.
- **`MAPPINGS` is a global read at import time** (suggestion). The tests
  use it as a fixed list; a parameter can come when something needs
  another list.
- **`find_mappings` is tested against one non-matching name**
  (suggestion). A later test tidy, with (b).
- **No test reaches the `alias not in aliases` clause** (suggestion). It
  is a guard on the response's shape; the re-read covers the real case.
- **The rewrite is only checked against the fake** (suggestion). 0019's
  dev-stack check can show the real rewrite.
- **The version comes from two places** (pipelines in code, mappings in
  the file name) (suggestion). Both are pinned by tests; a design line can
  follow.
- **`checks.py` grows with each step** (suggestion). About 425 lines;
  split when the next step arrives.
- **No documented way to remove the persistent setting** (suggestion).
  `make clean` removes it with the data; the reset command can join the
  README later.

## Commits on the branch

| Commit | Message |
|---|---|
| `84341b7` | Add plan for ticket 0018: index bootstrap with aliases |
| `2d62f5b` | Add failing tests for the index step and the auto-create setting (ticket 0018) |
| `ee1647d` | Add the index step with aliases and restrict auto-create (ticket 0018) |
| `947dd0f` | Reuse answer() and the mapping list in 0018 tests |

The closing commit adds this document and the review, makes the README
fix, and closes the ticket and the plan.
