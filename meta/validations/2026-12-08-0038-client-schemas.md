---
date: "2026-12-08"
type: validation
ticket: "0038"
plan: meta/plans/2026-12-08-0038-client-schemas.md
---

# 0038: Client Schemas — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis-lanes/laneA` (the lane A
worktree of an `/orchestrate` run), with `pipefail`, stderr merged into
stdout. `$ cmd` is the command, then its output, then `(exit N)` (the exit
of the whole pipeline). `make` exits 2 when its recipe fails. `$S` is the
lane's scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneA`).
Only the `tools` container was used; nothing touched `opensearch`,
`ollama` or `api`, and there is no `.env` in the worktree.

**Recording.** Each WSL command was run by a helper that writes `$ cmd`,
the merged output and `(exit N)` to its own new file,
`$S/out/NN-<name>.txt`, and refuses to overwrite one that exists
(`$S/lib.sh`). Git doesn't work inside WSL in this worktree, so the
`git status` blocks (01, 14, 25) were run on the host with read-only
`git -C F:/Nevis-lanes/laneA` and their output was written to the numbered
file unchanged. Every block below is pasted from the file named above it,
unchanged unless marked *trimmed*. A `tail -1` in a collection count is
part of the command. A rerun has a new number. Number 06 was never
written: `$S/b1-baseline.sh` stops at 05 and `$S/b2-red.sh` starts at 07.

## Before (Phase 1, item 1)

`$S/out/01-git-status.txt`: nothing changed, on the ticket branch.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain; git -C F:/Nevis-lanes/laneA branch --show-current
ticket/0038-client-schemas
(exit 0)
```

`$S/out/02-collect-unit.txt`, `03-collect-component.txt`,
`04-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
510/666 tests collected (156 deselected) in 6.01s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
113/666 tests collected (553 deselected) in 5.07s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/666 tests collected (623 deselected) in 4.88s
(exit 0)
```

510, 113 and 43, as the plan probed.

`$S/out/05-make-check.txt` (*trimmed*: the per-file progress lines, all
dots, cut where marked)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 81 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 43 deselected / 623 selected

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     928      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 623 passed, 43 deselected in 35.99s ======================
(exit 0)
```

## Phase 1: the red run

Written: `tests/unit/test_client_schemas.py`, the plan's 19 tests, 73
cases. No file under `app/` changed.

`$S/out/07-make-test-unit.txt`: the new file fails to collect.

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 1 error / 156 deselected / 510 selected

==================================== ERRORS ====================================
______________ ERROR collecting tests/unit/test_client_schemas.py ______________
ImportError while importing test module '/app/tests/unit/test_client_schemas.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_client_schemas.py:7: in <module>
    from app.schemas.clients import Client, ClientCreate, email_key
E   ModuleNotFoundError: No module named 'app.schemas'
=========================== short test summary info ============================
ERROR tests/unit/test_client_schemas.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 156 deselected, 1 error in 6.27s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

`$S/out/08-unit-continue.txt`: every other unit test passes (510). The
exit is 1 because of the collection error.

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors 2>&1 | tail -15
==================================== ERRORS ====================================
______________ ERROR collecting tests/unit/test_client_schemas.py ______________
ImportError while importing test module '/app/tests/unit/test_client_schemas.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_client_schemas.py:7: in <module>
    from app.schemas.clients import Client, ClientCreate, email_key
E   ModuleNotFoundError: No module named 'app.schemas'
=========================== short test summary info ============================
ERROR tests/unit/test_client_schemas.py
================ 510 passed, 156 deselected, 1 error in 19.86s =================

(exit 1)
```

`$S/out/09-make-lint.txt`: `ruff check` fails only on `I001`, import order
that depends on the missing module: while `app.schemas` doesn't exist,
ruff sorts it as third-party. It goes away once the module exists (block
18), with the imports unchanged. `ruff format --check` didn't run here
(`make` stops at the first failure); see block 15.

```
$ make lint 2>&1
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
 --> tests/unit/test_client_schemas.py:1:1
  |
1 | / import json
2 | | import unicodedata
3 | |
4 | | import pytest
5 | | from pydantic import ValidationError
6 | |
7 | | from app.schemas.clients import Client, ClientCreate, email_key
  | |_______________________________________________________________^
8 |
9 |   VALID = {"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com"}
  |
help: Organize imports
  |
4 | import pytest
  - from pydantic import ValidationError
  -
5 | from app.schemas.clients import Client, ClientCreate, email_key
6 + from pydantic import ValidationError
7 |
  |

Found 1 error.
[*] 1 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

`$S/out/10-make-typecheck.txt`: the missing module, and one real finding
in the test: `expected` in the `Client` dump test needed an annotation.

```
$ make typecheck 2>&1
docker compose run --rm tools mypy
tests/unit/test_client_schemas.py:7: error: Cannot find implementation or library stub for module named "app.schemas.clients"  [import-not-found]
tests/unit/test_client_schemas.py:7: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/unit/test_client_schemas.py:234: error: Need type annotation for "expected"  [var-annotated]
Found 2 errors in 1 file (checked 82 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

After annotating `expected: dict[str, object]`,
`$S/out/11-make-typecheck.txt` fails only on the missing module:

```
$ make typecheck 2>&1
docker compose run --rm tools mypy
tests/unit/test_client_schemas.py:7: error: Cannot find implementation or library stub for module named "app.schemas.clients"  [import-not-found]
tests/unit/test_client_schemas.py:7: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 1 error in 1 file (checked 82 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

`$S/out/12-ruff-format-check.txt`: two asserts fit on one line.

```
$ docker compose run --rm -T tools ruff format --check 2>&1
unformatted: File would be reformatted
   --> tests/unit/test_client_schemas.py:151:68
    |
150 |
    -     assert [(error["loc"], error["type"]) for error in errors] == [
    -         (("social_links",), "list_type")
    -     ]
151 +     assert [(error["loc"], error["type"]) for error in errors] == [(("social_links",), "list_type")]
152 |
--------------------------------------------------------------------------------
156 |
    -     assert [(error["loc"], error["type"]) for error in errors] == [
    -         (("emial",), "extra_forbidden")
    -     ]
157 +     assert [(error["loc"], error["type"]) for error in errors] == [(("emial",), "extra_forbidden")]
158 |
    |

1 file would be reformatted, 81 files already formatted

(exit 1)
```

`$S/out/13-make-test-unit.txt` repeated block 07 after the annotation
(same collection error, `(exit 2)`). After joining the two asserts,
`$S/out/15-ruff-format-check.txt`:

```
$ docker compose run --rm -T tools ruff format --check 2>&1
82 files already formatted
(exit 0)
```

`$S/out/14-git-status-app.txt`: end of Phase 1, nothing under `app/`
changed.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain app/; git -C F:/Nevis-lanes/laneA status --porcelain
?? tests/unit/test_client_schemas.py
(exit 0)
```

## Phase 2: the code and the docs

Written: `app/schemas/__init__.py` (empty) and `app/schemas/clients.py`,
as the plan sketches it. Every test passed on the first run.

`$S/out/16-make-test-unit.txt` (*trimmed*: the header and every file's
progress line other than `test_client_schemas.py`)

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
[...]
collected 739 items / 156 deselected / 583 selected
[...]
tests/unit/test_client_schemas.py ...................................... [ 27%]
...................................                                      [ 33%]
[...]
===================== 583 passed, 156 deselected in 18.15s =====================
(exit 0)
```

`$S/out/17-make-check.txt` passed (696 passed, 100%) before the design
changed. `$S/out/18-make-check.txt` is the final run before Simplify, after
the design changes; Simplify then changed `_check_link`, and its run (block
26) is the last one on the code before review round 1:

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
84 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 84 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 739 items / 43 deselected / 696 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_body_limit.py .................                     [  5%]
tests/component/test_domain_errors.py ...........                        [  7%]
tests/component/test_errors.py ........................                  [ 10%]
tests/component/test_health.py ...........                               [ 12%]
tests/component/test_request_id.py ...........................           [ 16%]
tests/unit/steps/test_cluster.py ....................................    [ 21%]
tests/unit/steps/test_embedding_model.py ........................        [ 24%]
tests/unit/steps/test_indices.py ......................                  [ 28%]
tests/unit/steps/test_order.py .                                         [ 28%]
tests/unit/steps/test_pipelines.py .................                     [ 30%]
tests/unit/steps/test_summary_model.py ................                  [ 32%]
tests/unit/test_asgi.py .......                                          [ 33%]
tests/unit/test_client_schemas.py ...................................... [ 39%]
...................................                                      [ 44%]
tests/unit/test_config.py .............................................. [ 51%]
...........................................................              [ 59%]
tests/unit/test_context.py ..                                            [ 59%]
tests/unit/test_dependencies.py .........                                [ 61%]
tests/unit/test_domain_errors.py ........                                [ 62%]
tests/unit/test_errors.py ...............                                [ 64%]
tests/unit/test_health.py ....................                           [ 67%]
tests/unit/test_indices.py .........................                     [ 70%]
tests/unit/test_logging.py ...................                           [ 73%]
tests/unit/test_main.py ..........                                       [ 75%]
tests/unit/test_middleware.py ...............                            [ 77%]
tests/unit/test_ollama.py ........                                       [ 78%]
tests/unit/test_opensearch.py ....                                       [ 78%]
tests/unit/test_pipelines.py .........                                   [ 80%]
tests/unit/test_redaction.py ........................................... [ 86%]
........................................................................ [ 96%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     977      0    192      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 696 passed, 43 deselected in 34.38s ======================
(exit 0)
```

Both new files are covered in full: "32 files skipped due to complete
coverage", up from 30, and nothing listed as missing. 696 = 583 + 113.

`$S/out/19-collect-unit.txt`, `20-collect-component.txt`,
`21-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
583/739 tests collected (156 deselected) in 5.09s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
113/739 tests collected (626 deselected) in 5.27s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/739 tests collected (696 deselected) in 6.68s
(exit 0)
```

Unit 583 (510 + 73), component 113, integration 43, as planned.

`$S/out/22-grep-design.txt`: 3.1 and 5.2.

```
$ grep -n "email_key\|NFC" meta/research/2026-12-01-search-api-architecture.md
481:   - `first_name` and `last_name`: required, trimmed, NFC-normalised, can't
485:   - `description`: optional, trimmed, NFC-normalised, at most 2,000
509:key (step 3) is `email_key`: `email-validator`'s normalised address (domain
510:lower-cased, NFC), lower-cased, so `John.Doe@NevisWealth.COM` is stored as
520:description are NFC-normalised on write, so a decomposed accent (`e` +
522:NFC is lossless. `q` stays NFKC (4.1).
855:| `ClientCreate` (request) | `first_name` (1–100), `last_name` (1–100), `email` (a valid address, ≤254, kept as sent), `description` (≤2,000, optional), `social_links` (≤10 http(s) URLs with a host, each ≤2,048, kept as sent, optional) | Trimmed; names and description NFC; blank name → `422`, blank description → `null`; unknown fields → `422`; no error message holds a value |
(exit 0)
```

`$S/out/23-grep-email-id.txt`: 2.3 and 3.1 step 3 name the email key.

```
$ grep -n "email key\|email-validator.s check" meta/research/2026-12-01-search-api-architecture.md
411:- `_id` = the email key (3.1); the only field is `client_id` (`keyword`)
490:3. **Reserve the email:** `client-emails/_create/{email key}` with
(exit 0)
```

The second pattern missed 4.1 (the backtick before `'s`);
`$S/out/24-grep-record-id.txt` shows the 4.1 row:

```
$ grep -n "Email as a record ID" meta/research/2026-12-01-search-api-architecture.md | cut -c1-140
658:| Email as a record ID | The same, through `client-emails/_create/{email}` | `email-validator`'s check (5.2) plus URL encoding. Checked 
(exit 0)
```

`$S/out/25-git-status.txt` (before this file was written and the plan's
boxes were ticked)

```
$ git -C F:/Nevis-lanes/laneA status --porcelain
 M meta/research/2026-12-01-search-api-architecture.md
?? app/schemas/
?? tests/unit/test_client_schemas.py
(exit 0)
```

The plan's list: this validation and the ticked plan are added after it.
2.3's `_id` line ("the lowercased email") was also brought in line with the
key, beyond the plan's list of design edits.

## Simplify

`_check_link` in `app/schemas/clients.py` caught
`(ValidationError, ValueError)`. pydantic's `ValidationError` is a
`ValueError`, so it now catches `ValueError` alone, and the
`ValidationError` import is gone. Behaviour is unchanged: the
`http://nevis wealth.com` case (an `HttpUrl` `ValidationError`) still gets
the constant message.

This block replaces the one first recorded here, which was pasted from
`$S/simplify_check.out`: that run was made outside the helper (no number,
no overwrite protection), and the block added a `$ make check` line and cut
about 45 lines without marking them (review 1, finding 2). In review round
1, `make check` was rerun through the helper on the same code (commit
`6778b17`, nothing changed), before any fix.

`$S/out/26-make-check.txt` (*trimmed*: the per-file progress lines, all
dots, cut where marked)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
84 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 84 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 739 items / 43 deselected / 696 selected

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     977      0    192      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 696 passed, 43 deselected in 34.76s ======================
(exit 0)
```

## Review round 1 fixes

Findings 1–12 of `meta/reviews/prs/0038-client-schemas-review-1.md`
(finding 2 is the Simplify block above; findings 3 and 4 are the notes on
block 18 and on number 06). Recorded the same way, numbers 26–40. The
reviewer's probe, `$S/r1-probe.py`, is the before and after evidence.

`$S/out/27-r1-probe-before.txt`: the probe on the unchanged code. Its lines
that change are shown in block 38.

`$S/out/28-explore-hosts-and-key.txt`: how the two URL parsers read hosts,
and how much NFKC and `casefold()` grow a key. `$S/r1f-explore.py`; the
`SyntaxWarning` is the script's own `'\@'` literal, which Python keeps as
a backslash.

```
$ docker compose run --rm -T tools python - < "$S/r1f-explore.py" 2>&1
<stdin>:24: SyntaxWarning: invalid escape sequence '\@'
== hosts: HttpUrl.host, unicode_host(), urlsplit hostname
'https://x.com/' 'x.com' 'x.com' 'x.com'
'HTTPS://X.COM' 'x.com' 'x.com' 'x.com'
'https://bücher.de/' 'xn--bcher-kva.de' 'bücher.de' 'bücher.de'
'https://BÜCHER.DE/' 'xn--bcher-kva.de' 'bücher.de' 'bücher.de'
'https://xn--bcher-kva.de/' 'xn--bcher-kva.de' 'bücher.de' 'xn--bcher-kva.de'
'https://ｘ.com/' 'x.com' 'x.com' 'ｘ.com'
'https://[::1]/' '[::1]' '[::1]' '::1'
'https://1.2.3.4/' '1.2.3.4' '1.2.3.4' '1.2.3.4'
'https://x.com./' 'x.com.' 'x.com.' 'x.com.'
'https://x%2ecom/' 'x.com' 'x.com' 'x%2ecom'
'https:x.com' 'x.com' 'x.com' None
'https:///johndoe' 'johndoe' 'johndoe' None
'https://user:pass@x.com:8080/a' 'x.com' 'x.com' 'x.com'
'https://evil.com\\@good.com/' 'evil.com' 'evil.com' 'good.com'
== NFKC growth of accepted local parts
U+FDFA Lo email bytes 198 key bytes 2118
U+FDFB Lo email bytes 198 key bytes 966
U+3302 So email bytes 198 key bytes 774
U+33FF So email bytes 198 key bytes 198
U+2474 No email bytes 198 key bytes 198
U+FB03 Ll email bytes 198 key bytes 198
U+00DF Ll email bytes 134 key bytes 134
U+0130 Lu email bytes 134 key bytes 198
U+FF4A Ll email bytes 198 key bytes 70
(exit 0)
```

Two results shaped the code. `urlsplit` keeps the host as written
(punycode, fullwidth, percent-encoded), so the hosts are compared after
running `urlsplit`'s host back through `HttpUrl`; an IPv6 literal loses
its brackets in `urlsplit` and so is refused. And NFKC can grow a valid
254-byte address's key to 2,118 bytes (U+FDFA), over OpenSearch's 512-byte
`_id` limit, so such an address is refused as invalid (not capped: a
truncated or hashed key would no longer be readable as the address).

Tests added to `tests/unit/test_client_schemas.py` (41 cases at the red
run):
- links: `\x00https://x.com/`, `ht\ttps://x.com/`, `https://x.com/a\nb`,
  a trailing zero-width space and `https://evil.com\@good.com/` in
  `INVALID_LINKS` (so in both `test_invalid_links_are_refused` and
  `test_no_message_holds_the_input`); valid links (Unicode and punycode
  hosts, a port, query and fragment) still accepted and kept as sent;
- names: zero-width, word-joiner and BOM-only names are blank
  (`string_too_short`); `test_names_with_control_characters_are_refused`
  (NUL alone, NUL, newline and DEL inside);
- description: the same invisible values become `null`;
- email: kept as sent when decomposed or fullwidth;
  `test_the_email_key_folds_equivalent_addresses` adds fullwidth local
  part and domain, `straße`/`STRASSE`, and Unicode against punycode
  domain; `test_an_email_whose_key_exceeds_the_id_limit_is_refused`;
- links kept as sent when decomposed.

`$S/out/29-make-test-unit-red.txt` (*trimmed*: the header, the progress
lines and each failure's traceback, keeping one `E` line per kind of
failure, cut where marked):
30 fail, all new; the other 11 new cases pass already (the ones that pin
existing behaviour).

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
[... trimmed ...]
collected 780 items / 156 deselected / 624 selected
[... trimmed ...]
E       Failed: DID NOT RAISE ValidationError
[... trimmed: the same line for each blank-name, control-name and link case ...]
E       AssertionError: assert 'ｊａｎｅ@x.com' == 'jane@x.com'
[... trimmed ...]
E       AssertionError: assert 'straße@x.com' == 'strasse@x.com'
[... trimmed ...]
E       AssertionError: assert '\u200b' is None
[... trimmed ...]
FAILED tests/unit/test_client_schemas.py::test_blank_names_are_refused[first_name-zero-width]
FAILED tests/unit/test_client_schemas.py::test_blank_names_are_refused[first_name-mixed-invisible]
FAILED tests/unit/test_client_schemas.py::test_blank_names_are_refused[first_name-bom]
FAILED tests/unit/test_client_schemas.py::test_blank_names_are_refused[last_name-zero-width]
FAILED tests/unit/test_client_schemas.py::test_blank_names_are_refused[last_name-mixed-invisible]
FAILED tests/unit/test_client_schemas.py::test_blank_names_are_refused[last_name-bom]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[first_name-\x00]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[first_name-Jo\x00hn]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[first_name-Jo\nhn]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[first_name-Jo\x7fhn]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[last_name-\x00]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[last_name-Jo\x00hn]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[last_name-Jo\nhn]
FAILED tests/unit/test_client_schemas.py::test_names_with_control_characters_are_refused[last_name-Jo\x7fhn]
FAILED tests/unit/test_client_schemas.py::test_invalid_links_are_refused[\x00https://x.com/]
FAILED tests/unit/test_client_schemas.py::test_invalid_links_are_refused[ht\ttps://x.com/]
FAILED tests/unit/test_client_schemas.py::test_invalid_links_are_refused[https://x.com/a\nb]
FAILED tests/unit/test_client_schemas.py::test_invalid_links_are_refused[https://x.com/\u200b]
FAILED tests/unit/test_client_schemas.py::test_invalid_links_are_refused[https://evil.com\\@good.com/]
FAILED tests/unit/test_client_schemas.py::test_the_email_key_folds_equivalent_addresses[fullwidth-local]
FAILED tests/unit/test_client_schemas.py::test_the_email_key_folds_equivalent_addresses[sharp-s]
FAILED tests/unit/test_client_schemas.py::test_an_email_whose_key_exceeds_the_id_limit_is_refused
FAILED tests/unit/test_client_schemas.py::test_a_blank_description_is_null[zero-width]
FAILED tests/unit/test_client_schemas.py::test_a_blank_description_is_null[mixed-invisible]
FAILED tests/unit/test_client_schemas.py::test_a_blank_description_is_null[bom]
FAILED tests/unit/test_client_schemas.py::test_no_message_holds_the_input[link-\x00https://x.com/]
FAILED tests/unit/test_client_schemas.py::test_no_message_holds_the_input[link-ht\ttps://x.com/]
FAILED tests/unit/test_client_schemas.py::test_no_message_holds_the_input[link-https://x.com/a\nb]
FAILED tests/unit/test_client_schemas.py::test_no_message_holds_the_input[link-https://x.com/\u200b]
FAILED tests/unit/test_client_schemas.py::test_no_message_holds_the_input[link-https://evil.com\\@good.com/]
=============== 30 failed, 594 passed, 156 deselected in 23.52s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

624 = 583 + 41. Then `app/schemas/clients.py` changed:
- `_check_link` refuses a link with a backslash or any `Cc`, `Cf` or
  whitespace character before parsing, then requires `HttpUrl`'s host to
  equal `urlsplit`'s host read back through `HttpUrl` (`_same_host`). The
  old "has a host" check is part of this. The message is unchanged.
- `_nfc` became `_text`: NFC, then a value made only of whitespace and `Cf`
  characters becomes `""`, so the existing blank rules apply (a name fails
  `min_length`, a description becomes `null`). `_check_name` refuses a
  name with a `Cc` character: "must not contain control characters".
- `email_key` is NFKC then `casefold()` of the normalised address;
  `_check_email` also refuses an address whose key is over 512 UTF-8
  bytes. `_normalised` was folded into `email_key`.

`$S/out/30-make-check.txt` and `$S/out/31-make-check.txt` failed in
`ruff check` on the test file only: `RUF001` for the literal fullwidth
letters (10, then 5 after the first edit) and one `E501`. The literals,
and the invisible characters the edit tool had written as raw characters,
became `\N{...}` escapes (`FULLWIDTH_J`, `FULLWIDTH_X`, `ZERO_WIDTH_SPACE`,
`\N{WORD JOINER}`, `\N{ZERO WIDTH NO-BREAK SPACE}`,
`\N{ARABIC LIGATURE SALLALLAHOU ALAYHE WASALLAM}`), the fullwidth `ｊａｎｅ`
local part became `ｊane` (one fullwidth letter is enough), and the
separate valid-links test was merged into `test_links_are_kept_as_sent`
(same assertion; its `https://x.com/johndoe` case dropped, as other tests
cover it). `$S/out/31-make-check.txt` (*trimmed*: the five `RUF001` reports and
the `E501` report):

```
$ make check 2>&1
docker compose run --rm tools ruff check
[... trimmed ...]
Found 6 errors.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

`$S/out/32-make-check.txt` passed every test (736) but left `_text`'s
non-string branch uncovered (*trimmed*: only the coverage table is
shown; the file ends `736 passed, 43 deselected`, `(exit 0)`):

```
Name                     Stmts   Miss Branch BrPart  Cover   Missing
--------------------------------------------------------------------
app/schemas/clients.py      67      1     10      1    97%   32
--------------------------------------------------------------------
TOTAL                      995      1    200      1    99%
```

Added `test_text_must_be_a_string` (names and description given `5` →
`string_type`). `$S/out/33-make-check.txt` is the run on the final code;
`$S/out/39-make-check.txt` repeats it after the doc edits, with the same
result (*trimmed*: the per-file progress lines, all dots, cut where
marked). Block 39:

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
84 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 84 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 782 items / 43 deselected / 739 selected

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     995      0    200      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 739 passed, 43 deselected in 37.33s ======================
(exit 0)
```

`$S/out/35-collect-unit.txt`, `36-collect-component.txt`,
`37-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
626/782 tests collected (156 deselected) in 6.16s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
113/782 tests collected (669 deselected) in 5.45s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/782 tests collected (739 deselected) in 6.15s
(exit 0)
```

Unit 626 = 583 + 43 (the 41 red cases, one fewer after the merge, and 3
for `test_text_must_be_a_string`); 739 = 626 + 113; integration unchanged.

`$S/out/34-r1-probe-after.txt` is the probe on the final code, and
`$S/out/38-probe-diff.txt` compares it with block 27. Every other line of
the probe is unchanged, including the IDN keys, the refused emails, and
the links and names the review listed as accepted on purpose:

```
$ diff "$S/out/27-r1-probe-before.txt" "$S/out/34-r1-probe-after.txt"
42c42
<     key 'ｊａｎｅ@x.com'
---
>     key 'jane@x.com'
60c60
<     key 'straße@x.com'
---
>     key 'strasse@x.com'
62,66c62,66
< OK  '\x00https://x.com/' {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': ['\x00https://x.com/']}
< OK  '\x01https://x.com/' {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': ['\x01https://x.com/']}
< OK  'https://x.com/a\nb' {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': ['https://x.com/a\nb']}
< OK  'ht\ttps://x.com/' {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': ['ht\ttps://x.com/']}
< OK  'https://evil.com\\@good.com/' {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': ['https://evil.com\\@good.com/']}
---
> ERR '\x00https://x.com/' [(('social_links', 0), 'value_error', 'Value error, must be an http(s) URL with a host')]
> ERR '\x01https://x.com/' [(('social_links', 0), 'value_error', 'Value error, must be an http(s) URL with a host')]
> ERR 'https://x.com/a\nb' [(('social_links', 0), 'value_error', 'Value error, must be an http(s) URL with a host')]
> ERR 'ht\ttps://x.com/' [(('social_links', 0), 'value_error', 'Value error, must be an http(s) URL with a host')]
> ERR 'https://evil.com\\@good.com/' [(('social_links', 0), 'value_error', 'Value error, must be an http(s) URL with a host')]
75c75
< OK  'https://x.com/\u200b' {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': ['https://x.com/\u200b']}
---
> ERR 'https://x.com/\u200b' [(('social_links', 0), 'value_error', 'Value error, must be an http(s) URL with a host')]
78,80c78,80
< OK  {'first_name': '\u200b'} {'first_name': '\u200b', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': []}
< OK  {'first_name': '\x00'} {'first_name': '\x00', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': []}
< OK  {'first_name': 'Jo\nhn'} {'first_name': 'Jo\nhn', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': []}
---
> ERR {'first_name': '\u200b'} [(('first_name',), 'string_too_short', 'String should have at least 1 character')]
> ERR {'first_name': '\x00'} [(('first_name',), 'value_error', 'Value error, must not contain control characters')]
> ERR {'first_name': 'Jo\nhn'} [(('first_name',), 'value_error', 'Value error, must not contain control characters')]
84c84
< OK  {'description': '\u200b'} {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': '\u200b', 'social_links': []}
---
> OK  {'description': '\u200b'} {'first_name': 'John', 'last_name': 'Doe', 'email': 'john.doe@neviswealth.com', 'description': None, 'social_links': []}
(exit 1)
```

`diff` exits 1 because the files differ.

Docs changed: design 3.1 (names have no control characters; the key's
IDNA mapping, NFKC and `casefold()`, and the 512-byte refusal; the links
sentence, with the pre-parse refusal and the host comparison; "NFC keeps
canonical equivalence", lengths counted after NFC; what counts as blank)
and the 4.1 row (`{email key}`, citing 3.1); tickets 0039 (lines 32-33)
and 0031 (lines 136-148) name the email key instead of the lower-cased
email and `EmailStr`; ticket 0038's own "lower-cases only the uniqueness
key", "the normalised address lower-cased" and "NFC is lossless" were
corrected the same way. ADR-0007 is unchanged: it records a past decision.

`$S/out/40-git-status.txt` (run on the host, like 01, 14 and 25, before
this section was written)

```
$ git -C F:/Nevis-lanes/laneA status --porcelain
 M app/schemas/clients.py
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0031-step-3-write-flows.md
 M meta/tickets/0038-client-schemas.md
 M meta/tickets/0039-client-and-email-repositories.md
 M tests/unit/test_client_schemas.py
(exit 0)
```

## Close-out

Review round 2 (`meta/reviews/prs/0038-client-schemas-review-2.md`) had no
critical or major findings. Minors 1, 7 and 8 were fixed here, tests first,
without another review round, because the email key becomes a stored
format (the `client-emails` `_id`) in 0039. Recorded the same way, numbers
41–46.

Tests added to `tests/unit/test_client_schemas.py` (20 cases):
- the key's golden cases moved to `EMAIL_KEYS`, with two more: `ΐ@x.com`
  (U+0390) and `Ϊ́@x.com` (U+03AA U+0301) both key to `ΐ@x.com` (U+0390)
  (minor 1);
- `test_the_email_key_is_idempotent` over all ten `EMAIL_KEYS` (minor 1);
- `https://x.com/a\\b`, `https://x.com/a\N{NO-BREAK SPACE}b` and
  `https://[::1]/` in `INVALID_LINKS`, so in both
  `test_invalid_links_are_refused` and `test_no_message_holds_the_input`
  (minor 7; each pins one part of the link check on its own);
- `test_an_email_whose_key_is_at_the_id_limit_is_accepted` (512 bytes) and
  `test_an_email_whose_key_is_one_byte_over_the_id_limit_is_refused` (513),
  each built from 15 × U+FDFA plus ASCII padding, with the key's byte
  length asserted first, which also shows `email-validator` accepts the
  address (minor 8).

`$S/out/41-make-test-unit-red.txt` (*trimmed*: the header, the other
files' progress lines, and each failure's traceback but its first `E`
line, cut where marked): 3 fail, the iota cases; the other 17 new cases
pin existing behaviour and pass.

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
[... trimmed ...]
collected 802 items / 156 deselected / 646 selected
[... trimmed ...]
tests/unit/test_client_schemas.py ...................................... [ 24%]
......................................FF.........F...................... [ 36%]
..........................                                               [ 40%]
[... trimmed ...]
E       AssertionError: assert '\u03b9\u0308\u0301@x.com' == '\u0390@x.com'
[... trimmed ...]
E       AssertionError: assert '\u03ca\u0301@x.com' == '\u0390@x.com'
[... trimmed ...]
E       AssertionError: assert '\u03b9\u0308\u0301@x.com' == '\u03ca\u0301@x.com'
[... trimmed ...]
FAILED tests/unit/test_client_schemas.py::test_the_email_key_folds_equivalent_addresses[iota-precomposed]
FAILED tests/unit/test_client_schemas.py::test_the_email_key_folds_equivalent_addresses[iota-combining]
FAILED tests/unit/test_client_schemas.py::test_the_email_key_is_idempotent[iota-combining]
================ 3 failed, 643 passed, 156 deselected in 19.42s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

646 = 626 + 20. The first failure shows the old key of `ΐ@x.com` is not
NFC; the third shows `email_key` isn't idempotent.

`$S/out/42-ruff-format-check.txt` and `$S/out/43-ruff-check.txt`: the new
tests pass lint at the red run.

```
$ docker compose run --rm -T tools ruff format --check 2>&1
84 files already formatted
(exit 0)
$ docker compose run --rm -T tools ruff check 2>&1
All checks passed!
(exit 0)
```

Then `email_key` in `app/schemas/clients.py` applies NFKC again after
`casefold()`:
`unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", normalised).casefold())`.

`$S/out/44-make-check.txt` (*trimmed*: the per-file progress lines, all
dots, cut where marked)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
84 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 84 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 802 items / 43 deselected / 759 selected

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     995      0    200      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 759 passed, 43 deselected in 37.61s ======================
(exit 0)
```

`$S/out/45-collect-unit.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
646/802 tests collected (156 deselected) in 6.18s
(exit 0)
```

Unit 646, so 759 = 646 + 113. Component (113) and integration (43) are
unchanged: only the unit test file changed.

Docs changed (no code): design 3.1 (the key's second NFKC; the domain is
folded, with `straße.de`/`strasse.de` and final sigma; the key is opaque
and never parsed or validated again; changing its definition means
re-keying `client-emails`; links are trimmed first and only inner
whitespace is refused; ZWJ and ZWNJ are refused with the other format
characters; userinfo is accepted and link text must be encoded on output;
names can keep format characters inside and a description may hold
control characters, as a known limit); ticket 0039 (the key is opaque);
the "stored exactly as entered" quote in tickets 0031 and 0038 (review 2,
minor 10); block 29's trim note (suggestion 13). ADR-0007 is unchanged: it
records a past decision; the PR doc lists its stale wording.

`$S/out/46-git-status.txt` (run on the host, before the PR doc, the run
log entry, and the ticket and plan status changes)

```
$ git -C F:/Nevis-lanes/laneA status --porcelain
 M app/schemas/clients.py
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0031-step-3-write-flows.md
 M meta/tickets/0038-client-schemas.md
 M meta/tickets/0039-client-and-email-repositories.md
 M meta/validations/2026-12-08-0038-client-schemas.md
 M tests/unit/test_client_schemas.py
(exit 0)
```
