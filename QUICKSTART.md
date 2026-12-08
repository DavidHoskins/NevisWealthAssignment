# Quick start

Use this guide to start the search API, try it and run the tests. For more detail, see the [README](README.md), the [API reference](docs/api.md) and the [trade-offs](docs/trade-offs-and-next-steps.md). No hosted instance of the API exists ([deployment](docs/trade-offs-and-next-steps.md#deployment)).

## Requirements

- Linux (tested on WSL Ubuntu), with Docker, Compose 2.24.4 or later, and GNU make.
- About 4.5 GB of images (about 7 GB on disk) and about 6 GB of memory for Docker.
- `vm.max_map_count` of 262144 or more. To see it, run `cat /proc/sys/vm/max_map_count`.
- The first start takes a few minutes. It downloads the summary model and the embedding model (about 1 GB).

## 1. Start the stack

    make up

This creates `.env` with a random API key if `.env` does not exist. Then it builds the API image and starts the stack. It returns when OpenSearch, Ollama and the API are healthy.

## 2. Load the example data

    make seed

This creates three clients and uploads four documents from `data/seed.json`. It shows each new record. A second run stops with `409`, because the data is already there. To start again, run `make clean`, `make up` and `make seed`.

## 3. Get the API key

    KEY=$(grep '^API_KEYS=' .env | cut -d= -f2 | cut -d, -f1)
    echo "$KEY"

The first command puts the first API key from `.env` in `KEY`. The second command shows it for step 5.

## 4. Search

    curl -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth'

The response is John Doe, because the domain of his email matches the query. Your IDs are different. [Example queries](docs/examples.md) has the other example searches.

    [{"type":"client","client":{"id":"1607a9d8-a47f-4b0c-92a5-9427ec24c9d1","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]

## 5. Use Swagger

Open http://127.0.0.1:8000/docs in a browser. Press **Authorize**. Paste the API key from step 3 into **Value**. In the dialog, press **Authorize**. Press **Close**. In an endpoint, press **Try it out**. Type the values. Press **Execute**.

## 6. Create a client and upload a document

This step stores a new client and a new document. After it, some searches can give more results than [Example queries](docs/examples.md) shows.

    RESPONSE=$(curl -sS -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"first_name": "Tomasz", "last_name": "Nowak", "email": "tomasz.nowak@example.com"}')
    echo "$RESPONSE"
    CLIENT=$(echo "$RESPONSE" | grep -o '"id":"[^"]*"' | cut -d'"' -f4)

The API returns `201` and the new client with its `id`. The last command puts that `id` in `CLIENT`.

    curl -sS -X POST "http://127.0.0.1:8000/clients/$CLIENT/documents" -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title": "Pension transfer note", "content": "Tomasz Nowak asks to move his workplace pension from Harbour Life to a self-invested personal pension. Transfer value 48,200 GBP. No exit fee."}'

The API returns `201` and the document with its `id`, `created_at` and `summary`. The summary model writes the summary during the request, so an upload takes some seconds.

    curl -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=pension%20transfer'

The response includes the new document. Search results show its `summary`, not its `content`.

## 7. Run the tests

    make check
    make test-integration

`make check` runs lint, the type check, and the unit and component tests. It does not use a stack. `make test-integration` starts a test stack (`nevis-test`), runs the tests on it and then removes it. The stack from step 1 does not change. The first run downloads the summary model again (about 1 GB) and keeps it for later runs. The two examples from the brief, `NevisWealth` and `address proof`, are tests in `tests/integration/test_search.py`.

## 8. Stop or reset

- `make down` stops the stack and keeps the data. The next `make up` waits until OpenSearch loads the embedding model again.
- `make clean` stops the stack and deletes all data, with the summary model and the embedding model.

## Without make

From the repository root, run these commands. The first command creates `.env` only if it does not exist.

    [ -f .env ] || cp .env.example .env
    docker compose up -d --wait
    docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json

A new `.env` from `.env.example` has the API key `replace-with-a-random-key`. Use it only on your own computer.

## Where to look in the code

| Path | What it holds |
|---|---|
| `app/search/queries.py`, `app/search/rrf.py` | The two search queries and their merge |
| `app/services/`, `app/repositories/` | The flows, the OpenSearch calls, their error mapping and the uses-line split |
| `app/summarizer/ollama.py` | The summary model calls, the prompt and the reply checks |
| `app/bootstrap/resources/` | The index mappings and the two pipelines |
| `tests/integration/test_search.py`, `test_client_mapping.py` | Search and the client analysers on a real test stack |

## If something fails

- To see the status of each container, run `make ps`. To see the logs, run `make logs`. For more help, see [Health](docs/operations.md#health), [Startup check](docs/operations.md#startup-check) and [Logs](docs/operations.md#logs).
- A search can return `503` just after OpenSearch restarts. Wait until `curl http://127.0.0.1:8000/health` returns `200`.
- If OpenSearch does not start, check `vm.max_map_count` (see [Requirements](#requirements)).
