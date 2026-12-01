---
date: "2026-12-01T18:00:00+00:00"
type: plan
skill: create-plan
ticket: "0002"
status: draft
---

# 0002: Repo Hygiene and Line Endings Implementation Plan

## Overview

Add `.gitattributes`, extend `.gitignore` and add `.dockerignore`, so text
files are LF in git and on disk, and secrets and generated files are never
committed or sent to a Docker build context. Also fix the
`internal_users.yml` generator name in design section 8.5, and carry the
deferred `.dockerignore` check into ticket 0004.

## Current State Analysis

- **Index is already all LF.** `git ls-files --eol` shows `i/lf` for every
  text file, so `git add --renormalize .` is a no-op.
- **The working copy is not.** Git for Windows sets `core.autocrlf=true` in
  `C:/Program Files/Git/etc/gitconfig`, so 11 files are `w/crlf`:
  `Nevis - Assignment.txt`, the nine `meta/decisions/ADR-*.md` and
  `meta/research/2026-12-01-search-api-architecture.md`. Adding
  `.gitattributes` does not rewrite files already on disk; they must be
  checked out again.
- `.gitignore` holds one line: `.claude/accelerator.local.md`.
- No `.gitattributes`, `.dockerignore`, `Makefile` or `Dockerfile` exists.
- The PDF is already detected as binary (`i/-text`). Baseline SHA-256:
  `d5ea9322b2ee23f04c447c3ae9430c7ec83685068be1e2f95649e6a17a58a94d`.
- Design 6.6 names `make deploy-env` as the generator of
  `internal_users.yml`; 8.5 says `make env`. 6.6 and the 0001 out-of-scope
  list both treat it as a deployment target, so 8.5 is the one that's wrong.

## Desired End State

- `git ls-files --eol` shows `i/lf w/lf` for every text file and
  `attr/text=auto eol=lf` on all of them; the PDF shows `-text` with the
  `binary` attribute.
- A fresh clone on Windows (with `core.autocrlf=true`) gives `w/lf`.
- `git check-ignore` lists every secret and generated path below, and does
  **not** ignore `.env.example`.
- `.dockerignore` exists as a denylist, reviewed now and checked by build in
  0004.
- The PDF hash is unchanged.

### Key Discoveries:

- Index already LF: verified with `git ls-files --eol` on 2026-12-01.
- System gitconfig forces CRLF on checkout without `.gitattributes`.
- `internal_users.yml` wording: `meta/research/2026-12-01-search-api-architecture.md:1264`
  vs `:938`.
- `uv sync` (0003/0006) runs in the bind-mounted repo, so `.venv/`, caches,
  `*.egg-info/` and coverage files will appear in the working tree.
- Terraform (8.6) is future work; its state files hold secrets.

## What We're NOT Doing

- No `Makefile`, `Dockerfile` or check script. Verification is by commands
  (ticket Technical Notes; agreed with the user).
- No Docker build to test `.dockerignore`. Deferred to 0004 by user choice.
- No CRLF exceptions (`*.bat`, `*.ps1`): none exist or are planned.
- No binary rules beyond `*.pdf`.
- No other design document edits beyond the 8.5 line.
- No commit. The user commits when ready, on branch
  `ticket/0002-repo-hygiene-and-line-endings`.

## Implementation Approach

CLAUDE.md rule 3, adapted for configuration: the agent runs the Phase 1
commands first and records them failing. Then each file is added and the
agent records its commands going green. Every run's command and output is
written to `meta/validations/2026-12-01-0002-repo-hygiene-and-line-endings.md`
for the user to review. `git` runs on the Windows host because the problem
being fixed is the Windows checkout itself; no other tool runs on the host.

All commands are for Git Bash from the repo root. `$SCRATCH` is any empty
temporary directory.

## Phase 1: Red Checks (agent runs before any change)

### Overview

Run the checks and record the failing state for every acceptance criterion
in the validation file.

### Commands

```bash
git ls-files --eol | grep -v 'w/lf\|w/none\|w/-text'

git check-ignore -v .env certs/x opensearch/security/internal_users.yml \
  __pycache__/x .pytest_cache/x .mypy_cache/x .ruff_cache/x \
  .coverage .coverage.1 htmlcov/x coverage.xml .venv/x \
  app.egg-info/x build/x dist/x .claude/settings.local.json \
  .terraform/x terraform.tfstate terraform.tfstate.backup prod.tfvars \
  .vscode/x .idea/x .DS_Store Thumbs.db

sha256sum "Nevis - Backend Home Assignment.pdf"
```

### Success Criteria:

#### Automated Verification (results recorded):

- [ ] The first command lists the 11 `w/crlf` files.
- [ ] `git check-ignore` prints nothing and exits 1.
- [ ] The PDF hash matches the baseline above.

---

## Phase 2: `.gitattributes` and Re-checkout

### Changes Required:

#### 1. `.gitattributes` (new)

```
* text=auto eol=lf
*.pdf binary
```

#### 2. Refresh the CRLF working-copy files

The tree is clean, so no edits are lost. Each file is deleted and restored
from the index, which now applies `eol=lf`:

```bash
git ls-files --eol | grep 'w/crlf' | cut -f2 | while IFS= read -r f; do
  rm -- "$f" && git checkout -- "$f"
done
git add --renormalize .
```

### Success Criteria:

#### Automated Verification:

- [ ] `git ls-files --eol | grep -v 'w/lf\|w/none\|w/-text'` prints nothing.
- [ ] `git ls-files --eol | grep -c 'attr/text=auto eol=lf'` equals the
      number of non-PDF files.
- [ ] `git check-attr binary -- "Nevis - Backend Home Assignment.pdf"` shows
      `binary: set`.
- [ ] `git status --short` shows only `?? .gitattributes` (renormalize
      changed nothing).
- [ ] `sha256sum` of the PDF matches the baseline; `git diff -- '*.pdf'` is
      empty.

#### Automated Verification (agent runs after the user commits):

- [ ] Fresh clone on Windows:
      `git -c core.autocrlf=true clone . "$SCRATCH/clone" && git -C "$SCRATCH/clone" ls-files --eol | grep -v 'w/lf\|w/none\|w/-text'`
      prints nothing.

---

## Phase 3: `.gitignore`

### Changes Required:

**File**: `.gitignore` (replace contents)

```
.claude/accelerator.local.md
.claude/settings.local.json

.env
certs/
opensearch/security/internal_users.yml

__pycache__/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
.coverage.*
htmlcov/
coverage.xml
.venv/
*.egg-info/
/build/
/dist/

.terraform/
*.tfstate
*.tfstate.*
*.tfvars

.vscode/
.idea/
.DS_Store
Thumbs.db
```

`/build/` and `/dist/` are anchored to the root so a package named `build`
inside `app/` is never ignored by accident.

### Success Criteria:

#### Automated Verification:

- [ ] The Phase 1 `git check-ignore -v …` command lists all 24 paths.
- [ ] `git check-ignore .env.example` exits 1 (the template stays tracked).
- [ ] `git check-ignore app/build/x` exits 1 (anchoring works).
- [ ] `git status --short --ignored` lists no tracked file as ignored.

---

## Phase 4: `.dockerignore` (denylist)

### Changes Required:

#### 1. `.dockerignore` (new)

```
.git
.env
certs
opensearch/security/internal_users.yml
meta
.claude
CLAUDE.md
Nevis - Backend Home Assignment.pdf
Nevis - Assignment.txt

**/__pycache__
**/.pytest_cache
.mypy_cache
.ruff_cache
.coverage
.coverage.*
htmlcov
coverage.xml
.venv
**/*.egg-info
build
dist

**/.terraform
**/*.tfstate
**/*.tfstate.*
**/*.tfvars

.vscode
.idea
**/.DS_Store
**/Thumbs.db
```

`.dockerignore` patterns are relative to the context root and don't match in
subdirectories by default, so `**/` is used where a file can appear at any
depth.

#### 2. Ticket 0004: carry the deferred check

**File**: `meta/tickets/0004-dockerfile-dev-and-runtime-targets.md`
**Changes**: add to Acceptance Criteria:

```markdown
- [ ] The build context excludes everything in `.dockerignore` (0002):
      a throwaway `COPY . /ctx` build shows no `.git`, `.env`, `certs/`,
      `meta/`, `.claude/`, `CLAUDE.md`, assignment PDF or `.txt`.
```

### Success Criteria:

#### Manual Verification:

- [ ] User reviews `.dockerignore` against the ticket list and the agreed
      extras.
- [ ] Ticket 0004 has the new criterion.

---

## Phase 5: Design Document Fix

**File**: `meta/research/2026-12-01-search-api-architecture.md:1264`
**Changes**: `**generated** by \`make env\`` becomes
`**generated** by \`make deploy-env\``.

### Success Criteria:

#### Automated Verification:

- [ ] `grep -n "internal_users.yml" meta/research/2026-12-01-search-api-architecture.md`
      shows no line naming `make env` as its generator.
- [ ] The file is still `w/lf` (`git ls-files --eol` on it).

---

## Phase 6: Wrap-up (CLAUDE.md rules 2 and 4)

- After each phase, explain what changed, why, and how it affects later
  tickets. Wait for the user to confirm they understand before moving on.
- When all phases are done, a fresh agent runs the `simplify` skill on the
  change set (`.gitattributes`, `.gitignore`, `.dockerignore`, the 0004 and
  design edits), keeping the change minimal.
- Re-run every automated check above after any simplification.

## Testing Strategy

Commands, not unit tests: no code is added. The agent runs them: Phase 1 is
the red run, and each phase's checks are the green run. Commands and outputs
go in the validation file. The `.dockerignore` build test moves to 0004.

## Migration Notes

- Other existing clones on Windows: after pulling `.gitattributes`, run the
  Phase 2 re-checkout loop once.
- Reverting: delete the three files. The index is unaffected, since it was
  already LF.

## References

- Ticket: `meta/tickets/0002-repo-hygiene-and-line-endings.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (6.1, 6.6,
  7.4, 8.5, 8.6)
- Parent: `meta/tickets/0001-step-0-project-scaffolding.md`
- Next: `meta/tickets/0003-python-project-definition.md`,
  `meta/tickets/0004-dockerfile-dev-and-runtime-targets.md`
