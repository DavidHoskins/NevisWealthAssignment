---
date: "2026-12-01"
type: validation
ticket: "0006"
plan: meta/plans/2026-12-01-0006-tools-service-and-quality-gates.md
---

# 0006: Tools Service and Quality-Gate Make Targets — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`. Probe files are created for a check and deleted after it.

## Phase 1: ruff and Markdown

Each command is
`docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev <command>`.
The probe `meta/_ruff_probe.md` holds a badly formatted ` ```python ` block.

### Before (`[tool.ruff]` has only `line-length`)

````
$ cat meta/_ruff_probe.md
```python
x = {  'a':1 }
```

$ ruff format --check
unformatted: File would be reformatted
 --> meta/_ruff_probe.md:2:6
  |
1 | ```python
  - x = {  'a':1 }
2 + x = {"a": 1}
3 | ```
  |

1 file would be reformatted, 40 files already formatted
(exit 1)

$ ruff check
All checks passed!
(exit 0)

$ ruff format
1 file reformatted, 40 files left unchanged
(exit 0)

$ cat meta/_ruff_probe.md
```python
x = {"a": 1}
```

$ git status --porcelain
(exit 0)
````

ruff reads 41 files: 11 `.py` and 30 `.md` (the 0006 plan and design 6.6
added two since 0005 counted 28). `ruff format` rewrites the block.

### After (`extend-exclude = ["*.md"]`)

````
$ cat meta/_ruff_probe.md
```python
x = {  'a':1 }
```

$ ruff format --check
11 files already formatted
(exit 0)

$ ruff check
All checks passed!
(exit 0)

$ ruff format
11 files left unchanged
(exit 0)

$ cat meta/_ruff_probe.md
```python
x = {  'a':1 }
```

$ git status --porcelain
 M pyproject.toml
(exit 0)
````

ruff reads only the 11 `.py` files and leaves the block as it was.

## Phase 2: `tools` service and `Makefile`

### Before (no `Makefile`, no `docker-compose.yml`)

```
$ make
make: *** No targets specified and no makefile found.  Stop.
(exit 2)

$ make check
make: *** No rule to make target 'check'.  Stop.
(exit 2)

$ docker compose config
no configuration file provided: not found
(exit 1)
```

### After

The `make build` output is filtered to the commands and image tags. Each
probe is created, checked, then deleted. The `## …` lines are section labels
from the script, not commands. The documents listed by the last
`git status` were changed for the `--user` decision below.

````
$ docker compose config
name: nevis
services:
  tools:
    build:
      context: /mnt/f/Nevis - Backend Home Assignment
      dockerfile: Dockerfile
      target: dev
    image: nevis-search-api:dev
    networks:
      default: null
    volumes:
      - type: bind
        source: /mnt/f/Nevis - Backend Home Assignment
        target: /app
        bind:
          create_host_path: true
networks:
  default:
    name: nevis_default
(exit 0)

$ make
make build           Build the dev and runtime images
make shell           Shell in the tools container
make lint            ruff check and ruff format --check
make format          ruff format
make typecheck       mypy (strict)
make test-unit       Unit tests
make test-component  Component tests
make check           lint, typecheck, unit and component tests with coverage
make lock            Regenerate uv.lock
(exit 0)

$ make help
make build           Build the dev and runtime images
make shell           Shell in the tools container
make lint            ruff check and ruff format --check
make format          ruff format
make typecheck       mypy (strict)
make test-unit       Unit tests
make test-component  Component tests
make check           lint, typecheck, unit and component tests with coverage
make lock            Regenerate uv.lock
(exit 0)

$ make build
docker compose build
#13 exporting to image
#13 naming to docker.io/library/nevis-search-api:dev
#13 naming to docker.io/library/nevis-search-api:dev done
docker build --target runtime -t nevis-search-api:runtime .
#16 exporting to image
#16 naming to docker.io/library/nevis-search-api:runtime done
(exit 0)

$ docker image ls nevis-search-api --format {{.Repository}}:{{.Tag}}
nevis-search-api:runtime
nevis-search-api:dev
(exit 0)

$ make lint
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
11 files already formatted
(exit 0)

$ make typecheck
docker compose run --rm tools mypy
Success: no issues found in 11 source files
(exit 0)

$ make test-unit
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 5 items / 3 deselected / 2 selected

tests/unit/test_main.py ..                                               [100%]

======================= 2 passed, 3 deselected in 1.05s ========================
(exit 0)

$ make test-component
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 5 items / 2 deselected / 3 selected

tests/component/test_app.py ...                                          [100%]

======================= 3 passed, 2 deselected in 0.85s ========================
(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
11 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 11 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 5 items

tests/component/test_app.py ...                                          [ 60%]
tests/unit/test_main.py ..                                               [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL       4      0      0      0   100%

2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
============================== 5 passed in 2.22s ===============================
(exit 0)

$ printf 'id -u\necho "$HOME"\npwd\n' | make shell
docker compose run --rm tools bash
0
/root
/app
(exit 0)

## lint probe
$ cat app/_lint_probe.py
import os

$ make lint
docker compose run --rm tools ruff check
F401 [*] `os` imported but unused
 --> app/_lint_probe.py:1:8
  |
1 | import os
  |        ^^
help: Remove unused import: `os`
  |
  - import os
  |

Found 1 error.
[*] 1 fixable with `--fix`.

make: *** [Makefile:26: lint] Error 1
(exit 2)

$ make check
docker compose run --rm tools ruff check
F401 [*] `os` imported but unused
 --> app/_lint_probe.py:1:8
  |
1 | import os
  |        ^^
help: Remove unused import: `os`
  |
  - import os
  |

Found 1 error.
[*] 1 fixable with `--fix`.

make: *** [Makefile:26: lint] Error 1
(exit 2)

## format probe
$ cat app/_format_probe.py
x  =  1

$ make lint
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
unformatted: File would be reformatted
 --> app/_format_probe.py:1:3
  |
  - x  =  1
1 + x = 1
  |

1 file would be reformatted, 11 files already formatted

make: *** [Makefile:27: lint] Error 1
(exit 2)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
unformatted: File would be reformatted
 --> app/_format_probe.py:1:3
  |
  - x  =  1
1 + x = 1
  |

1 file would be reformatted, 11 files already formatted

make: *** [Makefile:27: lint] Error 1
(exit 2)

## type probe
$ cat app/_type_probe.py
def f() -> int:
    return "a"

$ make typecheck
docker compose run --rm tools mypy
app/_type_probe.py:2: error: Incompatible return value type (got "str", expected "int")  [return-value]
Found 1 error in 1 file (checked 12 source files)

make: *** [Makefile:33: typecheck] Error 1
(exit 2)

$ make lint
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
12 files already formatted
(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
12 files already formatted
docker compose run --rm tools mypy
app/_type_probe.py:2: error: Incompatible return value type (got "str", expected "int")  [return-value]
Found 1 error in 1 file (checked 12 source files)

make: *** [Makefile:33: typecheck] Error 1
(exit 2)

## coverage probe
$ cat app/_coverage_probe.py
def probe(a: int) -> int:
    b = a + 1
    c = b * 2
    d = c - 3
    return d

$ make lint
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
12 files already formatted
(exit 0)

$ make typecheck
docker compose run --rm tools mypy
Success: no issues found in 12 source files
(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
12 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 12 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 5 items

tests/component/test_app.py ...                                          [ 60%]
tests/unit/test_main.py ..
ERROR: Coverage failure: total of 44 is less than fail-under=90
                                                                         [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name                     Stmts   Miss Branch BrPart  Cover   Missing
--------------------------------------------------------------------
app/_coverage_probe.py       5      5      0      0     0%   1-5
--------------------------------------------------------------------
TOTAL                        9      5      0      0    44%

2 files skipped due to complete coverage.
FAIL Required test coverage of 90.0% not reached. Total coverage: 44.44%
============================== 5 passed in 2.55s ===============================

make: *** [Makefile:42: check] Error 1
(exit 2)

## format probes
$ cat meta/_ruff_probe.md
```python
x = {  'a':1 }
```

$ cat app/_format_fix_probe.py
x  =  1

$ make format
docker compose run --rm tools ruff format
1 file reformatted, 11 files left unchanged
(exit 0)

$ cat meta/_ruff_probe.md app/_format_fix_probe.py
```python
x = {  'a':1 }
```
x = 1
(exit 0)

$ make lock
docker compose run --rm tools uv lock
Resolved 62 packages in 55ms
(exit 0)

$ git status --porcelain uv.lock
(exit 0)

$ git status --porcelain
 M meta/plans/2026-12-01-0006-tools-service-and-quality-gates.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0006-tools-service-and-quality-gates.md
 M meta/validations/2026-12-01-0006-tools-service-and-quality-gates.md
?? Makefile
?? docker-compose.yml
(exit 0)

$ docker ps -a --filter label=com.docker.compose.project=nevis --format {{.Names}}
(exit 0)
````

Every gate fails with make's exit code 2 when its check fails, and passes
otherwise. `make check` stops at the first failing step: the type probe
passes lint and fails at mypy, and the coverage probe passes lint and mypy
and fails only on coverage (44%). `make format` fixes the `.py` probe and
leaves the Markdown one alone. `make lock` leaves `uv.lock` unchanged. The
shell runs as root in `/app`. No `tools` containers are left.

### Running as root: with and without `--user`

The first version of the `Makefile` passed `--user "$(id -u):$(id -g)"`, and
`docker-compose.yml` set `HOME: /tmp` for that UID. Both were dropped during
implementation; the user judged root-owned files not a big issue. Run at the
user's request to show the difference: A on the repo, B and C on a copy in
`~/` (ext4) with the same `Makefile` and `docker-compose.yml`. The `find`
lists are cut to their top-level paths.

````
===== A: repo on /mnt/f (drvfs), no --user =====
$ id -un
david
(exit 0)

$ docker compose run --rm tools ruff check
All checks passed!
(exit 0)

$ docker compose run --rm tools ruff format --check
11 files already formatted
(exit 0)

$ docker compose run --rm tools mypy
Success: no issues found in 11 source files
(exit 0)

$ docker compose run --rm tools pytest -m "unit or component" --cov
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
5 passed in 3.26s
(exit 0)

$ docker compose run --rm tools bash   (piped: id; echo $HOME; pwd)
uid=0(root) gid=0(root) groups=0(root)
/root
/app
(exit 0)

$ find . -path ./.git -prune -o ! -user "$(id -u)" -print
(exit 0)

$ ls -ld .pytest_cache .mypy_cache .ruff_cache .coverage
-rwxrwxrwx 1 david david 53248 Dec  1 21:11 .coverage
drwxrwxrwx 1 david david  4096 Dec  1 19:35 .mypy_cache
drwxrwxrwx 1 david david  4096 Dec  1 19:27 .pytest_cache
drwxrwxrwx 1 david david  4096 Dec  1 19:27 .ruff_cache
(exit 0)

===== B: copy on ext4 (~/nevis-nouser), no --user =====
$ find . -path ./.git -prune -o ! -user "$(id -u)" -print
(exit 0)

$ docker compose run --rm tools ruff check
All checks passed!
(exit 0)

$ docker compose run --rm tools ruff format --check
11 files already formatted
(exit 0)

$ docker compose run --rm tools mypy
Success: no issues found in 11 source files
(exit 0)

$ docker compose run --rm tools pytest -m "unit or component" --cov
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
5 passed in 0.72s
(exit 0)

$ docker compose run --rm tools bash   (piped: id; echo $HOME; pwd)
uid=0(root) gid=0(root) groups=0(root)
/root
/app
(exit 0)

$ find . -path ./.git -prune -o ! -user "$(id -u)" -print
./.ruff_cache
./app/__pycache__
./.pytest_cache
./.coverage
./tests/component/__pycache__
./tests/unit/__pycache__
./tests/__pycache__
./.mypy_cache
(exit 0)

$ ls -ld .pytest_cache .mypy_cache .ruff_cache .coverage
-rw-r--r-- 1 root root 53248 Dec  1 21:11 .coverage
drwxr-xr-x 3 root root  4096 Dec  1 21:11 .mypy_cache
drwxr-xr-x 3 root root  4096 Dec  1 21:11 .pytest_cache
drwxr-xr-x 3 root root  4096 Dec  1 21:11 .ruff_cache
(exit 0)

$ rm -rf .pytest_cache
rm: cannot remove '.pytest_cache/README.md': Permission denied
rm: cannot remove '.pytest_cache/v/cache/nodeids': Permission denied
rm: cannot remove '.pytest_cache/CACHEDIR.TAG': Permission denied
rm: cannot remove '.pytest_cache/.gitignore': Permission denied
(exit 1)

$ touch .coverage
touch: cannot touch '.coverage': Permission denied
(exit 1)

===== C: same copy, cleaned, then the same checks with --user =====
$ find . -path ./.git -prune -o ! -user "$(id -u)" -print
(exit 0)

$ docker compose run --rm --user 1000:1000 tools ruff check
All checks passed!
(exit 0)

$ docker compose run --rm --user 1000:1000 tools ruff format --check
11 files already formatted
(exit 0)

$ docker compose run --rm --user 1000:1000 tools mypy
Success: no issues found in 11 source files
(exit 0)

$ docker compose run --rm --user 1000:1000 tools pytest -m "unit or component" --cov
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
5 passed in 0.80s
(exit 0)

$ docker compose run --rm --user 1000:1000 tools bash   (piped: id; echo $HOME; pwd)
uid=1000 gid=1000 groups=1000
/
/app
(exit 0)

$ find . -path ./.git -prune -o ! -user "$(id -u)" -print
(exit 0)

$ ls -ld .pytest_cache .mypy_cache .ruff_cache .coverage
-rw-r--r-- 1 david david 53248 Dec  1 21:12 .coverage
drwxr-xr-x 3 david david  4096 Dec  1 21:12 .mypy_cache
drwxr-xr-x 3 david david  4096 Dec  1 21:12 .pytest_cache
drwxr-xr-x 3 david david  4096 Dec  1 21:11 .ruff_cache
(exit 0)

$ rm -rf .pytest_cache
(exit 0)

$ test -e /home/david/nevis-nouser
(exit 1)

$ docker ps -a --filter label=com.docker.compose.project=nevis --format {{.Names}}
(exit 0)
````

On `/mnt/f` (`drvfs`) every file shows as the WSL user whoever wrote it, so
running as root makes no visible difference. On ext4 the root container
leaves root-owned caches and `.coverage` that the WSL user can't delete or
write without `sudo`; with `--user` they belong to the WSL user.

## Phase 3: README

`readme` lists the `make …` targets in the README table; `helped` lists the
targets `make help` prints, plus `help` itself.

```
$ make lint
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
11 files already formatted
(exit 0)

$ readme targets
make build
make check
make format
make help
make lint
make lock
make shell
make test-component
make test-unit
make typecheck

$ diff <(readme targets) <(make help targets + make help)
(exit 0)
```

ruff still reads only the 11 `.py` files, and the README table and
`make help` list the same targets.

## Phase 4: clean clone in the Linux filesystem

Run from `~` in WSL Ubuntu, on a fresh clone of the branch in ext4. Both
images are removed first, so `make build` creates them again. The `make
build` and `make check` output is filtered to the commands and results.

```
$ git clone --branch ticket/0006-tools-service-and-quality-gates "/mnt/f/Nevis - Backend Home Assignment" /home/david/nevis-0006-check
Cloning into '/home/david/nevis-0006-check'...
done.
(exit 0)

$ git log --oneline -1
e01eda7 Add tools service, make targets and README (ticket 0006)
(exit 0)

$ docker image rm nevis-search-api:dev nevis-search-api:runtime
Untagged: nevis-search-api:dev
Deleted: sha256:f4486563071bf6a9316b6eaa70bdad109f2e4cc5538d16331fc3e9f1af51804e
Untagged: nevis-search-api:runtime
Deleted: sha256:2c37e4274ad43abbf1a2f986da6643654cefe2290a9caf59cb5ccce99b6a16a4
(exit 0)

$ make build
docker compose build
#13 naming to docker.io/library/nevis-search-api:dev 0.0s done
docker build --target runtime -t nevis-search-api:runtime .
#16 naming to docker.io/library/nevis-search-api:runtime 0.0s done
(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
11 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 11 source files
docker compose run --rm tools pytest -m "unit or component" --cov
Required test coverage of 90.0% reached. Total coverage: 100.00%
============================== 5 passed in 0.76s ===============================
(exit 0)

$ make format
docker compose run --rm tools ruff format
11 files left unchanged
(exit 0)

$ make lock
docker compose run --rm tools uv lock
Resolved 62 packages in 3ms
(exit 0)

$ git status --porcelain
(exit 0)

$ docker compose run --rm tools sh -c 'rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage; find . -name __pycache__ -prune -exec rm -rf {} +'
(exit 0)

$ rm -rf /home/david/nevis-0006-check
(exit 0)

$ test -e /home/david/nevis-0006-check
(exit 1)

$ docker ps -a --filter label=com.docker.compose.project=nevis --format {{.Names}}
(exit 0)
```

On a clone with no images, `make build` builds both, and `make check`
passes. `make format` and `make lock` change nothing tracked. The root-owned
caches are removed from inside a container, the clone is deleted without
`sudo`, and no containers are left.

## Phase 5: simplify

A fresh agent ran the `simplify` skill on the change. Agreed with the user:
`make help` lists itself, and the `typecheck`, `check` and `lock`
descriptions in `make help` and the README use the same wording. The
README-to-`make help` comparison now needs no `make help` added by hand.

```
$ make
make help            List the targets
make build           Build the dev and runtime images
make shell           Shell in the tools container
make lint            ruff check and ruff format --check
make format          ruff format
make typecheck       mypy in strict mode
make test-unit       Unit tests
make test-component  Component tests
make check           lint, typecheck, unit and component tests, 90% coverage minimum
make lock            Regenerate uv.lock after changing pyproject.toml
(exit 0)

$ make lint
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
11 files already formatted
(exit 0)

$ diff <(readme targets) <(make help targets)
(exit 0)

$ git status --porcelain
 M Makefile
 M README.md
 M meta/plans/2026-12-01-0006-tools-service-and-quality-gates.md
 M meta/validations/2026-12-01-0006-tools-service-and-quality-gates.md
(exit 0)
```
