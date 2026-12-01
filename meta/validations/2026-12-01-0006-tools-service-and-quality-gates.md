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
