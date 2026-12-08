---
date: "2026-12-08"
type: validation
ticket: "0057"
---

# 0057: Quick start to a first search, recaptured examples (validation)

Every command run for ticket 0057, with its full output and exit code, in
order. They ran in WSL Ubuntu, on branch
`ticket/0057-quick-start-to-a-first-search` at `ef3e9b6` (0054 merged in),
with the docs edits uncommitted. The API key is redacted to `<key>`; `$KEY`
is the first key in `.env`. `curl` calls add `-sS -w '\nHTTP %{http_code}\n'`
to show the status. The user approved wiping the dev stack.

## 1. Reset: make clean, make up

Ollama shows `11434/tcp` with no host port: it isn't published (0054).

```text
$ git log -1 --oneline && git branch --show-current && git status --short
ef3e9b6 Merge master (0054 complete) into ticket 0057
ticket/0057-quick-start-to-a-first-search
 M README.md
 M docs/configuration.md
 M docs/examples.md
 M docs/operations.md
 M meta/tickets/0057-quick-start-to-a-first-search.md
(exit 0)
```

```text
$ make clean
docker compose down -v
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Volume nevis_ollama-models  Removing
 Network nevis_search  Removing
 Volume nevis_opensearch-data  Removing
 Network nevis_llm  Removing
 Volume nevis_ollama-models  Removed
 Volume nevis_opensearch-data  Removed
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)
```

```text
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
#4 DONE 0.5s

#5 [internal] load .dockerignore
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 23.07kB 0.4s done
#8 DONE 0.4s

#9 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#9 CACHED

#10 [runtime 2/4] WORKDIR /app
#10 CACHED

#11 [base 2/3] WORKDIR /app
#11 CACHED

#12 [build 1/1] RUN uv sync --locked --no-dev
#12 CACHED

#13 [runtime 1/4] RUN useradd --system --uid 10001 app
#13 CACHED

#14 [base 3/3] COPY pyproject.toml uv.lock ./
#14 CACHED

#15 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 DONE 0.1s

#17 exporting to image
#17 exporting layers 0.0s done
#17 writing image sha256:5659c1cb010b63d8281aa48582cf62e7813dabd905f913df5749894634c05d76 done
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
 Container nevis-ollama-1  Creating
 Container nevis-opensearch-1  Creating
 Container nevis-opensearch-1  Created
 Container nevis-ollama-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Running
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
```

```text
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED         STATUS                   PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          3 minutes ago   Up 2 minutes (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       3 minutes ago   Up 3 minutes (healthy)   11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   3 minutes ago   Up 3 minutes (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

```text
$ docker compose ps --format '{{.Service}} {{.Ports}}'
api 127.0.0.1:8000->8000/tcp
ollama 11434/tcp
opensearch 9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

## 2. Seed

`make seed` prints each created record without `content`; the README's `POST /clients` response is its first line.

```text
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
#4 DONE 0.0s

#5 [internal] load .dockerignore
#5 transferring context:
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 3.18kB 0.5s done
#8 DONE 0.5s

#9 [runtime 1/4] RUN useradd --system --uid 10001 app
#9 CACHED

#10 [base 3/3] COPY pyproject.toml uv.lock ./
#10 CACHED

#11 [build 1/1] RUN uv sync --locked --no-dev
#11 CACHED

#12 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#12 CACHED

#13 [runtime 2/4] WORKDIR /app
#13 CACHED

#14 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#14 CACHED

#15 [base 2/3] WORKDIR /app
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:5659c1cb010b63d8281aa48582cf62e7813dabd905f913df5749894634c05d76 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Recreate
 Container nevis-api-1  Recreated
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Running
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
```

```text
$ make seed
docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
{"id": "1607a9d8-a47f-4b0c-92a5-9427ec24c9d1", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}
{"id": "d162f74c-06ca-4275-96f8-5eca47487bd0", "first_name": "Anika", "last_name": "Patel", "email": "anika.patel@example.com", "description": "Retired teacher in Leeds, moving to a balanced portfolio", "social_links": []}
{"id": "75d354ad-9a1f-49e4-81ce-e08f7462a1b3", "first_name": "Mary", "last_name": "Smith", "email": "mary.smith@example.com", "description": "Sent a utility bill as proof of her new address", "social_links": []}
{"id": "989c5cf1-84d3-46a3-8b52-b2ca925d29d6", "client_id": "d162f74c-06ca-4275-96f8-5eca47487bd0", "title": "Electricity bill, March 2026", "created_at": "2026-12-08T21:23:08.890499Z", "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on 15 April 2026."}
{"id": "39fd21e0-0528-4ff4-bcbc-f94cb901e2b6", "client_id": "d162f74c-06ca-4275-96f8-5eca47487bd0", "title": "Passport scan", "created_at": "2026-12-08T21:23:13.892757Z", "summary": "The document is a British passport for Anika Patel, issued on June 3, 2021, with a validity until June 3, 2031."}
{"id": "a528bdc0-42b0-45de-9990-87d9b37157db", "client_id": "d162f74c-06ca-4275-96f8-5eca47487bd0", "title": "Portfolio review, first quarter 2026", "created_at": "2026-12-08T21:23:20.312504Z", "summary": "The portfolio as of March 31, 2026, consists of 58% global equity, 22% UK government gilts, 12% corporate bonds, and 8% cash. The return for the quarter was 2.4%, up from 2.1% in the previous quarter. The recommendation is to reduce equities by 3 points and increase gilts. The next review is scheduled for July 2026."}
{"id": "4588f8a2-bc8e-454e-9eca-58372bfc4ecb", "client_id": "d162f74c-06ca-4275-96f8-5eca47487bd0", "title": "Garden maintenance notes", "created_at": "2026-12-08T21:23:22.977428Z", "summary": "Trim the beech hedge back in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out."}
(exit 0)
```

## 3. Quick start search and the four example searches

08 is the Quick start command as written in the README. "address proof" returned the bill this time.

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $(grep API_KEYS .env | cut -d= -f2 | cut -d, -f1)" 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"1607a9d8-a47f-4b0c-92a5-9427ec24c9d1","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=address%20proof'
[{"type":"client","client":{"id":"75d354ad-9a1f-49e4-81ce-e08f7462a1b3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","client_id":"d162f74c-06ca-4275-96f8-5eca47487bd0","title":"Electricity bill, March 2026","created_at":"2026-12-08T21:23:08.890499Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on 15 April 2026."}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=utility%20bill'
[{"type":"client","client":{"id":"75d354ad-9a1f-49e4-81ce-e08f7462a1b3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","client_id":"d162f74c-06ca-4275-96f8-5eca47487bd0","title":"Electricity bill, March 2026","created_at":"2026-12-08T21:23:08.890499Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on 15 April 2026."}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'
[]
HTTP 200
(exit 0)
```

## 4. The README's POST requests

After `make seed` the README's `POST /clients` gets `409`, in either case of the email. The README's `POST /clients/{client_id}/documents` gives the response pasted in the README (with `content`); it created a second bill, deleted again in 15 so the stack holds exactly `data/seed.json` (16: 4 documents, 3 clients; 19: `utility bill` returns one bill).

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H 'Content-Type: application/json' -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
HTTP 409
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H 'Content-Type: application/json' -d '{"first_name": "John", "last_name": "Doe", "email": "John.Doe@NevisWealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
HTTP 409
(exit 0)
```

```text
$ echo ANIKA=$ANIKA; curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients/$ANIKA/documents -H "X-API-Key: $KEY" -H 'Content-Type: application/json' -d '{"title": "Electricity bill, March 2026", "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."}'
ANIKA=d162f74c-06ca-4275-96f8-5eca47487bd0
{"id":"e2fe8b3a-c2f1-4437-9e79-9dee6d71aaf0","client_id":"d162f74c-06ca-4275-96f8-5eca47487bd0","title":"Electricity bill, March 2026","content":"Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.","created_at":"2026-12-08T21:23:28.191096Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}
HTTP 201
(exit 0)
```

```text
$ echo EXTRA=$EXTRA; curl -sS -X DELETE "http://127.0.0.1:9200/documents/_doc/$EXTRA?refresh=true"
EXTRA=e2fe8b3a-c2f1-4437-9e79-9dee6d71aaf0
{"_index":"documents-v2","_id":"e2fe8b3a-c2f1-4437-9e79-9dee6d71aaf0","_version":2,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":5,"_primary_term":1}(exit 0)
```

```text
$ curl -sS 'http://127.0.0.1:9200/documents/_count'; echo; curl -sS 'http://127.0.0.1:9200/clients/_count'
{"count":4,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
{"count":3,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=utility%20bill'
[{"type":"client","client":{"id":"75d354ad-9a1f-49e4-81ce-e08f7462a1b3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","client_id":"d162f74c-06ca-4275-96f8-5eca47487bd0","title":"Electricity bill, March 2026","created_at":"2026-12-08T21:23:08.890499Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on 15 April 2026."}}]
HTTP 200
(exit 0)
```

## 5. Uses lines and cosine probes

The bill's uses line this time: "Proof of payment, proof of address, bill summary". Each probe returns each document's best chunk score, `(1 + cosine) / 2`: "address proof" 0.97379 (cosine 0.948) for the bill; "utility bill" 0.78625 (0.572) for the bill, the next 0.62398 (0.248); "holiday in Portugal" at most 0.61778 (0.236), below 0.56.

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search' -d '{"size": 10, "_source": ["id", "title", "uses", "summary"], "query": {"match_all": {}}}'
{"took":4,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":1.0,"hits":[{"_index":"documents-v2","_id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","_score":1.0,"_source":{"summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on 15 April 2026.","uses":["Proof of payment","proof of address","bill summary"],"id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"39fd21e0-0528-4ff4-bcbc-f94cb901e2b6","_score":1.0,"_source":{"summary":"The document is a British passport for Anika Patel, issued on June 3, 2021, with a validity until June 3, 2031.","uses":["Identification","travel authorization","document validity"],"id":"39fd21e0-0528-4ff4-bcbc-f94cb901e2b6","title":"Passport scan"}},{"_index":"documents-v2","_id":"a528bdc0-42b0-45de-9990-87d9b37157db","_score":1.0,"_source":{"summary":"The portfolio as of March 31, 2026, consists of 58% global equity, 22% UK government gilts, 12% corporate bonds, and 8% cash. The return for the quarter was 2.4%, up from 2.1% in the previous quarter. The recommendation is to reduce equities by 3 points and increase gilts. The next review is scheduled for July 2026.","uses":["Portfolio performance analysis","investment strategy adjustment","financial data","market trends"],"id":"a528bdc0-42b0-45de-9990-87d9b37157db","title":"Portfolio review, first quarter 2026"}},{"_index":"documents-v2","_id":"4588f8a2-bc8e-454e-9eca-58372bfc4ecb","_score":1.0,"_source":{"summary":"Trim the beech hedge back in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out.","uses":["instructions","maintenance schedule","gardening tasks"],"id":"4588f8a2-bc8e-454e-9eca-58372bfc4ecb","title":"Garden maintenance notes"}}]}}(exit 0)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "k": 100}}}}}}'
{"took":45,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":0.97378796,"hits":[{"_index":"documents-v2","_id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","_score":0.97378796,"_source":{"title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"39fd21e0-0528-4ff4-bcbc-f94cb901e2b6","_score":0.6161745,"_source":{"title":"Passport scan"}},{"_index":"documents-v2","_id":"4588f8a2-bc8e-454e-9eca-58372bfc4ecb","_score":0.61036146,"_source":{"title":"Garden maintenance notes"}},{"_index":"documents-v2","_id":"a528bdc0-42b0-45de-9990-87d9b37157db","_score":0.5701436,"_source":{"title":"Portfolio review, first quarter 2026"}}]}}(exit 0)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "holiday in Portugal", "k": 100}}}}}}'
{"took":23,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":0.6177755,"hits":[{"_index":"documents-v2","_id":"39fd21e0-0528-4ff4-bcbc-f94cb901e2b6","_score":0.6177755,"_source":{"title":"Passport scan"}},{"_index":"documents-v2","_id":"4588f8a2-bc8e-454e-9eca-58372bfc4ecb","_score":0.5859132,"_source":{"title":"Garden maintenance notes"}},{"_index":"documents-v2","_id":"a528bdc0-42b0-45de-9990-87d9b37157db","_score":0.5429423,"_source":{"title":"Portfolio review, first quarter 2026"}},{"_index":"documents-v2","_id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","_score":0.5408145,"_source":{"title":"Electricity bill, March 2026"}}]}}(exit 0)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "NevisWealth", "k": 100}}}}}}'
{"took":26,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":0.6190903,"hits":[{"_index":"documents-v2","_id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","_score":0.6190903,"_source":{"title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"39fd21e0-0528-4ff4-bcbc-f94cb901e2b6","_score":0.610411,"_source":{"title":"Passport scan"}},{"_index":"documents-v2","_id":"4588f8a2-bc8e-454e-9eca-58372bfc4ecb","_score":0.54916406,"_source":{"title":"Garden maintenance notes"}},{"_index":"documents-v2","_id":"a528bdc0-42b0-45de-9990-87d9b37157db","_score":0.5292899,"_source":{"title":"Portfolio review, first quarter 2026"}}]}}(exit 0)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "k": 100}}}}}}'
{"took":26,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":0.7862474,"hits":[{"_index":"documents-v2","_id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","_score":0.7862474,"_source":{"title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"a528bdc0-42b0-45de-9990-87d9b37157db","_score":0.6239828,"_source":{"title":"Portfolio review, first quarter 2026"}},{"_index":"documents-v2","_id":"4588f8a2-bc8e-454e-9eca-58372bfc4ecb","_score":0.6027571,"_source":{"title":"Garden maintenance notes"}},{"_index":"documents-v2","_id":"39fd21e0-0528-4ff4-bcbc-f94cb901e2b6","_score":0.59333086,"_source":{"title":"Passport scan"}}]}}(exit 0)
```

## 6. Fallback without make, first run

`/health` was `200` and the fallback seed command reached the api (`409`, exit 1, since the data was already there), but the search with the placeholder key got `503` (see 7 for why). 27 ends with exit 1 because `grep -c` counts 0 placeholder keys in the restored `.env`, which is the expected result. 29 and 30: after `make up` with the real `.env`, the real key searches and the placeholder gets `401`.

```text
$ make down
docker compose down
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Network nevis_search  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)
```

```text
$ mv .env .env.l57-aside && ls -a | grep "^\.env"
.env.example
.env.l57-aside
(exit 0)
```

```text
$ cp .env.example .env && docker compose up -d --wait
 Network nevis_search  Creating
 Network nevis_search  Created
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Container nevis-ollama-1  Creating
 Container nevis-opensearch-1  Creating
 Container nevis-ollama-1  Created
 Container nevis-opensearch-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=NevisWealth'
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is unavailable"}
HTTP 503
(exit 0)
```

```text
$ docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
Client John Doe: 409. The stack already holds the seed data; `make clean` deletes it, then `make up` and `make seed` start again.

(exit 1)
```

```text
$ docker compose down
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0)
```

```text
$ rm .env && mv .env.l57-aside .env && ls -a | grep "^\.env" && grep -c "^API_KEYS=replace-with-a-random-key" .env
.env
.env.example
0
(exit 1)
```

```text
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
#4 DONE 0.0s

#5 [internal] load .dockerignore
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 3.18kB 0.5s done
#8 DONE 0.5s

#9 [build 1/1] RUN uv sync --locked --no-dev
#9 CACHED

#10 [runtime 1/4] RUN useradd --system --uid 10001 app
#10 CACHED

#11 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#11 CACHED

#12 [base 3/3] COPY pyproject.toml uv.lock ./
#12 CACHED

#13 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#13 CACHED

#14 [runtime 2/4] WORKDIR /app
#14 CACHED

#15 [base 2/3] WORKDIR /app
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:5659c1cb010b63d8281aa48582cf62e7813dabd905f913df5749894634c05d76 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Network nevis_search  Creating
 Network nevis_search  Created
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Container nevis-ollama-1  Creating
 Container nevis-opensearch-1  Creating
 Container nevis-ollama-1  Created
 Container nevis-opensearch-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"1607a9d8-a47f-4b0c-92a5-9427ec24c9d1","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=NevisWealth'
{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}
HTTP 401
(exit 0)
```

```text
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          46 seconds ago   Up 19 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       46 seconds ago   Up 45 seconds (healthy)   11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   46 seconds ago   Up 45 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

## 7. Fallback without make, second run with api logs

The same `503` again right after the stack reported healthy. The logs show why: the search got `400 illegal_argument_exception` from OpenSearch, and the next health check found the embedding model `DEPLOYING`. After a restart, ML Commons redeploys the model, and `/health` can read up before it has (as `docs/operations.md#health` says). 30 s later the placeholder-key search returns John Doe (47). After the real `.env` was restored and `make up` run, the first search hit the same window (53).

```text
$ make down
docker compose down
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-ollama-1  Stopping
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Network nevis_search  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)
```

```text
$ mv .env .env.l57-aside && ls -a | grep "^\.env"
.env.example
.env.l57-aside
(exit 0)
```

```text
$ cp .env.example .env && docker compose up -d --wait
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Network nevis_search  Creating
 Network nevis_search  Created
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
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=NevisWealth'
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is unavailable"}
HTTP 503
(exit 0)
```

```text
$ docker compose logs api --no-log-prefix | grep -v "\"Request handled\"" | tail -n 40; docker compose logs api --no-log-prefix | grep -E "ERROR|Dependency" | tail -n 20
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Started server process [1]", "timestamp": "2026-12-08T21:26:13.952071+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Waiting for application startup.", "timestamp": "2026-12-08T21:26:13.952497+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Waiting up to 120.0 s for OpenSearch to report yellow or green", "timestamp": "2026-12-08T21:26:13.981693+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "OpenSearch cluster is green", "timestamp": "2026-12-08T21:26:14.000582+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Cluster setting plugins.ml_commons.only_run_on_ml_node is already false", "timestamp": "2026-12-08T21:26:14.014147+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*", "timestamp": "2026-12-08T21:26:14.017723+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model -dqGV6IBHImv1JUcuLj1 is deployed", "timestamp": "2026-12-08T21:26:14.148492+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.pipelines", "event": "Found ingest pipeline documents-ingest at version 3 with model -dqGV6IBHImv1JUcuLj1", "timestamp": "2026-12-08T21:26:14.152231+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.pipelines", "event": "Found search pipeline documents-hybrid at version 1 with model -dqGV6IBHImv1JUcuLj1", "timestamp": "2026-12-08T21:26:14.155285+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Found index client-emails-v1 behind alias client-emails at schema version 1", "timestamp": "2026-12-08T21:26:14.160665+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Found index clients-v1 behind alias clients at schema version 1", "timestamp": "2026-12-08T21:26:14.164869+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Found index documents-v2 behind alias documents at schema version 2", "timestamp": "2026-12-08T21:26:14.167889+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Found summary model qwen2.5:1.5b in Ollama", "timestamp": "2026-12-08T21:26:14.188666+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T21:26:14.188887+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Application startup complete.", "timestamp": "2026-12-08T21:26:14.189053+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)", "timestamp": "2026-12-08T21:26:14.189466+00:00"}
{"request_id": "1e6691c8-2fb0-4172-9f00-27bc26928ac9", "level": "WARNING", "logger": "opensearch", "event": "POST http://opensearch:9200/documents/_search [status:400 request:0.187s]", "timestamp": "2026-12-08T21:26:18.065320+00:00"}
{"request_id": "1e6691c8-2fb0-4172-9f00-27bc26928ac9", "level": "ERROR", "logger": "app.api.errors", "event": "Dependency error", "dependency": "opensearch", "status": 503, "cause": "RequestError: 400 illegal_argument_exception", "reason": null, "context": {}, "timestamp": "2026-12-08T21:26:18.066253+00:00"}
{"request_id": "1e6691c8-2fb0-4172-9f00-27bc26928ac9", "level": "ERROR", "logger": "app.api.errors", "event": "Dependency error", "dependency": "opensearch", "status": 503, "cause": "RequestError: 400 illegal_argument_exception", "reason": null, "context": {}, "timestamp": "2026-12-08T21:26:18.066253+00:00"}
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"1607a9d8-a47f-4b0c-92a5-9427ec24c9d1","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/_plugins/_ml/models/_search' -d '{"query": {"match_all": {}}, "_source": ["name", "model_state"]}'
{"took":306,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":11,"relation":"eq"},"max_score":1.0,"hits":[{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_2","_version":1,"_seq_no":3,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_3","_version":1,"_seq_no":4,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_6","_version":1,"_seq_no":7,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_8","_version":1,"_seq_no":9,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_5","_version":1,"_seq_no":6,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_7","_version":1,"_seq_no":8,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_4","_version":1,"_seq_no":5,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_0","_version":1,"_seq_no":1,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_9","_version":1,"_seq_no":10,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}},{"_index":".plugins-ml-model","_id":"-dqGV6IBHImv1JUcuLj1_1","_version":1,"_seq_no":2,"_primary_term":1,"_score":1.0,"_source":{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}}]}}(exit 0)
```

```text
$ docker compose logs api --no-log-prefix | grep -E "ERROR|WARNING|Dependency" | tail -n 20
{"request_id": "1e6691c8-2fb0-4172-9f00-27bc26928ac9", "level": "WARNING", "logger": "opensearch", "event": "POST http://opensearch:9200/documents/_search [status:400 request:0.187s]", "timestamp": "2026-12-08T21:26:18.065320+00:00"}
{"request_id": "1e6691c8-2fb0-4172-9f00-27bc26928ac9", "level": "ERROR", "logger": "app.api.errors", "event": "Dependency error", "dependency": "opensearch", "status": 503, "cause": "RequestError: 400 illegal_argument_exception", "reason": null, "context": {}, "timestamp": "2026-12-08T21:26:18.066253+00:00"}
{"request_id": "ef9e3945-ae70-4777-9d27-baf8f5a74e1d", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", "timestamp": "2026-12-08T21:26:23.003009+00:00"}
(exit 0)
```

```text
$ docker compose down
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-ollama-1  Stopping
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0)
```

```text
$ rm .env && mv .env.l57-aside .env && ls -a | grep "^\.env" && ! grep -q "^API_KEYS=replace-with-a-random-key" .env && echo real-key-restored
.env
.env.example
real-key-restored
(exit 0)
```

```text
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
#4 DONE 0.0s

#5 [internal] load .dockerignore
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 3.18kB 0.4s done
#8 DONE 0.4s

#9 [runtime 1/4] RUN useradd --system --uid 10001 app
#9 CACHED

#10 [base 2/3] WORKDIR /app
#10 CACHED

#11 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#11 CACHED

#12 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#12 CACHED

#13 [base 3/3] COPY pyproject.toml uv.lock ./
#13 CACHED

#14 [runtime 2/4] WORKDIR /app
#14 CACHED

#15 [build 1/1] RUN uv sync --locked --no-dev
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:5659c1cb010b63d8281aa48582cf62e7813dabd905f913df5749894634c05d76 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Network nevis_search  Creating
 Network nevis_search  Created
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Container nevis-ollama-1  Creating
 Container nevis-opensearch-1  Creating
 Container nevis-ollama-1  Created
 Container nevis-opensearch-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Running
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth'
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is unavailable"}
HTTP 503
(exit 0)
```

```text
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          30 seconds ago   Up 8 seconds (healthy)    127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       30 seconds ago   Up 29 seconds (healthy)   11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   30 seconds ago   Up 29 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

## 8. Final checks: the stack is up and seeded



```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $(grep API_KEYS .env | cut -d= -f2 | cut -d, -f1)" 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"1607a9d8-a47f-4b0c-92a5-9427ec24c9d1","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=utility%20bill'
[{"type":"client","client":{"id":"75d354ad-9a1f-49e4-81ce-e08f7462a1b3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"989c5cf1-84d3-46a3-8b52-b2ca925d29d6","client_id":"d162f74c-06ca-4275-96f8-5eca47487bd0","title":"Electricity bill, March 2026","created_at":"2026-12-08T21:23:08.890499Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on 15 April 2026."}}]
HTTP 200
(exit 0)
```

```text
$ curl -sS 'http://127.0.0.1:9200/documents/_count'; echo; curl -sS 'http://127.0.0.1:9200/clients/_count'
{"count":4,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
{"count":3,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}(exit 0)
```

```text
$ docker compose logs api --no-log-prefix | grep -E "WARNING|ERROR" | tail -n 10
{"request_id": "012b9e32-fcf3-4d26-a051-5c50162b978e", "level": "WARNING", "logger": "opensearch", "event": "POST http://opensearch:9200/documents/_search [status:400 request:0.182s]", "timestamp": "2026-12-08T21:27:24.933909+00:00"}
{"request_id": "012b9e32-fcf3-4d26-a051-5c50162b978e", "level": "ERROR", "logger": "app.api.errors", "event": "Dependency error", "dependency": "opensearch", "status": 503, "cause": "RequestError: 400 illegal_argument_exception", "reason": null, "context": {}, "timestamp": "2026-12-08T21:27:24.934673+00:00"}
{"request_id": "c2b63b57-1f54-4ef0-b727-853495bfd3df", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", "timestamp": "2026-12-08T21:27:28.496035+00:00"}
(exit 0)
```

```text
$ wc -l README.md docs/examples.md
  250 README.md
   71 docs/examples.md
  321 total
(exit 0)
```

```text
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1349 items / 81 deselected / 1268 selected

tests/component/test_app.py ........                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 21%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 33%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 47%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 51%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 64%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 66%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 67%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 71%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 86%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py .........                                        [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1552      0    272      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1268 passed, 81 deselected in 49.50s =====================
(exit 0)
```

```text
$ git status --short
 M README.md
 M docs/configuration.md
 M docs/examples.md
 M docs/operations.md
 M meta/tickets/0057-quick-start-to-a-first-search.md
(exit 0)
```

```text
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED              STATUS                        PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          About a minute ago   Up About a minute (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       About a minute ago   Up About a minute (healthy)   11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   About a minute ago   Up About a minute (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```
