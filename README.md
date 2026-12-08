# Nevis Search API

A search API over clients and their documents, built with FastAPI and
OpenSearch. Documents are summarised on upload by a local LLM (Ollama), and
search combines keyword and semantic matching.

| Endpoint | What it does |
|---|---|
| [`POST /clients`](#clients) | Create a client |
| [`POST /clients/{client_id}/documents`](#documents) | Add a document to a client; it is summarised on upload |
| [`GET /search?q=`](#search) | Search clients and documents in one ranked list |

## Quick start

You need Docker with Compose 2.24.4 or later and GNU make, on Linux (on
Windows, inside WSL Ubuntu).

    make env              # creates .env with a random API key
    make up               # builds and starts the stack; the first start takes a few minutes
    grep API_KEYS .env    # the API key

Then open http://127.0.0.1:8000/docs, press **Authorize** and paste the
key, or call the API with `curl -H "X-API-Key: <key>"`. `make down` stops
the stack and keeps the data.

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

### Evaluation

`make eval DOCUMENT_USES_EXPANSION=true RUN=1` starts a fresh, separate
stack (`nevis-eval`, no ports, sharing `nevis-test-ollama-models`), uploads
the labelled documents in `data/evaluation/` through the API, and measures
each query–document cosine, `/search` results, latency and memory. It
writes `run.json`, `memory.tsv` and `api.log` to
`meta/evaluation/0047/minilm-uses-<true|false>-run<RUN>/` (set
`EVAL_RESULTS` to write elsewhere; the defaults overwrite 0047's recorded
runs), then removes the stack. `make eval-report` prints the tables from
every run there. The dev stack isn't touched; don't run it alongside
`make test-integration`. Results and method:
`meta/notes/2026-12-08-0047-evaluation.md`.

## Running the stack

The stack is three services:

| Service | Address | Role |
|---|---|---|
| `api` | http://127.0.0.1:8000 (docs at `/docs`) | The search API |
| `opensearch` | http://127.0.0.1:9200 | Data store and search engine |
| `ollama` | http://127.0.0.1:11434 | Local LLM for document summaries |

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

## Configuration

The api is configured with environment variables, validated at startup
(`app/config.py`). `.env.example` lists each one with its default. To change
one, set it in `.env` and run `make up`. An invalid value stops the api;
`make logs` shows which variable is wrong, named in lower case (e.g.
`opensearch_startup_timeout_seconds`).

The api logs JSON lines to stdout (`make logs`), one per record, uvicorn's
included. Each line has `timestamp` (UTC, ISO 8601), `level`, `logger`,
`event` (the message), `request_id` and any context fields. A record logged
with an exception carries its traceback in `exception`; a failed startup or
shutdown is logged by uvicorn with its traceback as text in `event`.
`LOG_LEVEL` is one
of `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` (default `INFO`).
OpenSearch's and httpx's own loggers stay at `WARNING` or above at any
level, because they write request bodies. An invalid setting stops the api
before logging is set up, so that error is plain text. It names the
variable but never shows its value.

Every response carries an `X-Request-ID` header. A request's own
`X-Request-ID` is kept if it is 1 to 64 letters, digits, `-` or `_` (a
UUID qualifies); otherwise a new UUID is generated. Every log line written
while the request is handled has that ID as `request_id`; other lines have
`null`. A valid ID that matches a redaction pattern (one that looks like a
phone, card or IBAN number) comes back unchanged in the header but is
logged as `[REDACTED]`. uvicorn's access log is off: instead, one
`Request handled` line per request gives `method`, `path` (never the query
string), `status` and `duration_ms`.

Every log line, uvicorn's and the libraries' included, passes through a
redaction filter that replaces personal data and secrets it recognises by
field name or by pattern. It can't recognise a name in free text, such as
a name formatted into a message or in a request path: the logged `path` is
text the client chose. `LOG_REDACT_FIELDS` lists context field
names, comma-separated, each with an optional strategy (`name:strategy`):

- `mask`: an email keeps its first character and domain
  (`j***@neviswealth.com`); any other value is redacted.
- `redact` (the default): `[REDACTED]`.
- `hash`: `hmac-sha256:<hex>`, the same for the same value, so lines can be
  linked. It needs `LOG_REDACT_HMAC_KEY`, or the api won't start.

Names match in any case, with `-` read as `_` and a dotted name by its
first part (`email.parts` as `email`), in nested objects, lists,
dataclasses and pydantic models too. A blank name, an unknown strategy or
a repeated name stops the api. The default is
`email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,embedding_chunks,q,query,query_text`.
Setting the variable replaces the whole list; dropping `q`, `query` and
`query_text` logs search queries, for relevance tuning only. Credentials
are always redacted, whatever the list says: `x_api_key` (the API key
header), `api_key`, `api_keys`, `apikey`, `authorization`, `cookie`,
`set_cookie`, `token`, `secret`, any name containing `password`, and any
name ending in `_token`, `_secret` or `_api_key` (`access_token`). A
two-item list or tuple whose first item is one of these names, such as a
header pair `("x-api-key", key)`, has its second item redacted; any other
pair, such as `("first_name", "asc")`, is walked as a list. A message
argument that is a dict, list, tuple, set, dataclass or pydantic model is
walked the same way before the message is rendered, so
`logger.info("%s", {"X-API-Key": key})` doesn't show the key.

Patterns are also applied to the message, tracebacks, stack text and every
string in the context; other objects are turned into their text first:

- A URL's `user:password@` becomes `[REDACTED]@`, for any host.
- An email, with `@` or `%40`, is masked. Only ASCII letters, digits and
  `._%+-` are matched, in any case, and the domain needs a dot.
- An IBAN, in upper case only, becomes `[REDACTED]`.
- A card number becomes `[REDACTED]`: 13 to 19 digits starting with 2 to
  6, contiguous or in groups of four (single spaces or `-`), that pass the
  Luhn check.
- A phone number becomes `[REDACTED]`: 9 to 15 digits (E.164) that start
  with `+`, `%2B` or a `0` followed by a digit, with single spaces, `-` or
  a bracketed group such as `(0)` between digits; or a North American
  `(415) 555-2671` or `415-555-2671`. Any other digit run without such a
  prefix, plain or space-separated, isn't a phone number: `0441234567` is
  redacted, `441234567`, `took 123456789 ns` and `ports 9200 9300 5601`
  are kept.
- A card or phone number isn't matched inside a word, after `.`, `-` or `+`, or before a
  letter, `-`, or `.` or `:` and a digit, which keeps IP addresses, ports,
  timestamps, UUIDs and hashes.

An `int` or `float` in the context is kept as it is. A number formatted
into the message is text, and goes through the patterns like any other.

A line that can't be redacted is replaced by
`Log record could not be redacted`.

Summaries: a document's summary comes from Ollama's `SUMMARY_MODEL` with
`SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS` (150, below
`SUMMARY_NUM_CTX`) and `SUMMARY_TEMPERATURE` (0.2, 0 to 2), within
`SUMMARY_TIMEOUT_SECONDS` (110). Input too long for the context is
refused, never cut (`502`). A summary that runs out of room
(`SUMMARY_MAX_TOKENS`, or the end of the context) is cut back to its last
full sentence. A sentence counts as full only if whitespace follows it, so
a complete last sentence with nothing after it is dropped, and a reply that
is one such sentence is a `502`. A summary with no full sentence, or an
empty one, is a `502`. Ollama refusing the connection, or a host name that
can't be resolved, is a `503`; a connect that hangs is a `504` after
`SUMMARY_TIMEOUT_SECONDS`.

Documents: a document's `title` is at most 200 characters and its
`content` at most `DOCUMENT_CONTENT_MAX_CHARS` (20000), counted on the text
as sent and again after NFC normalisation. Longer content is refused with
`422`, never cut. The api refuses to start if `REQUEST_BODY_MAX_BYTES`
can't hold the largest body at the cap (`12 × (200 + cap) + 25` bytes), or
if the cap with a full title can exceed the `documents` index's analyser
token limit (`index.analyze.max_token_count`, 25000).

`DOCUMENT_USES_EXPANSION` (default `true`) turns the uses line on or off
(see [Documents](#documents)). With `false`, an upload makes no uses call
and stores no `uses` field, so no uses chunk is embedded; everything else
is unchanged. It applies to documents uploaded while it is set, so compare
the two modes on documents uploaded in each.

## Authentication

Business endpoints need the header `X-API-Key: <key>`. `/docs`,
`/openapi.json` and `/health` don't.

`API_KEYS` is a comma-separated list of keys, so a key can be rotated with
an overlap. Each key is trimmed and must be visible ASCII characters (no
spaces). An unset, empty or malformed value, such as a blank entry, stops
the api with an error naming `api_keys`, never the value. The `.env` that
`make env` or `make up` creates holds one random key; read it with
`grep API_KEYS .env`:

    curl -H "X-API-Key: <key>" http://127.0.0.1:8000/...

A missing or wrong key gets `401` with `WWW-Authenticate: ApiKey` and a
problem+json body whose detail is `Missing or invalid API key`. The header is compared with every key in constant time.

A body whose `Content-Length` is over `REQUEST_BODY_MAX_BYTES` gets `413`
before anything else (see [Errors](#errors) for streamed bodies). FastAPI reads the body before it checks the key, so a
body it can't read or parse (malformed JSON, invalid UTF-8) gets `400` even
without a key, and an unknown path or a wrong method gets `404` or `405`.
Any other request to a business endpoint without a valid key gets `401`
before it is validated. A test fails if an operation in the OpenAPI
document, other than `GET /health`, lacks the key. Routes left out of
OpenAPI aren't checked: `include_in_schema=False`, `app.add_route`,
`app.mount` and websockets.

The `.env.example` placeholder, `replace-with-a-random-key`, is accepted as
a real key. Don't copy `.env.example` by hand: use `make env`, or set a
random key.

`/docs` has an **Authorize** button for the key. Keys are never logged: the header and the setting are always
redacted (see [Configuration](#configuration)).

## Clients

`POST /clients` creates a client and returns `201` with it, searchable at
once:

    curl -X POST http://127.0.0.1:8000/clients \
      -H "X-API-Key: <key>" -H "Content-Type: application/json" \
      -d '{"first_name": "John", "last_name": "Doe",
           "email": "John.Doe@NevisWealth.com",
           "social_links": ["https://www.linkedin.com/in/johndoe"]}'

```json
{"id": "6f1c2a9e-0b7d-4c55-9a1e-3d2f8b7c4e10", "first_name": "John",
 "last_name": "Doe", "email": "John.Doe@NevisWealth.com",
 "description": null, "social_links": ["https://www.linkedin.com/in/johndoe"]}
```

The email is stored as sent, but unique regardless of case:
`john.doe@neviswealth.com` then gets `409` with the detail `A client with
this email already exists`, and no email or ID. The email is reserved
first, then the client saved. If OpenSearch fails, the answer is `503`
and the reservation is removed, retried a few times. If that fails too,
or the reservation or the save may have been applied (it timed out or
lost its connection), the reservation stays and an `ERROR` line gives the client ID and the
masked email: delete the `client-emails` document whose `client_id` is
that ID to free the email.

## Documents

`POST /clients/{client_id}/documents` summarises a document with Ollama,
stores it, and returns `201` with it and its `summary`, searchable at
once:

    curl -X POST http://127.0.0.1:8000/clients/6f1c2a9e-0b7d-4c55-9a1e-3d2f8b7c4e10/documents \
      -H "X-API-Key: <key>" -H "Content-Type: application/json" \
      -d '{"title": "Electricity bill, November",
           "content": "Northern Power electricity bill for November. Usage was 312 kWh. The total due is 87.36 pounds, paid by direct debit."}'

```json
{"id": "0b9e4c1d-5f2a-4e8b-9c3d-7a6f1e2b8c40",
 "client_id": "6f1c2a9e-0b7d-4c55-9a1e-3d2f8b7c4e10",
 "title": "Electricity bill, November",
 "content": "Northern Power electricity bill for November. Usage was 312 kWh. The total due is 87.36 pounds, paid by direct debit.",
 "created_at": "2026-12-08T14:03:12.481562Z",
 "summary": "Northern Power billed 87.36 pounds for 312 kWh used in November, paid by direct debit."}
```

The summary is made during the request, so an upload takes seconds: about
5–8 s for a one-page bill, up to about 50 s for content that fills the
model's context, plus any wait behind other uploads (Ollama handles one at
a time). A second, shorter call then asks the same model what the document
can be used as (a "uses" line such as "proof of payment, proof of address,
billing information"). The line is split at its commas into up to 5
phrases, and each phrase is stored and embedded as its own chunk next to
the content, but not returned. When a phrase names a use, a search for it can find the
document even if its text never says so; the model often doesn't name it
(see [Known limitations](#known-limitations)). `DOCUMENT_USES_EXPANSION`
turns it off. A client ID that isn't a known client, or isn't a UUID as
`POST /clients` returns it (lowercase, with hyphens), gets `404` `Client
not found`. If the summary or the uses line fails nothing is stored: `503` if Ollama can't
be reached, `504` if it takes longer than `SUMMARY_TIMEOUT_SECONDS`, `502`
for any other failure. If OpenSearch fails the answer is `503`, and an
`ERROR` line `Document not saved` gives the client and document IDs.
See [Known limitations](#known-limitations).

Logs hold the client and document IDs and the summary, uses and save times
(`summary_seconds`, `uses_seconds`, `save_seconds`), never the title,
content, summary or uses line.

## Errors

Every error is returned as `application/problem+json` (RFC 9457), with
`type` (always `about:blank`), `title` (the RFC 9110 status phrase), `status`
and `detail`:

```json
{"type": "about:blank", "title": "Not Found", "status": 404, "detail": "Not Found"}
```

For `413` the status line reads `Request Entity Too Large` (uvicorn writes
Python's phrase), while `title` is `Content Too Large`.

The status for each kind of error:

| Situation | Status |
|---|---|
| The body isn't valid JSON | `400` |
| A missing or wrong `X-API-Key` on a business endpoint | `401` with `WWW-Authenticate: ApiKey` (see [Authentication](#authentication)) |
| The body is larger than `REQUEST_BODY_MAX_BYTES` (default 262144 bytes, 256 KiB), with or without `Content-Length` | `413` |
| The body's `Content-Type` is missing or isn't `application/json` (or `application/*+json`) | `415` |
| Valid JSON, or a request parameter, that fails validation | `422`, with `errors: [{"loc": [...], "msg": "..."}]` |
| An unknown path; a wrong method | `404`; `405` with `Allow` |
| A dependency is down (`/health`) | `503`, with `dependencies` (see [Health](#health)) |
| OpenSearch fails during a request on a business endpoint (unreachable, a timeout or an error) | `503`, with a generic detail |
| Ollama fails during a request on a business endpoint | `503` unreachable, `504` timed out, `502` an error, with a generic detail |
| An unexpected error | `500`, with a generic detail |

`413` comes first: a body over the limit isn't read to the end or parsed.
A declared `Content-Length` over the limit is refused for any path; a
streamed body (chunked) only when a route reads it. `400` and `415` replace
FastAPI's `422`, and `415` wins over `400`. The `415` detail names only
`application/json`, though `application/*+json` is accepted too.

Error bodies never echo submitted values, exception text or stack traces.
A `422`'s `loc` names the field, and an unknown field by the name it was
sent with.

An unexpected error is logged once, as `Unhandled error`, with its traceback in
`exception` and the request's `request_id`. The response's `X-Request-ID`
header finds that line.

A dependency failure during a request on a business endpoint is logged
once, at `ERROR` as `Dependency error`, with the dependency, the status, the
cause, the request's `request_id`, any `reason` the error carries, and its
extra fields as one `context` object. A `context` key named in
`LOG_REDACT_FIELDS`, or a credential name, is redacted by its name; any
other key's value only gets the pattern scrubbing. `reason` is free text
that only gets the pattern scrubbing, so it never holds a document, summary
or client value; such a value goes in `context` under a name that is
redacted.

`/docs` shows the `422` of each route that takes input, the `400`, the
`413` and the `415` of each route with a JSON body, the `401` of each business
endpoint, the `409` and `503` of `POST /clients`, the `404`, `502`, `503`
and `504` of `POST /clients/{client_id}/documents`, and the `503` of
`/health` and `/search`.

## Search

`GET /search?q=` searches clients and documents at once and returns one
ranked array (`[]` when nothing matches). Each item is a client or a
document, selected by `type`; documents come without `content`. See
[Example queries](#example-queries).

- `q` is NFKC-normalised and trimmed; it can't be blank or hold control
  characters, and is at most `SEARCH_QUERY_MAX_CHARS` (256) characters and
  `SEARCH_QUERY_MAX_TERMS` (10) words. Otherwise `422`.
- Clients match on name and email (exact, whole words, prefixes, one or two
  typos, the middle of a word) and on description words. Documents are
  found by keywords or by meaning, and a document found either way is
  returned. Keywords: the title or the content holds the query's words: all
  of them for a query of one or two words, three quarters (rounded down) of
  a longer one, in the same field. Meaning: one of its chunks (its content
  in pieces, plus one per phrase of its uses line) reaches a cosine
  similarity of `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.56) with `q`; the
  threshold applies only here. The two scores are normalised and combined,
  0.3 keywords and 0.7 meaning. 0.56 comes from 0050's evaluation of one
  chunk per uses phrase: the tuned value was 0.564–0.569 in three runs,
  with a margin of 0.005 or less, on a small set (25 documents, 22
  queries).
- Up to `SEARCH_MAX_CLIENTS` (10) clients and `SEARCH_MAX_DOCUMENTS` (10)
  documents are merged by reciprocal rank fusion (`SEARCH_RRF_K`, 60): the
  two lists alternate, a client first on a tie, cut to `SEARCH_MAX_RESULTS`
  (20).
- If either search fails, the request fails with `503` and no partial
  result. At `LOG_LEVEL=DEBUG`, `Client search` and `Document search` lines
  give the hit IDs, scores and the clients' matched clauses (`q` is
  redacted by default).

### Example queries

Real responses from a fresh dev stack (`make clean`, `make up`) holding
three clients and four documents. The clients are John Doe
(`john.doe@neviswealth.com`), Anika Patel, and Mary Smith, whose
description is "Sent a utility bill as proof of her new address". The
documents are Anika's electricity bill with her name and address, a
passport scan, a portfolio review and garden notes, from
`data/evaluation/documents.json`. The searches were run at the 0.56
threshold (and gave the same results at 0.45). Every call is in
`meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=NevisWealth'

```json
[
  {"type": "client", "client": {"id": "bb9f6490-…", "first_name": "John", "last_name": "Doe",
    "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth",
    "social_links": ["https://www.linkedin.com/in/johndoe"]}}
]
```

The email is split into words, so `neviswealth` matches its domain.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=address%20proof'

```json
[
  {"type": "client", "client": {"id": "4fedc5ae-…", "first_name": "Mary", "last_name": "Smith",
    "email": "mary.smith@example.com",
    "description": "Sent a utility bill as proof of her new address", "social_links": []}}
]
```

Mary matches on her description's words. The bill can only match by
meaning, through a phrase of the LLM's uses line, so whether it is
returned varies from upload to upload. Here it wasn't: the model gave the
bill "Record of electricity usage, billing details, payment method", with
no "proof of address", and the closest phrase reached a cosine of 0.277.
When the line does name "proof of address", that phrase alone scores
0.948 and the bill is returned. See [Known limitations](#known-limitations).

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=utility%20bill'

```json
[
  {"type": "client", "client": {"id": "4fedc5ae-…", "first_name": "Mary", "last_name": "Smith",
    "email": "mary.smith@example.com",
    "description": "Sent a utility bill as proof of her new address", "social_links": []}},
  {"type": "document", "document": {"id": "f374ce11-…", "client_id": "5f58162a-…",
    "title": "Electricity bill, March 2026", "created_at": "2026-12-08T19:15:35.834817Z",
    "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh …"}}
]
```

Mary matches on her description's words. The bill matches by meaning: it
never says "utility", so the keywords don't match, but its content chunk
scores 0.58.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'

```json
[]
```

No word matches and no document chunk reaches the 0.56 threshold.

## Health

`GET /health` needs no key. It checks both dependencies at the same time,
each within `HEALTH_CHECK_TIMEOUT_SECONDS` (default 5; keep it under the
compose check's 30 s timeout):

- OpenSearch is up when the cluster is `yellow` or `green` and the
  embedding model is `DEPLOYED`.
- Ollama is up when it lists `SUMMARY_MODEL`.

Anything else, an error, a timeout or another state, is down. Each
OpenSearch request is also bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`;
`HEALTH_CHECK_TIMEOUT_SECONDS`, the shorter at the defaults, bounds the
whole check. An error from OpenSearch is down at once; it isn't retried.
All up gives `200`:

```json
{"status": "up", "dependencies": {"opensearch": "up", "ollama": "up"}}
```

Any down gives `503` problem+json with the same `dependencies` member:

```json
{"type": "about:blank", "title": "Service Unavailable", "status": 503,
 "detail": "A dependency is down",
 "dependencies": {"opensearch": "up", "ollama": "down"}}
```

The body shows only up or down, never hosts, versions or errors. The
reason a dependency is down is logged at `WARNING` as `Dependency down`,
with `dependency` and `reason`.

The api's compose health check calls `/health` every 5 s, so `make ps`
shows the api `healthy` once its startup check has passed and both
dependencies are up. A `200` from `/health` logs its `Request handled` line
at `DEBUG`, so `make logs` shows only the failing checks. The check allows
the api 40 minutes to start (`start_period`): the worst case of the
default timeouts, 32 minutes (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`, three
waits of `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` and
`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`), plus margin for the requests
between the waits (each bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`)
and the api's own start (design 8.3). Whoever raises those raises
`start_period` in `docker-compose.yml` too. A normal first start takes a
few minutes, and the api is healthy at the first passing check.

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
   each register or deploy task, and for each wait for the model to
   settle, including after its own deploy task, so a first start can take
   several multiples of it), a model in another state (such as
   `DEPLOY_FAILED`), a wrong hash or format, or two models with the name.
   The errors for two models and for another state give the fix; a failed
   task or a timeout reports what failed. After an OpenSearch restart, ML Commons
   redeploys the model by itself and the api waits for it.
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
   fragments, and fold accents (design 2.1). Each index is created
   together with its alias, `client-emails`, `clients` or `documents`,
   which is the only name the api uses. An index that exists is checked,
   not rewritten. If it exists without its alias, if its alias points
   elsewhere, or if its `_meta.schema_version` differs, the api stops.
   There are no migrations yet, so in development the fix is `make
   clean`, which deletes all data. A stack started before 0045 has
   `documents-v1` and `documents-ingest` version 1 (without the uses line),
   so the api stops at start-up until `make clean`. A stack started before
   0050 has `documents-ingest` version 2 (the uses line as one chunk), so
   the api stops too: run `make clean`, so that every document is embedded
   with one chunk per phrase. `make clean` keeps `.env`, and a `.env` made
   by `make env` before 0050 sets `SEARCH_DOCUMENT_MIN_SIMILARITY=0.45`,
   which overrides the new 0.56 default: change it to 0.56 or delete the
   line.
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
start. Run `make up` again to resume, since every step reads first (with
one exception during model registration: see design 8.7).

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

## Known limitations

- **Long dense documents are partly invisible to semantic search.** The
  ingest chunker makes at most 100 chunks and folds everything past about
  12,000 tokens into the last one, so dense text (CJK, emoji) near the
  content cap loses about 40% of its meaning matches. Keyword search still
  sees all of it.
- **Dense content can be refused.** The character cap fits the summary
  model's 8192-token context for English, but content dense in digits,
  non-Latin scripts or emoji can exceed it under the cap: that upload is a
  `502` and nothing is stored.
- **Prompt injection.** Content that tells the model what to reply can
  replace the summary with text the uploader chose. The `<document>`
  markers are escaped and the summary is stored and returned as plain
  text, never run.
- **A save that timed out may still be stored.** OpenSearch can finish the
  write after the API gave up, so a `503` can hide a stored document and a
  retried upload can store it twice.
- **Semantic search knows only what the summary model infers.** The
  embedding model (MiniLM) is small and general-purpose: it doesn't know
  what documents are used for, so on its own it scores a utility bill lower
  for "address proof" (0.093) than for the unrelated "NevisWealth" (0.226).
  The uses line (0045) helps only when `qwen2.5:1.5b` names the use. Since
  0050 each phrase of the line is its own chunk, so when the line names
  "proof of address" the bill scores 0.948 for "address proof" (as one
  chunk, the whole line reached only 0.396 in 0049's smoke test) and
  "NevisWealth" still finds nothing. **The brief's "address proof" example
  isn't met reliably:** the model named "proof of address" for the bill 4
  times in 10 in the 0045 probe, 6 times in 6 in 0047's evaluation, 2 times
  in 3 in 0050's, and not in 0050's smoke test, so there the bill wasn't
  returned ([Example queries](#example-queries)). Its limits:
  - **whether a document is found by its use depends on the model naming
    it.** A phrase that names the use scores about 0.95; when the line
    doesn't name it, the document's best chunk usually stays under 0.35
    and it isn't returned;
  - **a wrongly generated use matches in full.** The line is generated,
    so it can be wrong (the probe gave a council tax bill "proof of
    employment"), and as its own chunk a wrong phrase scores as if it were
    true: the gym membership, which shows no address, was given "proof of
    address" in every evaluation run and scores 1.0 for that query. No
    threshold removes it. The uploader can also steer the line by prompt
    injection, making a document match searches it shouldn't;
  - it costs a second model call per upload: under a second warm for a
    short document, more for long ones, since the model reads the whole
    document again;
  - **the 0.56 similarity threshold rests on a small set.** 0050 tuned it
    on 25 documents and 22 queries (0.564–0.569 in three runs, 33–36
    errors of 526 pairs, a margin of 0.005 or less); no threshold
    separates every pair. The threshold is higher than 0047's 0.45
    because short "proof of …" phrases match each other at 0.45–0.65 (for
    example "proof of employment" scores 0.55 for "proof of residence";
    0.56 removes the weaker ones, not all of them).
    The cost: "utility bill" no longer finds the gas bill. It doesn't say
    "utility", so the keywords miss it, and its best chunk scores 0.477
    (`meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md`).
- **aiohttp private attribute.** Resending a request on a dropped
  connection is turned off through aiohttp's private
  `ClientSession._retry_connection`, as there is no public setting. A test
  fails if an upgrade undoes it.
- **Health just after an OpenSearch restart.** For a few seconds the model
  reads `DEPLOYED` before ML Commons has redeployed it, so `/health` (and
  `make up`) can report up, then `503` with `opensearch` down while the
  model is redeployed.

## Future work

- Better semantic matching, beyond the uses line:
  - a stronger embedding model: bge-m3 through Ollama was tried and lost
    on our evaluation (ticket 0047);
  - a threshold calibrated on a larger evaluation set (below);
  - query-time expansion with the LLM (ticket 0023), if search latency
    allows it;
  - a cross-encoder re-rank on a larger model (MiniLM's failed in 0022);
  - a curated synonym list for common phrases ("address proof" → "utility
    bill", "council tax bill").
- A synthetic seed dataset and a pass/fail search evaluation, and a larger
  labelled set than 0047's to calibrate the similarity threshold.
- Deployment security: OpenSearch security on, TLS, deployment smoke tests.
- Search highlights and pagination.

## Agent workflow

Tickets are built with Claude Code. In a Claude Code session, `/orchestrate`
runs the next ticket end to end through agents: ticket drafting, plan,
test-first implementation, simplify, review (both skipped for spikes), a
summary and merge, stopping for approval only at a step's tickets, each
plan, design-changing decisions and the merge. Its
outputs go to `meta/tickets`, `meta/plans`, `meta/validations`,
`meta/reviews/prs` and `meta/prs`. The skill is in
`.claude/skills/orchestrate/SKILL.md`; the project rules are in `CLAUDE.md`.
