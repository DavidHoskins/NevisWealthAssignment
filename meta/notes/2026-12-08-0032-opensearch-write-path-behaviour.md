---
date: "2026-12-08"
type: note
ticket: "0032"
plan: meta/plans/2026-12-08-0032-opensearch-write-path-behaviour.md
---

# 0032: OpenSearch Write Path Behaviour

Hand-run on the dev stack (OpenSearch 3.10.1, opensearch-py 3.2.0) on
2026-12-08, on scratch resources (`spike-` names) built from the real
mapping and pipeline files. The before and after state is in
`meta/validations/2026-12-08-0032-opensearch-write-path-behaviour.md`; they
match.

## Summary

1. **Create through an alias with `refresh=wait_for`:** `201`, `result:
   created`, `_version` 1. `_index` in the response is the concrete index
   (`spike-clients-v1`), not the alias. There is no `forced_refresh` key
   (OpenSearch adds it only when it had to force a refresh). A `term`
   search straight after finds the record, including `JOHN.DOE@...` against
   a stored `John.Doe@...` (the lowercase normaliser). The control (the same
   create without `refresh`) is **not** found by a search straight after,
   so `wait_for` is what makes the record visible. A document gets its
   chunk and a 384-dimension vector.
2. **Duplicate `_create`:** `409`, `version_conflict_engine_exception`,
   reason `[<id>]: version conflict, document already exists (current
   version [1])`, on all three indices (the `documents` one goes through
   the ingest pipeline first and still answers `409`). opensearch-py raises
   `ConflictError` (`status_code` 409, `error`
   `'version_conflict_engine_exception'`). The originals are unchanged.
3. **Emails as IDs:** all nine addresses (`/`, `?`, `#`, `%2F`, non-ASCII,
   `+`, `*`, `&`/`=`, and a plain one) land as exactly that `_id`, and a
   `GET` with the same string finds each. opensearch-py percent-encodes
   each one (`a%2Fb%40x.com`, `a%252Fb%40x.com`, `zo%C3%AB%40b%C3%BCcher.de`
   ...); `*` is sent raw and still lands as `a*b@x.com`. Nothing reached
   another path and no other index appeared. The raw curl controls show
   what the encoding prevents: `a/b@x.com` is `400` (no handler),
   `a?b@x.com` is `400` (unrecognised parameter `b@x.com`), and
   `a#b@x.com` **is stored as `_id` `a`** (curl drops the fragment).
4. **Failing ingest pipeline:**
   - Model undeployed: **`400` `illegal_argument_exception`, "Model not
     ready yet. Please deploy the model first."**, so opensearch-py raises
     `RequestError`, not a 5xx error. Nothing is stored and `_count` is
     unchanged. A write without a pipeline (`client-emails`) still works.
   - Just after a restart: the window was hit. From 21.4 s after `docker
     compose restart`, OpenSearch answered: first `500`
     `status_exception` (for about 1 s, while the model API wasn't
     answering), then `400` `illegal_argument_exception` **while the model
     read `DEPLOYED`** (from 22.4 s), then the same `400` while it read
     `DEPLOYING` (from 31.2 s), until the first `201` at 38.5 s: **about
     17 s** of failed creates after OpenSearch first answered. 80 creates
     failed; none of their IDs is stored, and the count went up by exactly
     the five successes.
5. **A document at the cap:** `prose` (200 + 20,000 characters, 3,364
   words): 28 chunks, 1.82–1.89 s with `refresh=wait_for`. **`words` (the
   worst case: 10,100 one-letter words) fails: `500`
   `illegal_state_exception`, "The number of tokens produced by calling
   _analyze has exceeded the allowed maximum of [10000]"** in 0.04 s, and
   nothing is stored. `text_chunking` analyses the text with the index's
   `index.analyze.max_token_count` (default 10,000). On a scratch copy of
   the index with `index.analyze.max_token_count: 20000`, `words` is stored
   with 84 chunks (under `max_chunk_limit` 100) in 2.81–3.93 s. No chunk is
   over 150 words in any run, so there is no silent cut. The limit is a
   loud failure, not a silent one, but it rejects a document the API
   accepts (REVIEW, below).
6. **opensearch-py 3.2:** defaults `max_retries=3`,
   `retry_on_status=(502, 503, 504)`, `retry_on_timeout=False`, `timeout`
   10 s. With `max_retries=0`:
   - a timeout raises `ConnectionTimeout` (a `ConnectionError`, a
     `TransportError`), `status_code` `'TIMEOUT'`;
   - a refused connection raises `ConnectionError`, `status_code` `'N/A'`;
   - `500`, `502`, `503`, `504` and `429` raise a plain `TransportError`
     with the status as `status_code`;
   - the server sees exactly one request each time.

   With the app's current defaults, `502`, `503` and `504` reach the server
   **4 times** (three silent retries); `500` and `429` once; a slow answer
   isn't retried (`retry_on_timeout` is off), but with
   `retry_on_timeout=True` it is tried 4 times. **A `_create` that times
   out on the client (0.1 s) is applied anyway:** the document is found 2 s
   later.

### Outcomes and the status each maps to

| Outcome | Seen as (HTTP, error type) | opensearch-py raises | Maps to | Design |
|---|---|---|---|---|
| duplicate reservation | `409` `version_conflict_engine_exception` | `ConflictError` | `409`: the email is taken (5.6) | 3.1, 5.6 |
| duplicate client or document ID | `409` `version_conflict_engine_exception` | `ConflictError` | `503`: the API generates a fresh UUID, so a duplicate isn't the caller's conflict; with no transport retries it means a fault, logged at ERROR | 3.1, 3.2 |
| ingest pipeline fails: model undeployed | `400` `illegal_argument_exception` ("Model not ready yet") | `RequestError` | `503`: the body is valid by schema, the dependency isn't ready (1.3). A `400` from OpenSearch is never the caller's `400` | 3.2, 8.7 |
| ingest pipeline fails: restart window | `500` `status_exception` (~1 s), then `400` `illegal_argument_exception` (~16 s, model `DEPLOYED` then `DEPLOYING`) | `TransportError` (500), then `RequestError` | `503` (1.3) | 3.2, 8.7 |
| ingest pipeline fails: over 10,000 analyser tokens | `500` `illegal_state_exception` | `TransportError` (500) | `503` today (1.3); it won't pass on a retry, so the fix is the mapping setting (REVIEW) | 2.4, 3.2 |
| timeout | none (client side) | `ConnectionTimeout` (`status_code` `'TIMEOUT'`) | `503` (1.3), but the outcome is unknown: see the next row | 1.3 |
| timed-out write applied anyway | the document is stored 2 s after the client gave up | `ConnectionTimeout` | client save: keep the reservation (no compensating delete), log at ERROR, `503`; document save: `503`, and a retried upload can store the document twice (8.7) | 3.1, 3.2, 8.7 |
| refused connection | none | `ConnectionError` (`status_code` `'N/A'`) | `503` | 1.3 |
| `500`, `502`, `503`, `504`, `429` | that status | `TransportError` with that `status_code` | `503` (1.3: OpenSearch failures are `503`; `502` and `504` are Ollama's) | 1.3 |

Every failed create in questions 4 and 5 left nothing stored; "nothing is
stored" in 3.2 holds for every rejected write. It doesn't hold for a
timeout.

**Order of `except` clauses:** `ConnectionTimeout` is a subclass of
`ConnectionError`, so code that handles a timeout differently must catch it
first.

### The timeout default: 15 s

Rule (fixed in the plan): the slowest `words` run × 3, rounded up to a
whole multiple of 5 s, at least 10 s.

- `words` at the cap fails with the current mapping (0.04 s), so the rule
  uses the runs on the scratch index with the token limit raised: 3.93,
  2.81, 2.84 s. 3.93 × 3 = 11.8 → **15 s**.
- `prose` at the cap: 1.89, 1.85, 1.82 s (and 1.92, 1.77, 1.77 s on the
  raised-limit index), well inside it.
- An upload waits for the summary first (`SUMMARY_TIMEOUT_SECONDS`, 60)
  and then the save, so the worst case is about 75 s plus the client
  check. A `short` document takes 0.8–1.0 s, mostly `wait_for`'s refresh
  interval.

### REVIEW decisions

- **A timed-out `_create` is applied anyway** (question 6). Pre-decided by
  the orchestrator: the plan's option 1, "treat a timeout as outcome
  unknown". For the client save: keep the reservation (no compensating
  delete), log at ERROR as 3.4 does, return `503`; the worst case is a
  stray reservation, which 3.4 already accepts, never a duplicate email.
  For the document save: return `503`; a retried upload after a timeout
  can store the document twice (8.7). Recorded in design 3.1, 3.2 and 8.7
  and in tickets 0040 and 0043.
- **The analyser token limit rejects a document at the cap** (question 5).
  Not in the plan. Content of 20,000 characters can hold more than 10,000
  `standard` tokens only with very short words (one or two characters
  each); normal prose at the cap is about 3,400. The rejection is loud
  (`500`, nothing stored), so it isn't an ADR-0008 silent cut, but the API
  would accept the request and then fail it with `503` every time.
  Recommended fix: set `index.analyze.max_token_count` in the `documents`
  mapping (20,000 checked here; any value above about 10,100 covers the
  cap); the alternative is a lower content cap. Recorded in design 2.4; the
  mapping change is left for the user to place (0042 is the nearest
  ticket). The extra scratch index (`spike-documents-tokens-v1`) was
  needed to time `words`, which the timeout rule depends on.

### What the follow-up tickets take from this

- **0035:** default `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` = 15; with
  `max_retries=0` the server sees one request per call (measured), against
  four for a `502`/`503`/`504` today.
- **0037:** `DependencyUnavailable("opensearch")` covers every OpenSearch
  failure, including a `400` (`RequestError`) on a document write.
- **0039:** `ConflictError` on the reservation is the duplicate (`409`);
  every other `TransportError` is `DependencyUnavailable`. `ConflictError`
  on `clients/_create` isn't a duplicate email: `503`. A
  `ConnectionTimeout` on the client save means "outcome unknown", so the
  repository must let the service tell it apart (a distinct error, or the
  cause chained).
- **0040:** on a timed-out client save, keep the reservation and log at
  ERROR (client ID, masked email), then `503`; compensate only on other
  failures.
- **0042:** `RequestError`, `TransportError` (500) and `ConnectionError` on
  `documents/_create` are all `DependencyUnavailable` (`503`); nothing is
  stored on any of them except a timeout. The token limit needs the
  mapping setting above or a lower cap.
- **0043:** a save that times out returns `503` though the document may
  be stored; a retry can store it twice (8.7). The integration test for
  "model not deployed" expects OpenSearch's `400` to come back as `503`.

## Method

Every command ran in WSL Ubuntu through a script
(`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`). Scripts, bodies,
filters and probes are in the session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s32`,
`$S`). Each script sources `pre.sh` (in full in the validation file:
`exec 2>&1`, `set -o pipefail`, `S`, `REPO`, `OS`, `PY`, `run`, `make up`,
the `MODEL` lookup), then `wait.sh` (the recorded wait for `DEPLOYED`),
except the restart script. `run` prints the command, runs it with `eval`
and prints `(exit N)`. The output below is pasted as the scripts printed
it.

Curl and the JSON filters run in WSL. opensearch-py runs in the
`nevis-search-api:dev` image on the `nevis_search` network (`$PY`), whose
lock pins 3.2.0.

Deviations from the plan, all small:

- `pre.sh` gained `exec 2>&1` after the first run of question 3: WSL
  relays a script's stdout and stderr separately, and the opensearch-py
  log lines (stderr) were overwritten by the printed results (stdout) in
  the output file. The IDs were deleted and question 3 run again.
- `probe_client.py` failed on its first run: `AsyncTransport` builds its
  connections lazily, so `connection_pool.connections` was empty before the
  first request. `settings()` now awaits `transport._async_call()` first.
- `probe_timeout.py` takes the timeout and the ID as optional arguments,
  for the `timeout=0.02` rerun the plan allows. It wasn't needed: 0.1 s
  timed out.
- Question 5 added `spike-documents-tokens-v1` (above).
- `_cat/indices` `docs.count` counts nested Lucene documents (one per
  chunk vector plus the parent), so the document counts below use
  `_count`.

## 1 and 2: Create, Search, Duplicate

`p2.sh`, exit 0:

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

### set-up
$ python3 body.py pipeline documents-ingest $MODEL > ingest.json && python3 body.py pipeline documents-hybrid $MODEL > search.json && for n in client-emails clients documents; do python3 body.py mapping $n > $n.json; done; python3 -m json.tool ingest.json; python3 -m json.tool documents.json
{
    "description": "documents-ingest v1",
    "version": 1,
    "processors": [
        {
            "script": {
                "source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"
            }
        },
        {
            "text_chunking": {
                "algorithm": {
                    "fixed_token_length": {
                        "token_limit": 150,
                        "overlap_rate": 0.2
                    }
                },
                "field_map": {
                    "embedding_source": "embedding_chunks"
                }
            }
        },
        {
            "text_embedding": {
                "model_id": "s1MdTKIBsNrceW0Dntz3",
                "field_map": {
                    "embedding_chunks": "embedding_chunks_vector"
                }
            }
        },
        {
            "remove": {
                "field": "embedding_source"
            }
        }
    ]
}
{
    "settings": {
        "index": {
            "number_of_shards": 1,
            "number_of_replicas": 0,
            "knn": true,
            "default_pipeline": "spike-documents-ingest",
            "search": {
                "default_pipeline": "spike-documents-hybrid"
            }
        }
    },
    "mappings": {
        "dynamic": "strict",
        "_meta": {
            "schema_version": 1
        },
        "properties": {
            "id": {
                "type": "keyword"
            },
            "client_id": {
                "type": "keyword"
            },
            "title": {
                "type": "text",
                "analyzer": "english"
            },
            "content": {
                "type": "text",
                "analyzer": "english"
            },
            "summary": {
                "type": "text",
                "index": false
            },
            "created_at": {
                "type": "date"
            },
            "embedding_chunks": {
                "type": "text",
                "index": false
            },
            "embedding_chunks_vector": {
                "type": "nested",
                "properties": {
                    "knn": {
                        "type": "knn_vector",
                        "dimension": 384,
                        "method": {
                            "name": "hnsw",
                            "engine": "lucene",
                            "space_type": "cosinesimil"
                        }
                    }
                }
            }
        }
    },
    "aliases": {
        "spike-documents": {}
    }
}

(exit 0)

$ for k in short prose words; do python3 doc.py $k > $k.json; done; python3 -c "import json; [print(k, len(d[\"title\"]), len(d[\"content\"]), len((d[\"title\"] + \" \" + d[\"content\"]).split())) for k in (\"short\", \"prose\", \"words\") for d in [json.load(open(k + \".json\"))]]"
short 20 50 12
prose 200 20000 3364
words 200 20000 10100

(exit 0)

$ curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H "Content-Type: application/json" -d @ingest.json
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT $OS/_search/pipeline/spike-documents-hybrid -H "Content-Type: application/json" -d @search.json
{"acknowledged":true}
(exit 0)

$ for n in client-emails clients documents; do curl -s -XPUT $OS/spike-$n-v1 -H "Content-Type: application/json" -d @$n.json; echo; done
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-client-emails-v1"}
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-clients-v1"}
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-documents-v1"}

(exit 0)

$ curl -s "$OS/_cat/aliases/spike-*?v&s=alias"
alias               index                  filter routing.index routing.search is_write_index
spike-client-emails spike-client-emails-v1 -      -             -              -
spike-clients       spike-clients-v1       -      -             -              -
spike-documents     spike-documents-v1     -      -             -              -

(exit 0)

### question 1
$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/john.doe@neviswealth.com" -H "Content-Type: application/json" -d "{\"client_id\": \"00000000-0000-4000-8000-000000000101\"}"
{"_index":"spike-client-emails-v1","_id":"john.doe@neviswealth.com","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":0,"_primary_term":1}
HTTP 201

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000101?refresh=wait_for" -H "Content-Type: application/json" -d @client-1.json; curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d "{\"query\": {\"term\": {\"email\": \"JOHN.DOE@NEVISWEALTH.COM\"}}}" | python3 hits.py
{"_index":"spike-clients-v1","_id":"00000000-0000-4000-8000-000000000101","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":0,"_primary_term":1}
HTTP 201
total 1
'00000000-0000-4000-8000-000000000101' spike-clients-v1

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000102" -H "Content-Type: application/json" -d @client-2.json; curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d "{\"query\": {\"term\": {\"email\": \"maria.garcia@harbourlane.co.uk\"}}}" | python3 hits.py
{"_index":"spike-clients-v1","_id":"00000000-0000-4000-8000-000000000102","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":1,"_primary_term":1}
HTTP 201
total 0

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000201?refresh=wait_for" -H "Content-Type: application/json" -d @short.json; curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d "{\"_source\": false, \"query\": {\"term\": {\"client_id\": \"00000000-0000-4000-8000-000000000101\"}}}" | python3 hits.py
{"_index":"spike-documents-v1","_id":"00000000-0000-4000-8000-000000000201","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":0,"_primary_term":1}
HTTP 201
total 1
'00000000-0000-4000-8000-000000000201' spike-documents-v1

(exit 0)

$ curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000201 | python3 chunks.py
chunks 1 vectors 1 dims [384] max_words 12

(exit 0)

### question 2
$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/john.doe@neviswealth.com" -H "Content-Type: application/json" -d "{\"client_id\": \"00000000-0000-4000-8000-000000000103\"}"
{"error":{"root_cause":[{"type":"version_conflict_engine_exception","reason":"[john.doe@neviswealth.com]: version conflict, document already exists (current version [1])","index":"spike-client-emails-v1","shard":"0","index_uuid":"N_WeHlrxS9eNbvChgGfndg"}],"type":"version_conflict_engine_exception","reason":"[john.doe@neviswealth.com]: version conflict, document already exists (current version [1])","index":"spike-client-emails-v1","shard":"0","index_uuid":"N_WeHlrxS9eNbvChgGfndg"},"status":409}
HTTP 409

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000101?refresh=wait_for" -H "Content-Type: application/json" -d @client-2.json
{"error":{"root_cause":[{"type":"version_conflict_engine_exception","reason":"[00000000-0000-4000-8000-000000000101]: version conflict, document already exists (current version [1])","index":"spike-clients-v1","shard":"0","index_uuid":"EcRErAcYRTyJN1LyHnXYfA"}],"type":"version_conflict_engine_exception","reason":"[00000000-0000-4000-8000-000000000101]: version conflict, document already exists (current version [1])","index":"spike-clients-v1","shard":"0","index_uuid":"EcRErAcYRTyJN1LyHnXYfA"},"status":409}
HTTP 409

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000201?refresh=wait_for" -H "Content-Type: application/json" -d @prose.json
{"error":{"root_cause":[{"type":"version_conflict_engine_exception","reason":"[00000000-0000-4000-8000-000000000201]: version conflict, document already exists (current version [1])","index":"spike-documents-v1","shard":"0","index_uuid":"UnKwbQX7RFKHHcdIyCZRIw"}],"type":"version_conflict_engine_exception","reason":"[00000000-0000-4000-8000-000000000201]: version conflict, document already exists (current version [1])","index":"spike-documents-v1","shard":"0","index_uuid":"UnKwbQX7RFKHHcdIyCZRIw"},"status":409}
HTTP 409

(exit 0)

$ curl -s $OS/spike-client-emails/_doc/john.doe@neviswealth.com | python3 resp.py; curl -s $OS/spike-client-emails/_doc/john.doe@neviswealth.com | python3 -c "import json,sys; print(json.load(sys.stdin)[\"_source\"])"
{"_index": "spike-client-emails-v1", "_id": "john.doe@neviswealth.com", "_version": 1, "found": true, "_seq_no": 0}
{'client_id': '00000000-0000-4000-8000-000000000101'}

(exit 0)

$ curl -s $OS/spike-clients/_doc/00000000-0000-4000-8000-000000000101 | python3 resp.py; curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000201 | python3 resp.py; curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000201 | python3 chunks.py
{"_index": "spike-clients-v1", "_id": "00000000-0000-4000-8000-000000000101", "_version": 1, "found": true, "_seq_no": 0}
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000201", "_version": 1, "found": true, "_seq_no": 0}
chunks 1 vectors 1 dims [384] max_words 12

(exit 0)

$ $PY probe_errors.py conflict
client-emails ConflictError>TransportError>OpenSearchException>Exception status_code=409 error='version_conflict_engine_exception' root_cause=[{"type": "version_conflict_engine_exception", "reason": "[john.doe@neviswealth.com]: version conflict, document already exists (current version [1])", "index": "spike-client-emails-v1", "shard": "0", "index_uuid": "N_WeHlrxS9eNbvChgGfndg"}]
clients ConflictError>TransportError>OpenSearchException>Exception status_code=409 error='version_conflict_engine_exception' root_cause=[{"type": "version_conflict_engine_exception", "reason": "[00000000-0000-4000-8000-000000000101]: version conflict, document already exists (current version [1])", "index": "spike-clients-v1", "shard": "0", "index_uuid": "EcRErAcYRTyJN1LyHnXYfA"}]
documents ConflictError>TransportError>OpenSearchException>Exception status_code=409 error='version_conflict_engine_exception' root_cause=[{"type": "version_conflict_engine_exception", "reason": "[00000000-0000-4000-8000-000000000201]: version conflict, document already exists (current version [1])", "index": "spike-documents-v1", "shard": "0", "index_uuid": "UnKwbQX7RFKHHcdIyCZRIw"}]

(exit 0)
```

The duplicate document (`prose.json` under the short document's ID) was
refused with `409`, and the stored one still has the short document's one
chunk.

## 3: Email Addresses as IDs

The first run (`p3.sh`, exit 0) gave the same results as below, but the
opensearch-py log lines were lost: stderr overwrote stdout in the output
file. Its output, as written:

```
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/plain%40x.com?refresh=wait_for [status:201 request:0.182s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/plain%40x.com [statu'plain@x.com' created 'plain@x.com' get True True 00000000-0000-4000-8000-000000000301
'a/b@x.com' created 'a/b@x.com' get True True 00000000-0000-4000-8000-000000000302
'a?b@x.com' created 'a?b@x.com' get True True 00000000-0000-4000-8000-000000000303
'a#b@x.com' created 'a#b@x.com' get True True 00000000-0000-4000-8000-000000000304
'a%2Fb@x.com' created 'a%2Fb@x.com' get True True 00000000-0000-4000-8000-000000000305
'zoë@bücher.de' created 'zoë@bücher.de' get True True 00000000-0000-4000-8000-000000000306
'a+b@x.com' created 'a+b@x.com' get True True 00000000-0000-4000-8000-000000000307
'a*b@x.com' created 'a*b@x.com' get True True 00000000-0000-4000-8000-000000000308
'a&b=c@x.com' created 'a&b=c@x.com' get True True 00000000-0000-4000-8000-000000000309
all stored as sent: True
others: ['john.doe@neviswealth.com']

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a/b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-slash\"}"
{"error":"no handler found for uri [/spike-client-emails/_create/a/b@x.com] and method [PUT]"}
HTTP 400

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a?b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-query\"}"
{"error":{"root_cause":[{"type":"illegal_argument_exception","reason":"request [/spike-client-emails/_create/a] contains unrecognized parameter: [b@x.com]"}],"type":"illegal_argument_exception","reason":"request [/spike-client-emails/_create/a] contains unrecognized parameter: [b@x.com]"},"status":400}
HTTP 400

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a#b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-fragment\"}"
{"_index":"spike-client-emails-v1","_id":"a","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":10,"_primary_term":1}
HTTP 201

(exit 0)

$ curl -s -XPOST $OS/spike-client-emails/_refresh; echo; curl -s -XPOST $OS/spike-client-emails/_search -H "Content-Type: application/json" -d "{\"size\": 100, \"query\": {\"match_all\": {}}}" | python3 hits.py
{"_shards":{"total":1,"successful":1,"failed":0}}
total 11
'john.doe@neviswealth.com' spike-client-emails-v1
'plain@x.com' spike-client-emails-v1
'a/b@x.com' spike-client-emails-v1
'a?b@x.com' spike-client-emails-v1
'a#b@x.com' spike-client-emails-v1
'a%2Fb@x.com' spike-client-emails-v1
'zoë@bücher.de' spike-client-emails-v1
'a+b@x.com' spike-client-emails-v1
'a*b@x.com' spike-client-emails-v1
'a&b=c@x.com' spike-client-emails-v1
'a' spike-client-emails-v1

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*,client-emails*?v&h=index,docs.count&s=index"
index                  docs.count
client-emails-v1                0
spike-client-emails-v1         11
spike-clients-v1                2
spike-documents-v1              2

(exit 0)
```

The rerun (`p3b.sh`, exit 0), with `exec 2>&1`, first deletes everything
but Phase 2's reservation (`keep-john.json`). OpenSearch had restarted in
between (the WSL VM shut down while idle), hence `_primary_term` 2; `a` is
at `_version` 3 (created, deleted, created).

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ cat keep-john.json; curl -s -XPOST "$OS/spike-client-emails/_delete_by_query?refresh=true" -H "Content-Type: application/json" -d @keep-john.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(\"deleted\", d[\"deleted\"], \"failures\", d[\"failures\"])"; curl -s "$OS/spike-client-emails/_count"
{"query": {"bool": {"must_not": {"ids": {"values": ["john.doe@neviswealth.com"]}}}}}
deleted 10 failures []
{"count":1,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
(exit 0)

$ $PY probe_ids.py
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/plain%40x.com?refresh=wait_for [status:201 request:0.761s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/plain%40x.com [status:200 request:0.012s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a%2Fb%40x.com?refresh=wait_for [status:201 request:1.015s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a%2Fb%40x.com [status:200 request:0.008s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a%3Fb%40x.com?refresh=wait_for [status:201 request:1.019s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a%3Fb%40x.com [status:200 request:0.008s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a%23b%40x.com?refresh=wait_for [status:201 request:1.016s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a%23b%40x.com [status:200 request:0.006s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a%252Fb%40x.com?refresh=wait_for [status:201 request:1.023s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a%252Fb%40x.com [status:200 request:0.008s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/zo%C3%AB%40b%C3%BCcher.de?refresh=wait_for [status:201 request:1.015s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/zo%C3%AB%40b%C3%BCcher.de [status:200 request:0.007s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a%2Bb%40x.com?refresh=wait_for [status:201 request:1.022s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a%2Bb%40x.com [status:200 request:0.008s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a*b%40x.com?refresh=wait_for [status:201 request:1.019s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a*b%40x.com [status:200 request:0.009s]
opensearch: PUT http://opensearch:9200/spike-client-emails/_create/a%26b%3Dc%40x.com?refresh=wait_for [status:201 request:1.075s]
opensearch: GET http://opensearch:9200/spike-client-emails/_doc/a%26b%3Dc%40x.com [status:200 request:0.006s]
opensearch: POST http://opensearch:9200/spike-client-emails/_search [status:200 request:0.020s]
'plain@x.com' created 'plain@x.com' get True True 00000000-0000-4000-8000-000000000301
'a/b@x.com' created 'a/b@x.com' get True True 00000000-0000-4000-8000-000000000302
'a?b@x.com' created 'a?b@x.com' get True True 00000000-0000-4000-8000-000000000303
'a#b@x.com' created 'a#b@x.com' get True True 00000000-0000-4000-8000-000000000304
'a%2Fb@x.com' created 'a%2Fb@x.com' get True True 00000000-0000-4000-8000-000000000305
'zoë@bücher.de' created 'zoë@bücher.de' get True True 00000000-0000-4000-8000-000000000306
'a+b@x.com' created 'a+b@x.com' get True True 00000000-0000-4000-8000-000000000307
'a*b@x.com' created 'a*b@x.com' get True True 00000000-0000-4000-8000-000000000308
'a&b=c@x.com' created 'a&b=c@x.com' get True True 00000000-0000-4000-8000-000000000309
all stored as sent: True
others: ['john.doe@neviswealth.com']

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a/b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-slash\"}"
{"error":"no handler found for uri [/spike-client-emails/_create/a/b@x.com] and method [PUT]"}
HTTP 400

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a?b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-query\"}"
{"error":{"root_cause":[{"type":"illegal_argument_exception","reason":"request [/spike-client-emails/_create/a] contains unrecognized parameter: [b@x.com]"}],"type":"illegal_argument_exception","reason":"request [/spike-client-emails/_create/a] contains unrecognized parameter: [b@x.com]"},"status":400}
HTTP 400

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a#b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-fragment\"}"
{"_index":"spike-client-emails-v1","_id":"a","_version":3,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":30,"_primary_term":2}
HTTP 201

(exit 0)

$ curl -s -XPOST $OS/spike-client-emails/_refresh; echo; curl -s -XPOST $OS/spike-client-emails/_search -H "Content-Type: application/json" -d "{\"size\": 100, \"query\": {\"match_all\": {}}}" | python3 hits.py
{"_shards":{"total":1,"successful":1,"failed":0}}
total 11
'plain@x.com' spike-client-emails-v1
'a/b@x.com' spike-client-emails-v1
'a?b@x.com' spike-client-emails-v1
'a#b@x.com' spike-client-emails-v1
'a%2Fb@x.com' spike-client-emails-v1
'zoë@bücher.de' spike-client-emails-v1
'a+b@x.com' spike-client-emails-v1
'a*b@x.com' spike-client-emails-v1
'a&b=c@x.com' spike-client-emails-v1
'john.doe@neviswealth.com' spike-client-emails-v1
'a' spike-client-emails-v1

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*,client-emails*?v&h=index,docs.count&s=index"
index                  docs.count
client-emails-v1                0
spike-client-emails-v1         11
spike-clients-v1                2
spike-documents-v1             95

(exit 0)
```

`spike-documents-v1` shows 95 because `_cat/indices` counts nested
documents: by then it held 7 documents (the Phase 2 one and Phase 4's six
stored ones), 4 with 1 chunk and 3 with 28: 4 × 2 + 3 × 29 = 95. The
eighth, counted at the start of question 4, is `probe_timeout.py`'s
timed-out create.

## 5: A Document at the Cap

`p4.sh`, exit 0:

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ for k in short prose words; do for n in 1 2 3; do case $k in short) b=31;; prose) b=32;; words) b=33;; esac; id=00000000-0000-4000-8000-000000000$b$n; curl -s -o w.json -w "$k run $n HTTP %{http_code} %{time_total} s\n" -XPUT "$OS/spike-documents/_create/$id?refresh=wait_for" -H "Content-Type: application/json" -d @$k.json; python3 resp.py < w.json; curl -s $OS/spike-documents/_doc/$id | python3 chunks.py; done; done
short run 1 HTTP 201 0.995171 s
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000311", "_version": 1, "result": "created", "_seq_no": 1}
chunks 1 vectors 1 dims [384] max_words 12
short run 2 HTTP 201 0.946245 s
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000312", "_version": 1, "result": "created", "_seq_no": 2}
chunks 1 vectors 1 dims [384] max_words 12
short run 3 HTTP 201 0.812446 s
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000313", "_version": 1, "result": "created", "_seq_no": 3}
chunks 1 vectors 1 dims [384] max_words 12
prose run 1 HTTP 201 1.893911 s
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000321", "_version": 1, "result": "created", "_seq_no": 4}
chunks 28 vectors 28 dims [384] max_words 150
prose run 2 HTTP 201 1.852956 s
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000322", "_version": 1, "result": "created", "_seq_no": 5}
chunks 28 vectors 28 dims [384] max_words 150
prose run 3 HTTP 201 1.819443 s
{"_index": "spike-documents-v1", "_id": "00000000-0000-4000-8000-000000000323", "_version": 1, "result": "created", "_seq_no": 6}
chunks 28 vectors 28 dims [384] max_words 150
words run 1 HTTP 500 0.045921 s
ERROR 500 illegal_state_exception [["illegal_state_exception", "analyzer standard throws exception: The number of tokens produced by calling _analyze has exceeded the allowed maximum of [10000]. This limit can be set by changing the [index.analyze.max_token_count] index level setting."]]
found False
words run 2 HTTP 500 0.040858 s
ERROR 500 illegal_state_exception [["illegal_state_exception", "analyzer standard throws exception: The number of tokens produced by calling _analyze has exceeded the allowed maximum of [10000]. This limit can be set by changing the [index.analyze.max_token_count] index level setting."]]
found False
words run 3 HTTP 500 0.042776 s
ERROR 500 illegal_state_exception [["illegal_state_exception", "analyzer standard throws exception: The number of tokens produced by calling _analyze has exceeded the allowed maximum of [10000]. This limit can be set by changing the [index.analyze.max_token_count] index level setting."]]
found False

(exit 0)
```

To time `words` (the timeout rule needs it) and to check the fix, a second
scratch index, `spike-documents-tokens-v1` (alias
`spike-documents-tokens`), is the same `documents.json` with
`index.analyze.max_token_count: 20000`. `p4b.sh`, exit 0:

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ curl -s "$OS/spike-documents-v1/_settings?include_defaults=true&filter_path=**.analyze" ; echo
{"spike-documents-v1":{"defaults":{"index":{"analyze":{"max_token_count":"10000"}}}}}

(exit 0)

$ python3 -c "import json; b=json.load(open(\"documents.json\")); b[\"settings\"][\"index\"][\"analyze\"]={\"max_token_count\": 20000}; b[\"aliases\"]={\"spike-documents-tokens\": {}}; print(json.dumps(b))" > documents-tokens.json && python3 -c "import json; b=json.load(open(\"documents-tokens.json\")); print(b[\"settings\"], b[\"aliases\"])"
{'index': {'number_of_shards': 1, 'number_of_replicas': 0, 'knn': True, 'default_pipeline': 'spike-documents-ingest', 'search': {'default_pipeline': 'spike-documents-hybrid'}, 'analyze': {'max_token_count': 20000}}} {'spike-documents-tokens': {}}

(exit 0)

$ curl -s -XPUT $OS/spike-documents-tokens-v1 -H "Content-Type: application/json" -d @documents-tokens.json
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-documents-tokens-v1"}
(exit 0)

$ for n in 1 2 3; do id=00000000-0000-4000-8000-00000000034$n; curl -s -o w.json -w "words run $n HTTP %{http_code} %{time_total} s\n" -XPUT "$OS/spike-documents-tokens/_create/$id?refresh=wait_for" -H "Content-Type: application/json" -d @words.json; python3 resp.py < w.json; curl -s $OS/spike-documents-tokens/_doc/$id | python3 chunks.py; done
words run 1 HTTP 201 3.927332 s
{"_index": "spike-documents-tokens-v1", "_id": "00000000-0000-4000-8000-000000000341", "_version": 1, "result": "created", "_seq_no": 0}
chunks 84 vectors 84 dims [384] max_words 150
words run 2 HTTP 201 2.806941 s
{"_index": "spike-documents-tokens-v1", "_id": "00000000-0000-4000-8000-000000000342", "_version": 1, "result": "created", "_seq_no": 1}
chunks 84 vectors 84 dims [384] max_words 150
words run 3 HTTP 201 2.844515 s
{"_index": "spike-documents-tokens-v1", "_id": "00000000-0000-4000-8000-000000000343", "_version": 1, "result": "created", "_seq_no": 2}
chunks 84 vectors 84 dims [384] max_words 150

(exit 0)

$ for n in 1 2 3; do id=00000000-0000-4000-8000-00000000035$n; curl -s -o w.json -w "prose run $n HTTP %{http_code} %{time_total} s\n" -XPUT "$OS/spike-documents-tokens/_create/$id?refresh=wait_for" -H "Content-Type: application/json" -d @prose.json; python3 resp.py < w.json; curl -s $OS/spike-documents-tokens/_doc/$id | python3 chunks.py; done
prose run 1 HTTP 201 1.922037 s
{"_index": "spike-documents-tokens-v1", "_id": "00000000-0000-4000-8000-000000000351", "_version": 1, "result": "created", "_seq_no": 3}
chunks 28 vectors 28 dims [384] max_words 150
prose run 2 HTTP 201 1.768863 s
{"_index": "spike-documents-tokens-v1", "_id": "00000000-0000-4000-8000-000000000352", "_version": 1, "result": "created", "_seq_no": 4}
chunks 28 vectors 28 dims [384] max_words 150
prose run 3 HTTP 201 1.769134 s
{"_index": "spike-documents-tokens-v1", "_id": "00000000-0000-4000-8000-000000000353", "_version": 1, "result": "created", "_seq_no": 5}
chunks 28 vectors 28 dims [384] max_words 150
```

84 chunks matches the plan's estimate (10,102 tokens, a step of 120),
under `max_chunk_limit` (100). The longest chunk is 150 words in every
shape, never more.

## 6: opensearch-py Exceptions and Retries

`p5.sh`, exit 0. `probe_client.py` failed (an empty connection pool before
the first request, see Method); `probe_timeout.py` ran:

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ $PY probe_client.py
Traceback (most recent call last):
  File "/s/probe_client.py", line 80, in <module>
    asyncio.run(main())
  File "/usr/local/lib/python3.12/asyncio/runners.py", line 195, in run
    return runner.run(main)
           ^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/asyncio/runners.py", line 118, in run
    return self._loop.run_until_complete(task)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/asyncio/base_events.py", line 691, in run_until_complete
    return future.result()
           ^^^^^^^^^^^^^^^
  File "/s/probe_client.py", line 69, in main
    print(label, settings(client))
                 ^^^^^^^^^^^^^^^^
  File "/s/probe_client.py", line 40, in settings
    connection = transport.connection_pool.connections[0]
                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^
IndexError: list index out of range

(exit 1)

$ $PY probe_timeout.py
create raised ConnectionTimeout status_code='TIMEOUT' after 0.10 s
0.1 s: found False
2.1 s: found True
12.2 s: found True

(exit 0)
```

The `prose` create gave up on the client after 0.1 s; OpenSearch went on
and stored it (found at 2.1 s).

`p5b.sh`, exit 0, with `settings()` fixed:

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ grep -n -A4 "^async def settings" probe_client.py
38:async def settings(client):
39-    transport = client.transport
40-    await transport._async_call()
41-    connection = transport.connection_pool.connections[0]
42-    return (f"max_retries={transport.max_retries} retry_on_timeout={transport.retry_on_timeout} "

(exit 0)

$ $PY probe_client.py
app-default max_retries=3 retry_on_timeout=False retry_on_status=(502, 503, 504) timeout=10
strict max_retries=0 retry_on_timeout=False retry_on_status=(502, 503, 504) timeout=1
default-retries-timeout-1 max_retries=3 retry_on_timeout=False retry_on_status=(502, 503, 504) timeout=1
retry-on-timeout max_retries=3 retry_on_timeout=True retry_on_status=(502, 503, 504) timeout=1
strict-refused max_retries=0 retry_on_timeout=False retry_on_status=(502, 503, 504) timeout=1
strict GET /slow: ConnectionTimeout>ConnectionError>TransportError>OpenSearchException status_code='TIMEOUT' error=''; requests seen 1; 1.00 s
app-default GET /slow: ok; requests seen 1; 3.01 s
strict GET /status/500: TransportError>OpenSearchException>Exception>BaseException status_code=500 error='fake_error'; requests seen 1; 0.01 s
app-default GET /status/500: TransportError>OpenSearchException>Exception>BaseException status_code=500 error='fake_error'; requests seen 1; 0.00 s
strict GET /status/502: TransportError>OpenSearchException>Exception>BaseException status_code=502 error='fake_error'; requests seen 1; 0.00 s
app-default GET /status/502: TransportError>OpenSearchException>Exception>BaseException status_code=502 error='fake_error'; requests seen 4; 0.02 s
strict GET /status/503: TransportError>OpenSearchException>Exception>BaseException status_code=503 error='fake_error'; requests seen 1; 0.00 s
app-default GET /status/503: TransportError>OpenSearchException>Exception>BaseException status_code=503 error='fake_error'; requests seen 4; 0.02 s
strict GET /status/504: TransportError>OpenSearchException>Exception>BaseException status_code=504 error='fake_error'; requests seen 1; 0.00 s
app-default GET /status/504: TransportError>OpenSearchException>Exception>BaseException status_code=504 error='fake_error'; requests seen 4; 0.02 s
strict GET /status/429: TransportError>OpenSearchException>Exception>BaseException status_code=429 error='fake_error'; requests seen 1; 0.00 s
app-default GET /status/429: TransportError>OpenSearchException>Exception>BaseException status_code=429 error='fake_error'; requests seen 1; 0.00 s
default-retries-timeout-1 GET /slow: ConnectionTimeout>ConnectionError>TransportError>OpenSearchException status_code='TIMEOUT' error=''; requests seen 1; 1.00 s
retry-on-timeout GET /slow: ConnectionTimeout>ConnectionError>TransportError>OpenSearchException status_code='TIMEOUT' error=''; requests seen 4; 4.01 s
strict-refused GET /: ConnectionError>TransportError>OpenSearchException>Exception status_code='N/A' error="Cannot connect to host 127.0.0.1:9298 ssl:default [Connect call failed ('127.0.0.1', 9298)]"; requests seen 0; 0.00 s
```

The fake server (in the same container) can't be told from a cluster by
the client; it answers a 3 s `/slow` with `200`, and `/status/<n>` with
`<n>` and an OpenSearch-shaped error body. The app's default (10 s)
outlasts `/slow`, so `app-default` gets `ok`.

## 4: A Failing Ingest Pipeline

### Part A: the model undeployed

`p6a.sh`, exit 0. It also sources `redeploy.sh`, a trap that deploys the
model again on exit if it doesn't read `DEPLOYED` (its last line shows it
wasn't needed):

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ curl -s "$OS/spike-documents/_count"
{"count":8,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/$MODEL/_undeploy
{"cR47DiLnRu6Yo-9IYlpdIQ":{"stats":{"s1MdTKIBsNrceW0Dntz3":"undeployed"}}}
(exit 0)

$ for i in $(seq 60); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = UNDEPLOYED ] && break; sleep 1; done; echo $s
UNDEPLOYED

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000401?refresh=wait_for" -H "Content-Type: application/json" -d @short.json
{"error":{"root_cause":[{"type":"illegal_argument_exception","reason":"Model not ready yet. Please deploy the model first."}],"type":"illegal_argument_exception","reason":"Model not ready yet. Please deploy the model first."},"status":400}
HTTP 400

(exit 0)

$ $PY probe_errors.py ingest 00000000-0000-4000-8000-000000000402
documents RequestError>TransportError>OpenSearchException>Exception status_code=400 error='illegal_argument_exception' root_cause=[{"type": "illegal_argument_exception", "reason": "Model not ready yet. Please deploy the model first."}]
client-emails created spike-client-emails-v1 ingest-check@x.com created

(exit 0)

$ for id in 00000000-0000-4000-8000-000000000401 00000000-0000-4000-8000-000000000402; do curl -s -w " HTTP %{http_code}\n" $OS/spike-documents/_doc/$id; done; curl -s "$OS/spike-documents/_count"
{"_index":"spike-documents-v1","_id":"00000000-0000-4000-8000-000000000401","found":false} HTTP 404
{"_index":"spike-documents-v1","_id":"00000000-0000-4000-8000-000000000402","found":false} HTTP 404
{"count":8,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
(exit 0)

$ T=$(curl -s -XPOST $OS/_plugins/_ml/models/$MODEL/_deploy | python3 -c "import json,sys; print(json.load(sys.stdin)[\"task_id\"])"); for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/tasks/$T | python3 -c "import json,sys; print(json.load(sys.stdin).get(\"state\"))"); case $s in COMPLETED|FAILED) break;; esac; sleep 2; done; echo task $T $s
task OyY3U6IBorPi7g9HFf8Z COMPLETED

(exit 0)

$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $s
DEPLOYED

(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000403?refresh=wait_for" -H "Content-Type: application/json" -d @short.json
{"_index":"spike-documents-v1","_id":"00000000-0000-4000-8000-000000000403","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":8,"_primary_term":3}
HTTP 201

(exit 0)

trap: model s1MdTKIBsNrceW0Dntz3 reads DEPLOYED
```

### Part B: just after a restart

`p6b.sh`, exit 0. It skips `wait.sh` and sources `redeploy.sh`:

```
$ curl -s "$OS/spike-documents/_count"
{"count":9,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
(exit 0)

$ cd "$REPO" && docker compose restart opensearch; cd "$S"
 Container nevis-opensearch-1  Restarting
 Container nevis-opensearch-1  Started

(exit 0)

$ start=$(date +%s.%N); prev=""; ok=0; n=0; : > failed.txt; while [ $ok -lt 5 ]; do n=$((n+1)); id=$(printf "00000000-0000-4000-8000-%012d" $((500000+n))); code=$(curl -s -m 10 -o w.json -w "%{http_code}" -XPUT "$OS/spike-documents/_create/$id?refresh=wait_for" -H "Content-Type: application/json" -d @short.json); err=$(python3 errtype.py < w.json); state=$(curl -s -m 5 $OS/_plugins/_ml/models/$MODEL | python3 state.py); now=$(python3 -c "import time; print(f\"{time.time() - $start:.1f}\")"); cur="$code $err $state"; [ "$cur" != "$prev" ] && echo "$now s attempt $n $id: HTTP $cur"; prev=$cur; if [ "$code" = 201 ]; then ok=$((ok+1)); else ok=0; echo $id >> failed.txt; fi; [ "${now%.*}" -ge 300 ] && break; sleep 0.25; done; echo attempts $n failed $(wc -l < failed.txt)
0.2 s attempt 1 00000000-0000-4000-8000-000000500001: HTTP 000 ok -
21.4 s attempt 49 00000000-0000-4000-8000-000000500049: HTTP 500 status_exception None
22.4 s attempt 51 00000000-0000-4000-8000-000000500051: HTTP 400 illegal_argument_exception DEPLOYED
31.2 s attempt 68 00000000-0000-4000-8000-000000500068: HTTP 400 illegal_argument_exception DEPLOYING
38.5 s attempt 81 00000000-0000-4000-8000-000000500081: HTTP 201 ok DEPLOYED
attempts 85 failed 80

(exit 0)

$ python3 -c "import json; print(json.dumps({\"ids\": [l.strip() for l in open(\"failed.txt\")]}))" > mget.json; curl -s -XPOST $OS/spike-documents/_mget -H "Content-Type: application/json" -d @mget.json | python3 -c "import json,sys; d=json.load(sys.stdin)[\"docs\"]; print(len(d), \"failed ids\", sum(x.get(\"found\", False) for x in d), \"found\")"
80 failed ids 0 found

(exit 0)

$ curl -s "$OS/spike-documents/_count"
{"count":14,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
(exit 0)

$ cd "$REPO" && make ps; cd "$S"
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          57 seconds ago   Up 54 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago      Up 2 minutes (healthy)    127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago      Up 44 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

trap: model s1MdTKIBsNrceW0Dntz3 reads DEPLOYED
```

Reading the transitions:

- `000 ok -` (attempts 1–48): OpenSearch not answering. The `ok` is
  stale: curl writes nothing to `w.json` when it can't connect, so
  `errtype.py` read the last file Phase 4 left. `-` is the true signal.
- `500 status_exception None` (attempts 49–50, about 1 s): the document
  API answered and the model API returned an error without
  `model_state`. The reason text wasn't recorded; the loop records only
  the type.
- `400 illegal_argument_exception DEPLOYED` (from 22.4 s) and `DEPLOYING`
  (from 31.2 s): the window 8.7 describes, with the model reading
  `DEPLOYED` for its first 9 s. The type matches part A's ("Model not
  ready yet"); the reason text wasn't recorded.
- `201` from 38.5 s, five in a row. 9 + 5 = 14, the final count; none of
  the 80 failed IDs is stored.

## Bodies, Filters and Probes

All in `$S`, as run.

`models-query.json`:

```json
{"size": 100, "query": {"bool": {"must_not": {"exists": {"field": "chunk_number"}}}}, "_source": ["name", "model_state"]}
```

`keep-john.json`:

```json
{"query": {"bool": {"must_not": {"ids": {"values": ["john.doe@neviswealth.com"]}}}}}
```

`client-1.json`:

```json
{"id": "00000000-0000-4000-8000-000000000101", "first_name": "John", "last_name": "Doe", "email": "John.Doe@NevisWealth.com", "description": null, "social_links": []}
```

`client-2.json`:

```json
{"id": "00000000-0000-4000-8000-000000000102", "first_name": "Maria", "last_name": "Garcia", "email": "maria.garcia@harbourlane.co.uk", "description": null, "social_links": []}
```

`body.py`:

```python
import json, sys
from pathlib import Path

RESOURCES = Path("/mnt/f/Nevis - Backend Home Assignment/app/bootstrap/resources")
kind, name = sys.argv[1], sys.argv[2]
if kind == "pipeline":
    text = (RESOURCES / "pipelines" / f"{name}.v1.json").read_text(encoding="utf-8")
    print(json.dumps(json.loads(text.replace("<MODEL_ID>", sys.argv[3]))))
else:
    body = json.loads((RESOURCES / "mappings" / f"{name}.v1.json").read_text(encoding="utf-8"))
    index = body["settings"]["index"]
    if "default_pipeline" in index:
        index["default_pipeline"] = "spike-" + index["default_pipeline"]
        index["search"]["default_pipeline"] = "spike-" + index["search"]["default_pipeline"]
    body["aliases"] = {f"spike-{name}": {}}
    print(json.dumps(body))
```

`doc.py`:

```python
import json, sys

PARAGRAPH = (
    "The client transferred 12,500.00 GBP from account GB29 NWBK 6016 1331 9268 19 "
    "to the joint savings account on 3 March, as agreed at the annual review. "
    "The advisor noted that the remaining balance covers the planned house purchase, "
    "and that the pension contributions stay unchanged until the next tax year. "
)
kind = sys.argv[1]
if kind == "short":
    title, content = "Spike short document", "A one-line note saved to time the ingest pipeline."
elif kind == "prose":
    title, content = ("Annual review notes " * 10)[:200], (PARAGRAPH * 80)[:20000]
else:
    title, content = ("t " * 100)[:200], ("a " * 10000)[:20000]
print(json.dumps({
    "id": "00000000-0000-4000-8000-000000000200",
    "client_id": "00000000-0000-4000-8000-000000000101",
    "title": title,
    "content": content,
    "summary": "A fixed summary sentence for the spike.",
    "created_at": "2026-12-08T00:00:00Z",
}))
```

`model_id.py` and `state.py`: in the validation file.

`resp.py`:

```python
import json, sys
raw = sys.stdin.read()
try:
    d = json.loads(raw)
except ValueError:
    print("NO-JSON", repr(raw[:200]))
    sys.exit(0)
if "error" in d:
    e = d["error"]
    if isinstance(e, dict):
        causes = [(c.get("type"), c.get("reason")) for c in e.get("root_cause", [])]
        print("ERROR", d.get("status"), e.get("type"), json.dumps(causes))
    else:
        print("ERROR", d.get("status"), e)
else:
    keys = ("_index", "_id", "_version", "result", "found", "forced_refresh", "_seq_no")
    print(json.dumps({k: d[k] for k in keys if k in d}))
```

`errtype.py`:

```python
import json, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    print("-")
    sys.exit(0)
e = d.get("error")
print("ok" if e is None else (e.get("type") if isinstance(e, dict) else str(e)))
```

`chunks.py`:

```python
import json, sys
d = json.load(sys.stdin)
if not d.get("found"):
    print("found", d.get("found"))
    sys.exit(0)
s = d["_source"]
chunks, vectors = s.get("embedding_chunks", []), s.get("embedding_chunks_vector", [])
print("chunks", len(chunks), "vectors", len(vectors),
      "dims", sorted({len(v["knn"]) for v in vectors}),
      "max_words", max((len(c.split()) for c in chunks), default=0))
```

`hits.py`:

```python
import json, sys
d = json.load(sys.stdin)
if "error" in d:
    print("ERROR", d.get("status"), d["error"].get("type"))
    sys.exit(0)
print("total", d["hits"]["total"]["value"])
for h in d["hits"]["hits"]:
    print(repr(h["_id"]), h["_index"])
```

`redeploy.sh` (sourced by both question 4 scripts):

```bash
redeploy() {
  s=$(curl -s -m 5 $OS/_plugins/_ml/models/$MODEL | python3 state.py)
  echo "trap: model $MODEL reads $s"
  if [ "$s" != DEPLOYED ]; then
    for i in $(seq 60); do curl -s -m 5 $OS >/dev/null && break; sleep 2; done
    echo "trap: deploy $(curl -s -XPOST $OS/_plugins/_ml/models/$MODEL/_deploy)"
    for i in $(seq 180); do s=$(curl -s -m 5 $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 2; done
    echo "trap: model $MODEL reads $s"
  fi
}
trap redeploy EXIT
```

`probe_errors.py`:

```python
import asyncio, json, sys
from opensearchpy import AsyncOpenSearch, TransportError


def describe(error):
    chain = ">".join(c.__name__ for c in type(error).__mro__[:4])
    info = error.info
    root = info.get("error", {}).get("root_cause") if isinstance(info, dict) else repr(info)
    return f"{chain} status_code={error.status_code!r} error={error.error!r} root_cause={json.dumps(root)}"


async def attempt(client, label, **kwargs):
    try:
        result = await client.create(**kwargs)
        print(label, "created", result["_index"], result["_id"], result["result"])
    except TransportError as error:
        print(label, describe(error))


async def main(mode):
    short = json.load(open("short.json", encoding="utf-8"))
    client2 = json.load(open("client-2.json", encoding="utf-8"))
    async with AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0) as client:
        if mode == "conflict":
            await attempt(client, "client-emails", index="spike-client-emails",
                          id="john.doe@neviswealth.com",
                          body={"client_id": "00000000-0000-4000-8000-000000000103"})
            await attempt(client, "clients", index="spike-clients",
                          id="00000000-0000-4000-8000-000000000101", body=client2,
                          refresh="wait_for")
            await attempt(client, "documents", index="spike-documents",
                          id="00000000-0000-4000-8000-000000000201", body=short,
                          refresh="wait_for")
        else:
            await attempt(client, "documents", index="spike-documents", id=sys.argv[2],
                          body=short, refresh="wait_for")
            await attempt(client, "client-emails", index="spike-client-emails",
                          id="ingest-check@x.com",
                          body={"client_id": "00000000-0000-4000-8000-000000000104"})


asyncio.run(main(sys.argv[1]))
```

`probe_ids.py`:

```python
import asyncio, logging
from opensearchpy import AsyncOpenSearch

logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
IDS = ["plain@x.com", "a/b@x.com", "a?b@x.com", "a#b@x.com", "a%2Fb@x.com",
       "zoë@bücher.de", "a+b@x.com", "a*b@x.com", "a&b=c@x.com"]


async def main():
    async with AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0) as client:
        for n, email in enumerate(IDS, 1):
            created = await client.create(
                index="spike-client-emails", id=email,
                body={"client_id": f"00000000-0000-4000-8000-{300 + n:012d}"},
                refresh="wait_for",
            )
            got = await client.get(index="spike-client-emails", id=email)
            print(repr(email), created["result"], repr(created["_id"]),
                  "get", got["found"], got["_id"] == email, got["_source"]["client_id"])
        found = await client.search(
            index="spike-client-emails", body={"size": 100, "query": {"match_all": {}}}
        )
        stored = {h["_id"] for h in found["hits"]["hits"]}
        print("all stored as sent:", set(IDS) <= stored)
        print("others:", sorted(stored - set(IDS)))


asyncio.run(main())
```

`probe_client.py` (as in `p5b.sh`):

```python
import asyncio, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from opensearchpy import AsyncOpenSearch, TransportError

seen = {}


class Fake(BaseHTTPRequestHandler):
    def do_GET(self):
        seen[self.path] = seen.get(self.path, 0) + 1
        if self.path == "/slow":
            time.sleep(3)
            status = 200
        else:
            status = int(self.path.rsplit("/", 1)[1])
        body = json.dumps({"error": {"type": "fake_error", "reason": f"fake {status}"},
                           "status": status}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


def describe(error):
    chain = ">".join(c.__name__ for c in type(error).__mro__[:4])
    return f"{chain} status_code={error.status_code!r} error={error.error!r}"


async def settings(client):
    transport = client.transport
    await transport._async_call()
    connection = transport.connection_pool.connections[0]
    return (f"max_retries={transport.max_retries} retry_on_timeout={transport.retry_on_timeout} "
            f"retry_on_status={transport.retry_on_status} timeout={getattr(connection, 'timeout', None)}")


async def call(label, client, path):
    seen.clear()
    started = time.monotonic()
    try:
        await client.transport.perform_request("GET", path)
        outcome = "ok"
    except TransportError as error:
        outcome = describe(error)
    print(f"{label} GET {path}: {outcome}; requests seen {seen.get(path, 0)}; "
          f"{time.monotonic() - started:.2f} s")


async def main():
    server = QuietServer(("127.0.0.1", 9299), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    fake = "http://127.0.0.1:9299"
    clients = {
        "app-default": AsyncOpenSearch(hosts=[fake]),
        "strict": AsyncOpenSearch(hosts=[fake], max_retries=0, timeout=1),
        "default-retries-timeout-1": AsyncOpenSearch(hosts=[fake], timeout=1),
        "retry-on-timeout": AsyncOpenSearch(hosts=[fake], timeout=1, retry_on_timeout=True),
        "strict-refused": AsyncOpenSearch(hosts=["http://127.0.0.1:9298"], max_retries=0, timeout=1),
    }
    for label, client in clients.items():
        print(label, await settings(client))
    for path in ["/slow", "/status/500", "/status/502", "/status/503", "/status/504", "/status/429"]:
        for label in ("strict", "app-default"):
            await call(label, clients[label], path)
    for label in ("default-retries-timeout-1", "retry-on-timeout"):
        await call(label, clients[label], "/slow")
    await call("strict-refused", clients["strict-refused"], "/")
    for client in clients.values():
        await client.close()


asyncio.run(main())
```

`probe_timeout.py`:

```python
import asyncio, json, sys, time
from opensearchpy import AsyncOpenSearch, TransportError

DOC_ID = sys.argv[2] if len(sys.argv) > 2 else "00000000-0000-4000-8000-000000000601"
TIMEOUT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.1


async def main():
    body = json.load(open("prose.json", encoding="utf-8"))
    async with (
        AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0, timeout=TIMEOUT) as hasty,
        AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0) as reader,
    ):
        started = time.monotonic()
        try:
            await hasty.create(index="spike-documents", id=DOC_ID, body=body, refresh="wait_for")
            print(f"create returned after {time.monotonic() - started:.2f} s: no timeout")
        except TransportError as error:
            print(f"create raised {type(error).__name__} status_code={error.status_code!r} "
                  f"after {time.monotonic() - started:.2f} s")
        for pause in (0, 2, 10):
            await asyncio.sleep(pause)
            got = await reader.get(index="spike-documents", id=DOC_ID, ignore=404)
            print(f"{time.monotonic() - started:.1f} s: found {got.get('found')}")


asyncio.run(main())
```
