---
date: "2026-12-07"
type: validation
ticket: "0020"
plan: meta/plans/2026-12-07-0020-ollama-summary-model-check.md
---

# 0020: Ollama Summary Model Check — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call. `make` exits 2
whenever its recipe fails. Long outputs were saved to a scratch file (`$S`)
and filtered with `grep`, shown in the command. Helpers (as in the plan):

- `wait_api`: waits until the api log shows `Startup check passed` or
  `Application startup failed`.
- `devhash`: SHA-256 of the dev `ollama` container's listing of
  `/root/.ollama` (path, size, modification time).
- `devmodels`: SHA-256 of the dev `ollama` container's listing of
  `/root/.ollama/models` only (path, size, modification time of every
  file and directory under it, sorted), the part a run could change
  (added, see below). It runs
  `docker compose exec -T ollama sh -c 'find /root/.ollama/models -printf "%p %s %T@
" | sort | sha256sum'`.
- `blobs`: the listing of the test volume's blobs (name, size, modification
  time).

## Phase 1: Failing Tests

### Before state for Phase 3 (command 1)

No change under `app/`, `Makefile` or `docker-compose.test.yml` yet. The
dev api runs the 0019 code.

```
$ git status --porcelain app/ Makefile docker-compose.test.yml; echo "(status end)"
(status end)
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'summary model|Pulling|Startup check passed|Application startup'
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ docker compose exec -T ollama ollama list
NAME            ID              SIZE      MODIFIED     
qwen2.5:1.5b    65ec06548149    986 MB    24 hours ago    
(exit 0)

$ curl -s http://127.0.0.1:11434/api/tags | grep -o '"name":"[^"]*","model":"[^"]*","modified_at":"[^"]*"'
"name":"qwen2.5:1.5b","model":"qwen2.5:1.5b","modified_at":"2026-12-06T16:11:18.062138401Z"
(exit 0)

$ docker volume inspect nevis_ollama-models --format '{{.CreatedAt}}'
2026-12-06T15:07:18Z
(exit 0)

$ devhash
e7f27e63cc06ee0f641989a9dd8c880dbff51e779a65ac2f80a0368f4a049cc1  -
(exit 0)

$ docker volume ls --filter name=nevis-test --format '{{.Name}}'; echo '(volumes end)'
(volumes end)
(exit 0)

```

Result: as expected except for `devhash`. The api log has `Startup check
passed` and no summary-model line; Ollama lists `qwen2.5:1.5b`
(`modified_at` `2026-12-06T16:11:18.062138401Z`); the dev volume was created
`2026-12-06T15:07:18Z`; no `nevis-test` volume exists.

`devhash` is `e7f27e63…9cc1`, not the plan's `128e7a28…1c16`. The WSL VM had
restarted, and Ollama rewrites `/root/.ollama/cache/model-recommendations.json`
each time its container starts:

```
$ docker compose exec -T ollama sh -c 'find /root/.ollama -maxdepth 2 -newermt "2026-12-07" -printf "%p %TY-%Tm-%Td %TH:%TM\n"' | sort
/root/.ollama/cache 2026-12-07 16:10
/root/.ollama/cache/model-recommendations.json 2026-12-07 16:10
(exit 0)

$ docker compose ps ollama --format '{{.Service}} {{.Status}}'
ollama Up About a minute (healthy)
(exit 0)

$ devhash
e7f27e63cc06ee0f641989a9dd8c880dbff51e779a65ac2f80a0368f4a049cc1  -
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

```

So `devhash` changes on every Ollama restart for a reason unrelated to this
ticket. The comparisons below use `devmodels` (the models directory only,
the part the runs could change) as the stable check, and record `devhash`
alongside it.

### Red runs

The tests were written first; the status of `app/`, `Makefile` and
`docker-compose.test.yml` is empty.

```
$ git status --porcelain app/ Makefile docker-compose.test.yml; echo "(status end)"
(status end)
(exit 0)

$ make format 2>&1 | tail -2
docker compose run --rm tools ruff format
4 files reformatted, 31 files left unchanged
(exit 0)

$ make lint 2>&1 | tail -4
Found 1 error.
[*] 1 fixable with `--fix`.

make: *** [Makefile:57: lint] Error 1
(exit 2)

$ make typecheck > $S/p1-mypy.out 2>&1; s=$?; grep -E 'error|Success|Found' $S/p1-mypy.out; (exit $s)
tests/unit/test_ollama.py:5: error: Cannot find implementation or library stub for module named "app.bootstrap.ollama"  [import-not-found]
tests/integration/test_summary_model.py:9: error: Module "app.bootstrap.checks" has no attribute "ensure_summary_model"  [attr-defined]
tests/integration/test_summary_model.py:40: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/integration/test_summary_model.py:61: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/integration/test_summary_model.py:75: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/integration/test_pipelines.py:19: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/integration/test_indices.py:23: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/integration/test_embedding_model.py:54: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/unit/test_checks.py:18: error: Module "app.bootstrap.checks" has no attribute "ensure_summary_model"  [attr-defined]
tests/unit/test_summary_model.py:13: error: Module "app.bootstrap.checks" has no attribute "ensure_summary_model"  [attr-defined]
tests/unit/test_summary_model.py:80: error: Unexpected keyword argument "ollama" for "StartupContext"  [call-arg]
tests/unit/test_summary_model.py:135: error: Argument 1 to "ndjson" has incompatible type "*list[object]"; expected "dict[str, Any]"  [arg-type]
tests/unit/test_summary_model.py:156: error: Argument 1 to "ndjson" has incompatible type "*list[object]"; expected "dict[str, Any]"  [arg-type]
tests/unit/test_summary_model.py:179: error: Argument 1 to "ndjson" has incompatible type "*list[object]"; expected "dict[str, Any]"  [arg-type]
tests/unit/test_summary_model.py:195: error: Argument 1 to "ndjson" has incompatible type "*list[object]"; expected "dict[str, Any]"  [arg-type]
tests/unit/test_summary_model.py:295: error: Argument 1 to "ndjson" has incompatible type "*list[object]"; expected "dict[str, Any]"  [arg-type]
tests/unit/test_summary_model.py:331: error: Argument 1 to "ndjson" has incompatible type "*list[object]"; expected "dict[str, Any]"  [arg-type]
tests/unit/test_main.py:79: error: "StartupContext" has no attribute "ollama"  [attr-defined]
tests/unit/test_main.py:80: error: "StartupContext" has no attribute "ollama"  [attr-defined]
tests/unit/test_main.py:91: error: "StartupContext" has no attribute "ollama"  [attr-defined]
tests/unit/test_main.py:93: error: "StartupContext" has no attribute "ollama"  [attr-defined]
tests/unit/test_main.py:109: error: "StartupContext" has no attribute "ollama"  [attr-defined]
tests/unit/test_main.py:110: error: "StartupContext" has no attribute "ollama"  [attr-defined]
Found 23 errors in 8 files (checked 35 source files)
(exit 2)

$ make test-unit > $S/p1-unit.out 2>&1; s=$?; grep -E '^E   (Import|ModuleNotFound)Error|^(FAILED|ERROR)|passed|failed|error' $S/p1-unit.out | tail -15; (exit $s)
collected 128 items / 4 errors / 40 deselected / 88 selected
E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ModuleNotFoundError: No module named 'app.bootstrap.ollama'
E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ERROR tests/integration/test_summary_model.py
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_ollama.py
ERROR tests/unit/test_summary_model.py
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 40 deselected, 4 errors in 3.60s =======================
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' > $S/p1-unit-c.out 2>&1; s=$?; grep -E '^E   (Import|ModuleNotFound)Error|^(FAILED|ERROR)|passed|failed' $S/p1-unit-c.out | tail -20; (exit $s)
E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ModuleNotFoundError: No module named 'app.bootstrap.ollama'
E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ERROR tests/integration/test_summary_model.py
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_ollama.py
ERROR tests/unit/test_summary_model.py
FAILED tests/unit/test_main.py::test_lifespan_runs_the_check_with_a_client_for_the_configured_url
FAILED tests/unit/test_main.py::test_lifespan_closes_the_client_on_shutdown
FAILED tests/unit/test_main.py::test_lifespan_closes_the_client_when_the_check_fails
FAILED tests/unit/test_main.py::test_create_app_runs_the_default_steps - Asse...
============ 4 failed, 84 passed, 40 deselected, 4 errors in 5.19s =============
(exit 2)

$ printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0020-addopts.yml
(exit 0)

$ make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0020-addopts.yml' > $S/p1-int.out 2>&1; s=$?; grep -E '^E   (Import|ModuleNotFound|Type)Error|^(FAILED|ERROR)|passed|failed' $S/p1-int.out | sort | uniq -c | sort -rn | head -40; (exit $s)
      3 E   ImportError: cannot import name 'ensure_summary_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
      1 FAILED tests/integration/test_pipelines.py::test_simulating_the_ingest_pipeline_on_a_400_word_document_gives_chunks_and_vectors
      1 FAILED tests/integration/test_pipelines.py::test_an_empty_cluster_gets_both_pipelines_at_version_1_with_the_deployed_model
      1 FAILED tests/integration/test_pipelines.py::test_a_second_run_leaves_both_pipelines_untouched
      1 FAILED tests/integration/test_indices.py::test_an_older_app_list_on_the_cluster_is_rewritten_and_logged
      1 FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected
      1 FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_each_index_behind_its_alias_and_is_green
      1 FAILED tests/integration/test_indices.py::test_an_app_list_with_an_unknown_entry_stops_startup_on_the_cluster
      1 FAILED tests/integration/test_indices.py::test_a_second_run_creates_nothing_and_keeps_the_index_uuids
      1 FAILED tests/integration/test_indices.py::test_a_second_create_with_the_same_client_email_id_conflicts
      1 FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[documents]
      1 FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[clients]
      1 FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[client-emails]
      1 FAILED tests/integration/test_indices.py::test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors
      1 FAILED tests/integration/test_embedding_model.py::test_an_empty_cluster_gets_the_setting_and_a_deployed_model
      1 FAILED tests/integration/test_embedding_model.py::test_a_second_run_registers_and_deploys_nothing
      1 FAILED tests/integration/test_client_mapping.py::test_trigram_fragments_stay_inside_words
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[url_parts]
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[trigram]
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[trigram-whole-email]
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[name_text]
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[name_prefix]
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[email_prefix]
      1 FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[email_parts]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[social_links]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name.trigram]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name.prefix]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email.trigram]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email.prefix]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email.parts]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email-term-upper-case]
      1 FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[description]
      1 FAILED tests/integration/test_client_mapping.py::test_a_prefix_field_is_searched_with_the_plain_analyzer[full_name.prefix-joxyz]
      1 FAILED tests/integration/test_client_mapping.py::test_a_prefix_field_is_searched_with_the_plain_analyzer[email.prefix-nevisxyz]
      1 ERROR tests/unit/test_summary_model.py
      1 ERROR tests/unit/test_ollama.py
      1 ERROR tests/unit/test_checks.py
      1 ERROR tests/integration/test_summary_model.py
      1 E   ModuleNotFoundError: No module named 'app.bootstrap.ollama'
(exit 2)

$ docker volume ls --filter name=nevis-test --format '{{.Name}}'; echo '(volumes end)'
(volumes end)
(exit 0)

```

Result: as planned for the test runs, with two lint/type deviations.

- `make test-unit` stops at collection (exit 2): `ModuleNotFoundError` for
  `test_ollama.py`, `ImportError` for `ensure_summary_model` in
  `test_checks.py`, `test_summary_model.py` (unit) and
  `tests/integration/test_summary_model.py`, which pytest also collects.
- With `--continue-on-collection-errors`: the same 4 errors; the four
  changed `test_main.py` tests fail (`StartupContext` has no `ollama`; the
  default-steps test's tags route is never called); the other 84 pass.
- Integration with the same option: the collection errors, and the 34
  tests that call `run_steps` fail with `TypeError: StartupContext.__init__()
  got an unexpected keyword argument 'ollama'` (the tests pass `ollama=` by
  keyword: passed by position it would have filled `embedding_model_id` and
  passed); `test_stack.py` (2) and `test_startup_check.py` (1) pass. Exit 2.
- `make lint` failed on one I001 in `test_ollama.py`: ruff sorts
  `app.bootstrap.ollama` as third-party while it doesn't exist. It passes
  once the module exists (Phase 2).
- `make typecheck` failed on the names this ticket adds, plus six
  `arg-type` errors in the unit `test_summary_model.py`: `PULL` had no
  annotation. Fixed in the test (`PULL: list[dict[str, Any]]`).

## Phase 2: Implementation

### `make check`

First run, after the code:

```
$ make format 2>&1 | tail -1
1 file reformatted, 35 files left unchanged
(exit 0)

$ make check > $S/p2-check.out 2>&1; s=$?; grep -E 'error|Error|^(FAILED|ERROR)|passed|failed|TOTAL|Required|Success|All checks|app/' $S/p2-check.out | tail -30; (exit $s)
All checks passed!
Success: no issues found in 36 source files
E       AssertionError: assert URL('http://ollama:11434') == URL('http://ollama:11434/')
tests/unit/test_main.py:80: AssertionError
tests/unit/test_main.py:121: AssertionError
app/bootstrap/checks.py     283      1     80      1    99%   501
TOTAL                       422      1     96      1    99%
Required test coverage of 90.0% reached. Total coverage: 99.61%
FAILED tests/unit/test_main.py::test_lifespan_runs_the_check_with_a_client_for_the_configured_url
FAILED tests/unit/test_main.py::test_create_app_runs_the_default_steps - asse...
================ 2 failed, 221 passed, 40 deselected in 15.24s =================
make: *** [Makefile:80: check] Error 1
(exit 2)

```

Two test fixes, not code fixes:

- httpx keeps `base_url` `http://ollama:11434` with an empty path, not
  `http://ollama:11434/` as the plan's test assumed; the test now compares
  with `httpx.URL(settings.ollama_url)`.
- respx clears the router's `calls` when its context exits; the
  default-steps test now checks `len(ollama.calls) == 1` inside the block.

The uncovered line 501 is the skip of a blank line in the pull stream; a
unit test `test_blank_lines_in_the_pull_are_skipped` was added.

```
$ make format 2>&1 | tail -1
36 files left unchanged
(exit 0)

$ make check > $S/p2-check2.out 2>&1; s=$?; grep -E '^(FAILED|ERROR)|passed|failed|TOTAL|Required|Success|All checks|^app/' $S/p2-check2.out | tail -30; (exit $s)
All checks passed!
Success: no issues found in 36 source files
TOTAL     422      0     96      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 224 passed, 40 deselected in 15.21s ======================
(exit 0)

```

Result: lint, typecheck, 224 unit and component tests pass, coverage 100%.

### First integration run on the test volume

```
$ docker volume ls --filter name=nevis-test --format '{{.Name}}'; echo '(volumes end)'
(volumes end)
(exit 0)

$ { time make test-integration > $S/p2-int1.out 2>&1; } 2> $S/p2-int1.time; s=$?; grep -E '^(FAILED|ERROR)|passed|failed' $S/p2-int1.out; grep real $S/p2-int1.time; (exit $s)
================ 40 passed, 224 deselected in 218.45s (0:03:38) ================
real	4m13.442s
(exit 0)

$ grep -E 'tests/integration/.* [.FE]+' $S/p2-int1.out
tests/integration/test_client_mapping.py ...................             [ 47%]
tests/integration/test_embedding_model.py ..                             [ 52%]
tests/integration/test_indices.py ..........                             [ 77%]
tests/integration/test_pipelines.py ...                                  [ 85%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py .                                [ 92%]
tests/integration/test_summary_model.py ...                              [100%]
(exit 0)

$ docker volume ls --filter name=nevis-test --format '{{.Name}}'
nevis-test-ollama-models
(exit 0)

$ blobs | tee $S/blobs-1
sha256-183715c435899236895da3869489cc30ac241476b4971a20285b1a462818a5b4 986048512 1796660487.2918774060
sha256-1b226e2802dbb772b5fc32a58f103ca1804ef7501331012de126ab22f67475ef 707 1796660542.3715926890
sha256-377ac4d7aeefd5b870c9fccff9a6d4df36901d99fe3277c2f755bc401601ba1c 487 1796660372.5428983580
sha256-548455b7265836afeea130cfc8919fa3311af2a55b9fec3cbd04e811bb600ee8 407 1796660532.1715789050
sha256-65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b 857 1796660495.1832355640
sha256-66b9ea09bd5b7099cbb4fc820f31b575c0366fa439b08245566692c6784e281e 68 1796660489.1567066120
sha256-797b70c4edf85907fe0a49eb85811256f65fa0f7bf52166b147fd16be2be4662 45949216 1796660538.9675936850
sha256-832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e 11343 1796660492.6162481720
sha256-85011998c600549934d2b696d7f0cb5078192b56f6c954f6987bf9228870017e 16 1796660542.2355927290
sha256-c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4 11357 1796660540.1155933520
sha256-eb4402837c7829a690fa845de4d7f3fd842c2adee476d5341da8a46ea9255175 1482 1796660491.9865162620
(exit 0)

$ docker run --rm -v nevis-test-ollama-models:/root/.ollama --entrypoint find ollama/ollama:0.40.19 /root/.ollama/models/manifests -type f | sort
/root/.ollama/models/manifests/registry.ollama.ai/library/all-minilm/22m
/root/.ollama/models/manifests/registry.ollama.ai/library/qwen2.5/1.5b
(exit 0)


[exited with code 0]
```

Result: no `nevis-test` volume before; 40 passed in 253 s (`real`), against
0019's 79 s, with the 986 MB and 46 MB downloads. Afterwards only
`nevis-test-ollama-models` exists, and its blobs include the 986 MB
`sha256-183715c4…` and the 46 MB `sha256-797b70c4…` (`all-minilm:22m`).

The plan expected `nevis-test-pull-cache/latest` in the `manifests`
listing; it isn't there. Ollama 0.40.19 keeps a second tree,
`manifests-v2/ollama.com/library/`, whose entries aren't regular files, so
`-type f` skips them, and the copy made by `/api/copy` is only there:

```
$ docker run --rm -v nevis-test-ollama-models:/root/.ollama --entrypoint find ollama/ollama:0.40.19 /root/.ollama/models/manifests /root/.ollama/models/manifests-v2 -type f | sort
/root/.ollama/models/manifests/registry.ollama.ai/library/all-minilm/22m
/root/.ollama/models/manifests/registry.ollama.ai/library/qwen2.5/1.5b
(exit 0)

```

```
$ docker run --rm -v nevis-test-ollama-models:/root/.ollama --entrypoint find ollama/ollama:0.40.19 /root/.ollama -not -path '*/blobs/*' | sort
/root/.ollama
/root/.ollama/cache
/root/.ollama/cache/model-recommendations.json
/root/.ollama/id_ed25519
/root/.ollama/id_ed25519.pub
/root/.ollama/models
/root/.ollama/models/blobs
/root/.ollama/models/manifests
/root/.ollama/models/manifests-v2
/root/.ollama/models/manifests-v2/ollama.com
/root/.ollama/models/manifests-v2/ollama.com/library
/root/.ollama/models/manifests-v2/ollama.com/library/all-minilm
/root/.ollama/models/manifests-v2/ollama.com/library/all-minilm/22m
/root/.ollama/models/manifests-v2/ollama.com/library/nevis-test-pull-cache
/root/.ollama/models/manifests-v2/ollama.com/library/nevis-test-pull-cache/latest
/root/.ollama/models/manifests-v2/ollama.com/library/qwen2.5
/root/.ollama/models/manifests-v2/ollama.com/library/qwen2.5/1.5b
/root/.ollama/models/manifests/registry.ollama.ai
/root/.ollama/models/manifests/registry.ollama.ai/library
/root/.ollama/models/manifests/registry.ollama.ai/library/all-minilm
/root/.ollama/models/manifests/registry.ollama.ai/library/all-minilm/22m
/root/.ollama/models/manifests/registry.ollama.ai/library/qwen2.5
/root/.ollama/models/manifests/registry.ollama.ai/library/qwen2.5/1.5b
/root/.ollama/models/metadata
/root/.ollama/models/metadata/sha256-183715c435899236895da3869489cc30ac241476b4971a20285b1a462818a5b4.json
/root/.ollama/models/metadata/sha256-797b70c4edf85907fe0a49eb85811256f65fa0f7bf52166b147fd16be2be4662.json
(exit 0)

$ docker run --rm -v nevis-test-ollama-models:/root/.ollama --entrypoint sh ollama/ollama:0.40.19 -c 'grep -rl pull-cache /root/.ollama --exclude-dir=blobs'
(exit 1)

```

A scratch run of the copy on the test project confirms that `/api/tags`
already listed `nevis-test-pull-cache:latest` (from the test's teardown)
and that a second copy answers `{"status":"success"}`:

```
 Container nevis-test-ollama-1  Healthy
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
tags ['all-minilm:22m', 'nevis-test-pull-cache:latest', 'qwen2.5:1.5b']
copy 200 '{"status":"success"}'
tags ['all-minilm:22m', 'nevis-test-pull-cache:latest', 'qwen2.5:1.5b']
/root/.ollama/models/manifests/registry.ollama.ai/library/qwen2.5/1.5b
/root/.ollama/models/manifests/registry.ollama.ai/library/all-minilm/22m
 Network nevis-test_search  Removed
```

## Phase 3: Command Checks

Commands 2 to 5 in one script.

```
## 2
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ devhash
f47919635c5fea584b7f4177640261f486c65af7b7974c2d7d9f465824113991  -
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

$ blobs > $S/blobs-2a; diff $S/blobs-1 $S/blobs-2a; echo '(diff end)'
(diff end)
(exit 0)

$ { time make test-integration > $S/p3-int2.out 2>&1; } 2> $S/p3-int2.time; s=$?; grep -E '^(FAILED|ERROR)|passed|failed' $S/p3-int2.out; grep real $S/p3-int2.time; (exit $s)
FAILED tests/integration/test_embedding_model.py::test_an_empty_cluster_gets_the_setting_and_a_deployed_model
FAILED tests/integration/test_embedding_model.py::test_a_second_run_registers_and_deploys_nothing
FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_each_index_behind_its_alias_and_is_green
FAILED tests/integration/test_indices.py::test_a_second_run_creates_nothing_and_keeps_the_index_uuids
FAILED tests/integration/test_indices.py::test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors
FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[documents]
FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[client-emails]
FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[clients]
FAILED tests/integration/test_indices.py::test_a_second_create_with_the_same_client_email_id_conflicts
FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected
FAILED tests/integration/test_indices.py::test_an_older_app_list_on_the_cluster_is_rewritten_and_logged
FAILED tests/integration/test_pipelines.py::test_an_empty_cluster_gets_both_pipelines_at_version_1_with_the_deployed_model
FAILED tests/integration/test_pipelines.py::test_a_second_run_leaves_both_pipelines_untouched
FAILED tests/integration/test_pipelines.py::test_simulating_the_ingest_pipeline_on_a_400_word_document_gives_chunks_and_vectors
FAILED tests/integration/test_startup_check.py::test_startup_check_passes_on_a_healthy_cluster
========== 15 failed, 25 passed, 224 deselected in 151.61s (0:02:31) ===========
real	3m6.250s
(exit 2)

$ blobs > $S/blobs-2b; diff $S/blobs-1 $S/blobs-2b; echo '(diff end)'
(diff end)
(exit 0)

$ docker volume ls --filter name=nevis-test --format '{{.Name}}'
nevis-test-ollama-models
(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml config --volumes
opensearch-data
test-ollama-models
(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml config 2>/dev/null | sed -n '/^  ollama:/,/^  [a-z]/p' | grep -A6 '    volumes:'
    volumes:
      - type: volume
        source: test-ollama-models
        target: /root/.ollama
        volume: {}
  opensearch:
(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml config 2>/dev/null | sed -n '/^volumes:/,$p'
volumes:
  opensearch-data:
    name: nevis-test_opensearch-data
  test-ollama-models:
    name: nevis-test-ollama-models
    external: true
(exit 0)

## 3
$ devhash
f47919635c5fea584b7f4177640261f486c65af7b7974c2d7d9f465824113991  -
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

$ docker volume inspect nevis_ollama-models --format '{{.CreatedAt}}'
2026-12-06T15:07:18Z
(exit 0)

## 4
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'summary model|Pulling|Startup check passed|Application startup'
INFO:     app.bootstrap.checks: Found summary model qwen2.5:1.5b in Ollama
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ curl -s http://127.0.0.1:11434/api/tags | grep -o '"name":"[^"]*","model":"[^"]*","modified_at":"[^"]*"'
"name":"qwen2.5:1.5b","model":"qwen2.5:1.5b","modified_at":"2026-12-06T16:11:18.062138401Z"
(exit 0)

$ docker compose exec -T ollama ollama list
NAME            ID              SIZE      MODIFIED     
qwen2.5:1.5b    65ec06548149    986 MB    24 hours ago    
(exit 0)

$ devhash
f47919635c5fea584b7f4177640261f486c65af7b7974c2d7d9f465824113991  -
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

## 5
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'summary model|Pulling|Startup check passed|Application startup'
INFO:     app.bootstrap.checks: Found summary model qwen2.5:1.5b in Ollama
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ devhash
f47919635c5fea584b7f4177640261f486c65af7b7974c2d7d9f465824113991  -
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

```

Result, command by command:

- **2.** `devmodels` is unchanged from command 1 (`87bfb6dc…a23b`); `devhash`
  is `f4791963…3991`, changed only because the VM restarted Ollama again
  (the cache file above). `blobs-2a` equals `blobs-1`. The second `make
  test-integration` **failed: 15 tests**, all in the embedding-model step,
  not in step 7: 14 with `Embedding model … is DEPLOY_FAILED` and one with
  the deploy task `FAILED: Memory Circuit Breaker is open, please check your
  resources!` (ML Commons trips at 90% of the host's memory in use). Every
  `test_summary_model.py` test passed. `blobs-2b` equals `blobs-1`, so
  nothing was downloaded again, including `all-minilm:22m`'s blob. Only
  `nevis-test-ollama-models` exists after the teardown, and `config` shows
  the `ollama` service mounting the external `nevis-test-ollama-models`,
  with no `nevis-test_ollama-models`.
- **3.** `devmodels` and `devhash` match command 2 (same Ollama container);
  `CreatedAt` is unchanged (`2026-12-06T15:07:18Z`).
- **4.** The api log has `Found summary model qwen2.5:1.5b in Ollama` and
  `Startup check passed`, and no `Pulling` line; `/api/tags`'s
  `modified_at` (`2026-12-06T16:11:18.062138401Z`) and `ollama list` are as
  in command 1; `devmodels` is unchanged.
- **5.** The same lines again; `devmodels` and `devhash` unchanged.

### Command 2 again: the second integration run

The failure in command 2 is an ML Commons memory circuit breaker on the
embedding-model deploy, with the dev stack and the test stack up together.
To tell a flake from a failure, the run was repeated with memory readings
around it:

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ free -m
               total        used        free      shared  buff/cache   available
Mem:           15833        3783       10592           3        1671       12049
Swap:           4096           0        4096
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

$ { time make test-integration > $S/p3-int3.out 2>&1; } 2> $S/p3-int3.time; s=$?; grep -E 'tests/integration/.* [.FE]+|^(FAILED|ERROR)|passed|failed' $S/p3-int3.out; grep real $S/p3-int3.time; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 47%]
tests/integration/test_embedding_model.py ..                             [ 52%]
tests/integration/test_indices.py ..........                             [ 77%]
tests/integration/test_pipelines.py ...                                  [ 85%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py .                                [ 92%]
tests/integration/test_summary_model.py ...                              [100%]
================ 40 passed, 224 deselected in 83.10s (0:01:23) =================
real	1m59.139s
(exit 0)

$ grep -E '^E  ' $S/p3-int3.out | sort | uniq -c | cut -c1-220
(exit 1)

$ free -m
               total        used        free      shared  buff/cache   available
Mem:           15833        3831       10493           3        1725       12001
Swap:           4096           0        4096
(exit 0)

$ blobs > $S/blobs-3; diff $S/blobs-1 $S/blobs-3; echo '(diff end)'
(diff end)
(exit 0)

$ docker volume ls --filter name=nevis-test --format '{{.Name}}'
nevis-test-ollama-models
(exit 0)

$ devmodels
87bfb6dceecd42eb6fb0489590b36140ab6bab81b5e4c1c465832f2b2052a23b  -
(exit 0)

$ docker volume inspect nevis_ollama-models --format '{{.CreatedAt}}'
2026-12-06T15:07:18Z
(exit 0)


[exited with code 0]
```

Result: 40 passed in 119 s (`real`), against 253 s for the first run: no
download. `blobs-3` equals `blobs-1`, so no blob was written again; only
`nevis-test-ollama-models` exists afterwards. The dev models listing and
`CreatedAt` are unchanged. The `grep` for `E` lines found nothing (exit 1).
The earlier failure was the memory breaker during the deploy, a flake of
the environment, not of this change. With 12 GB available it didn't trip.
