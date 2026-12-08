---
date: "2026-12-08"
type: plan
ticket: "0059"
status: complete
---

# 0059: Health and Startup Use the Model's Live State (lean plan)

Read the model's live state from the ML Commons profile API in `/health`
and in the startup step. Tests first for the code; the restart behaviour
is checked by hand on the `nevis-test` project.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Hand check | On `nevis-test` with the api: the profile API's response with the model deployed, and polled each second after a stop and start on existing data | Commands and output in the validation record |
| 2. Tests first | Unit: health is down when the profile is empty, `DEPLOYING`, lists another model, or errors; up when one of two nodes reports `DEPLOYED`; the reason is logged. Startup step: a model stored `DEPLOYED` waits until a node reports it `DEPLOYED` without deploying; it stops startup with the redeploy steps when it never loads. Component: `/health` is `503` while the stored record says `DEPLOYED` and no node has it. Integration: the live state of the deployed model reads `DEPLOYED`, of an unknown ID not loaded | Run red through `make`, output recorded |
| 3. Code | `live_model_state` in `app/bootstrap/opensearch.py` (one call to `ml.get_profile_models`); used by `check_opensearch` and by a `poll_until` in `ensure_embedding_model` before the model ID is set | `make check`, `make test-integration` |
| 4. Restart check | `nevis-test` with the api: add a client and a document, `down`, `up`, then `/health` and a search each second until both answer `200` | Timeline in the validation record |
| 5. Docs | `docs/operations.md` Health and startup step 3; README restart line; `wc -l README.md` ≤ 250 | Read-through, `wc -l` output |

## Not done

- No `_predict` fallback: the profile API answered reliably in the hand check.
- No change to the design doc or ADRs (0058).
- No deploy of a model stored as `DEPLOYED`: ML Commons' auto-redeploy
  does it.

## Decisions

- Up means at least one node reports `DEPLOYED`: the stack has one node,
  and one serving node answers searches.
- The startup step checks the live state after its own deploy too, so the
  step means the same thing on every path.
- The new wait is a fourth wait of `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`
  on a first start, so the worst case of the default timeouts grows from
  32 to 37 minutes; the api's `start_period` goes from 40 to 45 minutes to
  keep the margin `docs/operations.md` describes.
- The restart check runs the api in `nevis-test` with a scratch compose
  override (own image tag, no published port), so the dev stack is
  untouched.
