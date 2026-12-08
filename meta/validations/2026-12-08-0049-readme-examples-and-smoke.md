---
date: "2026-12-08T18:40:00+00:00"
type: validation
ticket: "0049"
---

# 0049: README examples and smoke test

Run in WSL Ubuntu on branch `ticket/0049-readme-examples-and-smoke`, from
scripts in `C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\t49\`,
each run as `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`. Each block
is copied from its output file in `t49\out\`. The API key comes from `.env`
(`API_KEYS`) inside the script and is shown as `<key>`; no output file
holds it (`19-log-check.txt`: `key in any output file: 0`).

## 1. Fresh stack

`01-clean-up.txt`:

```
$ git checkout -b ticket/0049-readme-examples-and-smoke
Switched to a new branch 'ticket/0049-readme-examples-and-smoke'
(exit 0)

$ make clean
docker compose down -v
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-ollama-1  Stopping
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Removed
 Volume nevis_opensearch-data  Removing
 Volume nevis_ollama-models  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Volume nevis_opensearch-data  Removed
 Volume nevis_ollama-models  Removed
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0)

$ make up
docker compose build api
#1 [internal] load local bake definitions
#1 reading from stdin 410B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 853B 0.1s done
#2 DONE 0.1s

#3 [internal] load metadata for docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#3 DONE 0.0s

#4 [internal] load metadata for ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#4 DONE 0.9s

#5 [internal] load .dockerignore
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 33.93kB 0.4s done
#8 DONE 0.4s

#9 [base 2/3] WORKDIR /app
#9 CACHED

#10 [base 3/3] COPY pyproject.toml uv.lock ./
#10 CACHED

#11 [build 1/1] RUN uv sync --locked --no-dev
#11 CACHED

#12 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#12 CACHED

#13 [runtime 1/4] RUN useradd --system --uid 10001 app
#13 CACHED

#14 [runtime 2/4] WORKDIR /app
#14 CACHED

#15 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 DONE 0.1s

#17 exporting to image
#17 exporting layers 0.1s done
#17 writing image sha256:abaa78525a2e77e906e9f03bdc0d703ad971cc78012587881805a3dc36e23397 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.1s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Network nevis_search  Creating
 Network nevis_search  Created
 Volume "nevis_opensearch-data"  Creating
 Volume "nevis_opensearch-data"  Created
 Volume "nevis_ollama-models"  Creating
 Volume "nevis_ollama-models"  Created
 Container nevis-opensearch-1  Creating
 Container nevis-ollama-1  Creating
 Container nevis-ollama-1  Created
 Container nevis-opensearch-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/health
200
(exit 0)
```

The startup check took 2 min 9 s, including the embedding model's deploy
and the 986 MB summary model pull (`18-api-logs.txt`, lines 1–53).

## 2. Clients and documents

`03-client-john.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'
status: 201
{"id":"16b2161f-cd2f-439b-91f7-c761f33ce25d","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}
(exit 0)
```

`04-client-anika.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "Anika", "last_name": "Patel", "email": "anika.patel@example.com", "description": "Retired teacher in Leeds, moving to a balanced portfolio"}'
status: 201
{"id":"1dc02e83-1a81-43c7-80f5-711e40782a94","first_name":"Anika","last_name":"Patel","email":"anika.patel@example.com","description":"Retired teacher in Leeds, moving to a balanced portfolio","social_links":[]}
(exit 0)
```

`05-client-mary.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "Mary", "last_name": "Smith", "email": "mary.smith@example.com", "description": "Sent a utility bill as proof of her new address"}'
status: 201
{"id":"7301811a-3d5d-4ad0-b7b4-afa5c568a28f","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}
(exit 0)
```

The documents are from `data/evaluation/documents.json` (keys 0001, 0004,
0005, 0002). The bill gains `Customer: Ms Anika Patel.` so that it names
her; the garden notes keep their first two sentences, not the eight
repeats.

`06-doc-bill.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Electricity bill, March 2026", "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."}'
status: 201
{"id":"7d5cc989-8cdc-4f00-b95d-a8c0a6fb55b2","client_id":"1dc02e83-1a81-43c7-80f5-711e40782a94","title":"Electricity bill, March 2026","content":"Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.","created_at":"2026-12-08T18:32:30.671938Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}
(exit 0)
```

`07-doc-passport.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Passport scan", "content": "United Kingdom of Great Britain and Northern Ireland. Passport number 533401872. Surname: Patel. Given names: Anika. Nationality: British citizen. Date of birth: 12 May 1984. Place of birth: Leeds. Date of issue: 3 June 2021. Date of expiry: 3 June 2031. Issuing authority: HMPO."}'
status: 201
{"id":"ac0dc4c5-b4ec-4d52-843d-bfdf7f7cc480","client_id":"1dc02e83-1a81-43c7-80f5-711e40782a94","title":"Passport scan","content":"United Kingdom of Great Britain and Northern Ireland. Passport number 533401872. Surname: Patel. Given names: Anika. Nationality: British citizen. Date of birth: 12 May 1984. Place of birth: Leeds. Date of issue: 3 June 2021. Date of expiry: 3 June 2031. Issuing authority: HMPO.","created_at":"2026-12-08T18:32:34.440723Z","summary":"Anika Patel, a British citizen born on May 12, 1984, in Leeds, has a passport valid from June 3, 2021, until June 3, 2031."}
(exit 0)
```

`08-doc-portfolio.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Portfolio review, first quarter 2026", "content": "Holdings at 31 March 2026: global equity fund 58%, UK government gilts 22%, corporate bonds 12%, cash 8%. Return for the quarter 2.4% against a benchmark of 2.1%. Recommendation: reduce equities by 3 points and add to gilts. Next review in July 2026."}'
status: 201
{"id":"77616b95-d062-416d-9729-c3ce2576193a","client_id":"1dc02e83-1a81-43c7-80f5-711e40782a94","title":"Portfolio review, first quarter 2026","content":"Holdings at 31 March 2026: global equity fund 58%, UK government gilts 22%, corporate bonds 12%, cash 8%. Return for the quarter 2.4% against a benchmark of 2.1%. Recommendation: reduce equities by 3 points and add to gilts. Next review in July 2026.","created_at":"2026-12-08T18:32:38.535645Z","summary":"The global equity fund holds 58% of the portfolio, followed by UK government gilts at 22%, corporate bonds at 12%, and cash at 8%. The return for the quarter was 2.4%, up from 2.1% in the previous quarter. The recommendation is to reduce equities by 3 points and add to gilts. The next review is scheduled for July 2026."}
(exit 0)
```

The portfolio summary misreads the benchmark (2.1%) as the previous
quarter's return.

`09-doc-garden.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Garden maintenance notes", "content": "Trim the beech hedge back to shape in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out."}'
status: 201
{"id":"d0f3b333-a556-4d3f-a9cb-511c085bb192","client_id":"1dc02e83-1a81-43c7-80f5-711e40782a94","title":"Garden maintenance notes","content":"Trim the beech hedge back to shape in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out.","created_at":"2026-12-08T18:32:40.767523Z","summary":"Trim the beech hedge back to shape in late summer, clear the clippings from the borders, sow tomato and pepper seedlings indoors in early spring, and harden them off before planting out."}
(exit 0)
```

## 3. Searches

`10-search-neviswealth.txt`:

```
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=NevisWealth'
status: 200
[{"type":"client","client":{"id":"16b2161f-cd2f-439b-91f7-c761f33ce25d","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
(exit 0)
```

`11-search-address-proof.txt`:

```
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=address%20proof'
status: 200
[{"type":"client","client":{"id":"7301811a-3d5d-4ad0-b7b4-afa5c568a28f","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}}]
(exit 0)
```

The bill isn't returned: the known limitation. Not retried.

`12-search-utility-bill.txt`:

```
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=utility%20bill'
status: 200
[{"type":"client","client":{"id":"7301811a-3d5d-4ad0-b7b4-afa5c568a28f","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"7d5cc989-8cdc-4f00-b95d-a8c0a6fb55b2","client_id":"1dc02e83-1a81-43c7-80f5-711e40782a94","title":"Electricity bill, March 2026","created_at":"2026-12-08T18:32:30.671938Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}}]
(exit 0)
```

`13-search-holiday.txt`:

```
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'
status: 200
[]
(exit 0)
```

### Why "address proof" missed the bill

The stored uses lines (`03-uses.sh`, `20-uses-lines.txt`; OpenSearch on
127.0.0.1:9200, no key):

```
$ curl -s "http://127.0.0.1:9200/documents/_search?_source_includes=title,uses&size=10"
{"took":3,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":1.0,"hits":[{"_index":"documents-v2","_id":"7d5cc989-8cdc-4f00-b95d-a8c0a6fb55b2","_score":1.0,"_source":{"uses":"Record of payment, proof of address, billing information, utility usage.","title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"ac0dc4c5-b4ec-4d52-843d-bfdf7f7cc480","_score":1.0,"_source":{"uses":"Identification, travel authorization, document validity, holder information","title":"Passport scan"}},{"_index":"documents-v2","_id":"77616b95-d062-416d-9729-c3ce2576193a","_score":1.0,"_source":{"uses":"Financial report, investment strategy adjustment, performance analysis","title":"Portfolio review, first quarter 2026"}},{"_index":"documents-v2","_id":"d0f3b333-a556-4d3f-a9cb-511c085bb192","_score":1.0,"_source":{"uses":"instructions, maintenance schedule, gardening tasks","title":"Garden maintenance notes"}}]}}
(exit 0)
```

Cosines from the deployed MiniLM model (`04-cosine.sh`: two
`_plugins/_ml/_predict/text_embedding` calls per line, cosine in `awk`),
`21-cosine.txt`:

```
model F0rrVqIB-sEmqEdGhB1N, cosine with q='address proof'
uses line (bill): 0.396
'proof of address': 0.948
summary (bill): 0.058
cosine with q='utility bill', uses line (bill): 0.378
```

The model did name "proof of address", but the uses chunk is the whole
line, and the three other uses dilute it to 0.396, under the 0.45
threshold. The first run of `04-cosine.sh` printed empty values and a
division by zero, because the stack had stopped (section 6).

## 4. Error cases

`14-duplicate-email.txt` (John's email in another case):

```
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "Johnny", "last_name": "Doe", "email": "John.Doe@NevisWealth.com"}'
status: 409
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
(exit 0)
```

`15-unknown-client.txt`:

```
$ curl -X POST http://127.0.0.1:8000/clients/00000000-0000-4000-8000-000000000000/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Note", "content": "A short note."}'
status: 404
{"type":"about:blank","title":"Not Found","status":404,"detail":"Client not found"}
(exit 0)
```

`16-missing-key.txt`:

```
$ curl -i 'http://127.0.0.1:8000/search?q=NevisWealth'
status: 401
HTTP/1.1 401 Unauthorized
date: Tue, 08 Dec 2026 18:32:41 GMT
server: uvicorn
www-authenticate: ApiKey
content-length: 96
content-type: application/problem+json
x-request-id: ed35bbc8-d525-432b-b219-06db395b0f14

{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}
(exit 0)
```

`17-blank-q.txt` (`q` is two spaces):

```
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=%20%20'
status: 422
{"type":"about:blank","title":"Unprocessable Content","status":422,"detail":"The request is not valid","errors":[{"loc":["query","q"],"msg":"String should have at least 1 character"}]}
(exit 0)
```

## 5. Logs

`docker compose logs --no-color --since <make up start> api`,
`18-api-logs.txt`, from the first request on (lines 1–53 are the startup
check):

```
api-1  | {"request_id": "5bd1cdc5-611d-4bc2-b3d9-1c4f97f72584", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 396.19, "timestamp": "2026-12-08T18:32:22.367636+00:00"}
api-1  | {"request_id": "0c6f97c6-57bb-40ca-8695-1470ed0815dd", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 988.33, "timestamp": "2026-12-08T18:32:23.380194+00:00"}
api-1  | {"request_id": "186cac1c-c1a0-4b5e-8418-4cc09786f6b5", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 981.05, "timestamp": "2026-12-08T18:32:24.392049+00:00"}
api-1  | {"request_id": "0fd0cc8c-1bfe-49b1-a840-7850f24702af", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "1dc02e83-1a81-43c7-80f5-711e40782a94", "document_id": "7d5cc989-8cdc-4f00-b95d-a8c0a6fb55b2"}, "summary_seconds": 4.815, "uses_seconds": 1.43, "save_seconds": 0.914, "timestamp": "2026-12-08T18:32:31.586483+00:00"}
api-1  | {"request_id": "0fd0cc8c-1bfe-49b1-a840-7850f24702af", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents", "status": 201, "duration_ms": 7169.04, "timestamp": "2026-12-08T18:32:31.587123+00:00"}
api-1  | {"request_id": "45b127cd-81b9-4c67-9407-c2da1231b01a", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "1dc02e83-1a81-43c7-80f5-711e40782a94", "document_id": "ac0dc4c5-b4ec-4d52-843d-bfdf7f7cc480"}, "summary_seconds": 2.101, "uses_seconds": 0.72, "save_seconds": 0.162, "timestamp": "2026-12-08T18:32:34.602322+00:00"}
api-1  | {"request_id": "45b127cd-81b9-4c67-9407-c2da1231b01a", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents", "status": 201, "duration_ms": 2989.42, "timestamp": "2026-12-08T18:32:34.602993+00:00"}
api-1  | {"request_id": "5adbff09-a2c6-483a-9335-f7342384620d", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "1dc02e83-1a81-43c7-80f5-711e40782a94", "document_id": "77616b95-d062-416d-9729-c3ce2576193a"}, "summary_seconds": 3.209, "uses_seconds": 0.691, "save_seconds": 0.081, "timestamp": "2026-12-08T18:32:38.617199+00:00"}
api-1  | {"request_id": "5adbff09-a2c6-483a-9335-f7342384620d", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents", "status": 201, "duration_ms": 3987.9, "timestamp": "2026-12-08T18:32:38.617880+00:00"}
api-1  | {"request_id": "5273b508-7141-4848-903b-b93355609905", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "1dc02e83-1a81-43c7-80f5-711e40782a94", "document_id": "d0f3b333-a556-4d3f-a9cb-511c085bb192"}, "summary_seconds": 1.665, "uses_seconds": 0.459, "save_seconds": 0.864, "timestamp": "2026-12-08T18:32:41.631905+00:00"}
api-1  | {"request_id": "5273b508-7141-4848-903b-b93355609905", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/1dc02e83-1a81-43c7-80f5-711e40782a94/documents", "status": 201, "duration_ms": 2993.99, "timestamp": "2026-12-08T18:32:41.632617+00:00"}
api-1  | {"request_id": "9619e62e-7526-48eb-94d8-20b9c6d9e8d3", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 102.12, "timestamp": "2026-12-08T18:32:41.760048+00:00"}
api-1  | {"request_id": "ca6a7e20-3570-4a9d-8162-de2d5cc590b8", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 29.59, "timestamp": "2026-12-08T18:32:41.808004+00:00"}
api-1  | {"request_id": "e71e709c-4766-4f69-b70f-2f80e803a202", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 53.07, "timestamp": "2026-12-08T18:32:41.880653+00:00"}
api-1  | {"request_id": "743cf214-4c5d-44c5-abe3-8312f0ae2b8e", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 27.01, "timestamp": "2026-12-08T18:32:41.925381+00:00"}
api-1  | {"request_id": "57132cb3-d185-441a-aa00-c368774c28b4", "level": "WARNING", "logger": "opensearch", "event": "PUT http://opensearch:9200/client-emails/_create/j***@neviswealth.com [status:409 request:0.006s]", "timestamp": "2026-12-08T18:32:41.952807+00:00"}
api-1  | {"request_id": "57132cb3-d185-441a-aa00-c368774c28b4", "level": "INFO", "logger": "app.services.clients", "event": "Email taken", "context": {"email": "J***@NevisWealth.com"}, "timestamp": "2026-12-08T18:32:41.953186+00:00"}
api-1  | {"request_id": "57132cb3-d185-441a-aa00-c368774c28b4", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 409, "duration_ms": 9.13, "timestamp": "2026-12-08T18:32:41.953681+00:00"}
api-1  | {"request_id": "a87a31f7-d7cb-4af4-a03b-5a1079ac3f6c", "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/clients/_doc/00000000-0000-4000-8000-000000000000?_source=false [status:404 request:0.004s]", "timestamp": "2026-12-08T18:32:41.976225+00:00"}
api-1  | {"request_id": "a87a31f7-d7cb-4af4-a03b-5a1079ac3f6c", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/00000000-0000-4000-8000-000000000000/documents", "status": 404, "duration_ms": 5.84, "timestamp": "2026-12-08T18:32:41.976947+00:00"}
api-1  | {"request_id": "ed35bbc8-d525-432b-b219-06db395b0f14", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 401, "duration_ms": 0.93, "timestamp": "2026-12-08T18:32:41.996222+00:00"}
api-1  | {"request_id": "6cfbd846-210b-4148-9164-e345eabbfbce", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 422, "duration_ms": 1.38, "timestamp": "2026-12-08T18:32:42.016006+00:00"}
```

`19-log-check.txt`, match counts in all 75 lines (the `events` list is
left out here: it is the `event` of each line above, plus the startup
check's):

```
api log lines: 75
Request handled lines: 15
'john.doe@neviswealth.com' (case-insensitive): 0
'anika.patel@example.com' (case-insensitive): 0
'mary.smith@example.com' (case-insensitive): 0
'Northgrid' (case-insensitive): 0
'Elm Street' (case-insensitive): 0
'LS6 2QT' (case-insensitive): 0
'533401872' (case-insensitive): 0
'beech hedge' (case-insensitive): 0
'gilts' (case-insensitive): 0
'Electricity bill' (case-insensitive): 0
'Passport scan' (case-insensitive): 0
'NevisWealth' (case-insensitive): 2
'address proof' (case-insensitive): 0
'holiday' (case-insensitive): 0
'Portugal' (case-insensitive): 0
masked emails:       1 J***@;      1 j***@neviswealth.com;
key in any output file: 0
```

No full email, content, title, summary, uses line or query appears. The
two `NevisWealth` matches are the masked email's domain (the opensearch
library's `409` warning, and `Email taken`); the check's mask pattern
cut `J***@NevisWealth.com` short because it matched lower case only.

## 6. The stack stopped twice: WSL shut the distro down

After the smoke test, all three containers showed `Exited (255)` at the
same moment, with no error in their logs. The docker journal shows the
distro booting again on each later `wsl` call (`10-diag.sh`):

```
/nevis-api-1 started=2026-12-08T18:34:16.932978581Z finished=2026-12-08T18:35:27.947467429Z exit=255 oom=false
/nevis-ollama-1 started=2026-12-08T18:33:50.588273405Z finished=2026-12-08T18:35:27.947467155Z exit=255 oom=false
/nevis-opensearch-1 started=2026-12-08T18:33:50.593287577Z finished=2026-12-08T18:35:27.94746725Z exit=255 oom=false
Dec 08 18:29:28 DESKTOP-TER8HIQ systemd[1]: Starting docker.service - Docker Application Container Engine...
Dec 08 18:33:13 DESKTOP-TER8HIQ systemd[1]: Starting docker.service - Docker Application Container Engine...
Dec 08 18:35:27 DESKTOP-TER8HIQ systemd[1]: Starting docker.service - Docker Application Container Engine...
```

WSL ends the distro soon after the last `wsl` session closes, which kills
dockerd, and the compose services have no restart policy. This isn't an
app fault. `make up` brings the stack back with its data. The first time,
`/health` gave `503` for a few seconds while the embedding model was
redeployed (the known limitation, "Health just after an OpenSearch
restart"), then `200` (`22-restart.txt`, `08-health.sh`):

```
$ make up
 ...
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)
$ curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/health
503
(exit 0)

18:34:35 {"status":"up","dependencies":{"opensearch":"up","ollama":"up"}} 200
```

The final `make up` (`11-final-up.sh`, `24-final-up.txt`) keeps its `wsl`
session open afterwards (`sleep 3600`), so the stack stays up:

```
$ make up
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
health: 200
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=utility%20bill'
[{"type":"client","client":{"id":"7301811a-3d5d-4ad0-b7b4-afa5c568a28f","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"7d5cc989-8cdc-4f00-b95d-a8c0a6fb55b2","client_id":"1dc02e83-1a81-43c7-80f5-711e40782a94","title":"Electricity bill, March 2026","created_at":"2026-12-08T18:32:30.671938Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}}]
status: 200
(exit 0)
$ docker compose ps --format "{{.Name}} {{.Status}}"
nevis-api-1 Up 18 seconds (healthy)
nevis-ollama-1 Up 44 seconds (healthy)
nevis-opensearch-1 Up 44 seconds (healthy)
```

The same search as section 3 gives the same result, so the data survived.

## 7. `make check`

`23-check.txt` (last 25 lines of `make check`):

```
$ make check
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1552      0    266      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1242 passed, 81 deselected in 41.03s =====================
(exit 0)

$ git status --short; git branch --show-current
 M README.md
ticket/0049-readme-examples-and-smoke
(exit 0)
```

## Results

| Call | Expected | Got |
|---|---|---|
| `make clean`, `make up` | healthy | healthy, `/health` `200` |
| 3 × `POST /clients` | `201` | `201` |
| 4 × `POST /clients/{id}/documents` | `201` with a summary | `201`, 3.0–7.2 s each |
| `q=NevisWealth` | John Doe | John Doe only |
| `q=address proof` | the bill, if the uses line allows | Mary Smith only; the bill's uses line reached 0.396 |
| `q=utility bill` | Mary Smith and the bill | Mary Smith, then the bill |
| `q=holiday in Portugal` | `[]` | `[]` |
| Duplicate email, another case | `409` | `409` |
| Unknown client | `404` | `404` `Client not found` |
| No key | `401` | `401` with `WWW-Authenticate: ApiKey` |
| Blank `q` | `422` | `422`, `loc` `["query", "q"]` |
| Logs | no full email, content or query | none |
| `make check` | pass | 1242 passed, 100% coverage |
