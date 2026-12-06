---
date: "2026-12-06T14:00:00+00:00"
type: plan
skill: create-plan
ticket: "0009"
status: complete
---

# 0009: First Make Up Checks Implementation Plan

## Overview

Answer design open questions 4 and 6 on the running dev stack:

- Are `huggingface/sentence-transformers/all-MiniLM-L6-v2` (ML Commons) and
  `qwen2.5:1.5b` (Ollama) available under those names?
- Does OpenSearch need `vm.max_map_count` raised on WSL2?

Record the proof in `meta/notes/`, then update the design and the README.
This is a spike: no app code and no tests (ticket drafting notes; rule 3
applies to code).

## Current State Analysis

Checked in WSL Ubuntu on 2026-12-06, while planning:

- `/proc/sys/vm/max_map_count` is `1048576` (kernel
  `6.6.87.2-microsoft-standard-WSL2`). The value comes from Ubuntu's
  `/etc/sysctl.d/10-map-count.conf`, not from WSL. OpenSearch's minimum is
  262144.
- The dev stack (`nevis`) is up. `opensearch` (3.10.1) and `ollama`
  (0.40.19) are healthy, and the OpenSearch logs have no `max_map_count` or
  bootstrap-check lines.
- ML Commons has no models. Ollama lists `{"models":[]}`.
- OpenSearch's public pretrained list
  (`https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json`)
  has `huggingface/sentence-transformers/all-MiniLM-L6-v2` with versions
  `1.0.1` and `1.0.2`, formats `torch_script` and `onnx`, and 384
  dimensions.
- `.env.example` has only `API_KEYS`. Variables are added to it when the app
  starts reading them.

### Key Discoveries:

- **Question 3 is already answered with no host change.** OpenSearch has
  been healthy for many runs (tickets 0007 and 0008), and the value is 4×
  the minimum. The plan for 0007 already noted this
  (`meta/plans/2026-12-01-0007-full-stack-in-docker-compose.md:80`).
- **Registering a pretrained model needs a version and a format** as well
  as the name. Design 6.7 has only `EMBEDDING_MODEL_NAME`
  (`meta/research/2026-12-01-search-api-architecture.md:981`).
- **A single node needs `plugins.ml_commons.only_run_on_ml_node=false`**
  before ML tasks run on it (design 1.2, step 2).
- Docs to update: design 1.1 (line 127, "No host changes are expected"),
  6.7 (line 981), 8.1 (lines 1161–1163, "Also to check at build time") and
  the open questions table (lines 1399 and 1401).

## Desired End State

- `meta/notes/2026-12-06-0009-first-make-up-checks.md` answers the three
  research questions, each with the commands and their output.
- The design marks open questions 4 and 6 resolved and has
  `EMBEDDING_MODEL_VERSION` (`1.0.2`) in 6.7.
- The README says OpenSearch needs `vm.max_map_count` ≥ 262144 and how to
  check it.
- **Left in the dev stack (decided with the user):** the cluster setting,
  MiniLM registered and deployed, and `qwen2.5:1.5b` in the
  `nevis_ollama-models` volume. The startup check (a later ticket) finds them
  and reuses them.

## What We're NOT Doing

- No app code, no startup check, no tests.
- No host change (none needed).
- No `EMBEDDING_MODEL_VERSION` in `.env.example`: it's added when the app
  reads it.
- No change to the native memory threshold unless the deploy fails without
  it. If it does, the error and the setting go in the notes.
- No cleanup of what the checks create (decided with the user).
- No ONNX comparison: `TORCH_SCRIPT` is the format used in ML Commons'
  pretrained-model documentation.

## Implementation Approach

The agent runs every command in WSL Ubuntu from `/mnt/f/Nevis - Backend Home
Assignment`, through a script file (`wsl -d Ubuntu -- bash <script>`),
against the dev stack's localhost ports. Outputs are trimmed with
`grep`/`python3 -c` where they're long, and the filter appears in the
command.

**Plan commit** (on `ticket/0009-first-make-up-checks`, before any work):
this plan only.

## Phase 1: Run the Checks and Write the Notes

### Overview

Run the three checks and record each answer with its proof.

### Commands

`OS=http://127.0.0.1:9200`. `wait_task <id>` polls
`GET $OS/_plugins/_ml/tasks/<id>` every 5 s until `state` is `COMPLETED`
or `FAILED`, for at most 300 s (`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`).

**Question 3: `vm.max_map_count`**

```bash
cat /proc/sys/vm/max_map_count
grep -rs max_map_count /etc/sysctl.conf /etc/sysctl.d /usr/lib/sysctl.d
docker compose exec opensearch cat /proc/sys/vm/max_map_count
docker compose ps opensearch
docker compose logs opensearch | grep -icE 'max_map_count|bootstrap check'
```

**Question 1: MiniLM**

```bash
curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json \
  | python3 -c '<print the all-MiniLM-L6-v2 entry>'
curl -s -XPUT $OS/_cluster/settings -H 'Content-Type: application/json' \
  -d '{"persistent":{"plugins.ml_commons.only_run_on_ml_node":false}}'
curl -s -XPOST $OS/_plugins/_ml/models/_register -H 'Content-Type: application/json' \
  -d '{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2","version":"1.0.2","model_format":"TORCH_SCRIPT"}'
wait_task <register task id>
curl -s -XPOST $OS/_plugins/_ml/models/<model id>/_deploy
wait_task <deploy task id>
curl -s $OS/_plugins/_ml/models/<model id> | python3 -c '<print name, model_version, model_state, embedding_dimension>'
curl -s -XPOST $OS/_plugins/_ml/_predict/text_embedding/<model id> -H 'Content-Type: application/json' \
  -d '{"text_docs":["proof of address"],"return_number":true,"target_response":["sentence_embedding"]}' \
  | python3 -c '<print the shape>'
```

**Question 2: qwen2.5:1.5b**

```bash
docker compose exec ollama ollama --version
docker compose exec ollama ollama pull qwen2.5:1.5b
docker compose exec ollama ollama list
```

### Notes file

**File**: `meta/notes/2026-12-06-0009-first-make-up-checks.md` (new). Front
matter (`date`, `type: note`, `ticket: "0009"`), then one section per
question: the answer in a sentence or two, then the commands and their
output (`(exit N)` after each, as in `meta/validations/`). A short summary
at the top lists the three answers.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] `max_map_count` is ≥ 262144 on the host and in the container, its
      source is shown, `opensearch` is healthy, and the log count is `0`.
- [x] MiniLM `1.0.2` is in the list, the register and deploy tasks reach
      `COMPLETED`, the model is `DEPLOYED`, and `_predict` returns shape
      `[384]`.
- [x] `ollama pull` ends with `success`, and `ollama list` shows
      `qwen2.5:1.5b`.

#### Manual Verification:

- [x] The user reads the notes and agrees with the answers.
- [x] The agent commits after the user's OK.

**If a check fails** (a name not found, a task `FAILED`, the deploy needing
the memory threshold), the agent stops, records the error in the notes and
raises it with the user before changing anything else.

---

## Phase 2: Documents

### Overview

Bring the design and the README in line with the answers, then close the
ticket.

### Changes Required:

#### 1. Design

**File**: `meta/research/2026-12-01-search-api-architecture.md`

- **1.1:** replace "No host changes are expected. If one turns out to be
  needed (for example `vm.max_map_count` for OpenSearch on WSL2), it's
  raised with the user before going ahead." with: no host changes are
  needed. WSL Ubuntu already has `vm.max_map_count=1048576` (from Ubuntu's
  `/etc/sysctl.d/10-map-count.conf`), above OpenSearch's 262144 (checked in
  0009). Any future host change is raised with the user first.
- **6.7:** a row after `EMBEDDING_MODEL_NAME`:

  ```markdown
  | `EMBEDDING_MODEL_VERSION` | `1.0.2` | Version in the pretrained list (registered as `TORCH_SCRIPT`) |
  ```

- **8.1:** replace "Also to check at build time: …" with: checked on the
  first `make up` (0009): MiniLM `1.0.2` registers and deploys in 3.10.1,
  and Ollama 0.40.19 pulls `qwen2.5:1.5b`. Notes in
  `meta/notes/2026-12-06-0009-first-make-up-checks.md`.
- **Open questions 4 and 6:** "Resolve by" becomes **Resolved (0009)** with
  the one-line answer, in the style of 1.6.

#### 2. README

**File**: `README.md`, after "The stack needs about 6 GB of Docker memory.":

```markdown
OpenSearch needs the host's `vm.max_map_count` to be at least 262144.
Ubuntu (including WSL Ubuntu) sets 1048576; check it with
`cat /proc/sys/vm/max_map_count`.
```

#### 3. Ticket and plan

`meta/tickets/0009-first-make-up-checks.md`: `status: done`, acceptance
criteria ticked. This plan: `status: complete`.

### Success Criteria:

#### Automated Verification:

- [x] `grep -n 'EMBEDDING_MODEL_VERSION' meta/research/2026-12-01-search-api-architecture.md`
      finds the 6.7 row.
- [x] `git status --porcelain` shows only the design, the README, the notes,
      the ticket and this plan.

#### Manual Verification:

- [x] The user reads the design and README changes and agrees with them.
- [x] A fresh agent runs the `simplify` skill on the change (rule 4).
- [x] The agent commits after the user's OK.

---

## Testing Strategy

No tests: a spike with no code. The proof is the recorded command output.
Each answer has a positive check: the model is `DEPLOYED` and gives a
384-dim vector, the pull ends with `success`, and OpenSearch is healthy with
the value above the minimum.

## Performance Considerations

- The `qwen2.5:1.5b` pull is about 1 GB and MiniLM about 90 MB, both kept in
  the dev volumes.
- Deploying MiniLM uses some of OpenSearch's memory on the dev stack. It
  fits the 6 GB budget (design 1.5).

## Migration Notes

None. What's left in the dev stack is what the startup check would create
itself. `make clean` removes all of it.

## References

- Ticket: `meta/tickets/0009-first-make-up-checks.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.1,
  1.2, 6.7, 8.1, open questions 4 and 6)
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`
- Previous plan: `meta/plans/2026-12-01-0007-full-stack-in-docker-compose.md`
