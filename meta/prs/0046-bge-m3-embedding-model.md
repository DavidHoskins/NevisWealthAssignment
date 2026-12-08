---
date: "2026-12-08T23:45:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0046"
pr_title: "bge-m3 Embedding Model through Ollama"
status: complete
---

# 0046: bge-m3 Embedding Model through Ollama

Branch `ticket/0046-bge-m3-embedding-model`, from 0045's implementation
(`9143232`), with completed 0045 merged in from `master`. Built in worktree
`F:/Nevis-lanes/lane-b` (lane B). Closed in lean `/orchestrate` mode.

## Summary

The embedding model can now be chosen with `EMBEDDING_MODEL`:

- `minilm` (default) is today's pretrained MiniLM in ML Commons, unchanged.
- `bge-m3` is served by Ollama and called from OpenSearch through an ML
  Commons remote model whose connector posts to Ollama's
  `/v1/embeddings`, using ML Commons' built-in OpenAI pre- and
  post-process functions.

Each model has its own `documents` index and pipelines. The `documents`
alias moves between them on restart, so switching needs no reindex.
Documents saved under one model aren't searched by the other. The bge-m3
threshold `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3` (0.375) is the probe's
midpoint and is not calibrated yet; 0047 calibrates it and picks the
default model.

## Changes

- **Model profiles** (`app/bootstrap/embedding.py`, `app/config.py`):
  - What: `EmbeddingProfile` holds the dimension, the index and pipeline
    suffix, and whether the model is remote:
    - MiniLM: 384, no suffix, local;
    - bge-m3: 1024, `-bge-m3`, remote.

    New settings:
    - `EMBEDDING_MODEL` (`minilm` | `bge-m3`);
    - `EMBEDDING_OLLAMA_MODEL` (`bge-m3`);
    - `EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS` (900);
    - `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3` (0.375).

    `Settings.document_min_similarity` gives the active model's threshold.
  - Why: one place for the per-model values, applied in code, so the
    resource JSON files are left untouched.
  - Effect: `app/services/search.py` reads `document_min_similarity`. With
    MiniLM it is still `SEARCH_DOCUMENT_MIN_SIMILARITY`.
- **Per-model index and pipelines** (`app/bootstrap/indices.py`,
  `pipelines.py`, `steps/indices.py`, `steps/pipelines.py`):
  - What:
    - `mappings_for(profile)` gives the `documents` mapping the profile's
      index name (`documents-bge-m3-v2`), its vector dimension and its
      default pipelines;
    - `Pipeline.for_profile` gives `documents-ingest-bge-m3` and
      `documents-hybrid-bge-m3`;
    - when the alias points at the other model's index of the same schema
      version, startup creates this model's index if it's missing and
      moves the alias in one `_aliases` request, logging both names. Any
      other alias state still fails as before.
  - Why: switching is a restart, the repositories keep using the alias
    `documents`, and nothing in `app/repositories/` changes.
  - Effect: with MiniLM the names and definitions are exactly as before
    (`documents-v2`, `documents-ingest`, `documents-hybrid`, 384).
- **Cluster settings** (`app/bootstrap/steps/cluster.py`), bge-m3 only:
  - What:
    - `plugins.ml_commons.trusted_connector_endpoints_regex` is read with
      `include_defaults` from the effective scope, and
      `^<escaped OLLAMA_URL>/v1/embeddings$` is appended, keeping every
      entry;
    - `plugins.ml_commons.connector.private_ip_enabled` is set to `true`
      when missing, and a `false` set by someone else stops startup.
  - Why: phase 1 showed that ML Commons refuses the connector without the
    pattern and refuses the call to `ollama` without private IPs.
  - Effect: with MiniLM neither setting is read or written.
- **Ollama pull** (`app/bootstrap/steps/summary_model.py`,
  `remote_embedding_model.py`, `steps/__init__.py`):
  - What: the summary model's pull is now the generic
    `ensure_ollama_model(model, role, setting, within)`. A new step,
    `ensure_embedding_ollama_model`, placed before the embedding-model
    step, pulls `EMBEDDING_OLLAMA_MODEL` with bge-m3 and does nothing with
    MiniLM.
  - Why: the same pull rules as the summary model (design 1.2 row 7).
  - Effect: the summary model's messages now name their role and setting,
    which they already did in substance.
- **Remote model and `_predict`** (`app/bootstrap/steps/embedding_model.py`,
  `remote_embedding_model.py`, `app/bootstrap/ollama.py`):
  - What:
    - with bge-m3, `ensure_embedding_model` looks up
      `ollama/<EMBEDDING_OLLAMA_MODEL>` by exact name, or registers it
      with an inline connector;
    - it uses MiniLM's state rules (settling states waited on, the
      deployable states deployed, anything else fails with removal steps);
    - a found model that isn't `REMOTE`, or whose connector differs (URL,
      method, body, pre-/post-process, parameters), stops startup with the
      steps to remove it;
    - after deploy, one `_predict` call must return exactly one vector
      with the profile's dimension.
  - Why: this proves the network, both settings, the connector and the
    dimension at startup rather than at the first upload (ADR-0008).
  - Effect: with bge-m3, startup, uploads and searches depend on Ollama
    (503 when it's down).
- **Compose** (`docker-compose.yml`): a new `embed` network holds only
  `opensearch` and `ollama`. `search` and `llm` are unchanged.
- **Docs:**
  - New ADR-0010, plus a "Later changes" line in ADR-0004.
  - Design 1.1, 1.2, 1.5, 2.2, 4.4, 6.7, 8.2 and Future Work.
  - README Configuration, Running the stack, Startup check, Known
    limitations and Future work.
  - `.env.example`.

## Tests and validation

Recorded in `meta/validations/2026-12-08-0046-bge-m3-embedding-model.md`.

- **Network**: before the `embed` network, `opensearch` →
  `http://ollama:11434/api/version` failed (`Could not resolve host`);
  after it, it answered `{"version":"0.40.19"}`.
- **Phase 1 probe** on the dev stack. Three connectors were tried:
  - `/api/embed` with a custom Painless post-process;
  - `/api/embed` with `response_filter`;
  - `/v1/embeddings` with the built-in OpenAI functions.

  All three gave 1024 dimensions, the probe's cosine 0.3863, and an
  ingest and `neural` search that found the bill. The built-in one was
  kept because it needs no custom code. Scratch resources were removed and
  the dev stack left as found.
- **Tests first**: the red run had 4 collection errors (modules missing).
- New unit tests: `tests/unit/test_embedding_profiles.py`,
  `tests/unit/steps/test_embedding_cluster_settings.py`,
  `tests/unit/steps/test_remote_embedding_model.py`, plus
  `tests/unit/steps/test_order.py` and `tests/unit/test_config.py`.
- New integration tests in `tests/integration/test_bge_m3.py`:
  - a clean bge-m3 start creates everything and a second start reuses it;
  - a saved document has 1024-dimension vectors and is found;
  - minilm → bge-m3 → minilm moves the alias each way and keeps each
    index's document.
- **Final runs**: `make check` passed (1291 tests, 100% coverage, ruff
  and mypy clean), and so did `make test-integration` (84 tests, 180 s).
  `make check` passed again after the review's doc fix.
- **Not run**: `make up` on the dev stack. It still holds `documents-v1`
  from before 0045, so it stops at startup until `make clean`, whatever
  this ticket does. The MiniLM default path is pinned by unit tests:
  - `mappings_for(MINILM)` equals `MAPPINGS`;
  - the plain pipeline ids are unchanged;
  - MiniLM neither reads nor writes the new settings and pulls nothing;
  - every existing test passes unchanged.
- **Failure checks**: a `_predict` call that fails or returns the wrong
  dimension is covered by unit tests only.

## Review

One lean round (`meta/reviews/prs/0046-bge-m3-embedding-model-review-1.md`),
seven lenses, verdict COMMENT, with no critical or major findings. The
reviewers confirmed that:

- the default MiniLM path is unchanged;
- the trusted-endpoint regex is escaped and anchored (it admits exactly
  `OLLAMA_URL/v1/embeddings`);
- the settings merge keeps every entry from the effective scope;
- the alias move is atomic and safe to retry.

**Fixed:** one factual documentation error. Design 1.5 and ADR-0010 said
MiniLM "stays deployed" when bge-m3 is on, which is true only if an
earlier start deployed it. `make check` passed again.

**Left as comments.** Lean mode fixes only blockers (bugs that break an
endpoint or leak data), and none of these do.

Minor findings:

- Two starts switching models at the same time: the second one's alias
  remove fails, and a restart recovers. `"must_exist": false` would fix it.
- A user and password in `OLLAMA_URL` would end up in plain text in logs
  and cluster state. Ollama has no authentication, so none is expected.
- Existing trusted-endpoint entries are kept without being checked before
  private IPs are enabled. The ticket says to keep them, and the security
  plugin is off anyway.
- The `bge-m3` index suffix is fixed while `EMBEDDING_OLLAMA_MODEL` can
  change (see Upgrade notes).
- The shared Ollama pull helper lives in `summary_model.py`.
- The trusted-endpoint pattern builds the URL separately from
  `embeddings_url`.
- Test gaps:
  - which scope wins when both transient and persistent are set;
  - a different method, a non-predict action and several actions in the
    connector comparison;
  - the remote model's settling and failed-task paths;
  - real default entries kept, at integration level;
  - `_predict` failure at integration level.
- Containers recreated on the first `make up`, and rollback to an older
  build (both in Upgrade notes).
- No recorded run on a stack made by the current master.

Suggestions:

- ADR-0010 doesn't say that the loosened settings and the `embed` network
  stay in place on MiniLM.
- The connector comparison ignores `headers`, `client_config` and
  `protocol`.
- The local/remote split is an `if` in four places.
- The threshold is chosen by the `"bge-m3"` string rather than the
  profile.
- `IndexMapping` has profile and no-profile modes and a `with_alias` flag.
- The copied default trusted-endpoint list stays fixed at this version.
- The profile lives under `app/bootstrap` but now drives search.
- The design 6.1 layout has no entry for `embedding.py`.

## Upgrade notes

- The first `make up` after this change recreates the `opensearch` and
  `ollama` containers, because of the new `embed` network, even with
  MiniLM. Volumes are kept, and MiniLM is redeployed.
- Before running an older build after using bge-m3, start this build once
  with `EMBEDDING_MODEL=minilm`. That moves the alias back to
  `documents-v2`; an older build can't, and stops at startup.
- Changing `EMBEDDING_OLLAMA_MODEL` registers a new remote model, while
  the index keeps the `-bge-m3` name. Run `make clean` rather than
  deleting the pipelines, or `documents-bge-m3-v2` will hold vectors from
  two models.
- The dev stack needs `make clean` anyway, because of 0045 (mapping and
  ingest pipeline version 2).

## Commits on the branch

| Commit | Message |
|---|---|
| `c9bfeb7` | Merge master (ticket 0045 complete) into ticket 0046 |
| `112cd52` | Add tickets 0046-0048 and the plan for 0046 |
| `2664bbf` | Add selectable bge-m3 embedding model through Ollama (ticket 0046) |
| `33aa9a9` | Add review of ticket 0046 and fix a factual doc error |

The closing commit adds this document and closes the ticket and the plan.
