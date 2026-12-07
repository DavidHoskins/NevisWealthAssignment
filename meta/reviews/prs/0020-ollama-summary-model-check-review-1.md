---
date: "2026-12-07T00:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0020-ollama-summary-model-check"
pr_number: 0020
pr_title: "Ollama Summary Model Check"
review_number: 1
verdict: COMMENT
lenses: [architecture, code-quality, test-coverage, correctness, documentation, safety, portability]
status: complete
---

## Code Review: 0020 - Ollama Summary Model Check

**Verdict:** COMMENT (no critical or major findings; 12 minor, 11 suggestions)

Step 7 fits the bootstrap pattern well. Ollama's API knowledge sits in a pure sibling module (`ollama.py`), the step stays in `checks.py`, and the lifespan owns the httpx client next to the OpenSearch client and closes it on both shutdown and failure. Every path either finds the model, pulls it and confirms it in the list, or stops startup with a `StartupCheckError` that names the model, the env var and the last progress line. The unit tests cover every failure branch with specific message assertions. README, design and validation record match the code at HEAD. What's left is a stall that only the 900 s budget catches, a name-matching edge case, a tags body parsed outside the error wrapping, and an integration suite that now depends on the public Ollama registry.

**Reviewer's run at HEAD 1125b4b** (WSL, through `make`):
- `make check`: 224 passed, 422 statements, 100% coverage, exit 0
- `make test-integration`: 40 passed in 77.73 s, exit 0 (warm test volume)

### Cross-Cutting Themes

- **The integration suite now depends on Ollama and the public registry** (flagged by: test-coverage, portability, architecture). `test_a_missing_model_is_pulled_and_then_listed` and `test_a_model_the_registry_does_not_have_stops_startup` reach registry.ollama.ai on every run, and the second matches the registry's exact text. The OpenSearch-focused integration tests run the full `STEPS`, so they also need Ollama now, and whichever runs first on a fresh volume downloads the ~1 GB summary model. A red run can now come from the network rather than a regression.
- **The `/api/tags` body is decoded outside the error wrapping** (flagged by: code-quality, correctness). A 2xx answer that isn't the expected JSON gives a bare traceback without `OLLAMA_URL`.
- **The automatic pull needs network and disk with no guard** (flagged by: portability, safety, architecture). A missing model always goes to the registry: an air-gapped host fails only after the budget, a mistyped larger tag can fill the disk, and a dead stream is only noticed after 900 s.
- **Ollama access will need a home outside `bootstrap/`** (flagged by: architecture, portability, code-quality). The protocol is split between `ollama.py` and `checks.py`, and `checks.py` now has two error conventions. Nothing to change now; worth deciding when summaries (3.3) arrive.

### Tradeoff Analysis

- **Fail fast vs slow links**: `timeout=None` avoids false failures on slow downloads (portability, correctness), but a stalled stream then waits the full budget (architecture). A per-read limit well above the 2.24 s gap measured in the probes (e.g. 60 s) keeps both.

### Strengths

- ✅ `ollama.py` is pure and I/O-free, follows 0017's `pipelines.py`/`indices.py` pattern, and avoids an import cycle with `checks.py`.
- ✅ `asyncio.timeout` covers the whole streamed pull (connect, headers, body). The overall budget is validated as positive and finite, and only the per-read httpx timeout is turned off.
- ✅ No false success: an error line in an HTTP 200 stream, a stream that ends without `success`, and a pulled model that still isn't listed all stop startup. The list is read again after the pull.
- ✅ Error messages name the model, `OLLAMA_URL` or `SUMMARY_MODEL`, the exception type and the last progress line, and every wrap uses `raise ... from error`.
- ✅ `StartupContext.ollama` is optional and added last in `STEPS`, so existing callers are unaffected. The lifespan tests check the client is open inside and closed after, on both shutdown and failure.
- ✅ Every failure branch has a respx unit test with specific assertions; no-retry is checked by call count; `is_listed` covers a registry with a port.
- ✅ The integration tests compare `modified_at` across two runs to prove nothing was re-pulled.
- ✅ The external `nevis-test-ollama-models` volume with `volumes: !override` keeps test and dev models apart; the test `tools` container can't reach the dev Ollama, and the validation records the dev models directory unchanged.
- ✅ The validation record states its departures from the plan honestly (`devhash` to `devmodels`, the `manifests-v2` listing, the repeated second integration run).

### General Findings

- 🔵 **Architecture** (minor): the OpenSearch-focused integration tests now depend on Ollama, the registry and persistent volume state. Consider a session-scoped fixture that runs step 7 once, or `STEPS[:-1]` in the OpenSearch tests' `run_steps`.
- 🔵 **Portability / Test Coverage** (minor): `make test-integration` needs outbound access to the Ollama registry on every run. Document it in the README, or mark the registry tests so they can be deselected.
- 🔵 **Code Quality** (suggestion): `checks.py` keeps growing and step 7 is the first with its own HTTP error convention. When the framework/steps split happens, give Ollama a counterpart to `request()`.
- 🔵 **Portability** (suggestion): `/root/.ollama` is now written in both compose files, because `!override` replaces the whole list. Keep them in step on image upgrades, or set `OLLAMA_MODELS` once.
- 🔵 **Safety** (suggestion): the whole API now depends on Ollama at startup, as decision 1.A (b) and design 1.2 row 7 accept. Revisit when summaries are built.

### Additional Findings

- 🔵 `app/bootstrap/checks.py:481` — Startup needs outbound registry access when the model is missing, with no offline path (portability, minor)
- 🔵 `app/bootstrap/checks.py:534` — Ollama faults are only found after all the OpenSearch steps (architecture, suggestion)
- 🔵 `app/bootstrap/checks.py:469` — `ollama_models` takes the whole context only for the URL in its message (code-quality, suggestion)
- 🔵 `app/bootstrap/checks.py:498` — `status` vs `current` naming hides that one is the last logged status (code-quality, suggestion)
- 🔵 `app/bootstrap/ollama.py:18` — `describe` is a generic name once imported into `checks.py` (code-quality, suggestion)
- 🔵 `app/bootstrap/ollama.py:21` — Defensive branches in the pure helpers are untested (test-coverage, suggestion)
- 🔵 `app/bootstrap/ollama.py:1` — Ollama protocol handling is split across two modules under `bootstrap/` (architecture, portability, suggestion)
- 🔵 `Makefile:74` — The external test volume exists only when the stack is started through `make` (portability, suggestion)
- 🔵 `meta/validations/2026-12-07-0020-ollama-summary-model-check.md:19` — The `devmodels` helper is never defined (documentation, suggestion)

---
*Review generated by /review-pr*

## Inline Comments

### `app/bootstrap/checks.py:488` — A stalled pull is only caught by the 900 s overall budget
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

The pull sets `timeout=None` and relies only on `asyncio.timeout(SUMMARY_MODEL_PULL_TIMEOUT_SECONDS)`. That can't tell a slow download from a dead one: if Ollama or the registry stops sending lines, startup waits silently for up to 15 minutes before failing.

**Suggestion**: Keep the overall budget and add a stall limit, e.g. `timeout=httpx.Timeout(None, read=60.0)`. The probes measured at most 2.24 s between lines. A `ReadTimeout` is already wrapped by the `httpx.HTTPError` branch with the last progress line.

---

### `app/bootstrap/ollama.py:13` — Names Ollama shortens in `/api/tags` never match, so the pull succeeds and startup then fails
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

🔵 **Correctness**

`is_listed` compares `SUMMARY_MODEL` literally (plus `:latest` when untagged). Ollama accepts `registry.ollama.ai/library/qwen2.5:1.5b` or `library/qwen2.5:1.5b` for a pull but lists `qwen2.5:1.5b`. With such a name, every start pulls (quickly) and then raises "Ollama reported pulling … but doesn't list it", so a present model stops startup permanently.

**Suggestion**: Normalise both sides (strip `registry.ollama.ai/` and `library/`, add `:latest`), or reject fully qualified default-registry names in `Settings`. Add `is_listed` cases.

---

### `app/bootstrap/checks.py:478` — The `/api/tags` body is decoded outside the error wrapping
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality (correctness: suggestion)

🔵 **Code Quality / Correctness**

`response.json()` and `listed_names` run after the `try`. A 2xx answer that isn't JSON or lacks the expected shape (a proxy page, `OLLAMA_URL` pointing at the wrong service, `"models": null`) raises `JSONDecodeError`, `KeyError` or `TypeError` instead of the "Ollama at … (OLLAMA_URL) failed to list its models" error every other step-7 failure gets. Unlikely with the pinned Ollama, but it breaks the step's own convention.

**Suggestion**: Decode inside the `try` and also catch `ValueError`/`KeyError`/`TypeError`.

---

### `app/bootstrap/checks.py:481` — `pull_summary_model` mixes transport, parsing, throttled logging and success detection at depth 4
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**

About 45 lines hold the timeout scope, the refusal check, NDJSON parsing, error lines, a throttle with two pieces of mutable state, success detection and three exit paths.

**Suggestion**: Move the throttle decision into a small pure helper (e.g. `should_log(...)` in `ollama.py`) so the loop reads parse → error check → log → success. Optional; a readability point, not a defect.

---

### `app/bootstrap/checks.py:509` — The progress throttle is only tested at 0 s and 1000 s
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

At both extremes the reset of `logged_at` on each logged line has no effect. Measuring from the start of the pull, or never updating `logged_at`, would still pass, so "progress every 10 s" isn't pinned.

**Suggestion**: Patch `checks.time.monotonic` with a clock that advances 4 s per line, set the interval to 10 s, stream several lines of one layer and assert exactly which lines are logged.

---

### `tests/integration/test_summary_model.py:32` — Fixture teardown errors when the pull didn't succeed, hiding the real failure
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

`without_the_tiny_model` always copies `all-minilm:22m` to `nevis-test-pull-cache` and calls `raise_for_status()`. If the test fails before the pull, the copy answers 404 and pytest adds a teardown error on top of the real failure.

**Suggestion**: Copy only when the model is listed, or accept a 404 as setup does for the delete.

---

### `tests/integration/test_summary_model.py:71` — Integration tests depend on the public Ollama registry on every run
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage (portability, architecture)

🔵 **Test Coverage / Portability**

`test_a_model_the_registry_does_not_have_stops_startup` matches the registry's exact `file does not exist` text, so offline or during a registry outage it fails with a different message rather than skipping. The missing-model test also fetches a manifest every run.

**Suggestion**: Document the dependency in the README's `make test-integration` row, or loosen the assertion to a `StartupCheckError` naming the model and `SUMMARY_MODEL`, leaving the exact text to the respx unit test.

---

### `docker-compose.test.yml:13` — `!override` raises the minimum Compose version beyond the documented "Compose v2"
**Severity**: minor | **Confidence**: medium | **Lens**: portability

🔵 **Portability**

`!override` needs Compose 2.24.4 or later (`!reset` 2.24.0). The README only says "Docker with Compose v2". On an older v2 install the tag is rejected or both mounts land on `/root/.ollama`.

**Suggestion**: State the minimum version in the README prerequisites.

---

### `app/bootstrap/checks.py:490` — Automatic pull has no size limit, so a mistyped `SUMMARY_MODEL` can fill the Docker disk
**Severity**: minor | **Confidence**: medium | **Lens**: safety

🔵 **Safety**

Step 7 pulls whatever `SUMMARY_MODEL` names. A valid but much larger tag (`qwen2.5:72b` for `qwen2.5:1.5b`) starts a tens-of-GB download into the WSL VHD shared with OpenSearch's data; only the time budget limits it.

**Suggestion**: At least a README note that a changed `SUMMARY_MODEL` downloads automatically and `ollama rm` removes it. Stronger: fail when the first layer's `total` exceeds a configured maximum.

---

### `README.md:152` — README points to `make clean`, which deletes all data, to remove an old summary model
**Severity**: minor | **Confidence**: high | **Lens**: safety

🔵 **Safety**

"the old model stays in the volume until `make clean`" is the only removal path given, and `make clean` also deletes OpenSearch indices, the embedding model and pipelines.

**Suggestion**: "remove it with `docker compose exec ollama ollama rm <old-model>`, or with `make clean`, which deletes all data".

---

### `meta/research/2026-12-01-search-api-architecture.md:173` — Design row 7 narrows a refused pull to HTTP 400
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

Row 7 lists "a refused pull (400)", but the code checks `response.is_error`, so any 4xx or 5xx stops startup. The README wording is already accurate.

**Suggestion**: "a refused pull (an HTTP error status, e.g. 400 for an invalid name)".

## Per-Lens Results

### Architecture
**Summary**: Fits the bootstrap architecture: pure `ollama.py`, step in `checks.py`, client lifetime owned by the lifespan, fail-fast per ADR-0008, test and dev volumes separate. Concerns are about future change: protocol split under `bootstrap/`, a stall caught only by the budget, Ollama faults found last.
**Comments**: `app/bootstrap/checks.py:488` (minor), `app/bootstrap/ollama.py:1` (suggestion), `app/bootstrap/checks.py:534` (suggestion).
**General findings**: OpenSearch integration tests now depend on Ollama, the registry and persistent state (minor).

### Code Quality
**Summary**: Small and readable, with good error messages and injectable dependencies. `pull_summary_model` is dense, the tags decode escapes the error convention, and a few names could say more.
**Comments**: `app/bootstrap/checks.py:481` (minor), `app/bootstrap/checks.py:478` (minor), `app/bootstrap/checks.py:469` (suggestion), `app/bootstrap/checks.py:498` (suggestion), `app/bootstrap/ollama.py:18` (suggestion).
**General findings**: `checks.py` now has two error conventions (suggestion).

### Test Coverage
**Summary**: Thorough. Every failure branch has a unit test with specific assertions, the lifespan tests check the client's lifetime, and the integration tests use the real Ollama. Gaps: the throttle interval, the fixture teardown, the registry dependency.
**Comments**: `app/bootstrap/checks.py:509` (minor), `tests/integration/test_summary_model.py:32` (minor), `tests/integration/test_summary_model.py:71` (minor), `app/bootstrap/ollama.py:21` (suggestion).

### Correctness
**Summary**: Every branch returns after success or a listed model, or raises. The timeout covers the whole stream, and the lifespan closes both clients. One real gap in name matching.
**Comments**: `app/bootstrap/ollama.py:13` (minor), `app/bootstrap/checks.py:478` (suggestion, merged).

### Documentation
**Summary**: README item 7, the Makefile help, the README volume note, design 1.2 row 7, 6.1, 6.6, 7.2 and 7.3 all match the code at HEAD. The validation record is thorough. Two precision gaps.
**Comments**: `meta/research/2026-12-01-search-api-architecture.md:173` (minor), `meta/validations/2026-12-07-0020-ollama-summary-model-check.md:19` (suggestion).

### Safety
**Summary**: Fails safe: the pull is bounded, every failure stops startup, the list is read again, and the test volume can't touch dev models. Minor risks from disk use and the `make clean` advice.
**Comments**: `app/bootstrap/checks.py:490` (minor), `README.md:152` (minor).
**General findings**: the whole API depends on Ollama at startup (suggestion).

### Portability
**Summary**: Configuration is runtime-only and the image is pinned. Risks are environmental: the `!override` Compose version, registry egress at startup and in tests, and visible Ollama coupling.
**Comments**: `docker-compose.test.yml:13` (minor), `app/bootstrap/checks.py:481` (minor, egress), `Makefile:74` (suggestion), `app/bootstrap/checks.py:453` (suggestion, merged into the protocol-split finding).
**General findings**: integration suite needs the registry (minor, merged), `/root/.ollama` in two files (suggestion).
