# Trade-offs and next steps

This document gives the reasons for the main design decisions, the cost of
each decision, and what we do next. Read it in this order:
[trade-offs](#trade-offs), [evaluation evidence](#evaluation-evidence),
[known limitations](#known-limitations) and [next steps](#next-steps). To
start the stack first, follow the [quick start](../QUICKSTART.md). The full
reasons are in the [design](../meta/research/2026-12-01-search-api-architecture.md)
and the [decision records](../meta/decisions/).

## Trade-offs

The brief asks for a balance of correctness, clarity and simplicity. Each
subsection gives the decision, the reason for it, its cost and the
evidence.

### Python and FastAPI

- **Decision:** the API uses Python 3.12 and FastAPI. Pydantic models
  define the requests and the responses.
- **Why:** FastAPI makes the OpenAPI document and the Swagger UI from the
  models, so the documentation agrees with the code. Pydantic validates
  each request. The brief allows Python, and the budget was 10 to 14 hours.
- **Cost:** opensearch-py supports Python 3.12 at most, so the API cannot
  move to a newer Python. The API also changes two FastAPI defaults:
  malformed JSON gives `400` and a wrong `Content-Type` gives `415`, not
  `422`.
- **Evidence:** [ADR-0001](../meta/decisions/ADR-0001-python-fastapi-stack.md);
  design section 6.3.

### OpenSearch as the only store

- **Decision:** OpenSearch keeps all the data and does all the search. This
  decision replaces an earlier decision for Postgres with pgvector.
- **Why:** search is the main part of the brief. OpenSearch gives BM25
  relevance, an analyser for each field, chunks, embeddings and hybrid
  ranking in the engine, at no cost. Elasticsearch has hybrid ranking and
  model hosts only in paid tiers. The API has no update or delete
  endpoints, so it can keep the relations in its own code at a low cost.
- **Cost:** OpenSearch has no foreign keys, no unique constraints and no
  transactions over more than one record. The API checks that the client
  exists before each upload, and a reservation index keeps emails unique.
  One node keeps the data and runs the embedding model, with no backups.
- **Evidence:** [ADR-0007](../meta/decisions/ADR-0007-opensearch-single-store.md);
  [ADR-0002](../meta/decisions/ADR-0002-postgres-pgvector-storage.md)
  (replaced).

### Keyword search for clients, hybrid search for documents

- **Decision:** clients use keyword search only. Documents use keyword
  search and semantic search together, in one `hybrid` query. Reciprocal
  rank fusion (RRF) merges the client list and the document list into one
  list.
- **Why:** names and emails carry little meaning, so embeddings match them
  badly. "NevisWealth" must match a part of a word in an email, so the
  email has its own analysers for word parts, prefixes and fragments.
  "address proof" and "utility bill" share no words, so documents need
  semantic search. RRF uses positions, not scores, so the API never
  compares a BM25 score with a hybrid score.
- **Cost:** RRF alternates clients and documents by position. The top of
  the list does not show which result is strongest across the two types.
  The hybrid weights (0.3 for keyword search, 0.7 for semantic search) and
  the analysers have no tests on a large set. The fragment fields make the
  index larger.
- **Evidence:** [ADR-0003](../meta/decisions/ADR-0003-hybrid-search-strategy.md);
  design sections 4.2 and 4.5.

### The embedding model inside OpenSearch

- **Decision:** OpenSearch ML Commons runs the embedding model,
  `all-MiniLM-L6-v2` (384 dimensions). The ingest pipeline cuts the title
  and the content into chunks of 150 tokens (about 150 English words) and
  embeds each chunk. The API
  sends only plain text.
- **Why:** the stack needs no API key for a model provider, and no data
  leaves the stack. The API image has no ML libraries. One model makes the
  vectors at upload and at search, so they always agree.
- **Cost:** MiniLM is small and general. It does not know what a document
  is for, so it does not link "address proof" to a utility bill. The
  startup check must register and load the embedding model, and the
  embedding model uses memory on the single OpenSearch node.
- **Evidence:** [ADR-0004](../meta/decisions/ADR-0004-local-embedding-model.md).
  Two other pretrained models and a cross-encoder re-rank also missed the
  brief's example ([notes](../meta/notes/2026-12-06-0022-brief-address-proof-example.md)).
  We probed four larger models in Ollama, with MiniLM as the baseline.
  Only bge-m3 separated the brief's pairs on five documents, with a margin
  of 0.011
  ([probe](../meta/notes/2026-12-08-0045-embedding-model-probe.md)). On 25
  documents, bge-m3 lost to MiniLM on every measure, so we removed it
  ([ADR-0010](../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md),
  withdrawn; [evidence](#evaluation-evidence)).

### One ranked list, with summaries instead of content

- **Decision:** `GET /search` returns one array. Each item has a `type`,
  `client` or `document`. A document item has its `summary` and no
  `content`. The `summary` field is the one extension to the brief's
  models.
- **Why:** the brief defines the search response as an array. One list
  keeps one ranking. Summaries keep the responses small and easy to read.
- **Cost:** an item has no score. No endpoint returns the `content` of a
  document after the upload.
- **Evidence:** [ADR-0005](../meta/decisions/ADR-0005-unified-search-response.md).

### The summary during the upload, with no fallback

- **Decision:** the summary model (`qwen2.5:1.5b` in Ollama) writes the
  summary during the upload request, before the save. A second call writes
  the uses line. If a call fails, the API stores nothing and returns an
  error.
- **Why:** no search calls the summary model, so search stays fast. Each
  stored document has a real summary. The data stays in the stack.
- **Cost:** the brief makes the summary optional, but now the summary
  gates the required upload. When Ollama is down, too slow, or refuses the
  content, no upload succeeds. An upload takes seconds: the median was
  6.0 s in the evaluation, and content that fills the context took about
  50 s.
- **Evidence:** [ADR-0006](../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md);
  [summary call notes](../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md);
  [per-phrase uses chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md).

### Fail fast, and a startup check that creates only what is missing

- **Decision:** the API has no fallbacks. When a dependency fails during a
  request, the API returns an explicit error (`502`, `503` or `504`) and
  saves nothing. Before the API serves, the startup check examines the
  embedding model, the pipelines and the indices. It creates what is
  missing, and it stops the start when a resource has an unexpected
  version or state.
- **Why:** a silent fallback hides faults: the API looks healthy but gives
  worse results. An explicit failure shows the cause at once.
- **Cost:** availability is lower: an Ollama outage stops all uploads. The
  stack needs about 6 GB of Docker memory. A version change stops the
  start. There are no migration scripts, so in development the fix is a
  reset (`make clean`), which deletes all data.
- **Evidence:** [ADR-0008](../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md);
  [startup check](operations.md#startup-check).

### API keys, and OpenSearch security off in the stack

- **Decision:** each business endpoint needs an `X-API-Key` header.
  `/docs`, `/openapi.json` and `/health` need no key. The stack disables
  the OpenSearch security plugin and binds port 9200 to `127.0.0.1` only.
- **Why:** API keys are simple. `API_KEYS` holds more than one key, so a
  key can rotate. Every test suite sends them. Without the security plugin,
  local calls need no certificates, so development is faster.
- **Cost:** on the host, any process that can reach `127.0.0.1:9200` has
  full access to OpenSearch. The design for a deployment (the security
  plugin on, our own certificates, a least-privilege user) is not built.
- **Evidence:** [ADR-0009](../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md);
  [authentication](configuration.md#authentication).

### Radial search with a similarity threshold, not top-k

- **Decision:** semantic search returns only the chunks whose similarity
  with the query is at or above the threshold
  (`SEARCH_DOCUMENT_MIN_SIMILARITY`, 0.56). It does not return a fixed
  number of nearest chunks. The threshold does not apply to keyword
  search.
- **Why:** a nearest-neighbour query always returns results, and min-max
  normalisation always gives the best result 1.0. Without an absolute
  limit, "NevisWealth" returns unrelated bills at the top. OpenSearch
  applies this limit inside the `hybrid` query, in one request.
- **Cost:** one number decides semantic relevance for every query, and a
  small set gave that number. No single threshold separates every pair in
  that set.
- **Evidence:** [design section 4.4](../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check);
  [radial search notes](../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md).

### The uses line, one chunk per uses phrase, and the 0.56 threshold

- **Decision:** at upload, the summary model also writes a uses line. It
  has up to five short phrases that say what the document can serve as,
  for example "proof of address". The ingest pipeline embeds each uses phrase
  as its own chunk. The API never returns the uses line. The threshold is
  0.56.
- **Why:** of all the fixes we tried, only the uses line meets the brief's
  "address proof" example. When the uses line names "proof of address",
  "address proof" reaches the electricity bill with a similarity of 0.948.
  MiniLM alone gives 0.093. When the whole line was one chunk, the other
  phrases of the line diluted a named use.
- **Cost:** the result depends on the summary model. It named the use for
  the bill in 4 of 10 uploads in a first probe. In two evaluations, it
  named the use in 6 of 6 and 2 of 3 uploads. A wrong use matches in full: the gym membership
  shows no address, but has a similarity of 1.0 for "proof of address".
  At 0.56, "utility bill" no longer finds the gas bill (0.477). The second
  call adds about 2 s to each upload.
- **Evidence:** [uses line probe](../meta/notes/2026-12-08-0045-uses-expansion-probe.md);
  [evaluation](../meta/notes/2026-12-08-0047-evaluation.md);
  [per-phrase uses chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md);
  [the similarity threshold](evaluation.md#the-similarity-threshold);
  [the uses line](configuration.md#the-uses-line).

### Email uniqueness through a reservation index

- **Decision:** before the API saves a client, it creates a record in the
  `client-emails` index. The ID of that record is a normalised key of the
  email. If the record exists, the answer is `409`. If the save of the
  client then fails, the API deletes the reservation, with a bounded retry.
- **Why:** OpenSearch has no unique constraint. A `_create` on a fixed ID
  is atomic, so two requests with one email cannot both succeed. The key
  ignores case and Unicode variants, so `John.Doe@NevisWealth.com` and
  `john.doe@neviswealth.com` share one key.
- **Cost:** when the delete also fails, or the save has an unknown
  outcome, a stray reservation stays. That email then gets `409` until an
  operator deletes the record by hand ([logs](operations.md#logs)).
  Uniqueness is global, not per tenant.
- **Evidence:** design sections 3.1 and 3.4;
  [ADR-0007](../meta/decisions/ADR-0007-opensearch-single-store.md).

### The scope: three endpoints and some extras

- **Decision:** the API has the three endpoints of the brief, and no
  others for clients or documents. There is no `GET` by ID, no update, no
  delete and no pagination. The API also has extras. They are log redaction, the
  startup check, body and content limits, problem+json errors, request
  IDs, `GET /health`, the uses line, `make eval` and stricter client
  validation.
- **Why:** the brief asks for simplicity, and its API has three endpoints.
  Each extra closes a risk that a reviewer can meet on a first run. The
  risks are an API key in a log, a half-built index, a very large body and
  an unclear error.
- **Cost:** the extras add code and tests, against the brief's
  simplicity. No endpoint reads a client or a document by ID, and a `201`
  response has no `Location` header. The result counts are settings, not
  request parameters.
- **Evidence:** [ADR-0005](../meta/decisions/ADR-0005-unified-search-response.md);
  [the API reference](api.md).

## Evaluation evidence

We measured semantic search on one labelled set: 25 documents, 22 queries
and 526 judged pairs. An error is a relevant pair below the threshold or
an irrelevant pair at or above it. Each row gives its source note.

| Measure | Result | Source |
|---|---|---|
| "address proof" against the electricity bill, MiniLM alone | 0.093 (10th); "NevisWealth" against the same bill: 0.226 | [evaluation](../meta/notes/2026-12-08-0047-evaluation.md) |
| The same pair, the uses line names "proof of address", one chunk per uses phrase | 0.948 | [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md) |
| MiniLM against bge-m3, errors at the default threshold | MiniLM 35–63 at 0.35; bge-m3 250–407 at 0.375 | [ADR-0010](../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md) |
| MiniLM against bge-m3, errors at the best threshold | MiniLM 28–35; bge-m3 38–46 | [ADR-0010](../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md) |
| Uses line off against on, MiniLM | Off: 35 errors at 0.35 (34 missed, 1 false). On: 33–34 errors at 0.45 | [evaluation](../meta/notes/2026-12-08-0047-evaluation.md) |
| Whole line against one chunk per uses phrase, errors at 0.45 | 33–34 against 60–66 | [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md) |
| One chunk per uses phrase, tuned threshold | 0.564–0.569, with 33–36 errors and a margin of 0.005 or less | [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md) |
| The three negative queries | No document; the highest similarity is under 0.25 | [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md) |
| The summary model names "proof of address" for the bill | 4 of 10 (probe), 6 of 6, 2 of 3 | [probe](../meta/notes/2026-12-08-0045-uses-expansion-probe.md), [evaluation](../meta/notes/2026-12-08-0047-evaluation.md), [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md) |
| Upload time, median | 4.0 s with the uses line off; 6.0 s with it on | [evaluation](../meta/notes/2026-12-08-0047-evaluation.md) |
| Warm search time, median | MiniLM 24.5–25.2 ms; bge-m3 48.5–53.8 ms | [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md), [evaluation](../meta/notes/2026-12-08-0047-evaluation.md) |
| Memory after the upload of 25 documents | OpenSearch 3,197–3,249 MiB; Ollama about 1,670 MiB | [per-phrase chunks](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md), [evaluation](../meta/notes/2026-12-08-0047-evaluation.md) |

The negative queries are "NevisWealth", "cryptocurrency mining rig" and
"holiday in Portugal". The default threshold was 0.35 for MiniLM and 0.375
for bge-m3 at the time.

Caveats:

- The set is small. It has 50 relevant pairs, so one error is 2% of them.
- One person wrote all the labels, from a UK KYC view.
- The summary model samples each uses line. Three runs show the spread of
  the uses lines, not their distribution.
- We tuned and checked each threshold on the same set. A margin of 0.005
  or less is not robust.

How to run an evaluation: [Evaluation](evaluation.md).

## Known limitations

- **The brief's "address proof" example is not met reliably.** Semantic
  search finds the bill only when the uses line names the use. Then the
  similarity is about 0.95; when it does not, the similarity is usually
  under 0.35.
- **A wrong uses phrase matches in full.** The gym membership has a
  similarity of 1.0 for "proof of address". An uploader can also steer the
  summary and the uses line with instructions in the content. In a test,
  such content got its fixed reply as the summary in 6 of 6 runs. The API
  stores and shows both as plain text, and never runs them.
- **The 0.56 threshold rests on a small set.** At 0.56, "utility bill" no
  longer finds the gas bill
  ([evidence](evaluation.md#the-similarity-threshold)).
- **Dense content can fail, or lose semantic search.** Content with many
  digits, CJK or emoji can exceed the summary model's context of 8192
  tokens under the 20,000-character cap. The upload then fails with `502`
  and stores nothing ([limits](configuration.md#document-limits)).
- **Near the cap, the last chunk is too long.** The ingest pipeline makes
  at most 100 chunks. For CJK or emoji content near the cap, about 40% of
  it goes into the last chunk. The embedding of that chunk sees only its
  start. Keyword search still sees all of the content.
- **A save that timed out can still complete.** The API answers `503`, but
  OpenSearch can still store the document. A retry can then store it
  twice.
- **A stray email reservation needs a manual fix.** The email gets `409`
  until an operator deletes the reservation
  ([logs](operations.md#logs)).
- **English only.** The `english` analyser and MiniLM are English models.
  Names and documents in other languages match less well.
- **Email uniqueness is global,** not per tenant.
- **One node and no backups.** OpenSearch runs as a single node, with no
  high availability and no snapshots.
- **A burst of large uploads can stop embeddings for a time.** The ML
  Commons memory circuit breaker trips at 85% of the 2 GiB heap. Uploads
  and searches then get `503` until the heap recovers. In a probe, that
  took over a minute.
- **A restart of OpenSearch alone gives `503` for a time.**
  OpenSearch starts again, and then ML Commons loads the embedding model
  again by itself. Until the load ends, searches, uploads and `/health`
  answer `503`. In a test, this took about 40 s in all: about 24 s until
  OpenSearch answered, then about 17 s for the model load. After a stop
  and a start (`make down`, `make up`), the API waits for the embedding
  model ([health](operations.md#health)).
- **A request can wait about 10 s after OpenSearch stops.** In that time,
  the API can wait until its timeout instead of a fast failure.
- **An interrupted first start can register the embedding model twice.**
  This occurs when a second `make up` starts in the first 2 s after the
  register call. The next start stops, and its message names both models
  and the calls that remove the extra model
  ([startup check](operations.md#startup-check)).
- **No read, update or delete endpoints, and no pagination.** No endpoint
  returns the `content` of a document after the upload.
- **Uploads are slow.** Each upload waits for two calls to the summary
  model. Ollama does one request at a time, so other uploads wait in a
  queue.

## Next steps

The tables give the next steps in priority order, from 1 to 25. Search
quality is first, because the brief's "address proof" example is the
weakest point. Then come API completeness, upload robustness, deployment,
and data and operations.

### Search quality

| # | What | Why | Why not now |
|---|---|---|---|
| 1 | A larger labelled set with more than one labeller, a synthetic seed dataset and a pass or fail search evaluation (`make test-eval`) | The 0.56 threshold has a margin of 0.005 or less on 25 documents. A larger set can calibrate it again | Labels take time. The scope cut removed this step |
| 2 | Query expansion with the summary model at search time | It covers queries that the uses line misses, for example a use that the summary model did not name at upload | It adds a model call of about 1 s to each search. A search now takes about 25 ms |
| 3 | A stronger embedding model | MiniLM does not know what a document is for | bge-m3 lost on every measure. A new model must beat MiniLM on the labelled set first |
| 4 | A curated synonym list for known phrases, for example "address proof" to "utility bill" | It is cheap and predictable for the phrases on the list | It covers only the phrases on the list, and someone must keep it up to date |
| 5 | A cross-encoder re-rank on a larger model | A cross-encoder reads the query and the text together | The MiniLM cross-encoder found "address proof" irrelevant to every document. A larger model needs its own test |
| 6 | `cross_fields` queries for clients and documents | A query with its words in different fields, for example "John neviswealth" or "Northgrid bill", gets no keyword match | It changes the score of every query and needs new tests |

### API completeness

| # | What | Why | Why not now |
|---|---|---|---|
| 7 | `GET /clients/{id}` and `GET /documents/{id}`, with a `Location` header on each `201` | A caller can read a full record, with the `content` of a document | The brief has three endpoints. Each new endpoint must keep the relation and email rules in code |
| 8 | Pagination, a result limit in the request, and match highlights | A caller can page through results and see why each one matched | They are not in the brief. The result counts are settings now |
| 9 | A score in each search item | A caller can see the strength of each result | It is not in the brief. The API writes the scores only to the `DEBUG` log |
| 10 | Search on `social_links` | The links are in the index already, so this is a change to the query only | It is not in the brief |

### Upload robustness

| # | What | Why | Why not now |
|---|---|---|---|
| 11 | Summaries in the background: a fast `201`, a summary state, and a new queue entry after a restart | Uploads become fast, and an Ollama outage does not stop them | It needs a queue, a new field and new tests |
| 12 | A limit on concurrent uploads, and an idempotency key on each upload | Ollama does one request at a time. A retry after a timeout can store a document twice | The brief has no load target |
| 13 | Summaries of long documents in sections, then one summary of the sections | It lifts the 20,000-character cap and the `502` for dense content | Each upload then needs more model calls |
| 14 | Chunks by paragraph, then by fixed length | Long, structured documents keep their sections in one chunk | The current documents are short |

### Deployment

No hosted instance exists. The brief lists a deployment with credentials
as a plus. We cut it from scope, because a public instance needs the
security design first, and that part is not built. The first step is
security; the second step is design option A, one server with the stack
(design section 8.6).

| # | What | Why | Why not now |
|---|---|---|---|
| 15 | Security first: the OpenSearch security plugin on, our own certificates (`make certs`), a least-privilege `nevis_app` user and `make test-deploy-smoke` | Client data needs protection at the API and in OpenSearch | Local development is faster without certificates. The scope cut removed this step |
| 16 | Option A: one EC2 instance with the stack, made by Terraform, with Caddy for public TLS and only port 443 open | It uses the stack that the tests prove. It is the cheapest and quickest option | It has no high availability. Growth needs a larger instance |
| 17 | Secrets from SSM Parameter Store or Secrets Manager | No secret goes into an image or into the instance data | There is no deployment yet |
| 18 | Managed AWS services: OpenSearch Service, Bedrock or SageMaker | They give high availability, backups and updates | The models move out of the cluster, so the embedding decision changes, and data goes to AWS model services |

### Data and operations

| # | What | Why | Why not now |
|---|---|---|---|
| 19 | Postgres as the system of record, and OpenSearch as the search index | Deletes, ownership, advisor scope and audit need relations | Two stores need a sync and a reindex job. The API has no deletes yet |
| 20 | Snapshots and more than one OpenSearch node | Backups and high availability | One node is enough for this scope |
| 21 | Versioned migration scripts | A version change then has a history, and needs no reset | Development uses `make clean` |
| 22 | Automatic cleanup of a stray email reservation | The API recovers without an operator | It needs careful tests for the edge cases in time |
| 23 | Email uniqueness per tenant, rate limits on creates, a tenant for each API key, and OAuth2 or OIDC | A global `409` can show clients across firms | There are no tenants or users yet |
| 24 | Prometheus metrics | Operators can see the load and the errors | The logs and `/health` are enough for this scope |
| 25 | Multilingual search, a newer Python, and the `faiss` vector engine | Other languages; Python past 3.12; millions of vectors | The set is English; opensearch-py tests only 3.12 and lower; the data is small |
