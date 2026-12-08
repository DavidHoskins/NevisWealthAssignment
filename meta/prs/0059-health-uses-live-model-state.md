---
date: "2026-12-08"
type: pr
ticket: "0059"
branch: ticket/0059-health-uses-live-model-state
---

# 0059: Health and Startup Use the Model's Live State

## Summary

After a restart on existing data, `/health` and the startup check no longer
read up while ML Commons is still redeploying the embedding model. Both now
read the model's live state from the ML Commons profile API
(`GET /_plugins/_ml/profile/models/<id>`) instead of its stored record,
which still says `DEPLOYED` from before the stop. So after `make down` and
`make up`, the api serves nothing until searches work.

## Changes

- **`live_model_state` (`app/bootstrap/opensearch.py`).**
  - What: one call to `ml.get_profile_models`. It returns `DEPLOYED` if any
    node reports the model `DEPLOYED`. Otherwise it returns the sorted node
    states, or `not loaded on any node`. Entries without a `model_state`
    (seen while OpenSearch recovers) are skipped. A `DEPLOYED` constant goes
    with it.
  - Why: the stored record reads `DEPLOYED` for about 8 s after a restart
    while the model isn't loaded. The profile never read `DEPLOYED` before
    `_predict` worked (validation 1.3).
  - Effect: one shared definition of "model usable" for startup and
    `/health`, next to the other OpenSearch helpers. It follows the pattern
    of `app/bootstrap/ollama.py`.
- **`/health` (`app/services/health.py`).**
  - What: `check_opensearch` uses `live_model_state` instead of
    `ml.get_model`. The reason for a down check is logged, for example
    `embedding model not loaded on any node`.
  - Effect: still one OpenSearch call beside cluster health, within
    `HEALTH_CHECK_TIMEOUT_SECONDS`. An unknown ID gives `{}`, which reads
    as down.
- **Startup step 3 (`app/bootstrap/steps/embedding_model.py`).**
  - What: once the stored record says `DEPLOYED`, on every path (found so,
    after a settle, or after its own deploy), `wait_until_loaded` polls the
    profile within `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`. On timeout,
    startup stops with the redeploy steps. The model ID is set only after
    the wait.
  - Why: the step must not log "is deployed" before the model can embed.
    It doesn't deploy a model stored as `DEPLOYED`, so it doesn't race ML
    Commons' automatic redeploy.
  - Effect: a fourth wait on a first start. The worst case of the default
    timeouts goes from 32 to 37 minutes.
- **`docker-compose.yml`.** The api's `start_period` goes from 40 to 45
  minutes, to keep the margin over the new worst case.
- **Docs.**
  - `docs/operations.md`: Health, the `start_period` paragraph and startup
    step 3.
  - The README restart line: `make up` now waits for the redeploy (still
    250 lines).
  - Design: startup table row 3, the 5.1 `/health` bullet, 8.3 (45 minutes,
    four waits, 37 minutes; the HTTPS clause marked planned) and the 8.7
    restart-window note.
- **Tests and fakes.**
  - `FakeMLCommons.get_profile_models` with a `profile_script`, the
    `profile()` helper, and the monkeypatch in `tests/conftest.py`.
  - New unit, component and integration tests (below).

## Tests and validation

Recorded in `meta/validations/2026-12-08-0059-health-uses-live-model-state.md`.

- **Hand check (1).** The profile API on 3.10.1 read `{}`, then
  `DEPLOYING`, then `DEPLOYED` across a restart. For about 8 s the stored
  record read `DEPLOYED` while `_predict` failed. An unknown ID gives
  `200 {}`.
- **Red (2).**
  - `make test-unit`: 10 failed. These were the three startup tests
    (waits until loaded without deploying, stops startup when it never
    loads, checks after its own deploy) and the health cases (not loaded,
    deploying, deploy failed, another model, profile error, logged as not
    loaded, hung profile).
  - `make test-component`: 1 failed (`/health` `503` while no node has the
    model).
  - During the restart check, the `no-state` shape went red before its
    fix.
- **Green (3, 5).**
  - `make check`: 1276 passed, 100% coverage.
  - `make test-integration`: 82 passed. This includes
    `test_the_live_state_reads_the_nodes` against real OpenSearch.
- **Restart timeline before** (0057 validation, old code):
  - 21:26:14.000: OpenSearch green.
  - 21:26:14.148: "Embedding model … is deployed".
  - 21:26:14.189: startup check passed; the api serves.
  - 21:26:18: a search fails (`400 illegal_argument_exception`, answered
    `503`).
  - 21:26:23: `/health` reads `NotReady: embedding model DEPLOYING`.
  - In all, searches and uploads failed for about 30 s after `make up`
    returned healthy.
- **Restart timeline after** (4.1, `down`, then `up` on existing data):
  - 21:59:38: `up -d` returns.
  - 21:59:39–44: profile `{}`.
  - 21:59:45–50: profile `DEPLOYING`.
  - 21:59:51: profile `DEPLOYED`.
  - Over that time the startup step logs "not loaded on any node", then
    `DEPLOYING`, retrying. At 21:59:52 it logs "is deployed" and the check
    passes.
  - The first answers, at 21:59:53, are `/health` `200` and search `200`.
  - Ticks with `/health` `200` while search failed: 0.
- **OpenSearch restart under a running api** (4.2):
  - `/health` and searches were `503` from 22:00:02 to 22:00:41, and both
    turned `200` at 22:00:42.
  - Ticks with `/health` `200` while search failed: 0.
- **README length:** `wc -l README.md` gives 250.
- **At close:** `make check` passed (see the report for this close-out).

## Review

One round (lean mode), with correctness, test coverage, architecture and
documentation lenses. Verdict COMMENT, with no `critical` or `major`
findings (`meta/reviews/prs/0059-health-uses-live-model-state-review-1.md`).
Nothing was fixed. These comments are left, since none is a blocker:

- **Minor:**
  - A 4xx on the profile call gets the redeploy steps appended
    (`embedding_model.py:125`).
  - The fake's profile reports any ID `DEPLOYED` by default. As a result,
    the tests don't pin the wait after the deploy, and the not-ready reason
    formatting is unasserted.
  - `live_model_state` returns one string that is both the result and the
    log text.
  - `/health` fans the profile call out to every node, and it is a
    readiness check, not a liveness check.
  - The planned `nevis_app` role (design 8.5, not built) lacks the profile
    action.
  - `docs/operations.md` Health overstates how long the stored record reads
    `DEPLOYED`, and its "they work" is ambiguous.
  - `meta/research/2026-12-08-system-explainer.md`, outside the diff, still
    describes the old behaviour: 40 minutes and 32 minutes, three waits,
    and the post-restart window. It needs a follow-up under rule 7.
- **Suggestions:**
  - Fail straight away on a terminal live state.
  - Add a startup test for the settle path and for two nodes.
  - Use one `DEPLOYED` constant for the stored-state checks too.
  - Add the restart-under-a-running-api retry note to
    `docs/operations.md`.
  - "About 15–20 s" in design 8.7 sits slightly above the measured
    13–17 s.

## Commits on the branch

- `3e9cb37` Add ticket 0059 and its plan
- `b4d025b` Health and startup use the model's live state on the nodes (ticket 0059)
- `1ff00ce` Merge master (0058 complete) into ticket 0059
- `c42557b` Update design health and restart-window text for ticket 0059
- Uncommitted, for the orchestrator: the review, this PR doc, and the
  ticket, plan and epic status changes.
