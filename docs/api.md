# API

The API has three business endpoints and a health endpoint. Swagger UI at
http://127.0.0.1:8000/docs shows each request, response and status code.
This document gives the rules that Swagger does not show. The examples use
the data from `make seed` (see the [quick start](../QUICKSTART.md)).

## Authentication

The business endpoints need the header `X-API-Key: <key>`. `/docs`,
`/openapi.json` and `/health` do not need it. `API_KEYS` holds one or more
API keys, with a comma between them. A missing or wrong API key gets `401`,
with `WWW-Authenticate: ApiKey` and the detail `Missing or invalid API key`
([configuration](configuration.md#authentication)).

## Clients

`POST /clients` creates a client. The API returns `201` and the client.
Search finds the new client at once. `make seed` sends this request:

    curl -X POST http://127.0.0.1:8000/clients \
      -H "X-API-Key: <key>" -H "Content-Type: application/json" \
      -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com",
           "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'

```json
{"id": "39c73143-…", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com",
 "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}
```

The input rules are stricter than the brief. A request that breaks a rule
gets `422`. The API removes the spaces at the start and the end of each
text field before it checks the rules.

| Field | Rule |
|---|---|
| `first_name`, `last_name` | Required. 1 to 100 characters. No control characters. |
| `email` | Required. A valid email address of at most 254 characters. The API does not check that the domain receives email. |
| `description` | Optional. At most 2000 characters. An empty value becomes `null`. |
| `social_links` | Optional. At most 10 links. Each link is an `http` or `https` URL with a host, at most 2048 characters. No spaces, backslashes, control characters or invisible characters. For example, `@johndoe` gets `422`. |
| Any other field | Not permitted. |

The API keeps the email as it was sent. Each email is unique, and the case
of the letters does not change this. After `make seed`, the request above
gets `409` with the detail `A client with this email already exists`. A
request with `John.Doe@NevisWealth.com` gets the same `409`. The response
does not show the email or an ID. If OpenSearch fails, the API returns
`503` ([a stray email reservation](operations.md#logs)).

## Documents

`POST /clients/{client_id}/documents` uploads a document for a client. The
summary model writes a summary of the document. Then the API stores the
document and returns `201`, with the document and its `summary`. Search
finds the new document at once.

`make seed` uploads this bill for Anika Patel. Her `id` is in the output of
`make seed`. After `make seed`, this request stores a second copy of the
bill.

    curl -X POST http://127.0.0.1:8000/clients/<client_id>/documents \
      -H "X-API-Key: <key>" -H "Content-Type: application/json" \
      -d '{"title": "Electricity bill, March 2026", "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."}'

```json
{"id": "0232b24a-…", "client_id": "bc168d6a-…", "title": "Electricity bill, March 2026",
 "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.",
 "created_at": "2026-12-08T23:31:59.583193Z", "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and a total amount due of £103.43, collected by direct debit on 15 April 2026."}
```

Each upload makes two calls to the summary model:

1. The summary model writes a summary of 2 to 3 sentences.
2. The summary model writes a uses line: a list of the uses of the
   document, for example "proof of payment, proof of address". The API
   keeps up to 5 uses phrases.

The ingest pipeline divides the title and the content into chunks of 150
tokens. A token is about one English word. Hyphens and slashes also split
words and numbers. In Chinese text, a token is one character. The ingest
pipeline also makes one chunk for each uses phrase. The embedding model
makes an embedding for each chunk. The API never returns the uses line
([the uses line](configuration.md#the-uses-line)).

The summary model writes the summary during the request, so an upload takes
some seconds. A one-page bill takes about 5 to 8 s. A document at the full
context of the summary model takes up to about 50 s. Ollama does one
request at a time, so an upload can also wait for other uploads.

A client ID that is not a known client gets `404` with the detail `Client
not found`. A client ID that is not a lowercase UUID with hyphens gets the
same `404`. If a call to the summary model fails, the API stores nothing
([status codes](#errors), [limits](configuration.md#document-limits)).

## Search

`GET /search?q=` searches clients and documents at the same time. It
returns one ranked array, or `[]` when nothing matches. Each item has a
`type`, `client` or `document`, and the record in a field with the same
name. A document item has no `content`.

The rules for `q`:

- The API normalises `q` to NFKC and removes the spaces at the start and
  the end.
- `q` must not be blank, and it must not contain control characters.
- `q` has at most `SEARCH_QUERY_MAX_CHARS` (256) characters and
  `SEARCH_QUERY_MAX_TERMS` (10) words.
- A `q` that breaks a rule gets `422`.

Clients match on the name and the email. A match can be exact, a whole
word, a prefix, a word with one or two typos, or a part of a word. Clients
also match on the words of the description. Keyword search is the only
search for clients.

Search returns a document when keyword search or semantic search finds it:

- **Keyword search:** the title or the content holds the words of the
  query. Stopwords such as "in" do not count. A query of one or two words
  needs all of its words. A longer query needs three quarters of its words,
  rounded down. The words must be in the same field.
- **Semantic search:** one chunk of the document reaches a similarity of
  `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.56) with `q`. The chunks are the
  title and the content in parts, and one chunk for each uses phrase. The
  threshold applies only to semantic search.

We tuned the threshold on a small set of 25 documents and 22 queries. Its
margin is 0.005 or less
([evaluation](evaluation.md#the-similarity-threshold)). To rank the
documents, the search pipeline normalises the two scores and combines
them: 0.3 for keyword search and 0.7 for semantic search.

The API merges up to `SEARCH_MAX_CLIENTS` (10) clients and
`SEARCH_MAX_DOCUMENTS` (10) documents with reciprocal rank fusion (RRF,
`SEARCH_RRF_K` 60). The two lists alternate, and a client comes first on a
tie. The API returns at most `SEARCH_MAX_RESULTS` (20) items. If one of the
two searches fails, the request fails with `503`.

The [README](../README.md#api-at-a-glance) shows the `utility bill` search
and its response. [Example queries](examples.md) shows four searches on the
data from `make seed`.

## Errors

Each error is `application/problem+json` (RFC 9457). It has `type`
(`about:blank`), `title` (the RFC 9110 phrase), `status` and `detail`. An
error never shows the values from the request
([errors in detail](operations.md#errors-in-detail)).

| Situation | Status |
|---|---|
| The body is not valid JSON | `400` |
| A missing or wrong `X-API-Key` on a business endpoint | `401` with `WWW-Authenticate: ApiKey` (see [Authentication](#authentication)) |
| The body is larger than `REQUEST_BODY_MAX_BYTES` (default 262144 bytes, 256 KiB), with or without `Content-Length` | `413` |
| The `Content-Type` of the body is missing, or is not `application/json` (or `application/*+json`) | `415` |
| Valid JSON, or a request parameter, that fails validation | `422`, with `errors: [{"loc": [...], "msg": "..."}]` |
| An unknown path; a wrong method | `404`; `405` with `Allow` |
| OpenSearch fails during a request on a business endpoint (no connection, a timeout or an error) | `503`, with a generic detail |
| Ollama fails during a request on a business endpoint | `503` no connection, `504` timeout, `502` an error, with a generic detail |
| An unexpected error | `500`, with a generic detail |

## Health

`GET /health` needs no API key. When OpenSearch and Ollama are both up, it
returns `200` and `{"status": "up", "dependencies": {"opensearch": "up",
"ollama": "up"}}`. When one of them is down, it returns `503` problem+json,
with the same `dependencies`
([when each one is up](operations.md#health)).
