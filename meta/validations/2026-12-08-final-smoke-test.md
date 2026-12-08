---
date: "2026-12-08T10:05:00+00:00"
type: validation
ticket: "final-pass"
---

# Final pass: index setting and live smoke test

Run on the dev stack after 0040, 0043 and 0044 were merged into
`base/after-0041`. Each block is copied from its output file in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\final\`.
The API key is shown as `<key>`; no output file contains it
(`12-key-check.txt`: 0 matches in each).

## 1. `documents-v1` analyser token limit

The existing index still had OpenSearch's default. Raised with the
README's `PUT _settings`, run inside the `nevis` network, keeping the data.

`01-index-setting.txt`:

```
$ make up
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose exec -T opensearch curl -s "localhost:9200/documents-v1/_settings/index.analyze.max_token_count?include_defaults=true&flat_settings=true"
{"documents-v1":{"settings":{},"defaults":{"index.analyze.max_token_count":"10000"}}}

$ docker compose exec -T opensearch curl -s -XPUT localhost:9200/documents-v1/_settings -H 'Content-Type: application/json' -d '{"index.analyze.max_token_count": 25000}'
{"acknowledged":true}

$ docker compose exec -T opensearch curl -s "localhost:9200/documents-v1/_settings/index.analyze.max_token_count?include_defaults=true&flat_settings=true"
{"documents-v1":{"settings":{"index.analyze.max_token_count":"25000"},"defaults":{}}}
```

Before: 10000 (default). After: 25000 (set on the index).

## 2. Live smoke test

One script: `make up`, wait for `/health` 200, then the calls below.
`make up` output is its last lines only (`tail`).

`02-up.txt`:

```
$ make up
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)
health: 200
```

`03-create-client.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients -H X-API-Key: <key> -H Content-Type: application/json -d {"first_name": "Quillon", "last_name": "Brightwater", "email": "Quillon.Brightwater.1796723964@Example.com", "description": "Retired harbour pilot moving to a new flat", "social_links": ["https://www.linkedin.com/in/quillon-brightwater"]}
status: 201
{"id":"836dc504-b967-47ba-8027-5bddef117a41","first_name":"Quillon","last_name":"Brightwater","email":"Quillon.Brightwater.1796723964@Example.com","description":"Retired harbour pilot moving to a new flat","social_links":["https://www.linkedin.com/in/quillon-brightwater"]}
```

`04-duplicate-email.txt` (the same email in lower case):

```
$ curl -X POST http://127.0.0.1:8000/clients -H X-API-Key: <key> -H Content-Type: application/json -d {"first_name": "Other", "last_name": "Person", "email": "quillon.brightwater.1796723964@example.com"}
status: 409
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
```

`05-create-document.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients/836dc504-b967-47ba-8027-5bddef117a41/documents -H X-API-Key: <key> -H Content-Type: application/json -d {"title": "Water bill, autumn quarter", "content": "Saltmarsh Water quarterly statement for the flat at 14 Ferry Lane. Metered usage was 23 cubic metres between September and November. The amount due is 61.40 pounds, collected by direct debit on 3 December."}
status: 201
{"id":"09511433-16e5-4fa6-9cc4-cb8ede3fea8b","client_id":"836dc504-b967-47ba-8027-5bddef117a41","title":"Water bill, autumn quarter","content":"Saltmarsh Water quarterly statement for the flat at 14 Ferry Lane. Metered usage was 23 cubic metres between September and November. The amount due is 61.40 pounds, collected by direct debit on 3 December.","created_at":"2026-12-08T10:00:27.670662Z","summary":"The water bill for the flat at 14 Ferry Lane for the autumn quarter is £61. 40, due on December 3 by direct debit."}

elapsed_s: 6.253169859
```

The summary is the model's own text: no `Summary cut` line was logged. It
writes the amount as `£61. 40`.

`06-unknown-client.txt` (a random UUID):

```
$ curl -X POST http://127.0.0.1:8000/clients/f4a193e4-d4f6-48dc-a199-bd5b2ae139db/documents -H X-API-Key: <key> -H Content-Type: application/json -d {"title": "Water bill, autumn quarter", "content": "Saltmarsh Water quarterly statement for the flat at 14 Ferry Lane. Metered usage was 23 cubic metres between September and November. The amount due is 61.40 pounds, collected by direct debit on 3 December."}
status: 404
{"type":"about:blank","title":"Not Found","status":404,"detail":"Client not found"}
```

`07-search-name.txt`:

```
$ curl -H X-API-Key: <key> http://127.0.0.1:8000/search?q=Quillon%20Brightwater
status: 200
[{"type":"client","client":{"id":"836dc504-b967-47ba-8027-5bddef117a41","first_name":"Quillon","last_name":"Brightwater","email":"Quillon.Brightwater.1796723964@Example.com","description":"Retired harbour pilot moving to a new flat","social_links":["https://www.linkedin.com/in/quillon-brightwater"]}}]

client 836dc504-b967-47ba-8027-5bddef117a41 found: 1
first item: [{"type":"client","client":{"id":"836dc504-b967-47ba-8027-5b
```

`08-search-phrase.txt`:

```
$ curl -H X-API-Key: <key> http://127.0.0.1:8000/search?q=Saltmarsh%20Water%20quarterly%20statement
status: 200
[{"type":"document","document":{"id":"09511433-16e5-4fa6-9cc4-cb8ede3fea8b","client_id":"836dc504-b967-47ba-8027-5bddef117a41","title":"Water bill, autumn quarter","created_at":"2026-12-08T10:00:27.670662Z","summary":"The water bill for the flat at 14 Ferry Lane for the autumn quarter is £61. 40, due on December 3 by direct debit."}}]

document 09511433-16e5-4fa6-9cc4-cb8ede3fea8b found: 1
first item: [{"type":"document","document":{"id":"09511433-16e5-4fa6-9cc
```

`09-search-no-key.txt`:

```
$ curl -i http://127.0.0.1:8000/search?q=Quillon
status: 401
HTTP/1.1 401 Unauthorized
date: Tue, 08 Dec 2026 10:00:29 GMT
server: uvicorn
www-authenticate: ApiKey
content-length: 96
content-type: application/problem+json
x-request-id: 6ef272fd-4325-4ce6-ae06-ce37773bcc6b

{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}
```

### Logs

`docker compose logs --since <start> api` (the non-following form of
`make logs`), `10-api-logs.txt`:

```
api-1  | {"request_id": "3f5d615e-9c1f-48dd-97b7-09d07e3c36ac", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 615.68, "timestamp": "2026-12-08T10:00:22.793573+00:00"}
api-1  | {"request_id": "7b59d007-dec6-4c17-b8d8-56a579a30ce7", "level": "WARNING", "logger": "opensearch", "event": "PUT http://opensearch:9200/client-emails/_create/q***@example.com [status:409 request:0.020s]", "timestamp": "2026-12-08T10:00:22.961550+00:00"}
api-1  | {"request_id": "7b59d007-dec6-4c17-b8d8-56a579a30ce7", "level": "INFO", "logger": "app.services.clients", "event": "Email taken", "context": {"email": "q***@example.com"}, "timestamp": "2026-12-08T10:00:22.962809+00:00"}
api-1  | {"request_id": "7b59d007-dec6-4c17-b8d8-56a579a30ce7", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 409, "duration_ms": 28.84, "timestamp": "2026-12-08T10:00:22.964013+00:00"}
api-1  | {"request_id": "bf195867-e78a-40ab-8061-ecb9cd4fd74e", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "836dc504-b967-47ba-8027-5bddef117a41", "document_id": "09511433-16e5-4fa6-9cc4-cb8ede3fea8b"}, "summary_seconds": 4.574, "save_seconds": 1.532, "timestamp": "2026-12-08T10:00:29.202924+00:00"}
api-1  | {"request_id": "bf195867-e78a-40ab-8061-ecb9cd4fd74e", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/836dc504-b967-47ba-8027-5bddef117a41/documents", "status": 201, "duration_ms": 6130.91, "timestamp": "2026-12-08T10:00:29.204239+00:00"}
api-1  | {"request_id": "d83bf3b2-5144-4a07-8151-21367e173eed", "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/clients/_doc/f4a193e4-d4f6-48dc-a199-bd5b2ae139db?_source=false [status:404 request:0.009s]", "timestamp": "2026-12-08T10:00:29.368410+00:00"}
api-1  | {"request_id": "d83bf3b2-5144-4a07-8151-21367e173eed", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/f4a193e4-d4f6-48dc-a199-bd5b2ae139db/documents", "status": 404, "duration_ms": 15.2, "timestamp": "2026-12-08T10:00:29.370166+00:00"}
api-1  | {"request_id": "39d0d408-c657-45ae-beb2-5bfc7deaac63", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 229.76, "timestamp": "2026-12-08T10:00:29.701566+00:00"}
api-1  | {"request_id": "62fd22e6-5a76-4642-9bce-fd6ec7a97566", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 54.62, "timestamp": "2026-12-08T10:00:29.815141+00:00"}
api-1  | {"request_id": "6ef272fd-4325-4ce6-ae06-ce37773bcc6b", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 401, "duration_ms": 1.81, "timestamp": "2026-12-08T10:00:29.891019+00:00"}
```

`11-log-check.txt` (match counts in `10-api-logs.txt`):

```
api log lines: 11
Request handled lines: 7
content 'Saltmarsh': 0
content 'Ferry Lane': 0
title 'Water bill': 0
full email: 0
full email local part: 0
name 'Brightwater' in query string: 0
masked email: 2
events:
      1 "event": "Document created"
      1 "event": "Email taken"
      1 "event": "GET http://opensearch:9200/clients/_doc/f4a193e4-d4f6-48dc-a199-bd5b2ae139db?_source=false [status:404 request:0.009s]"
      1 "event": "PUT http://opensearch:9200/client-emails/_create/q***@example.com [status:409 request:0.020s]"
      7 "event": "Request handled"
```

No content, title, summary, full email or query appears in the logs. The
email shows only masked, twice: in `Email taken` and in the opensearch
library's `WARNING` for the `409` reservation, whose URL holds the email
(the reservation's ID) and is masked by the pattern.

## Results

| Call | Expected | Got |
|---|---|---|
| `GET /health` after `make up` | `200` | `200` |
| `POST /clients` | `201` | `201` |
| `POST /clients`, same email in lower case | `409` | `409` |
| `POST /clients/{id}/documents` | `201` with a summary | `201`, summary set, 6.1 s |
| `POST /clients/{random UUID}/documents` | `404` | `404` `Client not found` |
| `GET /search?q=Quillon Brightwater` | the client | the client, only item |
| `GET /search?q=Saltmarsh Water quarterly statement` | the document | the document, only item, no `content` |
| `GET /search` without a key | `401` | `401` with `WWW-Authenticate: ApiKey` |

No bug found. Observations: the opensearch library logs an expected `404`
or `409` at `WARNING`, and the small summary model wrote `61.40` as
`£61. 40`.
