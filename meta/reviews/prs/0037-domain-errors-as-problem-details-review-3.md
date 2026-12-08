---
date: "2026-12-08T23:59:30+00:00"
type: pr-review
skill: review-pr
target: "ticket/0037-domain-errors-as-problem-details"
pr_number: 0037
pr_title: "Domain Errors as Problem Details"
review_number: 3
verdict: COMMENT
lenses: [correctness, documentation, test-coverage]
status: complete
---

## Code Review: 0037 - Domain Errors as Problem Details (round 3)

**Verdict:** COMMENT (no critical or major findings; 4 minor, 3 suggestions)

Round 2's major is resolved. The plan has a "Changes After Review" section for both rounds. Its sketches of `app/services/errors.py` and of the handler and `ERROR_HANDLERS` match the code line for line. Its Desired End State, test descriptions, README wording and counts now match too. Two small leftovers remain in the test descriptions (finding 3). The nested `context` log field is correct and safe. The new tests do what they claim. Blocks 35–46 match their raw files. What is left is wording: how much protection `fields` gives a client value (finding 1), two trim and timing notes in the validation record (findings 2 and 4), and the plan leftovers.

**The nested `context` field, checked:**

- **Nothing can collide with it.** `context` is not a `LogRecord` attribute (Python 3.12, `taskName` included). It is not `message` or `asctime`, it is not in `app.logging.setup.RESERVED_ATTRS`, and it is not one of `FIELD_NAMES`' renames (`level`, `logger`, `event`, `exception`). So `makeRecord` can't raise, and `add_request_id` still tags the line with the real ID.
- **Each nested key gets key-based redaction.** `RedactionFilter.redacted` runs `walk(context(record))`, and a mapping goes through `entry` → `field` for every key. So `email` is masked (`email:mask` is in `DEFAULT_REDACT_FIELDS`), credential names are `[REDACTED]`, and the key text itself is scrubbed. Keys that are neither listed nor credentials get only the pattern scrubbing (finding 1).
- **The caller's mapping is never changed.** `DependencyError.__init__` copies it, `add_request_id` copies the record, and the filter builds new dicts.
- **Unusual input can't make the handler raise.** Non-str keys go through `text_of`, and values that aren't JSON become scrubbed strings. A self-referencing mapping, or any other failure in the filter, falls back to `Log record could not be redacted`, and the response keeps its status.
- **Dispatch is unchanged and correct.** The concrete classes find their own entry before the `DependencyError` fallback. `dependency_unavailable` is bound once, so the two `503` entries can't drift apart.

**The new tests do what they claim:**

- `test_log_fields_cannot_replace_the_line_s_own_keys` pins the nesting from three sides:
  - A flat spread before the fixed keys raises on `name`/`message` and gives `500`. Block 37 shows this.
  - A spread after the fixed keys overwrites `dependency` and `status`, and the test asserts both.
  - Filtering or dropping keys changes `context`, which the test checks exactly.
- The reasoned test asserts `client_id` and `email` are absent at the top level, so a version that nests the fields and also spreads them fails.
- `test_the_import_check_finds_fastapi_in_a_subpackage` can't pass for the wrong reason:
  - `import fastapi` is in a leaf module, so only the explicit import loop loads it.
  - `python -c` puts `tmp_path` first on `sys.path`, so nothing installed can stand in for `layered`.
  - The first assertion depends only on the walk.
  - The sibling `app.services` test, which uses the same `imports_of`, asserts `http == []`, so `fastapi` can't already be loaded in the subprocess.
  - Block 39's in-memory `iter_modules` mutation fails at line 79.
- The context and chained tests now call `assert_problem` and check the masked email.

**The validation record matches its runs.** Blocks 35–46 were compared with `s37/out/35-…46-*.txt`:

- Blocks 35, 38, 39, 41, 42, 43, 44, 45 and 46 are verbatim (42 and 43 checked with `diff`).
- Block 36 cuts only the header and the progress lines its note names.
- Block 40's summary matches its file.
- Every line kept in block 37 is verbatim, but its trim note understates the cut (finding 2).
- The red runs fail for the stated reasons: `KeyError: 'context'`, and `500 == 503` from `Attempt to overwrite 'name' in LogRecord`.
- The counts reconcile: unit 510, component 113, 623 in `make check` at 100% coverage, and integration 43 run in full.

### Cross-Cutting Themes

- **What `fields` protects** (flagged by: correctness, documentation). README "Each `context` key is redacted by its name" and 5.4's "never a document, summary or client value: those go in `fields`" both read as if anything moved into `fields` is safe. Only listed or credential names are redacted. The PR's own colliding test logs `"name": "Jane Doe"` in clear (finding 1).
- **Trim-note exactness** (flagged by: test-coverage, documentation). Block 37's note doesn't name everything the block cuts, the same kind of nit as round 2's finding 7 (finding 2).

### Strengths

- ✅ Round 2's major is fixed. The plan's "Changes After Review" covers both rounds, and its sketches are the code.
- ✅ Nesting `fields` under `context` removes every collision with one change: reserved `LogRecord` names, `request_id`, `event`, and the handler's own keys.
- ✅ Per-key redaction still applies inside `context`, and the colliding and reasoned tests show the email masked.
- ✅ The colliding test fails for every plausible regression: a spread before the fixed keys, a spread after them, or filtering. The red run shows the first.
- ✅ The recursion is now proven by a test, and by a recorded mutation run (block 39).
- ✅ The README limits "logged once" to business endpoints and states the `reason` rule.
- ✅ The validation record is verbatim where it claims to be, honest about tests that were green before the fix, and the counts reconcile.

### General Findings

- 🔵 **Documentation**: A tooling commit rides on the ticket branch (finding 6).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `meta/research/2026-12-01-search-api-architecture.md:943` and `README.md:245-246` — `fields` protects a client value only under a listed or credential key name
**Severity**: minor | **Confidence**: high | **Lens**: documentation, correctness

5.4 says `reason` "holds a constant description or the dependency's own error text, never a document, summary or client value: those go in `fields`". The README says "Each `context` key is redacted by its name". Both are accurate for `email` and credential names. But a `context` key is redacted only if it is a credential name or is listed in `LOG_REDACT_FIELDS`. Any other key, such as `name`, `client_id` or `phone_number`, gets only the pattern scrubbing, like `reason`. The PR's own `COLLIDING` puts `"name": "Jane Doe"` in `fields`, and the test expects it logged in clear (`name` isn't in the default list; `first_name`, `last_name` and `full_name` are). Round 2's finding 6 proposed "under their redacted names", but that qualifier was dropped. Graded minor because the statements are true as far as they go, and the field-name rule is in the README's redaction section. But 0040 and 0041 could move a client value from `reason` to an unlisted key and believe it is now hidden.

**Suggestion:** In 5.4: "those go in `fields` under a name `LOG_REDACT_FIELDS` lists (or a credential name)". In the README: "Keys inside `context` get the redaction their name is configured for, like any other field (`LOG_REDACT_FIELDS`, credential names); other values only get the pattern scrubbing." Optionally, use a key other than `name` for the person's name in `COLLIDING`, so the test doesn't model logging a client's name in clear.

---

### 2. `meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md:836-838` — Block 37's trim note doesn't name everything it cuts
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage, documentation

The note says the trim removed "each failure's fixture values and source above the failing line, and the `Unhandled error` traceback except its first and last frames". For the colliding failure, the block also cuts:
- the test's own failing line `>       assert_problem(response, *UNAVAILABLE)` and `tests/component/test_domain_errors.py:208:`;
- the `_ _ _` frame separator;
- the exception-chain lines between the two tracebacks: `app.services.errors.DependencyUnavailable: opensearch`, `During handling of the above exception, another exception occurred:` and the second `Traceback (most recent call last):`.

Every kept line is verbatim, and nothing about the failure's cause is hidden.

**Suggestion:** "(*trimmed*: each failure's fixture values, source and intermediate frames above the innermost failing line, and the `Unhandled error` tracebacks except the outer one's first frame and the inner one's last frame, the chained `DependencyUnavailable` line included)".

---

### 3. `meta/plans/2026-12-08-0037-domain-errors-as-problem-details.md:396, 423` — Two plan-vs-code leftovers in the test descriptions
**Severity**: minor | **Confidence**: high | **Lens**: documentation

Round 2's major is otherwise fixed, but two test descriptions still describe the pre-review code:
- Line 396: the no-HTTP test "Asserts ... `{"errors", "health"}` among the names". Since round 1, the walk uses the `app.services.` prefix and the test asserts `{"app.services.errors", "app.services.health"}` (`tests/unit/test_domain_errors.py:66`). Both import tests now share `imports_of`.
- Line 423: `test_each_domain_error_becomes_its_problem` is "parametrised over the five names". Round 1 added a sixth, `base` (a bare `DependencyError`, `503`). The general sentence at line 400 ("The review rounds add further unit and component tests") doesn't cover a change to an existing test's parameters.

**Suggestion:** Write "`app.services.errors` and `app.services.health` among the qualified names" and "over the six names (`base` raises a bare `DependencyError`)".

---

### 4. `meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md:1126-1127` — "edited before the run" is ambiguous against block 35
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The note under block 46 says the plan and the validation "were edited before the run". Block 35, at the start of the red run, shows only the two test files modified. So the edits came after the red run, and before the green run or this section. A reader may take "the run" to mean the red run and see a contradiction.

**Suggestion:** "were edited after the red run (block 35) and before the green run".

---

### 5. `tests/component/test_domain_errors.py:34-42` — No credential-named key in `COLLIDING`
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

5.4 and the validation say credential names inside `context` are `[REDACTED]`. The handler-path tests check only the `email` mask inside `context`. `tests/unit/test_redaction.py` already covers credentials in a nested mapping, so this is only a gap on the handler path.

**Suggestion (optional):** add `"api_key": "secret"` to `COLLIDING` and expect `"[REDACTED]"` for it in the `context` equality.

---

### 6. General — A tooling commit rides on the ticket branch
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

`ba3b361` ("Add lanes to /orchestrate", `.claude/skills/orchestrate/SKILL.md`) is on this branch and in the diff against `base/after-0028`, so it will merge with 0037. Tooling edits go in directly with no ticket (user preference), so this is allowed, but the merge summary should name it. `pyproject.toml`'s `S603` ignore is also missing from the plan's `git status` file list (plan line 540). The validation explains it (block at line 471).

**Suggestion:** Mention both in the end summary. No change needed.

---

### 7. Optional — round 2's finding 9 (the chained-cause mutation run) was not done
**Severity**: suggestion | **Confidence**: low | **Lens**: test-coverage

The record says so plainly. Reading the test, it would fail for a handler that reads only `__context__` (`"handled" not in cause`). No action needed.

## Per-Lens Results

### Correctness

**Summary**: The round 2 fix is correct and safe. `context` can't collide with a `LogRecord` attribute, the reserved attributes, or the renamed output keys. Redaction walks it key by key without changing the caller's dict. Odd keys and values are stringified and scrubbed, and a redaction failure falls back safely. No `fields` content can make the handler raise. MRO dispatch and the shared `503` binding are correct.

**Strengths**: no collision for `context`; per-key redaction preserved; the caller's dict is never changed; unusual input handled; the colliding test and its red run; MRO dispatch; a sound recursion test.

**Comments**: finding 1 (minor, merged; README wording).

**General Findings**: none.

### Documentation

**Summary**: Round 2's major is fixed: the plan's "Changes After Review", sketches, end state, design and README wording and counts match the code. Design 5.4, 6.1, 6.2, 6.5 and the README agree with the code. Blocks 35–46 match their raw files. What remains: 5.4 overstates what `fields` protects, block 37's trim note, and two plan leftovers.

**Strengths**: plan sketches match the code line for line; counts reconcile (510 + 113 = 623); the `context` and `reason` descriptions match the filter; `email:mask` is in the default list, so the examples hold; "logged once" is scoped; the validation claims match the blocks.

**Comments**: finding 1 (minor, merged), finding 2 (minor, merged), finding 3 (minor; the lens filed the qualified-names leftover as a suggestion, merged here with the five/six-names leftover found in synthesis), finding 4 (minor, found in synthesis).

**General Findings**: finding 6 (suggestion, found in synthesis).

### Test Coverage

**Summary**: The round 2 tests do what they claim. Worked through by hand, the colliding test fails for every plausible regression, and the recursion test can't pass for the wrong reason (block 39 shows it catching `iter_modules`). Blocks 35–46 match, and the counts reconcile. Only a trim-note nit and an optional credential-key case remain.

**Strengths**: the colliding test pins the nesting from three sides; the reasoned test rejects a version that nests and also spreads; a leaf-module fixture and `cwd` isolation; a valid mutation run; the context and chained tests call `assert_problem` and check the mask; all four acceptance criteria are covered.

**Comments**: finding 2 (minor, merged), finding 5 (suggestion).

**General Findings**: finding 7 (suggestion, carried from round 2).
