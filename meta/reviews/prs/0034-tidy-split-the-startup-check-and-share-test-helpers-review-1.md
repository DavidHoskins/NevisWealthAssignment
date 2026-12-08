---
date: "2026-12-08T18:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0034-tidy-split-the-startup-check-and-share-test-helpers"
pr_number: 0034
pr_title: "Tidy: Split the Startup Check and Share Test Helpers"
review_number: 1
verdict: COMMENT
lenses: [architecture, code-quality, test-coverage, correctness, documentation, standards]
status: complete
---

## Code Review: 0034 - Tidy: Split the Startup Check and Share Test Helpers (round 1)

**Verdict:** COMMENT (no critical or major findings; 8 minor, 6 suggestions)

The refactor keeps behaviour the same apart from the three changes the ticket asks for. Every function, constant and message in the deleted `app/bootstrap/checks.py` was compared line by line with `context.py`, `runner.py`, `opensearch.py` and `steps/*.py`, and each one moved unchanged. `STEPS` keeps its order. The only differences are that `StartupContext.ollama` is required (the `None` branches in step 7 and `check_ollama` are gone), that the pipeline message now says "which the embedding model step sets", and that `start_period` is `40m`. Logger names now follow the module names, which the plan intends. Dependencies run one way (context → runner → steps → `steps/__init__` → main), with no cycle. Outside `app/bootstrap`, the only `app.bootstrap.steps` import is `main.py`'s `STEPS` (AC1). No test module imports another test module or anything under `tests/unit/` (AC3).

**Tests, checked against `base/after-0028` for this review.** The node IDs were collected in Docker on both trees (`pytest -m <suite> --collect-only -q`): unit 474 → 474, component 84 → 84, integration 42 → 42. Comparing the test names without their paths shows exactly the planned changes and nothing else:
- removed: `test_ollama_is_down_when[no-client]` and `test_the_step_needs_the_ollama_client`;
- added: `test_pull_progress_is_logged_every_interval_on_a_stepped_clock` and `test_the_context_needs_an_ollama_client`;
- renamed: `test_the_context_has_no_model_id_until_step_3_sets_it` → `…_until_the_embedding_model_step_sets_it`.

All 52 test functions of the old `test_checks.py` are present in their new homes, with the same parametrize ids and assertions. Each `match=` change makes the test tighter (the `0\.3 s` timeouts, the never-settles message, the post-deploy `DEPLOY_FAILED` message), except the planned rewording. The `model_script`/`task_scripts` conversions keep the same number of reads; `script.calls` and `.calls == 2` assertions are kept. The log helper's `app.bootstrap` prefix leaves the positive log assertions as they were and makes the negative ones stricter. `make check` passes on this branch (re-run for this review): lint, format, mypy (76 files), 558 tests, 100% coverage. `make test-integration` wasn't re-run; the validation file records it passing after each phase.

The branch is based on `base/after-0028`; only this ticket's change was reviewed. Security, usability, performance, database, compatibility, portability and safety were skipped. The change is an internal refactor plus one compose timing, and the selected lenses cover both.

### Cross-Cutting Themes

- **`ContextFactory` is loosely typed and sits in the wrong module** (flagged by: architecture, code-quality, standards). `Callable[..., StartupContext]` types two factories with different signatures, so mypy checks neither call. It sits in `tests/fakes.py`, but the integration suite uses it for real clients.
- **The fakes' new `EXHAUSTED` sentinel is only handled by `get_model`** (flagged by: code-quality, correctness). Any other script built with `repeat_last=False` would pass a bare `object()` through as a reply.
- **`fake_ollama` lists the field default, not the test's settings** (flagged by: code-quality, correctness).

### Strengths

- ✅ Pure move: every moved body, constant and message is the same as before. The only lifespan construction (`app/main.py`) already passed the Ollama client, so making it required removes dead branches only.
- ✅ `StartupContext` has its own module, and `READY_STATUSES` moved to `opensearch.py`, so `/health` and step 3's code no longer reach into step internals. Design 6.2 states the rule.
- ✅ `STEPS` sits in `steps/__init__.py` to avoid a cycle with the runner. `OPENSEARCH_STEPS` is built from `STEPS` by identity, so it follows any reordering.
- ✅ The ticket's duplication is gone: one `tags()`, one log helper, one `run_steps`/`startup_context` fixture. `test_client_mapping.py` no longer imports from `test_indices.py`.
- ✅ The fakes' per-call replies are scripted one way. A scripted model read no longer overwrites the stored state (0019), and the deployed-task test proves the fallback with `script.calls == 3`.
- ✅ The stepped-clock test patches only the step module's `time`, leaving asyncio's loop clock alone. It pins both the interval and the reset of `logged_at`.
- ✅ Separate unit timeouts (0.2 s, 0.3 s) show that each wait reads its own setting.
- ✅ Design 8.3's 40-minute derivation matches the defaults in `app/config.py`: 120 + 3 × 300 + 900 = 1,920 s, or 32 minutes, plus margin. Design 6.1 and 6.2 match the new layout.
- ✅ The validation file has the red run (exactly the three planned failures), the `sha256sum` proof that only the four Phase 3 files changed after it, and before/after runs of the compose-config, mypy and health commands. It is candid about the stale-bytecode grep match and the `test_main.py` deviation.

### General Findings

- 🔵 **Code Quality** (minor): A `model_script` built with the default `repeat_last=True` overrides every later `get_model` read, so a completed deploy's stored `DEPLOYED` is hidden unless the script ends with it. The tests pick the right option each time, but the rule is written down only in the plan. Consider making the stored-state fallback the default, or naming the flag after what it does.
- 🔵 **Architecture** (suggestion): `app/services/health.py` imports `NotReady` from `app.bootstrap.runner`, which also holds the poller. Design 6.2 accepts this. If more request-time code needs the errors, move them to a small `errors.py`.

---
*Review generated by /review-pr*

## Inline Comments

### `tests/fakes.py:235` — `ContextFactory = Callable[..., StartupContext]` types two factories with different signatures
**Severity**: minor | **Confidence**: high | **Lens**: code-quality, standards, architecture

**Code Quality:** `ContextFactory` types both the unit `make_context(cluster, embedding_model_id=None)` and the integration `startup_context(settings=None)`. Because of `...`, mypy accepts `make_context(Settings())` or `startup_context(cluster)`. **Standards:** the plan put the alias in `tests/integration/helpers.py` as `MakeContext`. Simplify moved it to `tests/fakes.py`, so the integration suite imports a fakes module just for a type name. **Architecture:** every change to the context's constructor also touches the suite-neutral fakes module.

**Suggestion**: Give each suite a precise alias next to its fixture: `Callable[[FakeCluster, str | None], StartupContext]` (or a `Protocol` that keeps the default) in the unit conftest, and `Callable[[Settings | None], StartupContext]` in `tests/integration/helpers.py`. Then drop `ContextFactory` and the `StartupContext` import from `tests/fakes.py`.

---

### `tests/fakes.py:40` — `Script(repeat_last=False)` is honoured only by `get_model`
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality, correctness

`Script.next()` returns `EXHAUSTED` once its replies run out, but only `FakeMLCommons.get_model` (line 125) checks for it. `get_task` (line 98) and `FakeCluster.health` would pass the sentinel through as a task state or cluster status. The step would then fail with a confusing "ended <object …>" message, or match a loose `pytest.raises` for the wrong reason. No current test does this.

**Suggestion**: Make `answer()` raise `AssertionError("script exhausted")` when it is given `EXHAUSTED`, and keep the stored-state fallback in `get_model` alone. Or route both methods through one `scripted(script, default)` helper.

---

### `tests/conftest.py:60` — `fake_ollama` reads the pydantic field default instead of the test's settings
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality, correctness

`FakeOllama(Settings.model_fields["summary_model"].default)` replaces the `/health` fixtures' old `FakeOllama(settings.summary_model)`. The two agree only because the `environment` fixture clears `SUMMARY_MODEL`. A test whose settings name another model would see `check_ollama` report "not listed" for an unrelated reason.

**Suggestion**: `async def fake_ollama(settings: Settings)`, then `FakeOllama(settings.summary_model)`. Every current user already depends on `environment`.

---

### `tests/fakes.py:12` — Shared fakes and integration fixtures import setting names from a step module
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

`tests/fakes.py` imports `ML_NODE_SETTING` from `app.bootstrap.steps.cluster`. `tests/integration/conftest.py`, `test_indices.py` and `test_embedding_model.py` do the same for `AUTO_CREATE_SETTING`/`ML_NODE_SETTING`. The `/health` unit and component tests load the fakes, so they now depend on a step module. AC1 is about application code, and it holds there. Still, the plan calls `opensearch.py` "the home of OpenSearch API knowledge shared outside the steps".

**Suggestion**: Move both names to `app/bootstrap/opensearch.py`, next to `READY_STATUSES`.

---

### `README.md:265-271` — README calls 40 minutes "the worst case"; it is 32 minutes plus margin
**Severity**: minor | **Confidence**: high | **Lens**: documentation

With the defaults, the three timeouts the README lists add up to 1,920 s, or 32 minutes. Design 8.3 says so ("32 minutes in all, plus margin…"), but the README leaves out the margin. A reader who raises a timeout and adds up the values can't get back to 40.

**Suggestion**: "…40 minutes to start (`start_period`): the worst case of the default timeouts (…, 32 minutes) plus margin for the requests between them". Or point to design 8.3.

---

### `meta/plans/2026-12-08-0034-tidy-split-the-startup-check-and-share-test-helpers.md:613-614` — Ticked boxes don't point to the recorded deviations
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

Phase 1's box says the grep "finds nothing". As recorded, though, the command matched stale `__pycache__` bytecode, and only a re-run with `--include=*.py` found nothing. Phase 3 lists the `test_main.py` assert removal with the red tests, but it was done with the green code. The validation explains both, but neither box points there, although Phase 4's box sets that convention.

**Suggestion**: Add a short pointer to each box, e.g. "(run with `--include=*.py`; see validation, Phase 1)".

---

### `meta/validations/2026-12-08-0034-tidy-split-the-startup-check-and-share-test-helpers.md:457-469` — Simplify section records commands that don't match their output
**Severity**: minor | **Confidence**: high | **Lens**: standards

In the earlier sections, each recorded command includes its `| grep -E …` filter. The Simplify section records a bare `$ make check` and `$ make test-unit`, then shows only summary lines. Re-running the recorded command gives different output.

**Suggestion**: Record the filtered command that was run, or add one line saying the output was trimmed to the summary lines.

---

### `tests/unit/steps/test_summary_model.py:212` — Stepped clock never lands exactly on the 10 s interval
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

With a 4 s step, the logged lines are 12 s apart, so changing `>=` to `>` in the throttle would still pass this test. Use `SteppedClock(5.0)` (and update the expected indices), so that one line falls exactly on the boundary.

---

### `tests/unit/steps/test_embedding_model.py:103` — Registering-then-deployed test doesn't count model reads
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

The third read comes from the stored-state fallback, but the test doesn't assert `script.calls`. It would still pass if `deploy_model` stopped waiting after its task. The test had the same gap on the base, so this is not a regression. Add `assert script.calls == 3`.

---

### `tests/unit/test_health.py:44` — Pass-through `ollama` fixtures only rename `fake_ollama`
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

`tests/unit/test_health.py:44` and `tests/component/test_health.py:41` define `ollama` as `return fake_ollama`. Elsewhere, `ollama` names an `httpx.AsyncClient`. Request `fake_ollama` directly.

---

### `tests/unit/conftest.py:26` — Two fixture names for the context factory
**Severity**: suggestion | **Confidence**: medium | **Lens**: standards

The unit suite calls it `make_context` and the integration suite calls it `startup_context`. Consider one name for both. The signatures can stay different.

---

### `tests/unit/steps/test_order.py:10` — Name doesn't mirror the module it tests
**Severity**: suggestion | **Confidence**: low | **Lens**: standards

It tests `STEPS` in `steps/__init__.py`. The plan names the file, so this is optional. Keep it, or rename it `test_steps.py`.

## Per-Lens Results

### Architecture

**Summary**: Clean one-way dependency graph with no cycles. AC1 holds for application code, and AC3 holds. One seam is left: the shared fakes and integration fixtures get OpenSearch setting names from `steps.cluster`. `ContextFactory` is loosely typed.

**Comments**: `tests/fakes.py:12` (minor), `tests/fakes.py:235` (suggestion; merged into the minor `ContextFactory` comment).

**General Findings**: `/health` imports `NotReady` from the runner (suggestion).

### Code Quality

**Summary**: The split is clean, and the moved code matches the old `checks.py`. The ticket's duplication is gone. What remains is small maintainability points in the new test helpers.

**Comments**: `tests/fakes.py:235` (minor), `tests/fakes.py:36-42` (minor; anchored at line 40), `tests/conftest.py:60` (minor), `tests/unit/test_health.py:43-45` (suggestion).

**General Findings**: `Script`'s default `repeat_last=True` hides the stored model state for `model_script` (minor).

### Test Coverage

**Summary**: Every test of the old `test_checks.py` is in its new home, with the same parametrize ids and assertions. The only removals are the two planned. All `match` changes are tighter, apart from the planned rewording. The converted scripts keep the same read counts.

**Comments**: `tests/unit/steps/test_summary_model.py:212-229` (suggestion), `tests/unit/steps/test_embedding_model.py:108` (suggestion; anchored at the test's `def`, line 103).

**General Findings**: none.

### Correctness

**Summary**: Each function, constant and message moved unchanged; the only differences are the three the ticket asked for. Every converted fake script was traced, and none passes vacuously. No major issues.

**Comments**: `tests/fakes.py:120-127` (suggestion; merged into the minor `EXHAUSTED` comment), `tests/conftest.py:58-62` (suggestion; merged into the minor `fake_ollama` comment).

**General Findings**: none.

### Documentation

**Summary**: Design 6.1, 6.2 and 8.3 match the code, and the 32-minute arithmetic is right. Current docs have no stale `checks.py` or `20m` references. The README's "worst case" wording and two plan boxes drift.

**Comments**: `README.md:265-271` (minor), plan `:613-614` (minor).

**General Findings**: none.

### Standards

**Summary**: The changes follow the project's conventions: `getLogger(__name__)`, no comments, test files that mirror their modules, and the `unit` marker still applies under `tests/unit/steps/`. The validation file meets rule 3. The findings are naming and record-keeping points.

**Comments**: validation `:457-469` (minor), `tests/fakes.py:235` (minor; merged), `tests/unit/conftest.py:27` (suggestion; anchored at line 26), `tests/unit/steps/test_order.py:10` (suggestion).

**General Findings**: none.
