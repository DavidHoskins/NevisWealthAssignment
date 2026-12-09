# Nevis Search API

The API searches clients and their documents and returns one ranked list.
It uses FastAPI and OpenSearch, and a local summary model writes a summary
of each document at upload.

[Quick start](QUICKSTART.md) · [API](docs/api.md) · [Trade-offs and next steps](docs/trade-offs-and-next-steps.md) ·
[Configuration](docs/configuration.md) · [Operations](docs/operations.md) · [Example queries](docs/examples.md)

| Endpoint | What it does |
|---|---|
| [`POST /clients`](docs/api.md#clients) | Create a client |
| [`POST /clients/{client_id}/documents`](docs/api.md#documents) | Upload a document for a client; the summary model writes its summary |
| [`GET /search?q=`](docs/api.md#search) | Search clients and documents; one ranked list |
| [`GET /health`](docs/api.md#health) | The state of OpenSearch and Ollama; no API key |
| `/docs` | Swagger UI: try each endpoint in a browser |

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

Only the API is on both networks. The API sends plain text, and OpenSearch
makes the embeddings.

**Upload:** the API validates the request and checks that the client
exists. The summary model writes a summary of 2 to 3 sentences, then a
uses line ("proof of payment, proof of address, …"). The ingest pipeline
divides the title and the content into chunks of 150 tokens (about 150
English words). It makes one chunk for each uses phrase. The embedding
model makes an embedding for each chunk. Then the API returns `201`.

**Search:** a client search and a document search run at the same time.
Clients match on the name, the email and the description, with keyword
search only. The email analysers divide each email into words, prefixes and
fragments. Documents match on keyword search (BM25) or on semantic search,
when the similarity of a chunk reaches a threshold. Reciprocal rank fusion
(RRF) merges the two lists.

## Run it

Requirements: Docker with Compose 2.24.4 or later, GNU make, about 6 GB of
Docker memory, `vm.max_map_count` ≥ 262144. See the platforms below.

### Supported platforms

We built and tested the project on one computer. It is a Windows PC
(x86-64) with Ubuntu in WSL 2 and about 16 GB of memory for WSL. We had no Mac or
ARM computer for tests. Thus the table shows what we tested and what we
expect.

| Platform | Status | Notes |
|---|---|---|
| Windows 10 or 11 with WSL 2 | Tested | Run all commands in the WSL shell. Docker Desktop with the WSL 2 back end is not tested. |
| Linux, x86-64 | Tested | Ubuntu in WSL 2, with Docker Engine. |
| Linux, ARM64 | Not tested | The OpenSearch and Ollama images have ARM64 builds. |
| macOS, Intel | Not tested, expected to work | Use Docker Desktop. See the macOS notes. |
| macOS, Apple Silicon | Not tested, a risk | See the macOS notes. |
| Windows without WSL | Not supported | `make` and the example commands need a Bash shell. |

macOS notes:

- Set the Docker Desktop memory to 6 GB or more (Settings, Resources).
  The default is often less.
- macOS has GNU make 3.81. We did not test the `Makefile` with this
  version. If `make` fails, install GNU make with Homebrew
  (`brew install make`) and use `gmake`.
- The `sysctl` command in the quick start is for Linux only. On macOS,
  `vm.max_map_count` comes from the Linux VM of Docker Desktop.
- Ollama in Docker cannot use the Apple GPU. It uses the CPU, as in our
  tests, so the upload time depends on the CPU.
- On Apple Silicon, the embedding model runs in the OpenSearch ML Commons
  plugin with PyTorch for ARM64. We did not test this. If the startup check
  stops at the embedding model, this is the probable cause. Docker Desktop
  can emulate x86-64 (`DOCKER_DEFAULT_PLATFORM=linux/amd64`). We did not
  test this, and it is slow.

    make up      # create .env with a random API key if missing, build the API image, start the stack
    make seed    # create three clients and upload four documents from data/seed.json
    make down    # stop the stack and keep the data
    make clean   # reset: stop the stack and delete all data and the models

The first `make up` downloads about 4.5 GB of images and about 1 GB of
models. The [quick start](QUICKSTART.md) goes from `make up` to a first
search, Swagger and the tests. [Operations](docs/operations.md) has all the
`make` targets and the details of the stack.

The stack is for local use only. OpenSearch runs with its security plugin
off, and all ports are on `127.0.0.1`. No hosted instance exists
([deployment](docs/trade-offs-and-next-steps.md#deployment)).

## Tests

    make check              # lint, type check, unit and component tests, 90% coverage minimum
    make test-integration   # integration tests on a separate test stack (nevis-test)
    make eval               # one search-quality evaluation run on its own stack

`make check` does not use a stack. The two examples from the brief,
`NevisWealth` and `address proof`, are tests in `tests/integration/test_search.py`.
[Evaluation](docs/evaluation.md) explains `make eval`.

## API at a glance

Each business endpoint needs the header `X-API-Key: <key>`. `make up` puts
a random API key in a new `.env` ([how to get it](QUICKSTART.md#3-get-the-api-key)).

- `POST /clients` with `first_name`, `last_name`, `email`, and optionally
  `description` and `social_links`: `201` and the client. An email that
  exists, in any case, gets `409`.
- `POST /clients/{client_id}/documents` with `title` and `content`: `201`
  and the document with its `summary`. An upload takes some seconds.
- `GET /search?q=<query>`: `200` and one ranked array of clients and
  documents, each with a `type`. A document comes without its `content`.
- `GET /health`: `200` when OpenSearch and Ollama are up, else `503`.

The `utility bill` search, on the data from `make seed`:

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=utility%20bill'

```json
[{"type": "client", "client": {"id": "6cdc515b-…", "first_name": "Mary", "last_name": "Smith",
   "email": "mary.smith@example.com",
   "description": "Sent a utility bill as proof of her new address", "social_links": []}},
 {"type": "document", "document": {"id": "671d7c97-…", "client_id": "bc168d6a-…",
   "title": "Electricity bill, March 2026", "created_at": "2026-12-08T23:31:07.252721Z",
   "summary": "Ms Anika Patel's electricity bill for the period from 1 to 31 March 2026, …"}}]
```

Mary Smith matches on her description. The bill does not contain
"utility", so keyword search does not find it. Semantic search finds it:
its best chunk has a similarity of 0.655, over the 0.56 threshold.
[Example queries](docs/examples.md) shows the brief's two examples.
`NevisWealth` returns John Doe, from his email. `address proof` returns
Mary Smith, but not the bill in the recorded run ([how often](#key-limitations)).

Each error is `application/problem+json` (RFC 9457), with `type`, `title`,
`status` and `detail`. The [API reference](docs/api.md) has the input
rules, the search rules and the status codes.

## Key limitations

- **The brief's "address proof" example does not work each time.**
  Semantic search finds the bill only when the uses line names the use,
  for example "proof of address". In a first probe, the summary model named
  it for the bill in 4 of 10 tries. It named it in 6 of 6 and 2 of 3 uploads
  in two evaluations, and in 2 of 3 seed loads.
- **A wrong uses phrase matches in full.** The gym membership shows no
  address, but it has a similarity of 1.0 for "proof of address".
- **The 0.56 threshold rests on a small set** of 25 documents and 22
  queries.
- **Uploads are slow.** Each upload waits for two calls to the summary
  model, and Ollama does one request at a time.
- **No endpoint reads, changes or deletes one client or document, and
  search has no pagination.** After the upload, no endpoint returns the
  `content` of a document.

The full list is in [known limitations](docs/trade-offs-and-next-steps.md#known-limitations).

## More documentation

- [The code map](QUICKSTART.md#where-to-look-in-the-code): the main files for search, upload and the summary model.
- [Trade-offs and next steps](docs/trade-offs-and-next-steps.md): each decision with
  its reason and cost, the evaluation evidence, all known limitations and what we do next.
- [API](docs/api.md) · [Example queries](docs/examples.md) ·
  [Configuration](docs/configuration.md) · [Operations](docs/operations.md) ·
  [Evaluation](docs/evaluation.md) · [Development](docs/development.md)
- [The design](meta/research/2026-12-01-search-api-architecture.md) and
  [the decision records (ADRs)](meta/decisions/).
