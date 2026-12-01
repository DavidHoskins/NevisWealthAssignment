---
date: "2026-12-01"
type: validation
ticket: "0002"
plan: meta/plans/2026-12-01-0002-repo-hygiene-and-line-endings.md
---

# 0002: Repo Hygiene and Line Endings — Validation

Commands run in Git Bash on the Windows host, from the repo root.

## Phase 1: Red (before any change)

### Working-copy line endings

```
$ git ls-files --eol | grep -v 'w/lf\|w/none\|w/-text'
i/lf    w/crlf  attr/                 	Nevis - Assignment.txt
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0001-python-fastapi-stack.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0002-postgres-pgvector-storage.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0003-hybrid-search-strategy.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0004-local-embedding-model.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0005-unified-search-response.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0007-opensearch-single-store.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
i/lf    w/crlf  attr/                 	meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
i/lf    w/crlf  attr/                 	meta/research/2026-12-01-search-api-architecture.md
(exit 0)
```

Red as expected: 11 files are `w/crlf`.

### Ignored paths

```
$ git check-ignore -v .env certs/x opensearch/security/internal_users.yml \
  __pycache__/x .pytest_cache/x .mypy_cache/x .ruff_cache/x \
  .coverage .coverage.1 htmlcov/x coverage.xml .venv/x \
  app.egg-info/x build/x dist/x .claude/settings.local.json \
  .terraform/x terraform.tfstate terraform.tfstate.backup prod.tfvars \
  .vscode/x .idea/x .DS_Store Thumbs.db
"C:\\Users\\David/.config/git/ignore":3:**/.claude/settings.local.json	.claude/settings.local.json
(exit 0)
```

Red for 23 of 24 paths. `.claude/settings.local.json` is already ignored by
the user's global ignore file, not by the repo, so other clones would not
ignore it. The green run checks that every path is matched by `.gitignore`.

### PDF baseline

```
$ sha256sum "Nevis - Backend Home Assignment.pdf"
d5ea9322b2ee23f04c447c3ae9430c7ec83685068be1e2f95649e6a17a58a94d *Nevis - Backend Home Assignment.pdf
```

Matches the baseline in the plan.

## Phase 2: Green after `.gitattributes` and re-checkout

```
$ git ls-files --eol | grep -v 'w/lf\|w/none\|w/-text'
(exit 1)

$ git ls-files --eol | grep -c 'attr/text=auto eol=lf'
35
$ git ls-files | grep -vc '\.pdf$'
35

$ git ls-files --eol "Nevis - Backend Home Assignment.pdf"
i/-text w/-text attr/-text            	Nevis - Backend Home Assignment.pdf

$ git check-attr binary -- "Nevis - Backend Home Assignment.pdf"
Nevis - Backend Home Assignment.pdf: binary: set

$ git diff --cached --stat
 meta/plans/2026-12-01-0002-repo-hygiene-and-line-endings.md | 6 +++---
 1 file changed, 3 insertions(+), 3 deletions(-)

$ sha256sum "Nevis - Backend Home Assignment.pdf"
d5ea9322b2ee23f04c447c3ae9430c7ec83685068be1e2f95649e6a17a58a94d *Nevis - Backend Home Assignment.pdf

$ git diff -- '*.pdf'
(exit 0, no output)
```

`git add --renormalize .` changed no file contents. It staged only the plan's
checkbox edit, because it re-adds every tracked file; that was unstaged with
`git restore --staged`. Apart from that and the validation file,
`git status --short` showed only `?? .gitattributes`.

## Phase 3: Green after `.gitignore`

```
$ git check-ignore -v .env certs/x opensearch/security/internal_users.yml \
  __pycache__/x .pytest_cache/x .mypy_cache/x .ruff_cache/x \
  .coverage .coverage.1 htmlcov/x coverage.xml .venv/x \
  app.egg-info/x build/x dist/x .claude/settings.local.json \
  .terraform/x terraform.tfstate terraform.tfstate.backup prod.tfvars \
  .vscode/x .idea/x .DS_Store Thumbs.db
.gitignore:4:.env	.env
.gitignore:5:certs/	certs/x
.gitignore:6:opensearch/security/internal_users.yml	opensearch/security/internal_users.yml
.gitignore:8:__pycache__/	__pycache__/x
.gitignore:9:.pytest_cache/	.pytest_cache/x
.gitignore:10:.mypy_cache/	.mypy_cache/x
.gitignore:11:.ruff_cache/	.ruff_cache/x
.gitignore:12:.coverage	.coverage
.gitignore:13:.coverage.*	.coverage.1
.gitignore:14:htmlcov/	htmlcov/x
.gitignore:15:coverage.xml	coverage.xml
.gitignore:16:.venv/	.venv/x
.gitignore:17:*.egg-info/	app.egg-info/x
.gitignore:18:/build/	build/x
.gitignore:19:/dist/	dist/x
.gitignore:2:.claude/settings.local.json	.claude/settings.local.json
.gitignore:21:.terraform/	.terraform/x
.gitignore:22:*.tfstate	terraform.tfstate
.gitignore:23:*.tfstate.*	terraform.tfstate.backup
.gitignore:24:*.tfvars	prod.tfvars
.gitignore:26:.vscode/	.vscode/x
.gitignore:27:.idea/	.idea/x
.gitignore:28:.DS_Store	.DS_Store
.gitignore:29:Thumbs.db	Thumbs.db
(exit 0)
```

All 24 paths are matched by the repo `.gitignore`, including
`.claude/settings.local.json`, which was previously matched only by the
user's global ignore file.

```
$ git check-ignore .env.example
(exit 1)

$ git check-ignore app/build/x
(exit 1)

$ git ls-files -ci --exclude-standard
(exit 0, no output)
```

No tracked file is ignored.

## Phase 4: `.dockerignore`

Added as in the plan. No command check: the build-context test is deferred to
ticket 0004, which now carries it as an acceptance criterion.

## Phase 5: Design document fix

```
$ grep -n "internal_users.yml" meta/research/2026-12-01-search-api-architecture.md
795:├── opensearch/security/        # security plugin config for deployment; internal_users.yml generated, git-ignored
938:| `make deploy-env` | **Deployment:** generate OpenSearch passwords and `internal_users.yml` with bcrypt hashes (won't overwrite) |
1264:   - `internal_users.yml`: **generated** by `make deploy-env` from a template, with

$ git ls-files --eol meta/research/2026-12-01-search-api-architecture.md
i/lf    w/lf    attr/text=auto eol=lf 	meta/research/2026-12-01-search-api-architecture.md
```

## After commit: fresh clone on Windows

Run against commit `806f6df`.

```
$ git -c core.autocrlf=true clone . "$SCRATCH/clone"
$ git -C "$SCRATCH/clone" ls-files --eol | grep -v 'w/lf\|w/none\|w/-text'
(exit 1)

$ git -C "$SCRATCH/clone" ls-files --eol | grep -c 'w/lf'
27

$ sha256sum "$SCRATCH/clone/Nevis - Backend Home Assignment.pdf"
d5ea9322b2ee23f04c447c3ae9430c7ec83685068be1e2f95649e6a17a58a94d
```

A fresh clone with `core.autocrlf=true` checks out every text file as LF, and
the PDF is byte-identical.
