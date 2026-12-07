---
date: "2026-12-07T23:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0019"
pr_title: "Client Mapping and Analyzers"
status: complete
---

# 0019: Client Mapping and Analyzers

## Summary

- **The `clients` index.** `clients.v1.json` adds the 2.1 mapping with its
  six analyzers: `email_parts`, `email_prefix` (index only), `url_parts`,
  `name_text`, `name_prefix` (index only) and `trigram`. Step 6 from 0018
  finds the file and creates `clients-v1` behind the alias `clients`. Step
  2 adds `-clients*` to `action.auto_create_index`. Neither step's code
  changes for this.
- **Probe-confirmed analyzers.** Two probes on throwaway clusters
  (`nevis-probe19`, `nevis-probe19b`, removed with `down -v`) checked the
  mapping on OpenSearch 3.10.1. `_analyze` through the alias gives the
  design's examples exactly:

  | Analyzer | Text | Tokens |
  |---|---|---|
  | `email_parts` | `john.doe@neviswealth.com` | `john`, `doe`, `neviswealth`, `com` |
  | `email_prefix` | `john.doe@neviswealth.com` | `jo` … `john`, `do`, `doe`, `ne` … `nevisw` … `neviswealth`, `co`, `com` |
  | `url_parts` | `linkedin.com/in/johndoe` | `linkedin`, `com`, `in`, `johndoe` |
  | `name_text` | `José` | `jose` |
  | `name_prefix` | `José` | `jo`, `jos`, `jose` |
  | `trigram` | `neviswealth` | `nev`, `evi`, `vis`, `isw`, `swe`, `wea`, `eal`, `alt`, `lth` |

  The probes also showed that `"normalizer": "lowercase"` is built in, that
  a `term` on `email` is normalised, that `copy_to` fills `full_name` and
  its subfields, and that each index-only analyzer searches with its plain
  counterpart.
- **Trigram `token_chars` (the user's request, after the first probe).**
  The `trigram` tokenizer keeps letters and digits only, so no fragment
  crosses `.`, `@`, `-`, `'` or a space. `john.doe@neviswealth.com` gives
  `joh` … `com`, with no `n.d` or `@ne`.
- **The auto-create rewrite only adds entries (0018 review (a)).** A list
  in the app's own form is rewritten only when its deny entries are a
  subset of this build's. A list that denies a name this build has no
  mapping for (a newer build wrote it) stops startup and is left as it is.
- **One mapping file per alias (0018 review (b)).** Two files for one
  alias raise a `ValueError` naming both when `app.bootstrap.indices`
  loads.
- **Step 3 waits for `DEPLOYED` (round 1 review).** After its deploy task
  completes, startup now waits until the model reads `DEPLOYED`. A model
  left in another state, such as `DEPLOY_FAILED`, stops startup with the
  redeploy and removal steps. This changes the step 3 behaviour that 0016
  built. It is outside the ticket's scope: the new test order exposed it.

## Changes

### 1. The `clients` mapping

`app/bootstrap/resources/mappings/clients.v1.json` (new)

- **What:** 1 shard, 0 replicas, `dynamic: strict`,
  `_meta.schema_version: 1`. The analysis settings are the
  `non_alphanumeric` pattern tokenizer (`[^\p{L}\p{N}]+`), the `trigram`
  `ngram` tokenizer (3–3, `letter` and `digit`), the `prefix` `edge_ngram`
  filter (2–20) and the six analyzers. The fields:
  - `id` (`keyword`);
  - `first_name` and `last_name` (`name_text`, with `.prefix`), both copied
    to `full_name`;
  - `full_name` (`name_text`, with `.prefix` and `.trigram`);
  - `email` (`keyword` with the `lowercase` normaliser, with `.parts`,
    `.prefix` and `.trigram`);
  - `description` (`english`);
  - `social_links` (`url_parts`).

  Each `.prefix` field searches with `name_text` or `email_parts`.
- **Why:** design 2.1 and ADR-0003. "NevisWealth" has to match
  `john.doe@neviswealth.com`, which `standard` can't do.
- **Effect:** step 6 creates `clients-v1` behind `clients` with no code
  change, and the deny list becomes
  `-client-emails*,-clients*,-documents*,+*`. The 4.2 client query step can
  rely on these fields and analyzers: there is a field for each clause
  (exact email, token, prefix, fuzzy, infix, description). The `cross_fields`
  fix named in 4.2's "Known gap" would need a combined field, which is a
  mapping change (round 1 suggestion).

### 2. The auto-create rewrite only adds entries

`app/bootstrap/checks.py`

- **What:** `auto_create_rewritable(value)` replaces
  `APP_AUTO_CREATE_FORM.fullmatch` as the `rewritable` callback of
  `ensure_auto_create_setting`. A value not in the app's form is not
  rewritable, as before. A value in that form that denies an entry this
  build's list doesn't have raises a `StartupCheckError` before anything
  is written. The error names the unknown entries, the value found, the
  value expected and the fix. Any other value in the app's form is
  rewritten.
- **Why:** 0018 review finding (a), decided by the user. A rollback or a
  branch switch must not silently drop a newer build's entry. Without the
  entry, a stray write would create a plain index that blocks that build's
  alias.
- **Effect:** the dev stack's list (`-client-emails*,-documents*,+*`) is a
  subset, so it was rewritten on the first start with no manual step.
  Retiring a mapping later stops every existing cluster at startup until
  the setting is edited by hand. The error says how.

### 3. One mapping file per alias

`app/bootstrap/indices.py`

- **What:** `find_mappings` sorts the matching files by alias and version,
  groups them by alias, and raises a `ValueError` naming the alias and the
  files when an alias has more than one.
- **Why:** 0018 review finding (b), decided by the user. With two files,
  step 6 checked both against one alias and failed on every start, and the
  deny list named the alias twice.
- **Effect:** the api, `make check` and the tests stop at import if a
  second file is added. Until there are migrations, a mapping change edits
  the `v1` file.

### 4. Step 3 waits for the model to read `DEPLOYED`

`app/bootstrap/checks.py`

- **What:** `deploy_model` waits for its deploy task, then polls the model
  with `wait_for_model` (bounded by
  `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`). It raises unless the model
  reads `DEPLOYED`. `redeploy_steps(model_id)` holds the redeploy and
  removal advice that both wrong-state errors share.
- **Why:** ML Commons writes the task state and the model state as two
  separate updates. For a moment the task reads `COMPLETED` while the model
  still reads `DEPLOYING`. The step logged `is deployed` too early, and the
  embedding-model integration test failed 2 of 3 runs once
  `test_client_mapping.py` sorted ahead of it.
- **Effect:** `Embedding model … is deployed` and
  `context.embedding_model_id` now match the cluster. In the normal case it
  costs one more GET. A deploy can now wait up to twice the timeout, and a
  first start up to three times, because each wait has its own timeout.
  Steps 4–6 are unchanged.

### 5. Tests

`tests/unit/test_indices.py`, `tests/unit/test_checks.py`,
`tests/unit/test_main.py`, `tests/integration/conftest.py`,
`tests/integration/test_indices.py`,
`tests/integration/test_client_mapping.py` (new),
`tests/integration/test_embedding_model.py`

- **What:** see Tests and validation. `without_the_auto_create_setting`
  now also clears the setting after each test. `test_indices.py` adds
  `clients` to its list of indices and uses the new deny list.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** the fixtures that loop over `MAPPINGS` picked up `clients`
  with no change.

### 6. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **README:** step 2 gives the new list and the subset rule. Step 3 says
    the timeout bounds each wait, so a first start can take several
    multiples of it. Step 6 lists three indices, one file per alias, and
    what the `clients-v1` analyzers do.
  - **Design 1.2:** row 2 has the subset rule. Row 3 waits for `DEPLOYED`
    after the deploy task and lists the new failure (changed in 0019). The
    auto-create note says the rewrite only adds entries, and the
    versioning note says one file per alias.
  - **Design 2.1 and 4.2:** the trigram tokenizer is letters and digits
    only, with the reason.
  - **Design 6.7:** the `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` row
    covers each wait.
- **Why:** these documents describe startup and the mapping, and the
  round 2 review found row 3 and the timeout wording out of date.
- **Effect:** none on code.

### 7. Plan, validation and reviews

- **Plan** `meta/plans/2026-12-07-0019-client-mapping-and-analyzers.md`:
  `complete`.
- **Validation** `meta/validations/2026-12-07-0019-client-mapping-and-analyzers.md`:
  every command and its output. "Final checks" was renamed "Checks before
  review", because later runs follow it.
- **Reviews** `meta/reviews/prs/0019-client-mapping-and-analyzers-review-1.md`
  and `-review-2.md`.
- **Ticket** 0019: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` (or `docker compose` and
`curl` for the dev-stack checks). The validation file records them with
their exit codes, except this closing run, shown below.

**Red runs (Phase 1).** Before any change under `app/`
(`git status --porcelain app/` empty):

- `make test-unit`: 23 failed, 165 passed (exit 2). The failures were
  exactly the planned items: 4 in `test_indices.py`, 18 in
  `test_checks.py` and `test_create_app_runs_the_default_steps`.
- `make test-integration`: 25 failed, 12 passed (exit 2). These were all
  19 items of `test_client_mapping.py` and the 6 new or changed items of
  `test_indices.py`.
- Lint and typecheck passed. One `SIM300` in a new test was fixed before
  the run.

**Green runs.**

| When | `make check` | `make test-integration` |
|---|---|---|
| Phase 2 | 198 passed, 347 statements, 100%, exit 0 | 1 failed, 36 passed (the flaky test below) |
| Phase 2, test fix | 198 passed, 100%, exit 0 | 37 passed, three runs in a row |
| Round 1 fix (red first: the 3 new unit tests failed, 194 passed) | 200 passed, 352 statements, 100%, exit 0 | 37 passed, three runs in a row |
| Closing run, after the round 2 text fixes | 200 passed, 352 statements, 100%, exit 0 | 37 passed, exit 0 |

The closing run (`make up`, then both in one script, output saved to a
file):

```
make up exit 0
make check exit 0
make test-integration exit 0
All checks passed!
32 files already formatted
Success: no issues found in 32 source files
TOTAL     352      0     76      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 200 passed, 37 deselected in 14.44s ======================
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 200 deselected in 78.91s (0:01:18) =================
```

**Analyzer and field tests** (`test_client_mapping.py`, on `nevis-test`):

- `test_each_analyzer_gives_the_design_example` checks seven cases: the
  six design examples and the trigram on the whole email. It pins the
  `_analyze` output exactly (AC1).
- `test_trigram_fragments_stay_inside_words`: `Mary-Jane O'Brien` gives
  only 3-character letter-or-digit fragments.
- `test_a_saved_client_is_found_through_each_field` covers nine fields:
  "John Doe" on `full_name`, a `term` on `email` in upper case (AC3),
  `email.parts`, `email.prefix`, `email.trigram`, `full_name.prefix`,
  `full_name.trigram`, `description` and `social_links`.
- `test_a_prefix_field_is_searched_with_the_plain_analyzer`: `nevisxyz` on
  `email.prefix` and `joxyz` on `full_name.prefix` find nothing.
- `test_indices.py`:
  - an empty cluster gets all three indices behind their aliases, and a
    second run keeps the UUIDs (AC2);
  - a field outside the `clients` mapping is rejected;
  - on the real cluster, an older list is rewritten and logged;
  - a list with an unknown entry stops startup and is left as it was.
- Unit:
  - `test_the_clients_mapping_follows_the_design` pins the file against
    2.1;
  - `test_find_mappings_fails_on_two_files_for_one_alias` covers (b);
  - the auto-create tests cover the subset rewrite (0018's list, a
    reordered subset), unknown entries stopping with no write, and other
    forms stopping;
  - `test_create_app_runs_the_default_steps` covers the default steps,
    which write the new list and create three indices.

**The flaky test and its fix.**
`test_embedding_model.py::test_an_empty_cluster_gets_the_setting_and_a_deployed_model`
failed in 2 of 3 Phase 2 runs (`'DEPLOYING' == 'DEPLOYED'`).
`test_client_mapping.py` now ran first and deployed the model, so this
test's fixture removed it and the step registered and deployed it again.
The model then read `DEPLOYING` just after the deploy task completed.

- **The first fix** was in the test only: a 10 s wait.
- **Simplify (5a78652)** replaced that wait with the app's
  `wait_for_model`.
- **Round 1 moved the wait into the app** (change 4), test first:
  - `test_a_deployed_task_is_followed_by_a_wait_until_the_model_reads_deployed`;
  - `test_a_model_that_never_settles_after_its_deploy_task_stops_startup`;
  - `test_a_model_left_in_another_state_after_its_deploy_task_stops_startup`.

  The integration test lost its own wait. It now checks the state startup
  leaves, and its log checks match the start of the `registering` and
  `deploying` messages, so the wait's retry lines can't satisfy them.
- **Results:** three integration runs in a row passed after the test fix,
  and three more after the round 1 fix. The closing run passed too.

**Dev stack before and after (Phase 3).**

- **Before:** persistent `-client-emails*,-documents*,+*`, aliases
  `client-emails` and `documents` only, `GET clients` 404.
- **First start:**
  - the log shows `Rewrote cluster setting action.auto_create_index
    (persistent) from -client-emails*,-documents*,+* to
    -client-emails*,-clients*,-documents*,+*`, then `Created index
    clients-v1 with alias clients at schema version 1` and `Startup check
    passed`;
  - there are three aliases, and all indices are `green`;
  - `email_parts` gives `john`, `doe`, `neviswealth`, `com`;
  - a stray write to `clients-stray` got 404 (`[-clients*] which forbids
    automatic creation`), and no index was created.
- **Second start:** `is already -client-emails*,-clients*,-documents*,+*`,
  three `Found index` lines, no `Created` or `Rewrote` line. The UUIDs are
  unchanged.
- **`-notes*` added to the list:** `make up` failed (exit 2), and the api
  exited with code 3. The error named `-notes*`, the value found and the
  value expected. The setting still held the `-notes*` list.
- **Restored:** the api is `running`, with `is already …` and `Startup
  check passed`.

## Review

Two rounds, over the correctness, test-coverage, code-quality, standards,
architecture, documentation and safety lenses.

### Round 1: COMMENT, 1 major, 9 minor, 10 suggestions

`meta/reviews/prs/0019-client-mapping-and-analyzers-review-1.md`

Fixed (commit `d7cde3a`):

- **Major: the validation record described a test fix that no longer
  existed.** The record now explains the current fix, keeps the history,
  and records a red run, a green run and three integration runs after it.
- **Minor: the embedding-model test waited on the app's behalf, and
  `deploy_model` returned before the model read `DEPLOYED`.** Fixed in the
  app (change 4), test first.

Left as comments:

- **`auto_create_rewritable` is shaped like a predicate but can raise**
  (minor). It is tested, and the error it raises is clear. Moving it next
  to `APP_AUTO_CREATE_FORM` is a refactor for later.
- **`test_client_mapping.py` imports helpers from `test_indices.py`**
  (minor). It only affects tests. A shared helpers module is a later tidy.
- **The two-files message words the no-migrations advice differently**
  (minor). Only the wording differs; the facts are tested.
- **`find_mappings` uses an anonymous 3-tuple** (minor). It is readable at
  this size and fully tested.
- **The client test data is lower case and unaccented** (minor). The unit
  test pins `lowercase` and `asciifolding` in every analyzer, and the
  probe showed folding at index time.
- **Decomposed (NFD) accents split or escape the analyzers** (minor). The
  input normalisation belongs in the api's write and query paths (3.1,
  4.2), not in the mapping.
- **The unknown-entry error doesn't name the scope** (suggestion). Rare,
  and the value it gives is enough to find the scope.
- **`clients_alias` is a noun that runs steps** (suggestion). Naming only.
- **`save_client` replaces the description silently** (suggestion). It is
  test-only.
- **The Mary-Jane O'Brien test checks only the token shape**
  (suggestion). The probe recorded the exact tokens, and the shape is
  what the test is about.
- **README "start-up" vs "startup"** (suggestion). A cosmetic wording
  difference.
- **`cross_fields` would need a mapping change** (suggestion). Noted for
  the 4.2 query ticket.
- **General findings**:
  - retiring a mapping becomes a manual step: the trade-off the user
    accepted with (a);
  - older builds can drop `-clients*`: accepted in the plan's Migration
    Notes;
  - integration tests depend on file order: the known case is fixed, and a
    random-order run can come later;
  - README "at start-up" vs design "at load time": the effect is the
    same, the api stops.

### Round 2: COMMENT, no critical or major, 4 minor, 7 suggestions

`meta/reviews/prs/0019-client-mapping-and-analyzers-review-2.md`

The reviewer found both round 1 fixes correct. Its run at `d7cde3a`:
`make check` 200 passed, 100%, and `make test-integration` exit 0.

Fixed in the closing change (text only):

- **Design 1.2 row 3 didn't describe the wait for `DEPLOYED`** (minor).
  It now does, with the new failure and "changed in 0019".
- **A deploy can wait twice the timeout, and the docs said once**
  (minor). The design 6.7 row and README step 3 now say the timeout bounds
  each wait, so a first start can take several multiples of it.
- **"Final checks" was no longer the last run** (suggestion). Renamed
  "Checks before review"; the recorded output is unchanged.
- **The step 3 change is bundled into this ticket** (suggestion). It is
  credited to 0019 in row 3 and listed in the Summary as outside the
  ticket's scope.

**The register-path question (suggestion).** After a `COMPLETED`
register task, `ensure_embedding_model` reads the model once, without
waiting. The reviewers judged this not a defect on current ML Commons. On
register, ML Commons writes `REGISTERED` and the content hash in one
update and marks the task `COMPLETED` only after that update succeeds, so
the window seen on deploy can't happen there. If a future version changed
the order, the error would be misleading ("content hash None" or "is
REGISTERING"), and a plain restart would recover. Confidence is medium (it
comes from the source, not a probe), and the failure has never been seen.
The optional fix is a one-line swap to `wait_for_model`.

Left as comments:

- **A model stuck in `DEPLOYING` gets the generic timeout error, with no
  recovery steps** (minor). It is bounded, and the stuck-`REGISTERING`
  case in design 1.2 has the same gap. Adding the steps to both timeouts
  is a small later change.
- **The dev-stack evidence went through the found-`DEPLOYING` wait, not
  the new post-deploy wait** (minor). The unit tests and the three
  integration runs cover the new path.
- **The "must read `DEPLOYED`" check is in two places** (suggestion). The
  wording "after its deploy task completed" is worth keeping, and
  `redeploy_steps` already shares the advice.
- **The integration import is split over several lines** (suggestion).
  Formatting only.
- **One shared `model_states` script ties unit tests to the number of
  reads** (suggestion). A fake refactor for later.
- **The `DEPLOY_FAILED`-after-deploy test doesn't pin which error was
  raised** (suggestion). Its order check already requires the redeploy
  advice. A stricter match is a later test tidy.

## Commits on the branch

| Commit | Message |
|---|---|
| `c424fd5` | Add plan for ticket 0019: client mapping and analyzers |
| `fca5956` | Add failing tests for the clients mapping and the auto-create rules (ticket 0019) |
| `d4ca990` | Add the clients mapping and harden the mapping rules (ticket 0019) |
| `5a78652` | Reuse the app's model wait and test data in 0019 tests |
| `d7cde3a` | Address round 1 review of ticket 0019 |

The closing commit adds this document and the round 2 review, makes the
round 2 text fixes, and closes the ticket and the plan.
