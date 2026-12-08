# Operations

## Developer workflow

Everything runs in Docker through `make`, on Linux (on Windows, inside WSL
Ubuntu). The host needs only Docker with Compose 2.24.4 or later
and GNU make.

| Target | What it does |
|---|---|
| `make` / `make help` | List the targets |
| `make build` | Build the `dev` and `runtime` images |
| `make env` | Create `.env` with a random API key (never overwrites) |
| `make up` | Create `.env` if it is missing (as `make env`), build the `api` image and start the stack, waiting until OpenSearch, Ollama and the api are healthy; the api is healthy once its startup check has passed and both dependencies are up (see [Health](#health) and [Startup check](#startup-check)) |
| `make down` | Stop the stack, keeping data |
| `make clean` | Stop the stack and delete all data and models |
| `make seed` | Add the example clients and documents in `data/seed.json` to the running stack; a second run stops with `409` until `make clean` |
| `make logs` | Follow the service logs |
| `make ps` | Show service status |
| `make shell` | Shell in the `tools` container |
| `make lint` | `ruff check` and `ruff format --check` |
| `make format` | `ruff format` |
| `make typecheck` | `mypy` in strict mode |
| `make test-unit` | Unit tests |
| `make test-component` | Component tests |
| `make test-integration` | Integration tests against a separate stack (`nevis-test`), removed afterwards; the dev stack and its data aren't touched. Ollama's models are kept in the volume `nevis-test-ollama-models`, so the summary model (about 1 GB) is downloaded on the first run only |
| `make check` | Lint, type check, unit and component tests, 90% coverage minimum |
| `make lock` | Regenerate `uv.lock` after changing `pyproject.toml` |
| `make eval`, `make eval-report` | Search-quality evaluation (see [Evaluation](evaluation.md)) |

`make test-integration` removes its stack even when tests fail. If you stop
it with Ctrl-C, the `nevis-test` containers stay until the next run, which
reuses and then removes them.

The volume `nevis-test-ollama-models` isn't removed by the test teardown
or by `make clean`. It also keeps the 46 MB test model `all-minilm:22m` and
its copy `nevis-test-pull-cache`. Remove it with `docker volume rm
nevis-test-ollama-models`; the next run creates it and downloads the
models again.

Run `make build` after changing dependencies: the other targets use the
existing `dev` image.

## Running the stack

The stack is three services:

| Service | Address | Role |
|---|---|---|
| `api` | http://127.0.0.1:8000 (docs at `/docs`) | The search API |
| `opensearch` | http://127.0.0.1:9200 | Data store and search engine |
| `ollama` | Not published; only the api reaches it | Local LLM for document summaries |

    make up     # creates .env with a random API key if missing, builds the api image,
                # starts the stack, waits for opensearch, ollama and the api
    make ps     # status
    make logs   # follow the logs
    make down   # stop; data is kept
    make clean  # stop and delete all data and models

`make env` creates `.env` without starting the stack; neither it nor
`make up` overwrites an existing `.env`.
`make up` recreates the api container, so code changes take effect.
The first `make up` downloads about 4.5 GB of images (about 7 GB on disk).
The stack needs about 6 GB of Docker memory.

OpenSearch needs the host's `vm.max_map_count` to be at least 262144.
Ubuntu (including WSL Ubuntu) sets 1048576; check it with
`cat /proc/sys/vm/max_map_count`.

> **For local use only.** OpenSearch runs with its security plugin
> disabled: no TLS and no users, so anything that can reach port 9200 has
> full admin access. All ports are bound to `127.0.0.1`, so they can't be
> reached from other machines. Don't expose this setup.

## Health

OpenSearch is up when the cluster is `yellow` or `green` and a node reports
the embedding model `DEPLOYED` in the ML Commons profile API
(`GET /_plugins/_ml/profile/models/<id>`); Ollama when it lists
`SUMMARY_MODEL`. When either is down, `/health` returns `503` with the
detail `A dependency is down`. The model's stored record isn't used: after a
restart on existing data (`make down`, then `make up`) it still reads
`DEPLOYED` while ML Commons redeploys the model, and searches and uploads,
which need the model, would fail. The startup check and `/health` wait for
the redeploy instead, so once `make up` returns, they work.

`GET /health` checks both dependencies at the same time, each within
`HEALTH_CHECK_TIMEOUT_SECONDS` (default 5; keep it under the compose
check's 30 s timeout). Anything but up, an error, a timeout or another
state, is down. Each OpenSearch request is also bounded by
`OPENSEARCH_REQUEST_TIMEOUT_SECONDS`; `HEALTH_CHECK_TIMEOUT_SECONDS`, the
shorter at the defaults, bounds the whole check. An error from OpenSearch
is down at once; it isn't retried. The response body shows only up or
down, never hosts, versions or errors; the reason is in the
[logs](#logs).

The api's compose health check calls `/health` every 5 s, so `make ps`
shows the api `healthy` once its startup check has passed and both
dependencies are up. A `200` from `/health` logs its `Request handled` line
at `DEBUG`, so `make logs` shows only the failing checks. The check allows
the api 45 minutes to start (`start_period`): the worst case of the
default timeouts, 37 minutes (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`, four
waits of `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` and
`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`), plus margin for the requests
between the waits (each bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`)
and the api's own start. Whoever raises those raises `start_period` in
`docker-compose.yml` too. A normal first start takes a few minutes, and the
api is healthy at the first passing check.

## Startup check

Before it serves, the api checks the services it depends on, in order:

1. It waits up to `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` for OpenSearch to
   report `yellow` or `green`, logging each attempt, and stops if it
   doesn't. Only connection errors and HTTP 5xx are retried; any other HTTP
   error stops it at once. Each attempt is one request, bounded by
   `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (default 15). The OpenSearch client
   never retries on its own, so the failed attempts logged are all the
   failed attempts made.
2. It sets the cluster setting `plugins.ml_commons.only_run_on_ml_node`
   to `false`, and `action.auto_create_index` to
   `-client-emails*,-clients*,-documents*,+*`, if either is missing. The second
   setting means a write to one of the api's alias or index names that
   doesn't exist fails, instead of quietly creating an index in its
   place. Every other name, such as plugin indices, can still be created
   on first write. The list is built from the mapping files. If the
   cluster holds an older list in the same form (only `-<name>*` entries,
   then `+*`) in which every name it denies still has a mapping, for
   example after a mapping file was added, it's rewritten to the new list
   and the log shows both. If it denies a name this build has no mapping
   for, for example after switching to an older build, the api stops, and
   the error says what to do. Any other value of either setting stops the
   api, and the error says what to set.
3. It finds the embedding model by `EMBEDDING_MODEL_NAME`, and registers
   and deploys it if needed (about 40 s and a 90 MB download on first
   start; `make logs` shows each task). It confirms the model is the
   configured version by `EMBEDDING_MODEL_CONTENT_HASH`. It stops on a
   failed task, a timeout (`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` for
   each register or deploy task, for each wait for the model to settle,
   including after its own deploy task, and for the wait below, so a first
   start can take several multiples of it), a model in another state (such
   as `DEPLOY_FAILED`), a wrong hash or format, or two models with the name.
   The errors for two models and for another state give the fix; a failed
   task or a timeout reports what failed. Last, it waits until a node
   reports the model `DEPLOYED` in the profile API (see [Health](#health)).
   After an OpenSearch restart, ML Commons redeploys the model by itself;
   the api waits for that rather than deploying it again, and stops with
   the redeploy steps if it doesn't happen in time.
4. It creates the ingest pipeline `documents-ingest` (chunks of 150
   words with 20% overlap, each embedded) if it's missing, with the
   embedding model's ID filled in.
5. It creates the search pipeline `documents-hybrid` (sets the model for
   `neural` queries, then combines lexical and semantic scores 0.3 /
   0.7) the same way.

Both are versioned files in `app/bootstrap/resources/pipelines/`. A
pipeline that exists is checked, not rewritten. If its version or its
model ID differs, the api stops, and the error gives the `DELETE` that
lets the next start recreate it. That happens, for example, after the
embedding model was removed and registered again: the new model has a new
ID, so both pipelines hold the old one. Delete both before restarting, so
one restart recreates them.

6. It creates the indices `client-emails-v1`, `clients-v1` and
   `documents-v2` from the versioned mappings in
   `app/bootstrap/resources/mappings/`, one file per alias: two files for
   one alias stop the api at start-up, naming both. Only `documents-v2`
   uses the two pipelines above, as its `index.default_pipeline` and
   `index.search.default_pipeline`. The analyzers of `clients-v1` split
   emails and links into words, index word beginnings and 3-character
   fragments, and fold accents (see the design's
   [`clients` index](../meta/research/2026-12-01-search-api-architecture.md#21-clients)).
   Each index is created
   together with its alias, `client-emails`, `clients` or `documents`,
   which is the only name the api uses. An index that exists is checked,
   not rewritten. If it exists without its alias, if its alias points
   elsewhere, or if its `_meta.schema_version` differs, the api stops.
   There are no migrations yet, so in development the fix is `make
   clean`, which deletes all data.
7. It checks that Ollama lists `SUMMARY_MODEL`; a name without a tag
   matches `:latest`. If the model is missing, it pulls it (986 MB, about
   90 s here), logging each stage and the progress every 10 s, and checks
   the list again. It stops at once if Ollama can't be reached or answers
   with an error, if the pull fails or ends without success, if the model
   still isn't listed, or after `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`. To
   change the model, change `SUMMARY_MODEL` and run `make up`; the old
   model stays in the volume until `make clean`.

The OpenSearch calls between the waits (steps 2 to 6) aren't retried: a
single transient error, such as a `503` or a dropped connection, stops the
start. Run `make up` again to resume, since every step reads first. The
one exception is model registration: a start that searches for the
embedding model in the ~2 s after the register call, before its document
exists, registers it twice, and the start after that stops, naming both
models and the calls that remove the extra one.

To change the embedding model, change `EMBEDDING_MODEL_NAME`,
`EMBEDDING_MODEL_VERSION` and `EMBEDDING_MODEL_CONTENT_HASH` together (the
hash is in the model's `config.json` in the OpenSearch pretrained model
list), then run `make clean`.

`make up` returns once the api is healthy, after the startup check. On a
first start that includes the embedding model's deploy and the summary
model's download, a few minutes. If `make up` is interrupted during a first
start, the api keeps starting: wait for `make ps` to show it healthy, or
for `Startup check passed` in `make logs`, before running `make up` again,
since a restart while the embedding model is registering can register it
twice.

## Logs

The log format, request IDs and redaction are in
[Configuration](configuration.md#logging). The lines worth knowing:

- **Every request:** one `Request handled` line with `method`, `path`,
  `status` and `duration_ms` (a `200` from `/health` at `DEBUG`).
- **Clients:** if a failed save's email reservation can't be removed, or
  the reservation or the save may have been applied (it timed out or lost
  its connection), the reservation stays and an `ERROR` line gives the
  client ID and the masked email: delete the `client-emails` document whose
  `client_id` is that ID to free the email.
- **Documents:** logs hold the client and document IDs and the summary,
  uses and save times (`summary_seconds`, `uses_seconds`, `save_seconds`),
  never the title, content, summary or uses line. If OpenSearch fails
  during the save, an `ERROR` line `Document not saved` gives the client
  and document IDs. If the save timed out or lost its connection, the line
  is `Document save outcome unknown; it may be stored` instead, with the
  same IDs.
- **Search:** at `LOG_LEVEL=DEBUG`, `Client search` and `Document search`
  lines give the hit IDs, scores and the clients' matched clauses (`q` is
  redacted by default).
- **Health:** the reason a dependency is down is logged at `WARNING` as
  `Dependency down`, with `dependency` and `reason`.
- **Unexpected errors:** logged once, as `Unhandled error`, with the
  traceback in `exception` and the request's `request_id`. The response's
  `X-Request-ID` header finds that line.
- **Dependency failures** during a request on a business endpoint: logged
  once, at `ERROR` as `Dependency error`, with the dependency, the status,
  the cause, the request's `request_id`, any `reason` the error carries,
  and its extra fields as one `context` object. A `context` key named in
  `LOG_REDACT_FIELDS`, or a credential name, is redacted by its name; any
  other key's value only gets the pattern scrubbing. `reason` is free text
  that only gets the pattern scrubbing, so it never holds a document,
  summary or client value; such a value goes in `context` under a name that
  is redacted.

## Errors in detail

For `413` the status line reads `Request Entity Too Large` (uvicorn writes
Python's phrase), while `title` is `Content Too Large`.

`413` comes first: a body over the limit isn't read to the end or parsed.
A declared `Content-Length` over the limit is refused for any path; a
streamed body (chunked) only when a route reads it. `400` and `415` replace
FastAPI's `422`, and `415` wins over `400`. The `415` detail names only
`application/json`, though `application/*+json` is accepted too.

Error bodies never echo submitted values, exception text or stack traces.
A `422`'s `loc` names the field, and an unknown field by the name it was
sent with.

`/docs` shows the `422` of each route that takes input, the `400`, the
`413` and the `415` of each route with a JSON body, the `401` of each business
endpoint, the `409` and `503` of `POST /clients`, the `404`, `502`, `503`
and `504` of `POST /clients/{client_id}/documents`, and the `503` of
`/health` and `/search`.
