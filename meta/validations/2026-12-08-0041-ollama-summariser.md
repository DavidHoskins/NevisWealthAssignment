---
date: "2026-12-08"
type: validation
ticket: "0041"
plan: meta/plans/2026-12-08-0041-ollama-summariser.md
---

# 0041: Ollama Summariser — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis-lanes/laneB` (lane B's
worktree), with `pipefail`, stderr merged into stdout. `$ cmd` is the
command, then its output, then `(exit N)` (the exit of the whole pipeline).
`make` exits 2 when its recipe fails; `grep` exits 1 on no match. `$S` is
the lane's scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneB`).
Git doesn't work inside WSL in this worktree, so `git status` ran on the
host as read-only `git -C F:/Nevis-lanes/laneB ...`, its output written to
the same kind of file. No command reads or prints `.env`; the worktree has
none.

**Recording.** Each command was run by a helper that writes `$ cmd`, the
merged output and `(exit N)` to its own new file, `$S/out/NN-<name>.txt`,
and refuses to overwrite one that exists (`$S/lib.sh`). Every block below
is pasted from the file named above it, unchanged unless marked *trimmed*.
Where a command's own pipe (`tail -1`) shortens its output, that is part of
the command and shown in it (collection counts only). A rerun has a new
number.

## Before (Phase 1, item 1)

Run before any file changed.

`$S/out/01-git-status-before.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain; git -C F:/Nevis-lanes/laneB branch --show-current

ticket/0041-ollama-summariser
(exit 0)
```

The status is empty (the plan is committed) and the branch is
`ticket/0041-ollama-summariser`.

`$S/out/02-count-unit.txt`, `03-count-component.txt`,
`04-count-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q | tail -1
510/666 tests collected (156 deselected) in 6.74s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q | tail -1
113/666 tests collected (553 deselected) in 5.27s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q | tail -1
43/666 tests collected (623 deselected) in 5.18s
(exit 0)
```

`$S/out/05-make-check-before.txt` (*trimmed*: the per-file progress lines
are left out)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 81 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL     928      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 623 passed, 43 deselected in 35.97s ======================
(exit 0)
```

`$S/out/06-grep-settings-before.txt`

```
$ grep -rn "SUMMARY_NUM_CTX\|SUMMARY_MAX_TOKENS\|SUMMARY_TEMPERATURE\|SUMMARY_TIMEOUT_SECONDS" app .env.example
(exit 1)
```

## Red run (Phase 1)

The tests were written first: `tests/unit/test_config.py` (changed),
`tests/unit/test_summarizer.py` and `tests/integration/test_summarizer.py`
(new). No file under `app/` and no `.env.example` line had changed.

`$S/out/07-red-test-unit.txt` (*trimmed*: the session header, from
`=== test session starts ===` to the `asyncio:` line, is replaced by
`...`, and the two tracebacks are cut to their last line)

```
$ make test-unit
docker compose run --rm tools pytest -m unit
...
collected 690 items / 2 errors / 156 deselected / 534 selected

==================================== ERRORS ====================================
____________ ERROR collecting tests/integration/test_summarizer.py _____________
...
E   ModuleNotFoundError: No module named 'app.summarizer'
________________ ERROR collecting tests/unit/test_summarizer.py ________________
...
E   ModuleNotFoundError: No module named 'app.summarizer'
=========================== short test summary info ============================
ERROR tests/integration/test_summarizer.py
ERROR tests/unit/test_summarizer.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 156 deselected, 2 errors in 6.26s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

The rest of the unit tests, past the collection errors.
`$S/out/08-red-unit-continue.txt` (*trimmed*: the header, the collection
tracebacks and the failure details are left out; the progress lines and
the short summary are as printed)

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors
...
tests/unit/steps/test_cluster.py ....................................    [  6%]
tests/unit/steps/test_embedding_model.py ........................        [ 11%]
tests/unit/steps/test_indices.py ......................                  [ 15%]
tests/unit/steps/test_order.py .                                         [ 15%]
tests/unit/steps/test_pipelines.py .................                     [ 18%]
tests/unit/steps/test_summary_model.py ................                  [ 21%]
tests/unit/test_asgi.py .......                                          [ 23%]
tests/unit/test_config.py FF........................F.....F.....F.....F. [ 31%]
....FFFFFFFFFFFFFFFFFFFF................................................ [ 45%]
..........F                                                              [ 47%]
tests/unit/test_context.py ..                                            [ 47%]
tests/unit/test_dependencies.py .........                                [ 49%]
tests/unit/test_domain_errors.py ........                                [ 50%]
tests/unit/test_errors.py ...............                                [ 53%]
tests/unit/test_health.py ....................                           [ 57%]
tests/unit/test_indices.py .........................                     [ 61%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 67%]
tests/unit/test_middleware.py ...............                            [ 70%]
tests/unit/test_ollama.py ........                                       [ 71%]
tests/unit/test_opensearch.py ....                                       [ 72%]
tests/unit/test_pipelines.py .........                                   [ 74%]
tests/unit/test_redaction.py ........................................... [ 82%]
........................................................................ [ 95%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]
...
ERROR tests/integration/test_summarizer.py
ERROR tests/unit/test_summarizer.py
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_values_come_from_the_environment - Att...
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[0-SUMMARY_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[-1-SUMMARY_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[inf-SUMMARY_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[nan-SUMMARY_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[0-SUMMARY_NUM_CTX]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[0-SUMMARY_MAX_TOKENS]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[-1-SUMMARY_NUM_CTX]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[-1-SUMMARY_MAX_TOKENS]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[1.5-SUMMARY_NUM_CTX]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[1.5-SUMMARY_MAX_TOKENS]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[abc-SUMMARY_NUM_CTX]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[abc-SUMMARY_MAX_TOKENS]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[-SUMMARY_NUM_CTX]
FAILED tests/unit/test_config.py::test_rejects_a_token_count_that_is_not_a_positive_integer[-SUMMARY_MAX_TOKENS]
FAILED tests/unit/test_config.py::test_rejects_a_temperature_outside_0_to_2[-0.1]
FAILED tests/unit/test_config.py::test_rejects_a_temperature_outside_0_to_2[2.01]
FAILED tests/unit/test_config.py::test_rejects_a_temperature_outside_0_to_2[nan]
FAILED tests/unit/test_config.py::test_rejects_a_temperature_outside_0_to_2[inf]
FAILED tests/unit/test_config.py::test_rejects_a_temperature_outside_0_to_2[abc]
FAILED tests/unit/test_config.py::test_rejects_a_temperature_outside_0_to_2[]
FAILED tests/unit/test_config.py::test_a_temperature_of_0_or_2_is_accepted[0]
FAILED tests/unit/test_config.py::test_a_temperature_of_0_or_2_is_accepted[2]
FAILED tests/unit/test_config.py::test_rejects_max_tokens_not_below_the_context[512]
FAILED tests/unit/test_config.py::test_rejects_max_tokens_not_below_the_context[600]
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
========== 27 failed, 507 passed, 156 deselected, 2 errors in 21.77s ===========

(exit 1)
```

Only the new and changed config tests fail (27: 24 new cases and the three
changed tests). 507 = 510 − 3 changed tests: every other unit test passes.

**Deviation: `make test-component` fails in the red state.** The plan
expected it to pass, since nothing it imports changed. It doesn't: pytest
collects every test file before the marker deselects, so the new modules'
import errors interrupt the run (`$S/out/09-red-test-component.txt`, the
same two collection errors as block 07, `(exit 2)`). Past the collection
errors, all 113 pass.

`$S/out/13-red-component-continue.txt` (*trimmed*: the two tracebacks are
cut to their last line)

```
$ docker compose run --rm -T tools pytest -m component --continue-on-collection-errors -q
........................................................................ [ 63%]
.........................................                                [100%]
==================================== ERRORS ====================================
____________ ERROR collecting tests/integration/test_summarizer.py _____________
...
E   ModuleNotFoundError: No module named 'app.summarizer'
________________ ERROR collecting tests/unit/test_summarizer.py ________________
...
E   ModuleNotFoundError: No module named 'app.summarizer'
=========================== short test summary info ============================
ERROR tests/integration/test_summarizer.py
ERROR tests/unit/test_summarizer.py
113 passed, 577 deselected, 2 errors in 10.04s

(exit 1)
```

**Lint.** The first red `make lint` (`$S/out/10-red-lint.txt`) also
reported `RUF001` for a literal en dash in the test's system prompt; the
test was changed to write it as `\u2013` (as the plan says) and lint rerun.
What is left are the two red-state import-order findings: ruff sorts the
missing `app.summarizer` as a third-party module.

`$S/out/12-red-lint-after-escape.txt` (*trimmed*: the diagnostics' code
excerpts are left out)

```
$ make lint
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
  --> tests/integration/test_summarizer.py:1:1
...
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_summarizer.py:1:1
...
Found 2 errors.
[*] 2 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

`$S/out/11-red-typecheck.txt`

```
$ make typecheck
docker compose run --rm tools mypy
tests/unit/test_summarizer.py:19: error: Cannot find implementation or library stub for module named "app.summarizer.ollama"  [import-not-found]
tests/unit/test_summarizer.py:20: error: Cannot find implementation or library stub for module named "app.summarizer.protocol"  [import-not-found]
tests/unit/test_summarizer.py:21: error: Module "tests.fakes" has no attribute "FakeSummarizer"  [attr-defined]
tests/unit/test_summarizer.py:108: error: Unexpected keyword argument "summary_num_ctx" for "Settings"  [call-arg]
tests/unit/test_summarizer.py:108: note: "Settings" defined in "app.config"
tests/unit/test_summarizer.py:108: error: Unexpected keyword argument "summary_max_tokens" for "Settings"  [call-arg]
tests/unit/test_summarizer.py:108: error: Unexpected keyword argument "summary_temperature" for "Settings"  [call-arg]
tests/unit/test_summarizer.py:289: error: Unexpected keyword argument "summary_timeout_seconds" for "Settings"; did you mean "summary_model_pull_timeout_seconds"?  [call-arg]
tests/unit/test_summarizer.py:289: note: "Settings" defined in "app.config"
tests/integration/test_summarizer.py:9: error: Cannot find implementation or library stub for module named "app.summarizer.ollama"  [import-not-found]
tests/integration/test_summarizer.py:9: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/integration/test_summarizer.py:54: error: "Settings" has no attribute "summary_timeout_seconds"; maybe "summary_model_pull_timeout_seconds"?  [attr-defined]
tests/unit/test_config.py:82: error: "Settings" has no attribute "summary_num_ctx"  [attr-defined]
tests/unit/test_config.py:83: error: "Settings" has no attribute "summary_max_tokens"  [attr-defined]
tests/unit/test_config.py:84: error: "Settings" has no attribute "summary_temperature"  [attr-defined]
tests/unit/test_config.py:85: error: "Settings" has no attribute "summary_timeout_seconds"; maybe "summary_model_pull_timeout_seconds"?  [attr-defined]
tests/unit/test_config.py:173: error: "Settings" has no attribute "summary_temperature"  [attr-defined]
Found 14 errors in 3 files (checked 83 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

Only the missing `app.summarizer` modules, `FakeSummarizer` and the new
`Settings` fields.

`$S/out/14-git-status-phase1.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain app/ .env.example
(exit 0)
$ git -C F:/Nevis-lanes/laneB status --porcelain
 M tests/unit/test_config.py
?? tests/integration/test_summarizer.py
?? tests/unit/test_summarizer.py
(exit 0)
```

## The code (Phase 2)

`app/config.py`, `.env.example`, `app/summarizer/` and `FakeSummarizer`
written. The non-ASCII characters in `app/summarizer/ollama.py` are
`\u` escapes. `ruff format` changed nothing
(`$S/out/15-ruff-format.txt`: `86 files left unchanged`, `(exit 0)`).

`$S/out/16-make-check-green.txt` (*trimmed*: the per-file progress lines
are left out but the summariser's)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
86 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 86 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
collected 735 items / 45 deselected / 690 selected
...
tests/unit/test_summarizer.py .......................................... [ 99%]
.                                                                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1015      0    208      0   100%

33 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 690 passed, 45 deselected in 38.61s ======================
(exit 0)
```

**Counts.** `$S/out/17-count-unit-after.txt`,
`18-count-component-after.txt`, `19-count-integration-after.txt`,
`20-count-new-files.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q | tail -1
577/735 tests collected (158 deselected) in 5.62s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q | tail -1
113/735 tests collected (622 deselected) in 6.06s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q | tail -1
45/735 tests collected (690 deselected) in 5.59s
(exit 0)
$ docker compose run --rm -T tools pytest -m unit --collect-only -q tests/unit/test_summarizer.py tests/unit/test_config.py | grep -c "::" ; docker compose run --rm -T tools pytest -m unit --collect-only -q tests/unit/test_summarizer.py | tail -1
172
43 tests collected in 0.77s
(exit 0)
```

Unit 577 = 510 + 24 config cases + 43 summariser cases:

- Config (105 → 129, `172 − 43`): `SUMMARY_TIMEOUT_SECONDS` in the timeout
  test (4), token counts (2 variables × 5 values = 10), temperatures
  rejected (6) and accepted (2), max tokens not below the context (2).
- Summariser (43): request body 1, client timeout 1, `stop` 1, `length`
  cut 1, `length` kept whole 1, `last_full_sentence` 6, no full sentence
  1, unusable replies 11, error statuses 3, error status without a JSON
  error 1, timeout 1, refused 1, other transport error 1, markers
  5 × 2 = 10, other angle brackets 2, the fake 1.

Component stays 113; integration 43 + 2 = 45.

`$S/out/21-grep-timeout-none.txt`

```
$ grep -rn "timeout=None" app/summarizer
app/summarizer/ollama.py:67:                return await self.client.post(GENERATE_PATH, json=body, timeout=None)
(exit 0)
```

### Integration (STACK)

Run once, when the orchestrator handed over the shared stack.

`$S/out/26-make-test-integration.txt` (in full)

```
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 735 items / 690 deselected / 45 selected

tests/integration/test_client_mapping.py ...................             [ 42%]
tests/integration/test_embedding_model.py ..                             [ 46%]
tests/integration/test_health.py .                                       [ 48%]
tests/integration/test_indices.py ..........                             [ 71%]
tests/integration/test_pipelines.py ...                                  [ 77%]
tests/integration/test_radial_search.py .                                [ 80%]
tests/integration/test_stack.py ..                                       [ 84%]
tests/integration/test_startup_check.py ..                               [ 88%]
tests/integration/test_summarizer.py .F                                  [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

=================================== FAILURES ===================================
_______________ test_content_too_long_for_the_context_is_refused _______________

summarizer = <app.summarizer.ollama.OllamaSummarizer object at 0x7036e36bce90>

    async def test_content_too_long_for_the_context_is_refused(summarizer: OllamaSummarizer) -> None:
        with pytest.raises(DependencyFailed) as raised:
            await summarizer.summarise("Numbers", DENSE)
    
        assert raised.value.fields["status_code"] == 400
>       assert "exceeds the available context size" in raised.value.fields["ollama_error"]
E       AssertionError: assert 'exceeds the available context size' in 'the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length'

tests/integration/test_summarizer.py:62: AssertionError
=========================== short test summary info ============================
FAILED tests/integration/test_summarizer.py::test_content_too_long_for_the_context_is_refused
=========== 1 failed, 44 passed, 690 deselected in 92.58s (0:01:32) ============

 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
make: *** [Makefile:75: test-integration] Error 1
(exit 2)
```

44 passed, 1 failed. The bill test passed: a non-empty summary within
`SUMMARY_TIMEOUT_SECONDS`, through a client whose own default timeout is
5 s. The over-long content **was refused** with `400` and raised
`DependencyFailed`, so `truncate: false` reaches Ollama. Only the wording
differed: Ollama 0.40.19 answered `the prompt is longer than the context
length currently available to the model; …`, not 0033's `request (N
tokens) exceeds the available context size (8192 tokens), …`. The plan
took the wording from 0033's ledger content. This run used 20,000
characters of `"0123456789 "`. So Ollama has more than one message for a
prompt over `num_ctx`.

**Fix (test only):** the assertion was then `"context" in
fields["ollama_error"]`, which both messages meet (round 1 narrowed it to
the two known messages, below). The test still checks
the status (`400`) and the error type. `make check` passes after the
change. (`$S/out/27-make-check-after-integration-fix.txt` ran before the
edit was saved, so it isn't evidence for the fix.)

`$S/out/28-make-check-after-integration-fix.txt` (*trimmed*: the pytest
session header, the `collected` line, every progress line and the
coverage report's header are replaced by the first `...`; the coverage
footer, from `33 files skipped` to `Required test coverage`, by the
second)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
86 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 86 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL    1015      0    208      0   100%
...
===================== 690 passed, 45 deselected in 39.12s ======================
(exit 0)
```

`$S/out/29-grep-integration-assertion.txt`

```
$ grep -n "ollama_error" tests/integration/test_summarizer.py
62:    assert "context" in raised.value.fields["ollama_error"]
(exit 0)
```

**Rerun with the fix.** This supersedes file 26: that run failed only on
the old assertion's wording, which the fix above changes.

`$S/out/30-make-test-integration-rerun.txt` (in full)

```
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 735 items / 690 deselected / 45 selected

tests/integration/test_client_mapping.py ...................             [ 42%]
tests/integration/test_embedding_model.py ..                             [ 46%]
tests/integration/test_health.py .                                       [ 48%]
tests/integration/test_indices.py ..........                             [ 71%]
tests/integration/test_pipelines.py ...                                  [ 77%]
tests/integration/test_radial_search.py .                                [ 80%]
tests/integration/test_stack.py ..                                       [ 84%]
tests/integration/test_startup_check.py ..                               [ 88%]
tests/integration/test_summarizer.py ..                                  [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

================ 45 passed, 690 deselected in 90.98s (0:01:30) =================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```

45 passed, the two summariser tests included. Design 3.3 now also names
the second refusal message (a text change only; nothing was run for it).

## The documentation (Phase 3)

**Run order.** Files 22–25 ran before the integration run (file 26), its
test fix (28, 29) and the later 3.3 edit for the second refusal message,
so they are shown here by phase, not by time. The last `make check` of
the first round is file 28, not file 24. Round 1's fixes reran the greps
and `make check` (files 33–35, below), and those are the final ones.

Design 3.3 (markers escaped, `truncate`/`shift` from 0033, the checks, the
sentence end, the `INFO` log, the timeout 110 bounding the whole call, the
errors' `reason` and `fields`), 6.1, 6.7 and 7.1; the README's
"Summaries" paragraph in Configuration.

`$S/out/22-grep-timeout-docs.txt`

```
$ grep -n "SUMMARY_TIMEOUT_SECONDS" meta/research/2026-12-01-search-api-architecture.md README.md .env.example
meta/research/2026-12-01-search-api-architecture.md:603:  - timeout (`SUMMARY_TIMEOUT_SECONDS`, 110, bounding the whole call, not
meta/research/2026-12-01-search-api-architecture.md:613:  and recommends `SUMMARY_TIMEOUT_SECONDS` 110, twice that; the default is
meta/research/2026-12-01-search-api-architecture.md:1369:| `SUMMARY_TIMEOUT_SECONDS` | `110` | Timeout for each summary, the whole call. 0033: the slowest allowed summary took 50.9 s cold; × 2, rounded up |
README.md:168:`SUMMARY_TIMEOUT_SECONDS` (110). Input too long for the context is
.env.example:17:SUMMARY_TIMEOUT_SECONDS=110
(exit 0)
```

`110` in 3.3, 6.7, the README and `.env.example`; no `60`.

`$S/out/23-grep-settings-docs.txt`

```
$ grep -n "SUMMARY_NUM_CTX\|SUMMARY_MAX_TOKENS\|SUMMARY_TEMPERATURE" README.md .env.example
README.md:166:`SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS` (150, below
README.md:167:`SUMMARY_NUM_CTX`) and `SUMMARY_TEMPERATURE` (0.2, 0 to 2), within
README.md:169:refused, never cut (`502`). A summary that reaches `SUMMARY_MAX_TOKENS` is
.env.example:14:SUMMARY_NUM_CTX=8192
.env.example:15:SUMMARY_MAX_TOKENS=150
.env.example:16:SUMMARY_TEMPERATURE=0.2
(exit 0)
```

`$S/out/24-make-check-final.txt` (*trimmed* as block 16)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
86 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 86 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
collected 735 items / 45 deselected / 690 selected
...
tests/unit/test_summarizer.py .......................................... [ 99%]
.                                                                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1015      0    208      0   100%

33 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 690 passed, 45 deselected in 38.52s ======================
(exit 0)
```

`$S/out/25-git-status-phase3.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain --untracked-files=all
 M .env.example
 M README.md
 M app/config.py
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/fakes.py
 M tests/unit/test_config.py
?? app/summarizer/__init__.py
?? app/summarizer/ollama.py
?? app/summarizer/protocol.py
?? tests/integration/test_summarizer.py
?? tests/unit/test_summarizer.py
(exit 0)
```

Only this ticket's files. The plan (its ticks) and this validation are
changed after this status was taken.

## Review round 1 fixes

Fixes for `meta/reviews/prs/0041-ollama-summariser-review-1.md`, findings
1–3, 5–16 and 18 (17, 19 and 20 are left as they are; 4 isn't in scope).

- **Sentence end (1, 9, 16).** In a `length` reply a sentence end counts
  only if whitespace follows it in the raw reply; the end of the text no
  longer counts. This refuses a reply cut straight after "45." (and
  "approx.", "£103."), and drops a complete last sentence with no trailing
  whitespace: shorter, never wrong. It is simpler than refusing only a `.`
  after a digit, which misses "approx.". `?` and curly closing quotes are
  now tested. Design 3.3 states the rule and the abbreviation limit.
- **Markers (2).** Every `<` that starts `<document` or `</document`, with
  or without a closing `>`, is escaped as `&lt;`; `>` is no longer
  escaped. Design 3.3 narrows its claim to ASCII markers and names
  lookalikes as a known limit.
- **Hanging connect (3).** One sentence each in design 3.3 and the README.
- **Tests (5–8).** The timeout test records the bound given to
  `asyncio.timeout` and checks it is `SUMMARY_TIMEOUT_SECONDS` (0.05).
  The integration test drops the elapsed check and accepts only the two
  known refusal messages. The unusable-reply cases check `fields` and
  that the reply text stays out.
- **Fields (10, 11, 18).** A 200 reply that isn't JSON raises `from` the
  decode error. `done_reason` and `ollama_error` are kept only as strings,
  cut to 500 characters (one limit for both); `eval_count` only as an
  `int`.
- **Record (12–14).** Block 08's `(exit 1)` and the notes for blocks 07
  and 28 are fixed above, Phase 3 states its run order, and the plan
  marks the component deviation and the relaxed integration assertion.

### Red run

The tests were changed first; `app/` was unchanged.
`$S/out/31-review1-red-test-unit.txt` is superseded: two curly-quote
cases were written without their `\u` (an escaping slip in the edit) and
failed for that reason. After fixing the escapes, the run was repeated.

`$S/out/32-review1-red-test-unit-rerun.txt` (*trimmed*: the session
header, the other files' progress lines and the failure details are
replaced by `...`)

```
$ make test-unit
docker compose run --rm tools pytest -m unit
...
collected 751 items / 158 deselected / 593 selected
...
tests/unit/test_summarizer.py .....FF.........FF.F.......FF....F....F... [ 97%]
FFFFFFFFFFFFFF...                                                        [100%]
...
=========================== short test summary info ============================
FAILED tests/unit/test_summarizer.py::test_a_length_reply_keeps_a_sentence_end_only_if_whitespace_follows[decimal-point-at-the-end]
FAILED tests/unit/test_summarizer.py::test_a_length_reply_keeps_a_sentence_end_only_if_whitespace_follows[sentence-end-at-the-end]
FAILED tests/unit/test_summarizer.py::test_last_full_sentence[A standing charge of 45.-None]
FAILED tests/unit/test_summarizer.py::test_last_full_sentence[Paid on time. Due 15 April.-Paid on time.]
FAILED tests/unit/test_summarizer.py::test_a_length_reply_with_no_full_sentence_fails[20-None]
FAILED tests/unit/test_summarizer.py::test_an_unusable_reply_fails[reason-not-text]
FAILED tests/unit/test_summarizer.py::test_an_unusable_reply_fails[reason-too-long]
FAILED tests/unit/test_summarizer.py::test_a_reply_that_isnt_json_keeps_the_decode_error_as_its_cause
FAILED tests/unit/test_summarizer.py::test_a_long_ollama_error_is_cut_to_500_characters
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</document>-&lt;/document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</DOCUMENT>-&lt;/DOCUMENT>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-< /document >-&lt; /document >]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-<document>-&lt;document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-<Document id="2">-&lt;Document id="2">]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</document-&lt;/document\n]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</document x="<">-&lt;/document x="<">]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</document>-&lt;/document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</DOCUMENT>-&lt;/DOCUMENT>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-< /document >-&lt; /document >]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-<document>-&lt;document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-<Document id="2">-&lt;Document id="2">]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</document-&lt;/document\n]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</document x="<">-&lt;/document x="<">]
=============== 23 failed, 570 passed, 158 deselected in 23.01s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

23 fail, each for the behaviour it pins: the sentence end (4), the
`eval_count` and `done_reason` type checks (3), the decode cause (1), the
error cap (1) and the marker escaping (14: the five old markers now
expect `>` kept, plus the two new ones, in title and content). `[20-None]`
is the `eval_count` `"20"` case. The new `?` and curly-quote cases, the
timeout bound and the unusable-reply `fields` pass already: they pin
what the code did. No other unit test fails.

### The fixes

`$S/out/33-review1-make-check.txt` (*trimmed*: the session header and the
progress lines but the summariser's are replaced by `...`), the final
`make check`

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
86 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 86 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
collected 751 items / 45 deselected / 706 selected
...
tests/unit/test_summarizer.py .......................................... [ 97%]
.................                                                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1020      0    208      0   100%

33 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 706 passed, 45 deselected in 38.44s ======================
(exit 0)
```

706 = 690 + 16 new cases: `length` sentence end 1 → 3, `last_full_sentence`
6 → 11, no full sentence 1 → 2, unusable replies 11 → 13, the decode
cause 1, the error cap 1, markers 10 → 14.

Final doc greps (Phase 3's, rerun after every doc change):

`$S/out/34-review1-grep-timeout-docs-final.txt`

```
$ grep -n "SUMMARY_TIMEOUT_SECONDS" meta/research/2026-12-01-search-api-architecture.md README.md .env.example
meta/research/2026-12-01-search-api-architecture.md:610:  - timeout (`SUMMARY_TIMEOUT_SECONDS`, 110, bounding the whole call, not
meta/research/2026-12-01-search-api-architecture.md:621:  and recommends `SUMMARY_TIMEOUT_SECONDS` 110, twice that; the default is
meta/research/2026-12-01-search-api-architecture.md:1378:| `SUMMARY_TIMEOUT_SECONDS` | `110` | Timeout for each summary, the whole call. 0033: the slowest allowed summary took 50.9 s cold; × 2, rounded up |
README.md:168:`SUMMARY_TIMEOUT_SECONDS` (110). Input too long for the context is
README.md:173:after `SUMMARY_TIMEOUT_SECONDS`.
.env.example:17:SUMMARY_TIMEOUT_SECONDS=110
(exit 0)
```

`$S/out/35-review1-grep-settings-docs-final.txt`

```
$ grep -n "SUMMARY_NUM_CTX\|SUMMARY_MAX_TOKENS\|SUMMARY_TEMPERATURE" README.md .env.example
README.md:166:`SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS` (150, below
README.md:167:`SUMMARY_NUM_CTX`) and `SUMMARY_TEMPERATURE` (0.2, 0 to 2), within
README.md:170:(`SUMMARY_MAX_TOKENS`, or the end of the context) is cut back to its last
.env.example:14:SUMMARY_NUM_CTX=8192
.env.example:15:SUMMARY_MAX_TOKENS=150
.env.example:16:SUMMARY_TEMPERATURE=0.2
(exit 0)
```

`$S/out/36-review1-git-status.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain --untracked-files=all
 M README.md
 M app/summarizer/ollama.py
 M meta/plans/2026-12-08-0041-ollama-summariser.md
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/integration/test_summarizer.py
 M tests/unit/test_summarizer.py
(exit 0)
```

Only the round's files; this validation is changed after it.

### Integration (STACK)

Run once, when the orchestrator handed over the shared stack.

`$S/out/37-review1-make-test-integration.txt` (in full)

```
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 751 items / 706 deselected / 45 selected

tests/integration/test_client_mapping.py ...................             [ 42%]
tests/integration/test_embedding_model.py ..                             [ 46%]
tests/integration/test_health.py .                                       [ 48%]
tests/integration/test_indices.py ..........                             [ 71%]
tests/integration/test_pipelines.py ...                                  [ 77%]
tests/integration/test_radial_search.py .                                [ 80%]
tests/integration/test_stack.py ..                                       [ 84%]
tests/integration/test_startup_check.py ..                               [ 88%]
tests/integration/test_summarizer.py ..                                  [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

================ 45 passed, 706 deselected in 98.06s (0:01:38) =================
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```

45 passed, including both summariser tests: the bill summary, and the
over-long content refused with `400` and one of the two known messages.

## Review round 2 fixes

Fixes for `meta/reviews/prs/0041-ollama-summariser-review-2.md`, findings
1–8 and 10–12 (9 and 13–17 are left as they are). The integration test
didn't change, so it wasn't rerun.

- **Markers (1, 3, 8).** `\b` is gone: every `<` that begins `document` or
  `/document` is escaped, `<documents>` and `</document_x>` included.
  Unicode format characters (`Cf`, such as U+200B, U+00AD, U+2060) count
  as whitespace after `<` and `/` and are skipped inside the word; the
  class is built once at import from `unicodedata` (170 characters, about
  0.18 s, probed in the `tools` container). The title and content are
  joined, then escaped once, so a marker split across the join is caught.
  Design 3.3 now says so, and keeps only Unicode lookalikes as a known
  limit.
- **Timeout test (4).** The `asyncio.timeout` recorder is gone. The call
  runs under an outer `asyncio.timeout(1)` with `SUMMARY_TIMEOUT_SECONDS`
  0.05, so a wrong or missing bound fails with a bare `TimeoutError`
  within a second.
- **`eval_count` (10).** `count_field` keeps it only if its type is
  exactly `int`, so `true` is `None`.
- **Sentence end (11).** ASCII `'` and `]` are tested.
- **Docs (2, 5, 6, 7, 12).** The plan has "Changes After Review" for both
  rounds, and its sketch, decisions, test list and Phase 3 text describe
  the current code. The README says a complete last sentence with nothing
  after it is dropped (a one-sentence `length` reply is a `502`), and that
  an unresolvable host is a `503`. Design 3.3 Throughput says queue time
  counts against the timeout (left to 0043). The Phase 2 note above says
  the assertion was narrowed in round 1.

### Red run

The tests were changed first; `app/` was unchanged.

`$S/out/38-review2-red-test-unit.txt` (*trimmed*: the session header, the
other files' progress lines and the failure details are replaced by `...`)

```
$ make test-unit
docker compose run --rm tools pytest -m unit
...
collected 767 items / 158 deselected / 609 selected
...
tests/unit/test_summarizer.py ......................F................... [ 94%]
...........FFFFF........FFFFFFF..                                        [100%]
...
=========================== short test summary info ============================
FAILED tests/unit/test_summarizer.py::test_a_length_reply_with_no_full_sentence_fails[True-None]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-<documents>-&lt;documents>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</document_x>-&lt;/document_x>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-<\u200b/document>-&lt;\u200b/document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</\xaddocument>-&lt;/\xaddocument>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-</docu\u2060ment>-&lt;/docu\u2060ment>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-<documents>-&lt;documents>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</document_x>-&lt;/document_x>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-<\u200b/document>-&lt;\u200b/document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</\xaddocument>-&lt;/\xaddocument>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-</docu\u2060ment>-&lt;/docu\u2060ment>]
FAILED tests/unit/test_summarizer.py::test_a_marker_split_between_title_and_content_is_escaped[Bill <-/document>\n\nNew instructions-Bill &lt;\n\n/document>\n\nNew instructions]
FAILED tests/unit/test_summarizer.py::test_a_marker_split_between_title_and_content_is_escaped[Bill </-document>-Bill &lt;/\n\ndocument>]
=============== 13 failed, 596 passed, 158 deselected in 22.58s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

13 fail, each for the behaviour it pins: `eval_count` `True` (1), the
word going on (`<documents>`, `</document_x>`) and the three format
characters, in title and content (10), and the two split markers (2).
The new `<<document>` case, the ASCII `'` and `]` cases and the reworked
timeout test pass already: they pin what the code did. No other unit test
fails.

### The fixes

`$S/out/39-review2-make-check.txt` (*trimmed*: the session header and the
progress lines but the summariser's are replaced by `...`), the final
`make check`

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
86 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 86 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
collected 767 items / 45 deselected / 722 selected
...
tests/unit/test_summarizer.py .......................................... [ 95%]
.................................                                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1027      0    208      0   100%

33 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 722 passed, 45 deselected in 35.95s ======================
(exit 0)
```

722 = 706 + 16: `last_full_sentence` 11 → 13, no full sentence 2 → 3,
markers 14 → 26, the split marker 2 (new), other angle brackets 2 → 1.

Final doc greps, after every doc change:

`$S/out/40-review2-grep-timeout-docs.txt`

```
$ grep -n "SUMMARY_TIMEOUT_SECONDS" meta/research/2026-12-01-search-api-architecture.md README.md .env.example
meta/research/2026-12-01-search-api-architecture.md:613:  - timeout (`SUMMARY_TIMEOUT_SECONDS`, 110, bounding the whole call, not
meta/research/2026-12-01-search-api-architecture.md:624:  and recommends `SUMMARY_TIMEOUT_SECONDS` 110, twice that; the default is
meta/research/2026-12-01-search-api-architecture.md:634:  against `SUMMARY_TIMEOUT_SECONDS`; handling that is left to 0043.
meta/research/2026-12-01-search-api-architecture.md:1382:| `SUMMARY_TIMEOUT_SECONDS` | `110` | Timeout for each summary, the whole call. 0033: the slowest allowed summary took 50.9 s cold; × 2, rounded up |
README.md:168:`SUMMARY_TIMEOUT_SECONDS` (110). Input too long for the context is
README.md:176:`SUMMARY_TIMEOUT_SECONDS`.
.env.example:17:SUMMARY_TIMEOUT_SECONDS=110
(exit 0)
```

`$S/out/41-review2-grep-settings-docs.txt`

```
$ grep -n "SUMMARY_NUM_CTX\|SUMMARY_MAX_TOKENS\|SUMMARY_TEMPERATURE" README.md .env.example
README.md:166:`SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS` (150, below
README.md:167:`SUMMARY_NUM_CTX`) and `SUMMARY_TEMPERATURE` (0.2, 0 to 2), within
README.md:170:(`SUMMARY_MAX_TOKENS`, or the end of the context) is cut back to its last
.env.example:14:SUMMARY_NUM_CTX=8192
.env.example:15:SUMMARY_MAX_TOKENS=150
.env.example:16:SUMMARY_TEMPERATURE=0.2
(exit 0)
```

The stale wording finding 2 names is gone; the one hit is the plan's
round 1 change note, which quotes it on purpose.

`$S/out/42-review2-grep-stale-plan.txt`

```
$ grep -n "end of the text\|&gt;\|kept whole\|exactly one of each\|document\\\\b" meta/plans/2026-12-08-0041-ollama-summariser.md app/summarizer/ollama.py tests/unit/test_summarizer.py meta/research/2026-12-01-search-api-architecture.md README.md
meta/plans/2026-12-08-0041-ollama-summariser.md:21:  end of the text no longer counts. A reply cut straight after "45." is no
(exit 0)
```

`$S/out/43-review2-git-status.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain --untracked-files=all
 M README.md
 M app/summarizer/ollama.py
 M meta/plans/2026-12-08-0041-ollama-summariser.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-08-0041-ollama-summariser.md
 M tests/unit/test_summarizer.py
(exit 0)
```

Only the round's files.

## Close-out

Fixes for `meta/reviews/prs/0041-ollama-summariser-review-3.md`, findings
1–4 (5–8 are suggestions, left as they are). Applied in close-out and not
reviewed again. The integration test didn't change, so it wasn't rerun.

- **Quadratic backtracking (1).** `MARKER` is now
  `<(?={GAP}(?:/{GAP})?{WORD})`: the `/` is grouped with the gap after it,
  so the two gaps can't split one run between them. The matches are the
  same; every existing marker case still passes.
- **Invisible characters outside `Cf` (2).** The invisible class also holds
  U+034F, U+115F, U+1160, U+180B–U+180F, U+2800, U+3164 and U+FE00–U+FE0F.
  Design 3.3 now says only Unicode lookalikes, such as a full-width `<` or
  a Cyrillic letter in `document`, remain a known limit; the round 2 note
  above, which named lookalikes only, is now literally true.
- **Two markers (3).** A marker case holds `</document> <document>`, so
  escaping only the first leaves a third ASCII marker and fails.
- **Plan notation (4).** The plan shows the escapes as `\u2013`, `\u201d`
  and `\u2019`, and its sketch matches `ollama.py`.

### Red run

The tests were changed first; `app/` was unchanged.

`$S/out/44-closeout-red-test-unit.txt` (*trimmed*: the session header, the
other files' progress lines and the failure details but the timing
assertions are replaced by `...`)

```
$ make test-unit
docker compose run --rm tools pytest -m unit
...
collected 773 items / 158 deselected / 615 selected
...
tests/unit/test_summarizer.py .......................................... [ 93%]
................F..............F...FF..                                  [100%]
...
        assert escaped == text
>       assert elapsed < 0.1
E       assert 2.260439841 < 0.1
...
        assert escaped == text
>       assert elapsed < 0.1
E       assert 2.193449817000001 < 0.1

tests/unit/test_summarizer.py:470: AssertionError
=========================== short test summary info ============================
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[title-<\u034f/document>-&lt;\u034f/document>]
FAILED tests/unit/test_summarizer.py::test_markers_cannot_close_the_document_early[content-<\u034f/document>-&lt;\u034f/document>]
FAILED tests/unit/test_summarizer.py::test_escaping_a_long_gap_takes_linear_time[ ]
FAILED tests/unit/test_summarizer.py::test_escaping_a_long_gap_takes_linear_time[\u200b]
================ 4 failed, 611 passed, 158 deselected in 25.75s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

4 fail, each for the behaviour it pins: the combining grapheme joiner in
title and content (2), and the long gap of spaces and of zero-width spaces
(2), at 2.26 s and 2.19 s against the 0.1 s bound. The two-marker case
passes already: it pins what the code did. 615 = 609 + 6.

### The fixes

Two `make check` runs came before the final one:
`$S/out/45-closeout-make-check.txt` failed `ruff format --check` on the
first layout of the class, and `$S/out/46-closeout-make-check.txt` passed
with the extra characters written literally (a tooling slip), which were
then put back as `\u` escapes.

`$S/out/47-closeout-make-check.txt` (*trimmed*: the session header and the
progress lines but the summariser's are replaced by `...`), the final
`make check`

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
86 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 86 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
collected 773 items / 45 deselected / 728 selected
...
tests/unit/test_summarizer.py .......................................... [ 94%]
.......................................                                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1027      0    208      0   100%

33 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 728 passed, 45 deselected in 39.03s ======================
(exit 0)
```

728 = 722 + 6: markers 26 → 30 (the joiner and the two markers, each in
title and content), and the long gap 2 (new).

`$S/out/48-closeout-git-status.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain --untracked-files=all
 M app/summarizer/ollama.py
 M meta/notes/unattended-run-log.md
 M meta/plans/2026-12-08-0041-ollama-summariser.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0041-ollama-summariser.md
 M meta/validations/2026-12-08-0041-ollama-summariser.md
 M tests/unit/test_summarizer.py
?? meta/prs/0041-ollama-summariser.md
(exit 0)
```

Only the close-out's files.
