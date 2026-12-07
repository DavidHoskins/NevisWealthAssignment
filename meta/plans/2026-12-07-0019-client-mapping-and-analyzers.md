---
date: "2026-12-07T21:00:00+00:00"
type: plan
skill: create-plan
ticket: "0019"
status: approved
---

# 0019: Client Mapping and Analyzers Implementation Plan

## Overview

Add `app/bootstrap/resources/mappings/clients.v1.json`: the `clients`
mapping of design 2.1, with its six analyzers. Step 6 from 0018 finds the
file and creates `clients-v1` behind the alias `clients`. Step 2 adds
`-clients*` to `action.auto_create_index`. No step code changes for this.

Two findings from the 0018 review are folded in (the user decided):

- **(a) The auto-create rewrite must not drop entries.** Today any list in
  the app's own form is rewritten to this build's list. From now on it is
  rewritten only when its deny entries are a subset of the expected ones,
  which is the case when a mapping was added. A list that denies a name this
  build has no mapping for stops startup with a clear error. That happens,
  for example, when an older build starts after a rollback or a branch
  switch.
- **(b) Two mapping files for one alias fail clearly at load time**, naming
  both files, instead of making step 6 fail on every start.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first.** The agent writes the failing unit and
  integration tests, runs them through `make` and keeps the output. It does
  this before any change under `app/`, and also runs Phase 3's "before"
  commands.
- **Phase 2** is the code and the mapping file, worked on until
  `make check` and `make test-integration` pass, then the documentation.
- **Phase 3 is checked by commands on the dev stack:**
  - the first start rewrites the setting to include `-clients*` (logged)
    and creates `clients-v1` behind `clients`;
  - a second start finds everything unchanged;
  - a list with an entry this build doesn't know stops the api, and is left
    as it was.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0019-client-mapping-and-analyzers.md`.

## Current State Analysis

- **`app/bootstrap/indices.py`** (0018):
  - `MAPPING_FILE` matches `<name>.v<N>.json`;
  - `IndexMapping(VersionedResource)` gives `alias`, `index`
    (`<alias>-v<N>`) and `definition()` (the template plus its alias);
  - `find_mappings(folder)` builds one `IndexMapping` per matching file,
    sorted by name. It doesn't check for two files with one name, so
    `documents.v1.json` plus `documents.v2.json` give two mappings for one
    alias. Step 6 then checks both against `documents` and always stops,
    and the deny list names `-documents*` twice. Only the unit test
    `test_each_alias_has_one_mapping_file`, on the real folder, rules this
    out today;
  - `MAPPINGS = find_mappings(RESOURCES / "mappings")`, at import;
  - `auto_create_index_value(mappings)` gives `-<alias>*` for each, then
    `+*`;
  - `APP_AUTO_CREATE_FORM` matches only `-<name>*` entries, then `+*`.
- **`app/bootstrap/checks.py`:**
  - `ensure_cluster_setting(context, name, expected, reason, rewritable)`
    sets a missing value (persistent), leaves an equal one, and rewrites a
    differing one in its own scope when `rewritable(value)` is true. Any
    other value stops startup with the generic error
    `Cluster setting <name> is <value>; expected <wanted>: <reason>. Set it
    to <wanted>, or remove it so the next start sets it, and restart.`
  - `ensure_auto_create_setting` passes `APP_AUTO_CREATE_FORM.fullmatch` as
    `rewritable`, so any app-form list is rewritten, including one with
    more entries than this build knows (review finding (a)).
  - `ensure_index(context, mapping)` and `ensure_indices` (for each of
    `MAPPINGS`) need no change for a third mapping.
- **Mapping files:** `client-emails.v1.json` and `documents.v1.json`, with
  `settings.index` nested and 2-space JSON.
- **Tests that name today's list or indices and must change:**
  - `tests/unit/test_checks.py`: `EXPECTED =
    "-client-emails*,-documents*,+*"`, and
    `test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched`
    pins `reads == ["client-emails", "documents"]`;
  - `tests/unit/test_indices.py`:
    `test_the_mappings_are_found_from_their_files` and the first assertion
    of `test_the_auto_create_value_denies_each_alias_then_allows_the_rest`;
  - `tests/unit/test_main.py::test_create_app_runs_the_default_steps`: the
    setting write and the two created indices;
  - `tests/integration/test_indices.py`: `INDICES` and
    `EXPECTED_AUTO_CREATE`.
- **Integration fixtures:** `without_the_indices` loops over `MAPPINGS`, so
  it deletes `clients-v1` with no change. `without_the_auto_create_setting`
  clears both scopes before a test, not after.
- **The dev stack (`nevis`)**, checked 2026-12-07 (scratchpad
  `s19/devstate.sh`, after `make up` on this branch with no changes):
  - api, opensearch and ollama `running`;
  - persistent `action.auto_create_index` =
    `-client-emails*,-documents*,+*`, nothing transient;
  - aliases `client-emails` → `client-emails-v1`, `documents` →
    `documents-v1`, both `green`; no `clients*` index;
  - api log: `Cluster setting action.auto_create_index is already
    -client-emails*,-documents*,+*`, both `Found index …` lines,
    `Startup check passed`.

### Key Discoveries

Probed on 2026-12-07 on a throwaway compose project, `nevis-probe19`
(`docker-compose.yml` plus `docker-compose.test.yml`, OpenSearch only,
removed with `down -v`), with opensearch-py from the `tools` image. The
script, the mapping and the output are in the session scratchpad
(`s19/probe.py`, `s19/clients.v1.json`, `s19/probe.out`). That first
probe used the design's trigram tokenizer as written (default
`token_chars`). The user then chose to restrict it to letters and digits;
a second probe (`nevis-probe19b`, also removed with `down -v`;
`s19/probe2.py`, `s19/clients.v1.letters.json`, `s19/probe2.out`) used
exactly the mapping planned below. Everything outside the trigram
tokenizer is identical in both.

- **OpenSearch 3.10.1 accepts the mapping as written.** Creating
  `clients-v1` with the alias `clients` was acknowledged, and the cluster
  is `green`. `_meta` reads back `{"schema_version": 1}` and `dynamic`
  `strict`. Each `search_analyzer` and `copy_to` (as `["full_name"]`)
  reads back. The analysis settings read back with numbers as strings.
- **`_analyze` through the alias gives the design's examples exactly**
  (`indices.analyze(index="clients", body={"analyzer": …, "text": …})`):

  | Analyzer | Text | Tokens |
  |---|---|---|
  | `email_parts` | `john.doe@neviswealth.com` | `john`, `doe`, `neviswealth`, `com` |
  | `email_prefix` | `john.doe@neviswealth.com` | `jo`, `joh`, `john`, `do`, `doe`, `ne`, `nev`, `nevi`, `nevis`, `nevisw`, `neviswe`, `neviswea`, `nevisweal`, `neviswealt`, `neviswealth`, `co`, `com` |
  | `url_parts` | `linkedin.com/in/johndoe` | `linkedin`, `com`, `in`, `johndoe` |
  | `name_text` | `José` | `jose` |
  | `name_prefix` | `José` | `jo`, `jos`, `jose` |
  | `trigram` | `neviswealth` | `nev`, `evi`, `vis`, `isw`, `swe`, `wea`, `eal`, `alt`, `lth` |
  | `trigram` | `john.doe@neviswealth.com` | `joh`, `ohn`, `doe`, `nev`, `evi`, `vis`, `isw`, `swe`, `wea`, `eal`, `alt`, `lth`, `com` (second probe, letters and digits only) |

  Folding works at both ends: `email_parts` on `Jöhn.Dœ@NevisWealth.com`
  gives `john`, `doe`, `neviswealth`, `com`, and `trigram` on
  `NevisWéalth` gives the same nine fragments. For contrast, `standard`
  splits the email into `john.doe`, `neviswealth.com` (ADR-0003's gotcha).
- **OpenSearch has a built-in `lowercase` normaliser.** `"normalizer":
  "lowercase"` is accepted without defining one, and `_analyze` with it
  gives `john.doe@x.com` for `John.DOE@X.com`. 0013's scratch mapping
  defined its own `email_lowercase`; it isn't needed.
- **A `term` query on `email` is normalised.** `term` with
  `JOHN.DOE@NEVISWEALTH.COM`, the lower-case form, or the stored
  `John.Doe@NevisWealth.com` all match the client. `_source` keeps the
  email as entered (3.1).
- **`copy_to` fills `full_name` and its subfields.** A client saved with
  `first_name` John and `last_name` Doe matches `match full_name "John Doe"`
  and `"Doe John"` with `operator: and`. `match first_name "John Doe"`
  (`and`) doesn't, which is why `full_name` exists. `full_name.prefix`
  matches `jo`, and `full_name.trigram` matches `lvare` for Álvarez.
  `full_name` isn't in `_source`.
- **The index-only analyzers search with their plain counterparts.**
  `match email.prefix "nevisw"` (`and`) finds the client. `match
  email.prefix "nevisxyz"` (default `or`) finds nothing, because the plain
  `email_parts` gives one token, `nevisxyz`. Searching with
  `email_prefix` would have matched on `ne`…`nevis`.
- **The other fields work as 2.1 says.** `email.parts` matches
  `NevisWealth`; `email.trigram` matches `wealth` (`and`); `description`
  (`english`: `plan`, `retir`, `invest`) matches "retirement planning";
  `social_links` matches `johndoe` and `LinkedIn`. `dynamic: strict`
  rejects an unknown field (400 `strict_dynamic_mapping_exception`).
- **The trigram tokenizer is restricted to letters and digits (user's
  decision, after the first probe).**
  - With the default `token_chars` (every character), `trigram` on the
    whole email also gave fragments across punctuation (`hn.`, `n.d`,
    `oe@`, `@ne`, `th.`, `.co`), and on `Mary-Jane O'Brien` across spaces,
    hyphens and apostrophes (`y-j`, `ne `, `e o`, `o'b`). These are noise
    for "matching in the middle of words" and make the index bigger.
  - With `"token_chars": ["letter", "digit"]` (second probe), it's
    accepted and reads back as written, and the cluster is `green`.
    `trigram` on `john.doe@neviswealth.com` gives only `joh`, `ohn`, `doe`,
    `nev`, `evi`, `vis`, `isw`, `swe`, `wea`, `eal`, `alt`, `lth`, `com`.
    `neviswealth` and `NevisWéalth` still give `nev` … `lth`, and
    `Mary-Jane O'Brien` gives `mar`, `ary`, `jan`, `ane`, `bri`, `rie`,
    `ien`. Digits count (`a1b2c3` → `a1b`, `1b2`, `b2c`, `2c3`).
  - Fragment matches still work (`match`, `operator: and`):
    `email.trigram` "wealth", "eviswea" and "NEVISWEALTH" find John Doe;
    `full_name.trigram` "ohn", "lvare", "alvarez" (folded Álvarez) and
    "brien" find their client.
  - What changes for a query: a query is split at punctuation too, so
    "doe@nev" matches (fragments `doe`, `nev`), while "n.do", "y-j" and
    "ryjan" give no matching fragments and find nothing. A word part under
    3 characters gives no fragment, as before ("ai" finds nothing); the
    prefix clause covers short input (4.2).
- **Other differences from the design's wording, recorded, not changed:**
  - `edge_ngram` stops at 20 characters, so a word longer than 20 isn't in
    `.prefix` in full, and a `.prefix` search for it (plain analyzer)
    finds nothing. The `token` clause on `email.parts` and `full_name`
    (4.2) still matches the whole word.
  - `standard` keeps `o'brien` as one token in `name_text`.
  - A document that sets `full_name` itself is accepted, since the field
    is mapped. The api builds the document (3.1), so it never does.
  - An `ngram` *filter* of 2–20 is refused (400, `index.max_ngram_diff`
    is 1); the `edge_ngram` filter has no such limit. The design uses
    `edge_ngram`, so nothing changes.

## Desired End State

```
app/bootstrap/resources/mappings/clients.v1.json   new: 2.0 + 2.1
app/bootstrap/indices.py          find_mappings fails on two files for one alias
app/bootstrap/checks.py           the auto-create rewrite only adds entries;
                                  an unknown entry stops startup
tests/unit/test_indices.py        + clients mapping pinned, + two files fail;
                                  three mappings, new list
tests/unit/test_checks.py         new EXPECTED, + the rewrite cases, + unknown entries stop
tests/unit/test_main.py           the default steps write the new list, create three indices
tests/integration/conftest.py     without_the_auto_create_setting also clears after the test
tests/integration/test_indices.py clients in INDICES, new list, + real rewrite, + unknown stops
tests/integration/test_client_mapping.py   new: _analyze examples, a saved client found
                                  through each field, prefix fields search plainly
README.md                         Startup check: step 2 list and rule, step 6 three indices
meta/research/2026-12-01-search-api-architecture.md   1.2 row 2, auto-create note,
                                  versioning (one file per alias); 2.1 and 4.2
                                  trigram letters and digits only
```

- On an empty cluster, startup creates `client-emails-v1`, `clients-v1`
  and `documents-v1`, each with its alias, and sets
  `action.auto_create_index` to `-client-emails*,-clients*,-documents*,+*`.
- A cluster holding `-client-emails*,-documents*,+*` (the dev stack) has it
  rewritten in its scope, logged as `Rewrote cluster setting
  action.auto_create_index (persistent) from -client-emails*,-documents*,+*
  to -client-emails*,-clients*,-documents*,+*`.
- A list in the app's form that denies a name this build has no mapping
  for (for example `-client-emails*,-clients*,-documents*,-notes*,+*`)
  stops startup. The error names the unknown entries, the value found and
  the value expected, and isn't followed by a write.
- Two mapping files for one alias raise a `ValueError` naming the alias
  and both files when `app.bootstrap.indices` is loaded, so the api and the
  tests stop at import.
- `_analyze` on `clients` gives the table above, and a saved client is
  found by "John Doe" on `full_name` and by a `term` on `email` in upper
  case.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- **The client query (4.2):** clauses, boosts, fuzziness, `_name`. Tests
  use plain `match` and `term` queries only (ticket).
- **Analyzer tuning beyond the trigram `token_chars`** (n-gram sizes,
  other filters). That belongs to the client query step and its
  evaluation set.
- **`POST /clients`, repositories and email uniqueness (3.1).** Tests save
  clients with the raw client through the alias.
- **Keeping the highest version per alias.** Considered for (b) and not
  chosen (see Implementation Approach).
- **Failing or warning on files in `mappings/` that don't match
  `<name>.v<N>.json`** (0018 review comment, left with (b)). A mistyped
  name shows at once: no index and no `Created` line.
- **Protecting older builds.** Builds before this one still rewrite any
  app-form list, so switching the dev stack back to `master` before this
  merge drops `-clients*` as before. The protection holds from this build
  on.
- **Migrations, reindexing and alias swaps** (1.2, future work).
- **Other 0018 review comments** (the `None` meanings in `ensure_index`,
  wording of `NO_MIGRATIONS`, the stray-write test deleting
  `documents-v1`, the two names for the setting in integration tests, the
  case-insensitive comparison, `checks.py` size). They stay as comments.

## Implementation Approach

### The `clients` mapping

`app/bootstrap/resources/mappings/clients.v1.json`, 2-space JSON like the
other two:

```json
{
  "settings": {
    "index": {
      "number_of_shards": 1,
      "number_of_replicas": 0,
      "analysis": {
        "tokenizer": {
          "non_alphanumeric": {"type": "pattern", "pattern": "[^\\p{L}\\p{N}]+"},
          "trigram": {"type": "ngram", "min_gram": 3, "max_gram": 3, "token_chars": ["letter", "digit"]}
        },
        "filter": {
          "prefix": {"type": "edge_ngram", "min_gram": 2, "max_gram": 20}
        },
        "analyzer": {
          "email_parts":  {"type": "custom", "tokenizer": "non_alphanumeric", "filter": ["lowercase", "asciifolding"]},
          "email_prefix": {"type": "custom", "tokenizer": "non_alphanumeric", "filter": ["lowercase", "asciifolding", "prefix"]},
          "url_parts":    {"type": "custom", "tokenizer": "non_alphanumeric", "filter": ["lowercase", "asciifolding"]},
          "name_text":    {"type": "custom", "tokenizer": "standard", "filter": ["lowercase", "asciifolding"]},
          "name_prefix":  {"type": "custom", "tokenizer": "standard", "filter": ["lowercase", "asciifolding", "prefix"]},
          "trigram":      {"type": "custom", "tokenizer": "trigram", "filter": ["lowercase", "asciifolding"]}
        }
      }
    }
  },
  "mappings": {
    "dynamic": "strict",
    "_meta": {"schema_version": 1},
    "properties": {
      "id": {"type": "keyword"},
      "first_name": {"type": "text", "analyzer": "name_text", "copy_to": "full_name",
        "fields": {"prefix": {"type": "text", "analyzer": "name_prefix", "search_analyzer": "name_text"}}},
      "last_name": {"type": "text", "analyzer": "name_text", "copy_to": "full_name",
        "fields": {"prefix": {"type": "text", "analyzer": "name_prefix", "search_analyzer": "name_text"}}},
      "full_name": {"type": "text", "analyzer": "name_text",
        "fields": {
          "prefix": {"type": "text", "analyzer": "name_prefix", "search_analyzer": "name_text"},
          "trigram": {"type": "text", "analyzer": "trigram"}}},
      "email": {"type": "keyword", "normalizer": "lowercase",
        "fields": {
          "parts": {"type": "text", "analyzer": "email_parts"},
          "prefix": {"type": "text", "analyzer": "email_prefix", "search_analyzer": "email_parts"},
          "trigram": {"type": "text", "analyzer": "trigram"}}},
      "description": {"type": "text", "analyzer": "english"},
      "social_links": {"type": "text", "analyzer": "url_parts"}
    }
  }
}
```

(Shown compact here; the file is written out one key per line, as the
other mapping files are, and is exactly the second probe's file
`s19/clients.v1.letters.json`.)

- The `trigram` tokenizer keeps only letters and digits
  (`token_chars`), so fragments never cross punctuation or spaces (user's
  decision; Key Discoveries).

- `url_parts` is defined as its own analyzer with the same steps as
  `email_parts` (2.1 names it), so `social_links` can be tuned on its own.
- One `prefix` filter (edge n-grams 2–20) serves both index-only
  analyzers.
- The built-in `lowercase` normaliser replaces 0013's custom one.
- `social_links` is indexed; not searching it is the query's business
  (2.1).

### (a) The auto-create rewrite only adds entries

In `app/bootstrap/checks.py`, `ensure_auto_create_setting` passes a new
predicate instead of `APP_AUTO_CREATE_FORM.fullmatch`:

```python
def auto_create_rewritable(value: str) -> bool:
    if not APP_AUTO_CREATE_FORM.fullmatch(value):
        return False
    expected = auto_create_index_value(MAPPINGS)
    unknown = sorted(set(value.split(",")) - set(expected.split(",")))
    if unknown:
        raise StartupCheckError(
            f"Cluster setting {AUTO_CREATE_SETTING} is {value}; it denies "
            f"{', '.join(unknown)}, which this build has no mapping for (a newer build "
            f"probably wrote it). Rewriting it to {expected} would let a write to those "
            "names create an index in place of their alias. Start a build that has those "
            f"mappings, or, if they are no longer used, set it to {expected}, or remove it "
            "so the next start sets it, and restart."
        )
    return True
```

- **A subset is rewritten, as today:** `+*`, `-documents*,+*`,
  `-client-emails*,-documents*,+*`, and the same entries in another order.
  The write and the `Rewrote …` log line are unchanged.
- **A value that isn't in the app's form** still gets the generic error
  from `ensure_cluster_setting`, unchanged.
- **`ensure_cluster_setting` doesn't change.** The predicate raises from
  the same `elif` the rewrite sits in, before any write. The ML setting is
  unaffected.
- The set difference uses the comma-separated entries, so `+*` is never
  unknown (both lists end with it).

### (b) Two mapping files for one alias fail at load time

In `app/bootstrap/indices.py`, `find_mappings` raises when two files share
a name:

```python
def find_mappings(folder: Path) -> tuple[IndexMapping, ...]:
    files = sorted(
        (match["name"], int(match["version"]), path.name)
        for path in folder.iterdir()
        if (match := MAPPING_FILE.fullmatch(path.name))
    )
    for name, group in itertools.groupby(files, key=lambda found: found[0]):
        names = [file for _, _, file in group]
        if len(names) > 1:
            raise ValueError(
                f"Found {len(names)} mapping files for the alias {name}: {', '.join(names)}. "
                "Keep one: there are no migrations yet (design 1.2), so a mapping change "
                f"edits {name}.v1.json and, in development, needs make clean."
            )
    return tuple(IndexMapping(name, version) for name, version, _ in files)
```

(The exact shape is the implementer's; the behaviour and the message
contents are what the tests pin.)

**Why fail rather than keep the highest version:**

- Design 1.2 keeps everything at version 1 during development, and a
  mapping change means wiping the cluster (`make clean`), not a second
  file. A second file has no use until migrations exist (future work).
- Keeping the highest would silently ignore a file, and the start would
  still stop at step 6 (the alias on `-v1`, expected `-v2`), further from
  the cause. Failing names both files at once.
- `MAPPINGS` is built at import, so the error stops the api before it
  serves and stops the test run at collection, which is where a broken
  resource folder should show. `ValueError` is used because `checks.py`
  (which defines `StartupCheckError`) imports `indices.py`.
- When reindex migrations arrive, this rule is revisited with them (2.2's
  `documents-v2` path).

## Phase 1: Failing tests (test first)

### Overview

Write or change every test below, then run them through `make` before any
change under `app/` (`git status --porcelain app/` empty). No new name is
imported from `app/`, so there are no collection errors; every listed test
fails on an assertion or a missing alias.

### Changes Required

#### 1. Unit tests: `tests/unit/test_indices.py`

| Test | Change | Criterion | Fails now because |
|---|---|---|---|
| `test_the_clients_mapping_follows_the_design` | new: `IndexMapping("clients", 1).template()` equals the whole planned file, including the trigram tokenizer's `"token_chars": ["letter", "digit"]` | Requirements: the six analyzers, index-only analyzers search with their plain counterparts, the 2.1 fields; trigram fragments stay inside words | `FileNotFoundError` |
| `test_the_mappings_are_found_from_their_files` | expects `client-emails`, `clients`, `documents` | AC2 (the file is picked up) | two mappings found |
| `test_the_auto_create_value_denies_each_alias_then_allows_the_rest` | `auto_create_index_value(MAPPINGS) == "-client-emails*,-clients*,-documents*,+*"` | AC2 (the deny list follows the files) | old list |
| `test_find_mappings_fails_on_two_files_for_one_alias` | new: `tmp_path` holds `documents.v1.json`, `documents.v2.json`, `clients.v1.json`; `pytest.raises(ValueError)`; the message names `documents`, both file names and `make clean` | (b) | no error raised |

`EACH_MAPPING` picks up `clients` with no change, so the common settings,
version and definition tests cover the new file too.

#### 2. Unit tests: `tests/unit/test_checks.py`

| Test | Change | Criterion | Fails now because |
|---|---|---|---|
| `EXPECTED` | `"-client-emails*,-clients*,-documents*,+*"` | | |
| `test_the_auto_create_setting_is_set_when_missing`, `…_already_expected_is_not_written`, `test_another_auto_create_setting_stops_startup`, `test_the_cluster_settings_step_sets_both_settings_when_missing` | unchanged bodies, new `EXPECTED` | AC2 | the old list is written or expected |
| `test_an_older_app_list_is_rewritten_in_its_scope_and_logged` | add the cases `-client-emails*,-documents*,+*` (persistent, 0018's list, `ids` `persistent-0018-list`) and `-documents*,-client-emails*,+*` (transient, `transient-reordered-subset`) | (a): a subset is rewritten | the old list is written |
| `test_an_app_list_with_entries_this_build_does_not_know_stops_startup` | new, parametrised: `-client-emails*,-clients*,-documents*,-notes*,+*` (persistent, `newer-build`) and `-documents*,-notes*,-archive*,+*` (transient, `unknown-and-missing`). `pytest.raises(StartupCheckError)`; the message names the setting, the value found, each unknown entry (`-notes*`, `-archive*`) and `EXPECTED`; `settings_writes == []`; the stored value is unchanged | (a): unknown entries stop startup | the list is rewritten, nothing raised |
| `test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched` | `reads == ["client-emails", "clients", "documents"]` | AC2 | two reads |

#### 3. Unit tests: `tests/unit/test_main.py`

`test_create_app_runs_the_default_steps`: the settings write is the new
list, and `cluster.indices.created` names `client-emails-v1`,
`clients-v1`, `documents-v1` with their aliases. (AC2; fails on the old
list.)

#### 4. Integration fixture: `tests/integration/conftest.py`

`without_the_auto_create_setting` becomes a yield fixture that clears both
scopes before and after the test, so a test that leaves an unknown entry
behind doesn't break the tests after it.

#### 5. Integration tests: `tests/integration/test_indices.py`

| Test | Change | Criterion | Fails now because |
|---|---|---|---|
| `INDICES` | adds `"clients": "clients-v1"` | | |
| `EXPECTED_AUTO_CREATE` | the new list | | |
| `test_an_empty_cluster_gets_each_index_behind_its_alias_and_is_green` | renamed from `…_both_indices_…`; loops over `INDICES` as now, so it covers `clients` and its `Created index clients-v1 with alias clients at schema version 1` line | AC2 (created) | `get_alias("clients")` 404 |
| `test_a_second_run_creates_nothing_and_keeps_the_index_uuids` | unchanged body, now over three indices | AC2 (untouched) | `clients-v1` missing |
| `test_a_field_outside_the_mapping_is_rejected` | adds a `clients` case with a full client body | Requirement: `dynamic: strict` (2.0) | alias assertion fails first |
| `test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected` | unchanged body, new list | AC2 | the old list is set |
| `test_an_older_app_list_on_the_cluster_is_rewritten_and_logged` | new, `without_the_auto_create_setting`: put persistent `-client-emails*,-documents*,+*`, run the steps; persistent holds `EXPECTED_AUTO_CREATE`, and the `Rewrote cluster setting action.auto_create_index (persistent) from … to …` line is logged | (a) on a real cluster (0018 review: the rewrite was only checked against the fake) | "is already" is logged instead |
| `test_an_app_list_with_an_unknown_entry_stops_startup_on_the_cluster` | new, `without_the_auto_create_setting`: put persistent `EXPECTED_AUTO_CREATE` with `-notes*` before `+*`; `pytest.raises(StartupCheckError, match="-notes\\*")`; the persistent value is unchanged | (a) on a real cluster | rewritten, nothing raised |

#### 6. Integration tests: `tests/integration/test_client_mapping.py` (new)

Same helpers as `test_indices.py` (`run_steps`, `alias_targets`). Each
test runs the steps, then asserts `alias_targets(opensearch, "clients") ==
["clients-v1"]` before using the alias. Without that guard a red run would
write to a missing `clients`, which today's deny list doesn't cover, and
auto-create a plain index.

| Test | What | Criterion |
|---|---|---|
| `test_each_analyzer_gives_the_design_example` | parametrised over the seven rows of the Key Discoveries table (ids = analyzer names, the last `trigram-whole-email`); `indices.analyze(index="clients", body={"analyzer": …, "text": …})` tokens equal the row exactly (the `email_prefix` row includes `nevisw`) | AC1 |
| `test_trigram_fragments_stay_inside_words` | `trigram` on `john.doe@neviswealth.com` and on `Mary-Jane O'Brien`: every token matches `[a-z0-9]{3}` (so no `@ne`, `n.d`, `y-j`, `ne `), and the email gives exactly the 13 fragments of the table | Design 2.1 as amended: letters and digits only |
| `test_a_saved_client_is_found_through_each_field` | parametrised: one client (`John` / `Doe`, `john.doe.<hex>@NevisWealth.com`, a retirement-planning description, `https://www.linkedin.com/in/johndoe`) saved through `clients` with `refresh=wait_for`, then a `bool` with the query in `must` and `ids: [<id>]` in `filter` gives one hit for each of: `match full_name "John Doe"` (`and`); `term email` with the email upper-cased; `match email.parts "NevisWealth"`; `match email.prefix "nevisw"`; `match email.trigram "wealth"` (`and`); `match full_name.prefix "jo"`; `match full_name.trigram "ohn"` (`and`); `match description "retirement planning"`; `match social_links "johndoe"`. Ids, in that order: `full_name`, `email-term-upper-case`, `email.parts`, `email.prefix`, `email.trigram`, `full_name.prefix`, `full_name.trigram`, `description`, `social_links`. | AC3 (the first two cases), requirements (the fields of 2.1) |
| `test_a_prefix_field_is_searched_with_the_plain_analyzer` | with the same kind of client: `match email.prefix "nevisxyz"` and `match full_name.prefix "joxyz"` (default `or`) give no hit for its id | Requirement: index-only analyzers search with their plain counterparts |

### Success Criteria

#### Automated Verification

- [ ] `git status --porcelain app/` is empty before the runs.
- [ ] `make test-unit` fails, exit non-zero, with exactly these failing:
      the four `test_indices.py` items above, the auto-create items in
      `test_checks.py` (set, already expected, older list, other value,
      both settings, the new unknown-entries cases), the untouched-indices
      item, and `test_create_app_runs_the_default_steps`. Every other unit
      test passes.
- [ ] `make test-integration` fails, exit non-zero: every new or changed
      item in `test_indices.py` and every item in
      `test_client_mapping.py` fails; the other integration tests pass.
- [ ] `make lint` and `make typecheck` pass on the tests (fix at once if
      not).
- [ ] Phase 3's "before" commands are run and recorded.
- [ ] All outputs are in the validation file.

---

## Phase 2: Implementation and documentation

### Overview

Add the mapping file and the two code changes, until everything passes;
then update the README and the design.

### Changes Required

#### 1. `app/bootstrap/resources/mappings/clients.v1.json` (new)

As in Implementation Approach.

#### 2. `app/bootstrap/indices.py`

`find_mappings` raises on two files for one alias (b).

#### 3. `app/bootstrap/checks.py`

`auto_create_rewritable` (a), passed as `rewritable` by
`ensure_auto_create_setting`. `APP_AUTO_CREATE_FORM` and
`auto_create_index_value` are imported as now.

#### 4. `README.md`, "Startup check"

- **Step 2:** the list is `-client-emails*,-clients*,-documents*,+*`. An
  older list in the same form is rewritten only when every name it denies
  still has a mapping (for example after a mapping file was added). If it
  denies a name this build has no mapping for (for example after
  switching to an older build), the api stops, and the error says what to
  do.
- **Step 6:** three indices, `client-emails-v1`, `clients-v1` and
  `documents-v1`, with their aliases. One sentence on `clients-v1`: its
  analyzers split emails and links into words, index word beginnings and
  3-character fragments, and fold accents (design 2.1). One mapping file
  per alias: two files for one alias stop the api at start-up with both
  names.

#### 5. `meta/research/2026-12-01-search-api-architecture.md`

- **1.2, row 2, "Unexpected state":** an older list in the app's own form
  is rewritten only if its deny entries are a subset of the expected ones;
  one that denies a name the build has no mapping for fails (a newer build
  wrote it).
- **1.2, "Why auto-create is restricted":** the same rule, and why: a
  rollback or branch switch must not silently drop a newer build's entry.
  "Checked in 0018" becomes "checked in 0018 and 0019".
- **1.2, "Versioning", "During development":** one mapping file per alias;
  a second file for the same alias stops the api at load time, naming both
  (0019).

- **2.1, analyzer table, `trigram` row:** "`ngram` tokenizer (min 3,
  max 3, letters and digits only) → `lowercase` → `asciifolding`", with a
  short note under the table: fragments are taken inside words only, so
  none crosses `.`, `@`, `-`, `'` or a space
  (`john.doe@neviswealth.com` → `joh` … `com`, with no `n.d` or `@ne`).
  Why: cross-punctuation fragments are noise for matching in the middle
  of words and enlarge the index; changed in 0019 at the user's request,
  after the probe.
- **4.2, "Matching in the middle of words":** the analyzer description
  gains "letters and digits only", and one line: a query is split at
  punctuation too, so a fragment that spans it ("n.do") matches nothing.

The rest of 2.1 needs no change: the probes matched its table and
examples exactly.

### Success Criteria

#### Automated Verification

- [ ] `make check` passes (lint, strict mypy, unit and component tests,
      coverage at least 90%; today 100%).
- [ ] `make test-integration` passes, including every Phase 1 item.
- [ ] Every Phase 1 test that failed now passes, with no test changed
      after Phase 1 other than lint fixes (any change is recorded with
      its reason).

---

## Phase 3: Dev-stack checks (commands)

### Overview

Show on the real dev stack that the first start after this change
rewrites the setting and creates `clients-v1`, that a second start
changes nothing, and that an unknown entry stops the api without being
rewritten. Each block is one WSL script starting with `make up`, from
`/mnt/f/Nevis - Backend Home Assignment`, run with `MSYS_NO_PATHCONV=1
wsl -d Ubuntu -- bash <script>`. Queries use `docker compose exec -T
opensearch curl -s http://localhost:9200/…`.

### Commands

1. **Before (Phase 1, no change under `app/`):** `make up`; then
   `_cluster/settings?flat_settings=true`, `_cat/aliases?h=alias,index`,
   `GET clients` (expected 404), and the api log lines for auto-create,
   indices and `Startup check passed`. Expected: the 0018 list, two
   aliases, no `clients`.
2. **First start after Phase 2:** `make up`; then:
   - the api log has `Rewrote cluster setting action.auto_create_index
     (persistent) from -client-emails*,-documents*,+* to
     -client-emails*,-clients*,-documents*,+*`, `Created index clients-v1
     with alias clients at schema version 1`, `Found index …` for the other
     two, and `Startup check passed`;
   - the persistent setting holds the new list, nothing transient;
   - `_cat/aliases` shows three aliases; `_cat/indices/clients-v1` is
     `green`; record the three index UUIDs;
   - `POST clients/_analyze {"analyzer": "email_parts", "text":
     "john.doe@neviswealth.com"}` gives the four tokens;
   - a stray write `POST clients-stray/_doc {"x": 1}` answers 404 with
     `[-clients*] which forbids automatic creation`, and `GET
     clients-stray` is 404.
3. **Second start:** `make up`; the log has `Cluster setting
   action.auto_create_index is already -client-emails*,-clients*,-documents*,+*`
   and three `Found index …` lines, no `Created index` and no `Rewrote`;
   the UUIDs are unchanged.
4. **Unknown entry:** `PUT _cluster/settings {"persistent":
   {"action.auto_create_index":
   "-client-emails*,-clients*,-documents*,-notes*,+*"}}`; `make up`
   (expected to fail); `docker compose ps -a api` shows the api exited
   (code 3, as in 0018); its log ends with the error naming `-notes*`;
   the setting still holds the `-notes*` list.
5. **Restore:** `PUT` the expected list back; `make up`; the api is
   `running` with `Cluster setting … is already …` and `Startup check
   passed`. The dev stack is left this way.

### Success Criteria

#### Automated Verification

- [ ] Each command above is recorded with its output and `(exit N)` in
      the validation file, with the results as stated.

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Unit Tests

- The `clients` file pinned against 2.1 in full, plus the generic
  per-mapping tests.
- Discovery: three mappings found; two files for one alias raise with both
  names.
- The auto-create rule: missing, equal, a subset rewritten (including
  0018's list and a reordered one), unknown entries stop with no write,
  other forms stop.
- Step 6 and the default steps over three mappings.

### Integration Tests

- `_analyze` gives the six design examples exactly, and trigram fragments stay inside words.
- A saved client is found through each 2.1 field (AC3: "John Doe" on
  `full_name`, an upper-case `term` on `email`), and the prefix subfields
  search with the plain analyzer.
- Three indices created on an empty cluster and left untouched on a second
  run; unknown fields rejected.
- The real cluster: an older list rewritten and logged; a list with an
  unknown entry stops startup and stays.

### Acceptance criteria → tests

| Acceptance criterion | Tests |
|---|---|
| AC1: `_analyze` gives the 2.1 examples | `test_client_mapping.py::test_each_analyzer_gives_the_design_example` (seven cases) |
| Trigram letters and digits only (user's addition) | unit `test_the_clients_mapping_follows_the_design`; `test_client_mapping.py::test_trigram_fragments_stay_inside_words`, `test_a_saved_client_is_found_through_each_field[email.trigram]`, `[full_name.trigram]` |
| AC2: an empty cluster gets `clients-v1` and `clients`; a second run leaves them untouched | integration `test_indices.py::test_an_empty_cluster_gets_each_index_behind_its_alias_and_is_green`, `::test_a_second_run_creates_nothing_and_keeps_the_index_uuids`; unit: `test_the_mappings_are_found_from_their_files`, the auto-create tests, the untouched-indices test, `test_create_app_runs_the_default_steps`; Phase 3 commands 2–3 |
| AC3: a saved client matches "John Doe" on `full_name` and an upper-case `term` on `email` | `test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name]`, `[email-term-upper-case]` |
| Requirement: analyzers and fields as in 2.1 | unit `test_indices.py::test_the_clients_mapping_follows_the_design`; the other `test_a_saved_client_is_found_through_each_field` cases |
| Requirement: index-only analyzers search with their plain counterparts | `test_the_clients_mapping_follows_the_design`; `test_a_prefix_field_is_searched_with_the_plain_analyzer` |
| (a) the rewrite only adds entries | unit: `test_an_older_app_list_is_rewritten_in_its_scope_and_logged`, `test_an_app_list_with_entries_this_build_does_not_know_stops_startup`; integration: `test_an_older_app_list_on_the_cluster_is_rewritten_and_logged`, `test_an_app_list_with_an_unknown_entry_stops_startup_on_the_cluster`; Phase 3 commands 2 and 4 |
| (b) two files for one alias fail at load | unit: `test_find_mappings_fails_on_two_files_for_one_alias` |
| Tests are written first | Phase 1 red runs in the validation file |

## Performance Considerations

- `clients-v1` adds one shard. The edge n-gram and trigram subfields make
  the index larger (ADR-0003), which is negligible at this scale.
- Each start makes one more alias read.

## Migration Notes

- **The dev stack needs no manual step:** its 0018 list is a subset, so
  the first start rewrites it and creates `clients-v1` (Phase 3).
- **Going back to a build before this one** rewrites the list without
  `-clients*` as before (not protected; see What We're NOT Doing). Going
  back to this build afterwards rewrites it again.
- **A build after this one that adds a mapping** gets its entry added the
  same way; going back to this build then stops startup with the
  unknown-entry error, whose fix is to start the newer build or set the
  list this build expects.

## References

- Ticket: `meta/tickets/0019-client-mapping-and-analyzers.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 2.0,
  2.1, 3.1, 4.2)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`
- 0013 notes, "Scratch client mapping that worked":
  `meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
- 0018: `meta/plans/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md`,
  `meta/prs/0018-index-bootstrap-with-aliases-documents-and-client-emails.md`,
  `meta/reviews/prs/0018-index-bootstrap-with-aliases-documents-and-client-emails-review-1.md`
  (findings (a) and (b))
- Code: `app/bootstrap/indices.py` (`find_mappings`,
  `auto_create_index_value`, `APP_AUTO_CREATE_FORM`),
  `app/bootstrap/checks.py` (`ensure_cluster_setting`,
  `ensure_auto_create_setting`, `ensure_index`)
