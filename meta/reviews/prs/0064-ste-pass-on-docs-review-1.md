---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0064-ste-pass-on-docs (base 74581e5)"
pr_number: 0064
pr_title: "STE pass on docs/ and a safe make eval default folder"
review_number: 1
verdict: COMMENT
lenses: [correctness, documentation, code-quality]
status: complete
---

## Code Review: 0064 - STE pass on docs/ and a safe make eval default folder

**Verdict:** COMMENT

The rewrite keeps the facts. They still match the code: env var names
and defaults, the 37-minute worst case and the 45-minute
`start_period`, log events, the 503/502/504 mapping, the redaction
rules and the 0045 probe count. All lane B contract anchors are kept,
and the links moved as the epic says. The `Makefile` guard uses the same
`*/run.json` layout as `report.py` and `make eval`, and the `.gitignore`
entry matches the new default. There are no critical or major findings.
The minor findings are about sentences where "the stack" lost its "dev"
qualifier, one narrowed failure window in Health, and small points.

### Cross-Cutting Themes

- **"the stack" after a paragraph about another stack** (flagged by:
  correctness, documentation): `docs/evaluation.md:18` and
  `docs/operations.md:26` say "does not touch the stack" right after
  text about `nevis-eval` or `nevis-test`. The reader can take "the
  stack" to mean that other stack.
- **Health failure window** (flagged by: correctness, documentation):
  `docs/operations.md:88-90` ties the search failures to the 8 s in which
  the stored record reads `DEPLOYED`. In fact they last until the redeploy
  ends.
- **Approval points in `docs/development.md:31-33`** (flagged by:
  correctness, documentation): "or that a ticket reserves for the user"
  is missing. This gap was already in the old text.

### Strengths

- ✅ All lane B contract anchors are present. The moved links match the
  epic's "Links that move" list.
- ✅ The new "Recorded runs" table in `docs/evaluation.md` says which
  folder holds which runs and gives the command for the 0.56 runs.
- ✅ Health now separates the stored-record window (about 8 s), the wait
  for the live state, and the 503 window of about 40 s after an
  OpenSearch restart (0059 validation 4.2).
- ✅ The new default `meta/evaluation/local` is git-ignored with an
  anchored entry. The guard stops before a container starts, and its
  message gives the next command.
- ✅ "four larger models, with MiniLM as the baseline" matches the 0045
  probe table.
- ✅ The development workflow paragraph now covers lean mode, lanes and
  the unattended run log.

### General Findings

- 🔵 **Documentation** (minor): the design doc
  (`meta/research/2026-12-01-search-api-architecture.md:1567`) and the
  system explainer (`meta/research/2026-12-08-system-explainer.md:1385-1389`)
  still give the old `EVAL_RESULTS` default `meta/evaluation/0047`. The
  explainer's CAUTION box about overwriting the 0047 runs is no longer
  true. Proposed fix: 0065 (explainer) and 0066 (design doc).
- 🔵 **Correctness** (minor): `api.md#documents`, `api.md#search` and
  `../QUICKSTART.md` do not exist on this branch. The link check lists
  them as `pending`. Merge after lane A, or check at merge time.
- 🔵 **Correctness** (minor): the validation record's fact map lists
  "dev stack untouched" as kept. It does not note the dropped "dev"
  qualifier.
- 🔵 **Documentation** (suggestion): some STE wordings read awkwardly
  ("also when tests fail", "also the lines of uvicorn", "Ubuntu, also in
  WSL").

## Inline Comments

### `docs/evaluation.md:18` — "`make eval` does not touch the stack" reads as the nevis-eval stack
**Severity**: minor | **Confidence**: high | **Lens**: correctness, documentation

The old text said "The dev stack isn't touched". The new sentence
follows steps that start and remove the `nevis-eval` stack, so it seems
to contradict them. "Do not run it" can also refer to the stack.
Suggestion: "`make eval` does not touch the stack from `make up`. Do not
run `make eval` at the same time as `make test-integration`."

---

### `docs/operations.md:26` — test-integration row: "does not touch the stack" follows two mentions of the test stack
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

The guarantee that the development stack's data is safe becomes
ambiguous. Suggestion: "It does not touch the stack from `make up`, or
its data."

---

### `docs/operations.md:88` — searches fail for longer than the 8 s window
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, documentation

0059 validation 1.3: `_predict` still failed after the record moved to
`DEPLOYING`, and returned 200 only at 21:45:18. Suggestion: "Searches and
uploads need the model, so they fail until the redeploy ends."

---

### `docs/development.md:31` — third approval point incomplete
**Severity**: minor | **Confidence**: high | **Lens**: documentation (correctness: suggestion)

Skill gate 3 also covers decisions a ticket reserves for the user. The
old text had the same gap.

---

### `docs/configuration.md:192` — "On other computers" changes the condition of "Anywhere else"
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

The condition is a stack that can be reached beyond 127.0.0.1.
Suggestion: "If other machines can reach the stack, use `make env` or
set a random key."

---

### `Makefile:113` — message hard-codes `meta/evaluation/0050` and goes to stdout
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality

The hint can go out of date when new reference runs are recorded.
Suggestion: `>&2`, and point to `docs/evaluation.md` or a named
variable.

---

### `Makefile:112-114` — run-folder layout check in two places
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

The guard repeats `report.py`'s `*/run.json` glob, and the shell copy has
no tests. A tested empty-folder exit in `report.py` would keep the rule
in one place. The plan chose the `Makefile` on purpose ("Not done").

## Per-Lens Results

### Correctness

**Summary**: Nearly all facts survive and match the code and config. The
guard and the `.gitignore` entry are right. Two sentences drop "dev"
from "dev stack", and Health narrows the failure window.

**Comments**: `docs/evaluation.md:18-19` (minor),
`docs/operations.md:26` (minor), `docs/operations.md:88-90` (minor),
`docs/development.md:31-33` (suggestion).

**General Findings**: pending lane A links (minor); fact map misses the
dropped "dev" qualifier (minor).

### Documentation

**Summary**: The rewrite keeps the facts and is easier to scan. The
anchors and links are as the epic says, and every listed review comment
is addressed. There is one ambiguity in `evaluation.md`, and two
documents outside the diff still give the old default.

**Comments**: `docs/evaluation.md:18-20` (minor),
`docs/operations.md:88-90` (minor), `docs/development.md:31-33` (minor),
`docs/configuration.md:192-194` (suggestion).

**General Findings**: old `EVAL_RESULTS` default in the design doc and
the explainer (minor); awkward STE wordings (suggestion).

### Code Quality

**Summary**: The change is small and clear. The new default is ignored
by git, the help text matches, and `eval-report` stops early with a
useful message.

**Comments**: `Makefile:112-114` (suggestion), `Makefile:113` (minor).

**General Findings**: none.
