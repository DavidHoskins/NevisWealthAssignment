# Operations

## Developer workflow

Everything runs in Docker through `make`, on Linux. On Windows, use WSL
Ubuntu. The host needs only GNU make and Docker with Compose 2.24.4 or
later.

| Target | What it does |
|---|---|
| `make` / `make help` | List the targets |
| `make build` | Build the `dev` and `runtime` images |
| `make env` | Create `.env` with a random API key. It never overwrites a `.env` that exists |
| `make up` | Create `.env` if it is missing (as `make env`), build the `api` image and start the stack. Then wait until OpenSearch, Ollama and the API are healthy. The API is healthy when its startup check has passed and both dependencies are up, so searches and uploads work (see [Health](#health) and [Startup check](#startup-check)) |
| `make down` | Stop the stack and keep the data |
| `make clean` | Reset: stop the stack and delete all data and models |
| `make seed` | Create the example clients and upload the example documents from `data/seed.json`, after `make up`. A second run stops with `409` until `make clean` |
| `make logs` | Follow the logs of the stack |
| `make ps` | Show the status of the containers |
| `make shell` | Open a shell in the `tools` container |
| `make lint` | `ruff check` and `ruff format --check` |
| `make format` | `ruff format` |
| `make typecheck` | `mypy` in strict mode |
| `make test-unit` | Unit tests |
| `make test-component` | Component tests |
| `make test-integration` | Integration tests against a separate test stack (`nevis-test`). The target removes the test stack after the tests. It does not change the stack from `make up` or its data. The first run downloads the summary model (about 1 GB). Later runs use the copy in the volume `nevis-test-ollama-models` |
| `make check` | Lint, type check, unit and component tests, 90% coverage minimum |
| `make lock` | Make `uv.lock` again after a change to `pyproject.toml` |
| `make eval`, `make eval-report` | Search-quality evaluation (see [Evaluation](evaluation.md)) |

`make test-integration` removes the test stack also when tests fail. If
you stop it with Ctrl-C, the `nevis-test` containers stay. The next run
uses them again and then removes them.

The test teardown and `make clean` do not remove the volume
`nevis-test-ollama-models`. The volume also keeps the 46 MB test model
`all-minilm:22m` and its copy `nevis-test-pull-cache`. To remove the
volume, run `docker volume rm nevis-test-ollama-models`. The next run then
creates it and downloads the models again.

Run `make build` after a change to the dependencies. The other targets use
the `dev` image that exists.

## Running the stack

The stack has three services:

| Service | Address | Role |
|---|---|---|
| `api` | http://127.0.0.1:8000 (docs at `/docs`) | The search API |
| `opensearch` | http://127.0.0.1:9200 | Data store and search engine |
| `ollama` | Not published. Only the API connects to it | Runs the summary model for document summaries |

    make up     # creates .env with a random API key if it is missing, builds the api image,
                # starts the stack, waits for opensearch, ollama and the api
    make ps     # status
    make logs   # follow the logs
    make down   # stop; the data stays
    make clean  # reset: stop and delete all data and models

`make env` creates `.env` and does not start the stack. `make env` and
`make up` never overwrite a `.env` that exists. `make up` creates the
`api` container again, so code changes take effect. The first `make up`
downloads about 4.5 GB of images (about 7 GB on disk). The stack needs
about 6 GB of Docker memory.

OpenSearch needs the host's `vm.max_map_count` to be at least 262144.
Ubuntu, also in WSL, sets 1048576. To see the value, run
`cat /proc/sys/vm/max_map_count`.

> **For local use only.** OpenSearch runs with its security plugin
> disabled: no TLS and no users. Anything that can reach port 9200 has
> full admin access. Compose binds all ports to `127.0.0.1`, so other
> machines cannot reach them. Do not expose this setup.

## Health

`GET /health` answers `200` when both dependencies are up. When one of
them is down, it answers `503` with the detail `A dependency is down`.

- OpenSearch is up when the cluster is `yellow` or `green`, and a node
  reports the embedding model `DEPLOYED` in the ML Commons profile API
  (`GET /_plugins/_ml/profile/models/<id>`).
- Ollama is up when it lists `SUMMARY_MODEL`.

The check does not use the stored record of the embedding model. After a
restart on data that exists (`make down`, then `make up`), ML Commons
redeploys the embedding model. Searches and uploads need the embedding
model, so they fail until the redeploy ends. In tests, the load took up to
about 17 s after OpenSearch answered. For about the first 8 s of the load,
the stored record still read `DEPLOYED`. The profile API shows the live
state of the embedding model. The startup check and `/health` wait for the
live state. So when `make up` returns, searches and uploads work.

A restart of OpenSearch alone, while the API runs, also causes a redeploy.
Searches, uploads and `/health` answer `503` until the redeploy ends. In a
test, this took about 40 s in all: about 24 s until OpenSearch answered,
then about 17 s for the model load.

`GET /health` checks both dependencies at the same time. Each check has a
limit of `HEALTH_CHECK_TIMEOUT_SECONDS` (default 5). Keep this value under
the 30 s timeout of the compose health check. Any result other than up is
down: an error, a timeout or another state. `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`
also limits each OpenSearch request. At the defaults,
`HEALTH_CHECK_TIMEOUT_SECONDS` is the shorter, so it limits the whole
check. An error from OpenSearch is down at once, with no retry. The
response body shows only up or down, never hosts, versions or errors. The
[logs](#logs) give the reason.

The compose health check of the API calls `/health` every 5 s. So `make ps`
shows the API `healthy` when its startup check has passed and both
dependencies are up. A `200` from `/health` logs its `Request handled` line
at `DEBUG`. So `make logs` shows only the checks that fail.

The compose health check gives the API 45 minutes to start
(`start_period`). The worst case of the default timeouts is 37 minutes:

- `OPENSEARCH_STARTUP_TIMEOUT_SECONDS`;
- four waits of `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`;
- `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`.

The other 8 minutes are a margin for the requests between the waits, and
for the start of the API itself. `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`
limits each of those requests. If you increase these timeouts, also
increase `start_period` in `docker-compose.yml`. A normal first start takes
a few minutes. The API is healthy at the first check that passes.

## Startup check

Before it serves, the API checks the services it depends on, in this
order:

1. It waits up to `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` for OpenSearch to
   report `yellow` or `green`. It logs each attempt, and stops when the
   time ends. It retries only connection errors and HTTP 5xx. Any other
   HTTP error stops it at once. Each attempt is one request, with a limit
   of `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (default 15). The OpenSearch
   client never retries by itself. So the log shows all the failed
   attempts.
2. It sets two cluster settings if they are missing:
   - `plugins.ml_commons.only_run_on_ml_node` to `false`;
   - `action.auto_create_index` to
     `-client-emails*,-clients*,-documents*,+*`.

   With the second setting, a write to an alias or index name of the API
   that does not exist fails. It does not create an index in its place.
   OpenSearch still creates other names, such as plugin indices, on the
   first write. The API makes the list from the mapping files.

   The cluster can hold an older list in the same form: only `-<name>*`
   entries, then `+*`. If each name that the older list denies still has a
   mapping, the API writes the new list. The log shows both lists. This
   occurs, for example, after a new mapping file. If the older list denies
   a name with no mapping in this build, the API stops. This occurs, for
   example, after a change to an older build. The error says what to do.
   Any other value of either setting stops the API, and the error says
   what to set.
3. It finds the embedding model by `EMBEDDING_MODEL_NAME`. If necessary,
   it registers and deploys the model. On the first start, this takes
   about 40 s and a 90 MB download, and `make logs` shows each task. It
   uses `EMBEDDING_MODEL_CONTENT_HASH` to confirm that the model is the
   configured version. It stops in these conditions:
   - a task fails;
   - a wait is longer than `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`;
   - the model is in another state, such as `DEPLOY_FAILED`;
   - the hash or the format is wrong;
   - two models have the name.

   The timeout applies to each register or deploy task. It also applies to
   each wait for the model to settle, also after its own deploy task, and
   to the last wait below. So a first start can take several multiples of
   it. The errors for two models and for another state give the fix. For a
   failed task or a timeout, the error says what failed.

   Last, it waits until a node reports the model `DEPLOYED` in the profile
   API (see [Health](#health)). After an OpenSearch restart, ML Commons
   redeploys the model by itself. The API waits for that, and does not
   deploy the model again. If the redeploy does not occur in time, the API
   stops, and the error gives the redeploy steps.
4. It creates the ingest pipeline `documents-ingest` if it is missing, with
   the ID of the embedding model in it. The pipeline cuts the text into
   chunks of 150 tokens with 20% overlap, and embeds each chunk. A token is
   about one English word, or one character in Chinese text. Hyphens and
   slashes also split words and numbers.
5. It creates the search pipeline `documents-hybrid` in the same way. The
   pipeline sets the model for `neural` queries. Then it combines the
   keyword search scores and the semantic search scores, with the weights
   0.3 and 0.7.

Both pipelines are versioned files in `app/bootstrap/resources/pipelines/`.
The API checks a pipeline that exists, and does not write it again. If its
version or its model ID is different, the API stops. The error gives the
`DELETE` call that lets the next start create the pipeline again. This
occurs, for example, after you remove the embedding model and register it
again. The new model has a new ID, so both pipelines hold the old ID.
Delete both pipelines before the restart, so that one restart creates them
again.

6. It creates the indices `client-emails-v1`, `clients-v1` and
   `documents-v2` from the versioned mappings in
   `app/bootstrap/resources/mappings/`. Each alias has one mapping file. If
   two files have the same alias, the API stops at the start, and the
   error names both files. Only `documents-v2` uses the two pipelines
   above, as its `index.default_pipeline` and
   `index.search.default_pipeline`.

   The analysers of `clients-v1` split emails and links into words. They
   also index word beginnings and 3-character fragments, and fold accents
   (see the design's
   [`clients` index](../meta/research/2026-12-01-search-api-architecture.md#21-clients)).

   The API creates each index together with its alias: `client-emails`,
   `clients` or `documents`. The API uses only the alias names. The API
   checks an index that exists, and does not write it again. The API stops
   in these conditions:
   - the index has no alias;
   - its alias points to another index;
   - its `_meta.schema_version` is different.

   There are no migrations yet. So in development, the fix is `make clean`,
   which deletes all data.
7. It checks that Ollama lists `SUMMARY_MODEL`. A name without a tag
   matches `:latest`. If the model is missing, the API pulls it (986 MB,
   about 90 s on the development machine) and checks the list again. In
   the pull, it logs each stage, and the progress every 10 s. It stops at
   once in these conditions:
   - Ollama is not available, or answers with an error;
   - the pull fails, or ends without success;
   - the model is still not in the list;
   - the pull takes longer than `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`.

   To change the model, change `SUMMARY_MODEL` and run `make up`. The old
   model stays in the volume until `make clean`.

The API does not retry the OpenSearch calls between the waits (steps 2 to
6). One transient error, such as a `503` or a lost connection, stops the
start. To continue, run `make up` again: each step reads the state first.

Model registration is the one exception. A start can search for the
embedding model in the 2 s after the register call, before the model
record exists. That start registers the model a second time. The next
start then stops. Its error names both models and the calls that remove
the extra model.

To change the embedding model, change `EMBEDDING_MODEL_NAME`,
`EMBEDDING_MODEL_VERSION` and `EMBEDDING_MODEL_CONTENT_HASH` together.
Then run `make clean`. The hash is in the `config.json` of the model, in
the OpenSearch pretrained model list.

`make up` returns when the API is healthy, after the startup check. On a
first start, this includes the deploy of the embedding model and the
download of the summary model: a few minutes. If you interrupt `make up`
in a first start, the API continues to start. Before you run `make up`
again, wait until `make ps` shows the API healthy. As an alternative, wait
until `make logs` shows `Startup check passed`. A restart while the
embedding model registers can register it twice.

## Logs

[Configuration](configuration.md#logging) gives the log format, the request
IDs and the redaction. These lines are important:

- **Every request:** one `Request handled` line with `method`, `path`,
  `status` and `duration_ms`. For a `200` from `/health`, this line is at
  `DEBUG`.
- **Clients:** in two cases, the email reservation stays, and an `ERROR`
  line gives the client ID and the masked email:
  - the save failed, and the API cannot remove the reservation;
  - the reservation or the save timed out or lost its connection, so
    OpenSearch can have applied it.

  To free the email, delete the `client-emails` document whose `client_id`
  is that ID.
- **Documents:** the logs hold the client ID, the document ID and three
  times: `summary_seconds`, `uses_seconds` and `save_seconds`. They never
  hold the title, the content, the summary or the uses line. If OpenSearch
  fails in the save, an `ERROR` line `Document not saved` gives the client
  and document IDs. If the save timed out or lost its connection, the line
  is `Document save outcome unknown; it may be stored`, with the same IDs.
- **Search:** at `LOG_LEVEL=DEBUG`, the `Client search` and
  `Document search` lines give the hit IDs, the scores and the matched
  clauses of the clients. By default, the log redacts `q`.
- **Health:** the API logs the reason that a dependency is down at
  `WARNING`, as `Dependency down`, with `dependency` and `reason`.
- **Unexpected errors:** the API logs each one once, as `Unhandled error`,
  with the traceback in `exception` and the `request_id` of the request.
  The `X-Request-ID` header of the response finds that line.
- **Dependency failures** in a request to a business endpoint: the API
  logs each one once, at `ERROR`, as `Dependency error`. The line gives
  the dependency, the status, the cause and the `request_id` of the
  request. It also gives any `reason` of the error, and the extra fields of
  the error as one `context` object.

  The log redacts a `context` key by its name if `LOG_REDACT_FIELDS` names
  it, or if it is a credential name. The value of any other key gets only
  the pattern redaction. `reason` is free text that gets only the pattern
  redaction. So it never holds a document, summary or client value. Such a
  value goes in `context`, under a name that the log redacts.

## Errors in detail

For `413`, the status line reads `Request Entity Too Large`, which is the
Python phrase that uvicorn writes. The `title` is `Content Too Large`.

`413` comes first: the API does not read a body over the limit to the
end, and does not parse it. The API refuses a declared `Content-Length`
over the limit for any path. It refuses a streamed (chunked) body only when
a route reads the body. `400` and `415` replace the `422` of FastAPI, and
`415` wins over `400`. The `415` detail names only `application/json`, but
the API also accepts `application/*+json`.

Error bodies never show submitted values, exception text or stack traces.
The `loc` of a `422` names the field. For an unknown field, `loc` uses the
name that the request sent.

`/docs` shows these errors:

- the `422` of each route that takes input;
- the `400`, `413` and `415` of each route with a JSON body;
- the `401` of each business endpoint;
- the `409` and `503` of `POST /clients`;
- the `404`, `502`, `503` and `504` of `POST /clients/{client_id}/documents`;
- the `503` of `/health` and `/search`.
