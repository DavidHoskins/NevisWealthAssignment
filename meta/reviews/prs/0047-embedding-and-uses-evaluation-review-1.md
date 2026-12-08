---
date: "2026-12-08T23:30:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0047-embedding-and-uses-evaluation"
pr_number: 0047
pr_title: "Embedding Model and Uses Line Evaluation"
review_number: 1
verdict: COMMENT
lenses: [correctness, test-coverage, documentation, code-quality, compatibility]
status: complete
---

## Code Review: 0047 - Embedding Model and Uses Line Evaluation

**Verdict:** COMMENT

Lean mode, one round. Diff: `git diff master...HEAD`, without
`meta/evaluation/` and the evaluation notes. Removing bge-m3 is clean. Five
lenses checked it independently. `app/`, `docker-compose*.yml`, the
Makefile (apart from the new `eval` targets) and `.env.example` match master
before 0046 (`41dfccd`) apart from the 0.35 → 0.45 threshold. No reference to
`EMBEDDING_MODEL`, bge-m3, the removed steps, profiles or the `embed`
network is left in code, tests, compose files, README, the design or
`.env.example`. The evaluation maths in `report.py`/`run.py` is correct.
There are no `critical` or `major` findings. Everything is `minor` or
`suggestion` and stays as a comment. MiniLM only, uses on, 0.45 and
removing bge-m3 are user decisions, not findings.

### Cross-Cutting Themes

- **`make eval-report` crashes on a partial run** (flagged by: correctness,
  code-quality). `report.py:268` indexes `query_gaps` for every query with
  relevant labels. A run with `EVAL_LIMIT>0`, or with failed uploads, raises
  `KeyError`. The recorded 0047 runs are all complete, so this has no effect
  today.
- **The eval and test stacks share `nevis-test-ollama-models`** (flagged by:
  correctness, compatibility). Running them one after the other is safe.
  Running them at the same time could race on a first model pull. The README
  Evaluation subsection now says not to run them together.
- **Upgrading existing installs** (compatibility, a theme across its
  findings). An existing `.env` keeps `SEARCH_DOCUMENT_MIN_SIMILARITY=0.35`,
  and leftover bge-m3 variables are silently ignored. These go in the PR
  doc's upgrade notes.

### Strengths

- ✅ The MiniLM path is restored exactly: `vs-pre-0046.patch` has no hunks
  under `app/bootstrap` or `docker-compose.yml`.
- ✅ `2 × score − 1` is the exact inverse of `lucene_score` for the
  `cosinesimil` mapping. `errors_at` uses the same `>=` rule as `min_score`.
  `tune` returns the midpoint of the widest interval with the fewest errors.
  Missing pairs count as −1.
- ✅ The threshold change was made test first: the red run had 5 failures,
  then green, recorded in the validation file. `make check` and
  `make test-integration` pass.
- ✅ The eval stack is isolated: project `nevis-eval`, `ports: !reset []`,
  `env_file: !reset []`, its own image tag, and an external model volume
  that `down -v` can't remove.
- ✅ ADR-0010 keeps its text and adds a Withdrawn section. ADR-0004 has a
  matching line. The design's 4.4 and open question 2 point at the notes.
  The figures quoted match the notes.

### General Findings

- 🔵 **Test coverage** (minor): `analyse()`/`report()` have no tests, and
  `scripts/` is outside coverage `source`.
- 🔵 **Code quality** (minor): mypy `files` doesn't include `scripts`, so
  `run.py` is never type-checked.
- 🔵 **Compatibility** (minor): a stack switched to bge-m3 on master stops at
  startup after the upgrade (the alias is on `documents-bge-m3-v2`).
  `make clean` fixes it and loses data. Switching back to minilm on master
  first avoids that.
- 🔵 **Documentation** (minor): the design's Makefile target table doesn't
  list `make eval`/`make eval-report`.
- 🔵 **Test coverage** (suggestion):
  `tests/integration/test_radial_search.py` keeps its own
  `MIN_SIMILARITY = 0.35`.
- 🔵 **Correctness / compatibility** (suggestion): the shared Ollama volume
  between eval and test stacks (see the themes above).
- 🔵 **Code quality** (suggestion): `DATA` depends on the working directory,
  and container names are defined both in `memory.sh` and in `report.py`.

## Inline Comments

### `scripts/evaluation/report.py:268` — Per-query gap table raises KeyError on a partial run
**Severity**: minor | **Confidence**: high | **Lens**: correctness, code-quality

`per_query_gaps` only has queries whose relevant documents were stored. A
run made with `EVAL_LIMIT>0`, or one with failed uploads, leaves a key
missing, and `make eval-report` stops for every run. Use `.get()` and render
`-`.

---

### `.env.example:26` — Existing `.env` files pin 0.35, so 0.45 never takes effect
**Severity**: minor | **Confidence**: high | **Lens**: compatibility

`make env`/`make up` never overwrite `.env`, so existing installs keep 0.35.
Put this in the upgrade notes: edit the value to 0.45, or delete the line.

---

### `.env.example:6` (old) — Stale bge-m3 settings are silently ignored
**Severity**: minor | **Confidence**: high | **Lens**: compatibility

`EMBEDDING_MODEL=bge-m3` and the related variables now do nothing and give
no warning. Put this in the upgrade notes: delete them from `.env`.

---

### `Makefile:8-9` — `make eval` overwrites the committed 0047 results by default
**Severity**: minor | **Confidence**: high | **Lens**: code-quality

`EVAL_RESULTS` defaults to `meta/evaluation/0047`. Default to a scratch
path, or pass it explicitly. The README Evaluation subsection now warns
about this.

---

### `scripts/evaluation/run.py:83-181` — `main` is about 100 lines covering every phase
**Severity**: minor | **Confidence**: high | **Lens**: code-quality

Split it into functions per phase. `upload()` mutates a caller-owned list.

---

### `scripts/evaluation/run.py:59-80` — `raw_cosines` repeats the score conversion and the query shape
**Severity**: minor | **Confidence**: high | **Lens**: code-quality

`2 * score - 1` and the nested neural query duplicate `app/search/queries.py`.
The literals (`size: 100`, `sleep(5)`) have no names.

---

### `scripts/evaluation/run.py:88` — Default threshold read from the Settings default, not from the api
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality

The two agree only because the eval compose file resets `env_file`.

---

### `scripts/evaluation/report.py:107-112` — Merging equal-error intervals in `tune()` is untested
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

No test makes the fewest-errors run span two adjacent intervals, so
removing the merge would leave the tests green.

---

### `scripts/evaluation/report.py:180-209` — `analyse()`/`report()` have no tests
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

The numbers quoted in the notes, such as the transfer check and
`brief_errors`, come from untested code.

---

### `meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md:19` — "Worse on every measure" overstates the notes
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

bge-m3 has a less negative overall gap and lower OpenSearch memory. The
notes' Recommendation says "worse at every threshold". The same wording is
in ADR-0004, design 4.4 and the deferred-work row, and in the notes'
Decision section, which records the user's reasoning. Left unchanged.

---

### `meta/research/2026-12-01-search-api-architecture.md:2129` — Open question 2 and 8.7 give only the 0045 "4 times in 10" figure
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The overview and README already qualify it with 0047's 6 of 6. **Fixed**
(a clear factual inconsistency in the same document): 8.7 and open
question 2 now give both figures.

---

### `Makefile:94-104` — Dense inline shell in the eval recipe
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

Move the body to a script and use `trap`. `kill $$sampler` doesn't stop an
in-flight `docker stats`.

---

### `scripts/evaluation/run.py:112-124` — OpenSearch reads without `raise_for_status`
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

---

### `scripts/evaluation/report.py:67-72` — The relevant boundary (cosine == T) isn't pinned
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

---

### `scripts/evaluation/report.py:180-304` — `analyse`/`report` pass untyped dicts, and `report()` is about 90 lines
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

## Per-Lens Results

### Correctness

**Summary**: The evaluation maths is sound, and the MiniLM path matches
master before 0046 apart from the threshold. No bge-m3 references are left.
One minor finding: the `report.py:268` KeyError on partial runs.

### Test Coverage

**Summary**: The threshold change was made test first. No test refers to the
removed code. `test_order.py` is back to the pre-0046 order. The report
tests cover the core calculations. `tune` merging, the relevant boundary and
`analyse`/`report` are untested, which is acceptable for spike tooling.

### Documentation

**Summary**: README, design, `.env.example`, ADR-0004 and ADR-0010 have no
stale bge-m3 references. The figures match the notes. Minor findings:
"every measure" wording, the unqualified 4-in-10 figure (fixed), and the
eval targets missing from the design's Makefile table.

### Code Quality

**Summary**: The removal is clean, with no dead code in `app/**`. The eval
tooling was written quickly, as a spike: a long `main`, untyped dicts, a
dense recipe, results overwritten by default, and no mypy on `scripts/`.
All minor or suggestion.

### Compatibility

**Summary**: The MiniLM path, index, pipelines, networks and API contract
are restored exactly. The eval stack is isolated from `nevis` and
`nevis-test`. The remaining risks are silent upgrade behaviour on existing
installs (`.env` keeping 0.35, ignored bge-m3 variables, bge-m3-switched
stacks needing `make clean`), and these go in the upgrade notes.

---
*Review generated by /review-pr*
