# Nevis Search API

A search API over clients and their documents, built with FastAPI and
OpenSearch. Documents are summarised on upload by a local LLM (Ollama), and
search combines keyword and semantic matching.

| Endpoint | What it does |
|---|---|
| [`POST /clients`](#clients) | Create a client |
| [`POST /clients/{client_id}/documents`](#documents) | Add a document to a client; it is summarised on upload |
| [`GET /search?q=`](#search) | Search clients and documents in one ranked list |

## How it works

```text
caller (curl, Swagger UI at /docs): HTTP 127.0.0.1:8000, header X-API-Key
      v
+------------------------------------------------------------------+
| api (FastAPI): routes -> services -> repositories / summariser   |
+-------------+---------------------------------+------------------+
              | network "search"                | network "llm"
              v                                 v
+-----------------------------------+   +--------------------------+
| opensearch                        |   | ollama                   |
|  aliases: clients, documents,     |   |  qwen2.5:1.5b            |
|   client-emails                   |   |  summary and uses line   |
|  ML Commons: MiniLM embeddings    |   +--------------------------+
|  ingest pipeline: chunk, embed    |
|  search pipeline: hybrid scores   |
+-----------------------------------+
```

Only the api is on both networks. It sends plain text; OpenSearch makes the
vectors.

**Upload:** validate → check the client exists → Ollama writes a 2–3
sentence summary, then a "uses" line ("proof of payment, proof of address,
…") → save through the ingest pipeline: title and content in 150-word
chunks plus one chunk per uses phrase, each embedded. Then `201`.

**Search:** a client search and a document search run in parallel.
Clients: keywords over analysers that split emails into words, prefixes and
fragments. Documents: keywords (BM25) plus meaning (a chunk's cosine
similarity, above a threshold). Reciprocal rank fusion merges the lists.

## Trade-offs

Reasoning: [the design](meta/research/2026-12-01-search-api-architecture.md), [the ADRs](meta/decisions/).

| Decision | Why | Cost |
|---|---|---|
| Python and FastAPI ([ADR-0001](meta/decisions/ADR-0001-python-fastapi-stack.md)) | OpenAPI and validation from the models | Python held at 3.12 by opensearch-py |
| OpenSearch as the only store ([ADR-0007](meta/decisions/ADR-0007-opensearch-single-store.md); replaces Postgres, [ADR-0002](meta/decisions/ADR-0002-postgres-pgvector-storage.md)) | The engine does relevance, chunking, embedding and hybrid ranking | No unique constraint: email uniqueness needs a reservation index; single node, no backups |
| Keywords for clients, hybrid for documents, RRF merge ([ADR-0003](meta/decisions/ADR-0003-hybrid-search-strategy.md)) | Names and emails need exact and fuzzy words; documents need meaning | RRF interleaves by position, not by absolute strength |
| Embedding model inside OpenSearch ML Commons ([ADR-0004](meta/decisions/ADR-0004-local-embedding-model.md)) | No vectors or ML libraries in the api | MiniLM is small and general: it doesn't know what documents are used for. bge-m3 lost the evaluation ([ADR-0010](meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md), withdrawn) |
| One ranked list with `type`; summary instead of content ([ADR-0005](meta/decisions/ADR-0005-unified-search-response.md)) | Follows the brief; small results | No score; no way to read `content` back |
| LLM summary during the upload, no fallback ([ADR-0006](meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md)) | Every stored document has a real summary; data stays local | Uploads take seconds (two model calls) and depend on Ollama |
| Fail fast and loudly ([ADR-0008](meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md)) | No partial results, no silent cuts, mismatches stop the start | A version mismatch needs `make clean` in development |
| API keys everywhere ([ADR-0009](meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md)) | Simple, rotatable, tested in every suite | OpenSearch security is off locally (localhost only) |

## Where to look in the code

- `app/search/queries.py`, `rrf.py`: the two queries and the merge.
- `app/services/`, `app/repositories/`: the flows, the OpenSearch calls,
  their error mapping and the uses-line split.
- `app/summarizer/ollama.py`: the model calls, prompt and reply checks.
- `app/bootstrap/resources/`: the index mappings and the two pipelines.
- `tests/integration/test_search.py`, `test_client_mapping.py`: search
  and the client analysers ("NevisWealth") against the real stack.

## Deliberate extras beyond the brief

Log redaction; a startup check that creates what's missing and stops on a
mismatch; body and content limits; problem+json errors; request IDs;
`GET /health`; the uses line; `make eval`; stricter client validation. Not
there: no `GET`, update or delete endpoints, so a document's `content`
can't be read back after the upload; no pagination.

## Quick start

You need Docker with Compose 2.24.4 or later and GNU make, on Linux (tested
on WSL Ubuntu); about 4.5 GB of images (about 7 GB on disk), about 6 GB of
Docker memory, and `vm.max_map_count` of at least 262144. The first start
takes a few minutes, including a ~1 GB model download.

    make up      # creates .env with a random API key, builds and starts the stack
    make seed    # adds three clients and four documents from data/seed.json
    curl -H "X-API-Key: $(grep API_KEYS .env | cut -d= -f2 | cut -d, -f1)" 'http://127.0.0.1:8000/search?q=NevisWealth'

It returns John Doe ([all four example searches](docs/examples.md)). Or open
http://127.0.0.1:8000/docs, press **Authorize** and paste the key. `make down`
stops the stack and keeps the data; a later `make up` also waits until the
embedding model is redeployed ([how](docs/operations.md#health)). Without make, the key
is `replace-with-a-random-key`, for local use only (else `make env`):

    cp .env.example .env && docker compose up -d --wait
    docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json

## Authentication

Business endpoints need `X-API-Key: <key>`; `/docs`, `/openapi.json` and
`/health` don't. `API_KEYS` holds comma-separated keys. A missing or wrong
key gets `401` with `WWW-Authenticate: ApiKey` and the detail `Missing or
invalid API key` ([details](docs/configuration.md#authentication)).

## Clients

`POST /clients` creates a client and returns `201` with it, searchable at
once. `make seed` sends this request:

    curl -X POST http://127.0.0.1:8000/clients \
      -H "X-API-Key: <key>" -H "Content-Type: application/json" \
      -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com",
           "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'

```json
{"id": "1607a9d8-…", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com",
 "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}
```

The email is stored as sent but unique in any case: after `make seed`,
this request, or one with `John.Doe@NevisWealth.com`, gets `409` `A client
with this email already exists`, with no email or ID. If OpenSearch fails,
`503` ([a reservation left behind](docs/operations.md#logs)).

## Documents

`POST /clients/{client_id}/documents` summarises a document with Ollama,
stores it, and returns `201` with it and its `summary`, searchable at
once. `make seed` adds this bill to Anika Patel; her `id` is in its output:

    curl -X POST http://127.0.0.1:8000/clients/<client_id>/documents \
      -H "X-API-Key: <key>" -H "Content-Type: application/json" \
      -d '{"title": "Electricity bill, March 2026", "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."}'

```json
{"id": "e2fe8b3a-…", "client_id": "d162f74c-…", "title": "Electricity bill, March 2026",
 "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.",
 "created_at": "2026-12-08T21:23:28.191096Z", "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}
```

The summary is made during the request, so an upload takes seconds: about
5–8 s for a one-page bill, up to about 50 s at the full context, plus any
wait behind other uploads (Ollama handles one at a time). The uses line's
phrases (up to 5) are embedded but never returned. A client ID that isn't
a known client, or isn't a lowercase UUID with hyphens, gets `404` `Client
not found`. If a model call fails, nothing is stored ([statuses](#errors),
[limits](docs/configuration.md#document-limits)).

## Search

`GET /search?q=` searches clients and documents at once and returns one
ranked array (`[]` when nothing matches). Each item is a client or a
document, selected by `type`; documents come without `content`.

- `q` is NFKC-normalised and trimmed, not blank, without control
  characters, at most `SEARCH_QUERY_MAX_CHARS` (256) characters and
  `SEARCH_QUERY_MAX_TERMS` (10) words; otherwise `422`.
- Clients match on name and email (exact, whole words, prefixes, one or two
  typos, the middle of a word) and on description words.
- Documents found by keywords or by meaning are returned. Keywords: the
  title or the content holds the query's words, not counting stopwords
  such as "in": all of them for a query of one or two words, three
  quarters (rounded down) of a longer one, in the same field. Meaning: one
  of its chunks (its title and content in pieces, plus one per uses
  phrase) reaches a cosine similarity of `SEARCH_DOCUMENT_MIN_SIMILARITY`
  (0.56) with `q`; the threshold applies only here, and was tuned on a
  small set (25 documents, 22 queries) with a margin of 0.005 or less
  ([evaluation](docs/evaluation.md#the-similarity-threshold)). To rank the
  documents, the two scores are normalised and combined, 0.3 keywords and
  0.7 meaning.
- Up to `SEARCH_MAX_CLIENTS` (10) clients and `SEARCH_MAX_DOCUMENTS` (10)
  documents are merged by reciprocal rank fusion (`SEARCH_RRF_K`, 60): the
  two lists alternate, a client first on a tie, cut to `SEARCH_MAX_RESULTS`
  (20). If either search fails, the request fails with `503`.

### Example queries

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=utility%20bill'

```json
[{"type": "client", "client": {"id": "75d354ad-…", "first_name": "Mary", "last_name": "Smith",
   "email": "mary.smith@example.com",
   "description": "Sent a utility bill as proof of her new address", "social_links": []}},
 {"type": "document", "document": {"id": "989c5cf1-…", "client_id": "d162f74c-…",
   "title": "Electricity bill, March 2026", "created_at": "2026-12-08T21:23:08.890499Z",
   "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh …"}}]
```

Mary matches on her description's words, the bill by meaning (it never
says "utility"); `NevisWealth` finds John Doe by his email's domain
([all four searches, on the data from `make seed`](docs/examples.md)).

## Errors

Every error is `application/problem+json` (RFC 9457): `type`
(`about:blank`), `title` (the RFC 9110 phrase), `status` and `detail`,
never echoing submitted values ([details](docs/operations.md#errors-in-detail)).

| Situation | Status |
|---|---|
| The body isn't valid JSON | `400` |
| A missing or wrong `X-API-Key` on a business endpoint | `401` with `WWW-Authenticate: ApiKey` (see [Authentication](#authentication)) |
| The body is larger than `REQUEST_BODY_MAX_BYTES` (default 262144 bytes, 256 KiB), with or without `Content-Length` | `413` |
| The body's `Content-Type` is missing or isn't `application/json` (or `application/*+json`) | `415` |
| Valid JSON, or a request parameter, that fails validation | `422`, with `errors: [{"loc": [...], "msg": "..."}]` |
| An unknown path; a wrong method | `404`; `405` with `Allow` |
| OpenSearch fails during a request on a business endpoint (unreachable, a timeout or an error) | `503`, with a generic detail |
| Ollama fails during a request on a business endpoint | `503` unreachable, `504` timed out, `502` an error, with a generic detail |
| An unexpected error | `500`, with a generic detail |

## Health

`GET /health` needs no key. Both up: `200` `{"status": "up",
"dependencies": {"opensearch": "up", "ollama": "up"}}`; any down: `503`
problem+json, same `dependencies` ([when each is up](docs/operations.md#health)).

## Known limitations

- **The brief's "address proof" example isn't met reliably.** MiniLM alone
  scores a utility bill lower for "address proof" (0.093) than for
  "NevisWealth" (0.226). The uses line finds the bill only when
  `qwen2.5:1.5b` names the use (about 0.95; otherwise usually under 0.35):
  4 times in 10 in a first probe, 6 of 6 and 2 of 3 in two evaluations.
- **A wrongly generated use matches in full:** the gym membership, which shows
  no address, scores 1.0 for "proof of address". An uploader can steer the
  uses line and the summary by prompt injection; both are plain text, never run.
- **The 0.56 threshold rests on a small set,** and at 0.56 "utility bill"
  no longer finds the gas bill ([evidence](docs/evaluation.md#the-similarity-threshold)).
- **Dense content** (digits, CJK, emoji) can exceed the summary's
  8192-token context (`502`, nothing stored), and near the content cap
  about 40% of it is folded into the last of at most 100 chunks and lost to
  meaning search (keywords still see it all).
- **A save that timed out may still be stored;** a retry can store it twice.

## Future work

- Better semantic matching: a stronger embedding model (bge-m3 lost on our
  evaluation); query-time expansion with the LLM; a cross-encoder re-rank
  on a larger model (MiniLM's failed); a curated synonym list.
- A larger labelled set to calibrate the threshold; a synthetic seed
  dataset and a pass/fail search evaluation.
- Deployment security (OpenSearch security, TLS, smoke tests); search
  highlights and pagination.

## More documentation

[Configuration](docs/configuration.md) (variables, logging, redaction, limits) ·
[Operations](docs/operations.md) (`make`, tests, the stack, startup check, logs) ·
[Evaluation](docs/evaluation.md) · [Development](docs/development.md) · [Example queries](docs/examples.md)
