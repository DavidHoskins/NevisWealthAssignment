---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0059-health-uses-live-model-state"
pr_number: 0059
pr_title: "Health and Startup Use the Model's Live State"
review_number: 1
verdict: COMMENT
lenses: [correctness, test-coverage, architecture, documentation]
status: complete
---

## Code Review: 0059 - Health and Startup Use the Model's Live State

**Verdict:** COMMENT

The change is correct. `live_model_state` handles every profile shape seen
on 3.10.1: `{}`, another model, an entry with no `model_state`,
`DEPLOYING`, and `DEPLOYED` on one of two nodes. Every path through
`ensure_embedding_model` ends in `wait_until_loaded` before the model ID is
set. The step never deploys a model stored as `DEPLOYED`, so it can't race
ML Commons' redeploy. The timeout figures check out: 120 + 4 × 300 + 900 s
is 37 minutes, under the 45-minute `start_period`. The tests cover the
parsing well. The fake's default profile reply is lenient, so the order of
the wait in the flow isn't pinned by a test. The docs match the code and
the restart timelines, apart from small wording points and the system
explainer, which is outside the diff and still describes the old
behaviour. No `critical` or `major` findings.

### Cross-Cutting Themes

- **The order of the profile wait isn't pinned by a test** (flagged by:
  test coverage, correctness). By default the fake reports any model
  `DEPLOYED`, so moving `wait_until_loaded` before the deploy, or into
  single branches, would still pass the tests. Today there is one call
  site, after the branch, so the code is right.
- **`/health`'s cost and scope as the deployment grows** (flagged by:
  architecture, documentation). The profile call is cheap on one node. It
  needs the ML Commons profile permission in the planned `nevis_app` role,
  and it reads down for the whole restart window under a running api. That
  is right for readiness, but not for a liveness probe.

### Strengths

- ✅ Startup and `/health` share one definition of "model usable", and both
  read the live state rather than the stale stored record.
- ✅ The step only reads the profile for a model stored as `DEPLOYED`; it
  doesn't deploy, so it can't race ML Commons' automatic redeploy.
- ✅ `embedding_model_id` is set only after the wait. On timeout it stays
  `None`, so `/health` keeps reading down.
- ✅ The placement follows the existing pattern (`app/bootstrap/ollama.py`
  serves a startup step and the health service), with no new dependency
  direction or cycle.
- ✅ Every branch of `live_model_state` has a targeted test. The `no-state`
  shape found in the restart check went red first. The integration test
  checks the real shapes for a deployed model and an unknown ID.
- ✅ The validation records the restart timelines before and after. After
  the change, `/health` was never `200` while a search failed, both on
  `down`/`up` and on an OpenSearch restart under a running api.
- ✅ The 45-minute `start_period`, four waits and 37 minutes agree across
  `docker-compose.yml`, `docs/operations.md` and design 8.3. The README
  stays at 250 lines.

### General Findings

- 🔵 **Documentation** (minor): `meta/research/2026-12-08-system-explainer.md`
  (outside the diff) still describes the old behaviour: the 40-minute
  `start_period` and 32 minutes (1.4, lines 150–152), `DEPLOYED` meaning
  "use the model" with no fourth wait (lines 541–559), the post-restart
  window (8.2, lines 1510–1512), and the health check reading `DEPLOYED`
  (8.4, lines 1542–1543). Left for a follow-up (rule 7).
- 🔵 **Test Coverage** (suggestion): the ticket's "loaded on one of two
  nodes" case is tested for `/health` only, not the startup step. Both
  share `live_model_state`.
- 🔵 **Architecture** (suggestion): `app/bootstrap` now also serves
  runtime code (context, errors, helpers). This was already so before 0059.
  If more runtime code depends on it, consider a neutral package.

## Inline Comments

### `app/bootstrap/steps/embedding_model.py:125` — Redeploy steps appended to non-timeout errors
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

`poll_until` raises `StartupCheckError` both on timeout and straight away
on a non-transient `TransportError` (a 4xx such as 401 or 403). The
`except` wraps both and appends `redeploy_steps`, so an HTTP or
authorisation failure on the profile call is given the wrong fix.
Suggestion: append the steps only on timeout.

---

### `tests/fakes.py:174` — Fake profile reports any model ID as `DEPLOYED` by default
**Severity**: minor | **Confidence**: high | **Lens**: test coverage

With no `profile_script`, `get_profile_models` returns `DEPLOYED` for any
ID, including models stored `REGISTERED` or unknown. The real API returns
`{}`. The settle, register and deploy tests pass only because of this
default, which hides a misplaced wait (for example, before the deploy).
Suggestion: base the default on the stored record, `{}` unless it is
`DEPLOYED`.

---

### `tests/unit/steps/test_embedding_model.py:80` — Deploy-path test doesn't pin the wait after the deploy
**Severity**: minor | **Confidence**: medium | **Lens**: test coverage

`deployed == [FOUND_ID]` and `calls == 2` still hold if the wait ran
before `deploy_model`. Suggestion: record the call order, or use the
state-aware fake default above.

---

### `app/bootstrap/opensearch.py:21` — Not-ready reason formatting is unasserted
**Severity**: minor | **Confidence**: high | **Lens**: test coverage

Only "not loaded on any node" is asserted. The `", ".join(sorted(states))`
reason (for example `DEPLOYING`, or two nodes in different states) shows
in `/health` warnings and the startup logs, but no test checks it.
Suggestion: assert the reason for `DEPLOYING` and for a two-node mix.

---

### `app/bootstrap/opensearch.py:12` — One string is both the result and the log text
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

Callers compare `state != DEPLOYED` and log the same string. Suggestion:
a small typed result, or a helper that raises `NotReady(description)`,
would let both callers share the check as well as the lookup.

---

### `app/services/health.py:22` — `/health` asks every node on each probe
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

The profile API fans out to every node, where `get_model` was one read.
That is fine on one node, within `HEALTH_CHECK_TIMEOUT_SECONDS`. With
more nodes or api replicas, one slow node makes the check read down.
`/health` is a readiness check (about 40 s down while OpenSearch restarts
under the api, validation 4.2), so it shouldn't be used as a liveness
probe. Suggestion: note this in design 5.1 or 8.3.

---

### `meta/research/2026-12-01-search-api-architecture.md:1033` — Planned `nevis_app` role lacks the profile action
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

The app now needs `GET /_plugins/_ml/profile/models/<id>` at startup and on
every `/health`. Design 8.5's planned role grants only registering,
deploying and reading models and tasks. With the security plugin the
profile is a separate action (`cluster:admin/opensearch/ml/profile/nodes`).
The deployment half isn't built, so nothing breaks now. Suggestion: add
the action to the planned role when it is built.

---

### `docs/operations.md:82` — Stored record overstated; "they work" is ambiguous
**Severity**: minor | **Confidence**: high | **Lens**: documentation

"it still reads `DEPLOYED` while ML Commons redeploys the model" holds
only for the first few seconds (validation 1.3: about 8 s, then
`DEPLOYING`). Design 8.7 has this right. "they work" reads as the startup
check and `/health`, but means searches and uploads. Suggestion: "it can
still read `DEPLOYED` for the first seconds of the redeploy", and "so
once `make up` returns, searches and uploads work".

---

### `app/bootstrap/steps/embedding_model.py:111` — A terminal live state is polled until the timeout
**Severity**: suggestion | **Confidence**: medium | **Lens**: correctness

If the auto-redeploy fails (`DEPLOY_FAILED`), the step polls for the full
`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` before stopping. The final error
is still right. Suggestion: optionally fail straight away on a known
terminal state.

---

### `app/bootstrap/steps/embedding_model.py:65` — Settle path reaches the wait only through the fake's default
**Severity**: suggestion | **Confidence**: medium | **Lens**: test coverage

No test shows the profile wait after `wait_for_model` settles from
`DEPLOYING`, which is the post-restart case. Suggestion: script
`[{}, "DEPLOYING", "DEPLOYED"]` in the `DEPLOYING` settle test.

---

### `app/bootstrap/opensearch.py:9` — One `DEPLOYED` constant; the client-factory module holds ML Commons logic
**Severity**: suggestion | **Confidence**: medium | **Lens**: architecture

`embedding_model.py` still compares the stored state with the literal
`"DEPLOYED"` (lines 60, 180). The client module now also holds a domain
query. Suggestion: use the constant for both, or move ML Commons helpers
to their own module if more arrive.

---

### `docs/operations.md:86` — Restart under a running api no longer mentioned
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

The old text said to retry after the post-restart `503` window. Restarting
OpenSearch alone under a running api still gives `503` for about 40 s
(validation 4.2). Design 8.7 says so, but `docs/operations.md` doesn't.
Suggestion: one clause saying to retry after the redeploy.

---

### `meta/research/2026-12-01-search-api-architecture.md:2122` — "About 15–20 s" sits slightly high
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

The recorded redeploys took about 13–17 s after OpenSearch answered (1.3,
4.1, 4.2; 0032: about 17 s). This is within "about", and the running-api
outage is about 40 s, including OpenSearch's own boot.

## Per-Lens Results

### Correctness

**Summary**: Sound. Every profile shape and every path through the step
is handled. No race with the redeploy. The `start_period` arithmetic is
right. Two minor points: a terminal live state polls to the timeout, and
a 4xx gets the redeploy fix.

**Comments**: `embedding_model.py:111` (suggestion), `embedding_model.py:125` (minor).

**General Findings**: none.

### Test Coverage

**Summary**: Every branch of `live_model_state` and `wait_until_loaded`
is covered, at the right levels, and the red run is recorded. The weakness
is the fake's lenient default, which leaves the order of the wait
unpinned, and the reason strings are unasserted.

**Comments**: `tests/fakes.py:174` (minor),
`tests/unit/steps/test_embedding_model.py:80` (minor),
`app/bootstrap/opensearch.py:21` (minor), `embedding_model.py:65`
(suggestion).

**General Findings**: two-node case not tested for the startup step
(suggestion).

### Architecture

**Summary**: The placement follows the existing `ollama.py` pattern, with
no new dependency direction. A profile call per `/health` is acceptable
here. Minor: the string-typed result, the profile action missing from the
planned least-privilege role, and the fan-out as nodes grow.

**Comments**: `opensearch.py:12` (minor), `opensearch.py:9` (suggestion),
`health.py:22` (minor), design `:1033` (minor).

**General Findings**: `app/bootstrap` now also serves runtime code
(suggestion).

### Documentation

**Summary**: The README, `docs/operations.md` and the design match the
code and the restart timelines. The figures (45 minutes, four waits, 37
minutes) are consistent. Small wording points, plus the stale system
explainer outside the diff.

**Comments**: `docs/operations.md:82` (minor), `docs/operations.md:86`
(suggestion), design `:2122` (suggestion).

**General Findings**: the system explainer is stale (minor).

---
*Review generated by /review-pr*
