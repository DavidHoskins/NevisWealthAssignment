---
date: "2026-12-08"
type: validation
ticket: "0066"
plan: meta/plans/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md
---

# 0066: Accuracy Review on a Fresh Stack: validation

Every command run for ticket 0066, with its full output, exit code and
duration, in order. All commands ran in WSL Ubuntu through script files,
from `/mnt/f/Nevis - Backend Home Assignment`, on
`ticket/0066-accuracy-review-on-a-fresh-stack` at `7820e2b` (0061-0065
merged), with the changes uncommitted. `L66` is the session scratchpad
folder `/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l66`
(the scripts, the claim script and the raw logs), and `CHECKS` is
`.../scratchpad/t60/checks` (the epic's `ste_check.py` and
`link_check.py`, mounted read-only into `tools`).

The runner prints each command as `$ <command>`, then its output, then
`(exit N, S s)`: the exit code and the seconds it took. The API key is
redacted to `<key>`; `$KEY` is the first key in `.env`. `curl` calls add
`-sS -w '\nHTTP %{http_code}\n'` (or `-w` alone) to show the status, where
the documented command does not already have it. The user approved
`make clean` on the dev stack.

## Summary

| Check | Result |
|---|---|
| Claim inventory (`L66/claims.py`, 888 claims in 10 documents) | 0 wrong by the mechanical checks; 26 `MISSING`/`check`/`manual` rows, all false positives (section 1.2); numbers reviewed by hand (section 1.3); 9 claims wrong and fixed (section 6) |
| Fresh stack: `make clean`, `make up` | `make up` returned in 192 s; embedding model registered and deployed in 41 s; summary model 986 MB pulled in 89 s |
| `make seed` | 3 clients, 4 documents (exit 0); a second run stops with `409` (exit 2) |
| Every request in `QUICKSTART.md`, `README.md`, `docs/api.md`, `docs/examples.md` | All status codes as documented. Changed outputs: the generated summaries, the IDs, "address proof" (Mary Smith only, no bill), the `utility bill` similarity (0.655, was 0.572) |
| `/docs`, `/openapi.json` | `200`; the security scheme is `ApiKey`, header `X-API-Key` |
| The chunk unit (`_simulate`) | 150 analyser tokens: 150 English words, or 150 CJK characters, per chunk |
| Restart: `make down`, `make up` | `make up` 48 s; `/health` and the first search `200` at once; 0 warnings |
| Without make (`.env` set aside, trap) | `/health` `200`; the placeholder key searches (`200`); `.env` restored, same hash; then the real key `200`, the placeholder `401` |
| `make check` | exit 0, 1276 passed, 100% coverage |
| `make test-integration` | exit 0, 82 passed (5.3) |
| `make -n eval`, `make -n eval-report` | the commands as documented; `make eval-report` with no runs prints the hint and stops |
| Final STE, links, `wc -l`, terms | 0 blocking (after one README fix), 128 links 0 broken 0 pending, `QUICKSTART.md` 98 and `README.md` 149 lines, no banned term or ticket number (7) |
| End state | dev stack up, seeded with exactly `data/seed.json` (3 clients, 4 documents) |

## 1. Claim inventory and mechanical checks (phases 1 and 2)

### 1.1 The script

`L66/claims.py` reads `README.md`, `QUICKSTART.md`, `docs/*.md` and the
explainer's changed sections (the intro, 1.3, 1.4, 2.1, 2.7, 3.5, 5.5,
6.5, 7.3, 7.4, 8.1, 8.2, 8.4, 9.2, 10.1, 10.2, 11, 12). It lists one row
for each claim:

- `make` targets in code spans and code lines, against `.PHONY` in the
  `Makefile`;
- paths in code spans and link targets, against the file system;
- endpoints, against the route definitions in `app/api/routes/` and the
  OpenSearch calls in `app/`;
- environment variables, against `.env.example` and `app/config.py`, with
  each `VAR (default)` compared to `.env.example`; `Makefile` variables
  against its `?=` lines; the `QUICKSTART.md` shell variables against
  their assignments;
- quoted log lines and details in code spans, against a grep of `app/`;
- numbers with a unit, against a grep of the configuration, the code, the
  notes, the validations, the ADRs and the design (`found` = the number
  is in one of them; each one was then checked by hand, section 1.3);
- status codes in code spans, against a grep of `app/`.

```text
$ docker compose run --rm -T -v $L66:/l66:ro tools python /l66/claims.py problems
claims: 888
README.md {'ok': 55, 'MISSING': 2, 'found': 6}
QUICKSTART.md {'ok': 51, 'found': 6, 'MISSING': 1}
docs/api.md {'ok': 57, 'found': 13, 'MISSING': 1, 'manual': 1}
docs/configuration.md {'ok': 52, 'found': 1, 'manual': 1}
docs/development.md {'ok': 11}
docs/evaluation.md {'ok': 19, 'MISSING': 4, 'found': 3}
docs/examples.md {'ok': 7, 'found': 2}
docs/operations.md {'ok': 144, 'found': 19, 'check': 1, 'MISSING': 2}
docs/trade-offs-and-next-steps.md {'ok': 87, 'found': 25, 'MISSING': 4}
meta/research/2026-12-08-system-explainer.md {'ok': 269, 'found': 19, 'manual': 6, 'MISSING': 10, 'check': 1, 'CHECK': 2, 'planned': 6}
(26 problem rows, listed with their results in 1.2)
(exit 0)
```

The full table (888 rows) is in section 10.

### 1.2 The rows that are not `ok`

| Rows | Result | Reason |
|---|---|---|
| `/clients/{client_id}/documents` (README 13, 92; api 52; operations 318) | ok | The route is added with `router.add_api_route` in `app/api/routes/documents.py:30-31`, which the script's regex does not read; `/openapi.json` lists it (3.4) |
| `test_client_mapping.py` (QUICKSTART 92) | ok | `tests/integration/test_client_mapping.py`; the table cell names the folder in the same cell |
| `run.json`, `memory.tsv`, `api.log`, `meta/evaluation/local` (evaluation 13, 17; explainer 1450, 1475, 1480, 1748) | ok | Files that `make eval` writes (`Makefile:101-108`, `scripts/evaluation/run.py:176`); the folder is git-ignored and made by `make eval` |
| `run.py`, `report.py`, `queries.json`, `resources/` (explainer) | ok | Relative to the folder that the same sentence names: `scripts/evaluation/`, `data/evaluation/`, `app/bootstrap/` |
| `/_plugins/_ml/profile/models/` (operations 83, explainer 591) | ok | `app/bootstrap/opensearch.py:13`, `get_profile_models` (the opensearch-py call for that path) |
| `config.json` (operations 243) | unverifiable | A file inside the OpenSearch pretrained model list, outside the repository |
| `make test-eval`, `make certs`, `make test-deploy-smoke`, `/clients/{id}` (trade-offs 333-368) | ok | Next steps, named as not built |
| `make certs`, `deploy-env`, `test-deploy-smoke`, `test-eval`, `test` (explainer 12) | ok | Section 12 is history; it says these were missing |
| `405` (api 155, configuration 181, explainer 1617) | ok | FastAPI's default; checked live (3.14) |
| `429` (explainer 1057) | ok | An OpenSearch answer that `app/repositories/` maps to `503` (design 3.2); not reproducible live |
| `CAUTION` (explainer) | ok | A callout label, not a claim |
| `huggingface/sentence-transformers/all-MiniLM-L6-v2` (explainer 545) | ok | A model name, not a path: `.env.example:6` |
| `CHECK default` for `DOCUMENT_USES_EXPANSION`, `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (explainer 1441, 1564) | ok | False positives: the parentheses hold a line reference, not a default |

### 1.3 Numbers, checked by hand

| Claim | Where | Source | Result |
|---|---|---|---|
| 150 words (chunk size) | README 44, api 78, operations 180 | `documents-ingest.v3.json:14` `token_limit: 150`; `_simulate` (3.8) | **fixed**: 150 tokens (item 2) |
| 150 tokens | trade-offs 72, explainer | as above | ok |
| 4.5 GB of images, 7 GB on disk | README 65, QUICKSTART 8, operations 64 | 0007 validation (1.16 + 3.43 GB compressed); 3.1 `docker image ls`: 5.09 + 1.69 + 0.21 GB | ok |
| about 1 GB of models | README 65, QUICKSTART 10, 22, 67, operations 26 | 3.1: `nevis_ollama-models` 986.1 MB, plus the 90 MB embedding model | ok |
| 6 GB of Docker memory | README 58, QUICKSTART 8, operations 65, trade-offs 132 | the design's memory budget; OpenSearch 2 GiB heap (`docker-compose.yml:42`) and Ollama about 1,670 MiB (0050 report, 5.2) | ok (not measured here) |
| a few minutes (first start) | QUICKSTART 10, operations 248 | 3.1: 192 s | ok |
| about 40 s and a 90 MB download (first embedding deploy) | operations 158 | 3.1: 23:28:32 to 23:29:13, 41 s; the 90 MB from the 0016 PR doc | ok |
| 986 MB, about 90 s (summary model pull) | operations 219-220 | 3.1: 986 MB, 23:29:15 to 23:30:44, 89 s | ok |
| progress every 10 s | operations 221 | 3.1: progress lines 10 s apart | ok |
| 8 s, about 17 s, about 40 s (restart) | operations 89, 96; trade-offs 305-306; explainer 589, 1590; design 8.7 | 0059 validation 1.3 and 4.2 | **fixed**: each figure names its part (items 4, 5) |
| `make up` after `make down` | operations 86-92 | 3.16: 48 s, then `/health` and a search `200` at once | ok |
| 45 minutes `start_period`, 37 minutes worst case, 8 minutes margin | operations 113-120, explainer 157-170 | `docker-compose.yml:36`; 120 + 4 × 300 + 900 s = 2220 s = 37 min | ok |
| every 5 s; 30 s timeout | operations 100, 108 | `docker-compose.yml:33-34` | ok |
| 312 kWh, 28.6p, £14.20, £103.43 | README, api, examples | `data/seed.json` | ok |
| 100, 254, 2000, 2048 characters, 10 links | api 37-40 | `app/schemas/clients.py:69-94` | ok |
| 200 characters (title), 20000, 25000, `12 × (200 + cap) + 25` | configuration 145-153 | `app/schemas/documents.py:18`, `app/config.py:22-28, 132, 155-169`, `documents.v2.json` | ok |
| 262144 bytes, 256 KiB | api 152 | `.env.example:2` | ok |
| about 5 to 8 s (one-page bill upload) | api 84 | design, the summary measurements (4.5-6.8 s warm, 7.5-8.0 s cold); 3.12: 4 s; seed gaps 2.6-5.1 s | ok (this run was at the low end) |
| up to about 50 s (full context) | api 85, trade-offs 116 | 0033 note | ok (not repeated) |
| 25 documents, 22 queries, 526 pairs, 50 relevant pairs | README, api, evaluation, trade-offs | 0050 note; 5.2 report ("of 526") | ok |
| 0.564-0.569, 33-36 errors, margin 0.005 or less | evaluation, trade-offs | 5.2: 0.564/33/0.0053, 0.564/36/0.0053, 0.569/35/0.0003 | ok |
| upload median 6.0 s; 4.0 s with the uses line off | trade-offs 246 | 5.2 (6.02 s); 0047 note | ok |
| warm search 24.5-25.2 ms; memory 3,197-3,249 MiB, about 1,670 MiB | trade-offs 247-248 | 5.2 | ok |
| 0.948, 0.093, 0.226, 0.477, 1.0 | README, examples, evaluation, trade-offs | 0050 and 0047 notes; 5.2 (gym 1.0000, gas bill 0.4772) | ok |
| similarity 0.572 (`utility bill`) | README 113, examples 73 | 3.7: score 0.8273676, cosine 0.655 | **fixed**: recaptured as 0.655 |
| 0.236 (`holiday in Portugal`) | examples 83 | 3.7: score 0.6177755, cosine 0.236 | ok |
| "address proof" this run (0.948, bill in results) | examples 47-52 | 3.6, 3.7: no bill; uses line "Record of payment, billing information, utility usage"; cosine 0.285 | **fixed**: recaptured |
| 46 MB test model | operations 36 | `tests/integration/test_summary_model.py:14` names `all-minilm:22m`; 46 MB in the 0020 plan and the 0045 probe note | ok (size not measured here) |
| 2 s (double register window) | operations 236, trade-offs 312 | design, the startup check notes | unverifiable: a race, not reproduced |
| about 10 s after OpenSearch stops | trade-offs 309 | design 8.7, 0035 | unverifiable: not reproduced |
| 85% of the 2 GiB heap; over a minute | trade-offs 299-301 | `docker-compose.yml:42`; 0032 note | ok (not reproduced) |
| 10 to 14 hours | trade-offs 23 | the brief | unverifiable: the brief is not in the repository |
| about 1 s (query expansion), about 25 ms (search) | trade-offs 334 | estimate; 5.2 (24.5-25.2 ms) | ok |
| 384 dimensions | trade-offs 71 | `documents.v2.json` | ok |
| 100 chunks, about 40% | trade-offs 284-285 | `tests/integration/test_documents_repository.py:13`; design 2.4 | ok |
| 8192 tokens, 20,000 characters | trade-offs 280-281 | `.env.example:14, 18` | ok |

## 3. Fresh stack (phase 3)

### 3.1 Reset and first start

```text
$ git log -1 --oneline && git branch --show-current && git status --short
7820e2b Complete ticket 0065
ticket/0066-accuracy-review-on-a-fresh-stack
 M meta/plans/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md
 M meta/tickets/0066-accuracy-review-on-a-fresh-stack.md
(exit 0, 2 s)
```

```text
$ make help
make help              List the targets
make build             Build the dev and runtime images
make env               Create .env with a random API key (never overwrites)
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy
make down              Stop the stack, keeping data
make clean             Stop the stack and delete all data and models
make seed              Load the README example clients and documents into the running stack
make logs              Follow the service logs
make ps                Show service status
make shell             Shell in the tools container
make lint              ruff check and ruff format --check
make format            ruff format
make typecheck         mypy in strict mode
make test-unit         Unit tests
make test-component    Component tests
make test-integration  Integration tests against a separate stack; Ollama models are kept in nevis-test-ollama-models
make check             lint, typecheck, unit and component tests, 90% coverage minimum
make lock              Regenerate uv.lock after changing pyproject.toml
make eval              One evaluation run (DOCUMENT_USES_EXPANSION, RUN) on a fresh nevis-eval stack, written to EVAL_RESULTS (meta/evaluation/local)
make eval-report       Tables from every evaluation run in EVAL_RESULTS (meta/evaluation/local)
(exit 0, 0 s)
```

```text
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
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Volume nevis_opensearch-data  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Volume nevis_ollama-models  Removing
 Volume nevis_opensearch-data  Removed
 Volume nevis_ollama-models  Removed
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0, 5 s)
```

```text
$ make up
docker compose build api
#1 [internal] load local bake definitions
#1 reading from stdin 410B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 853B 0.2s done
#2 DONE 0.2s

#3 [internal] load metadata for docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#3 DONE 0.0s

#4 [internal] load metadata for ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#4 DONE 1.3s

#5 [internal] load .dockerignore
#5 transferring context: 33B 0.0s
#5 transferring context: 406B 0.2s done
#5 DONE 0.2s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 13.68kB 1.0s done
#8 DONE 1.0s

#9 [runtime 1/4] RUN useradd --system --uid 10001 app
#9 CACHED

#10 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#10 CACHED

#11 [runtime 2/4] WORKDIR /app
#11 CACHED

#12 [base 2/3] WORKDIR /app
#12 CACHED

#13 [base 3/3] COPY pyproject.toml uv.lock ./
#13 CACHED

#14 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#14 CACHED

#15 [build 1/1] RUN uv sync --locked --no-dev
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:95319b21906f853aa8cbadeea207533e70be4de97831acf08c1f3e452d693c72 done
#17 naming to docker.io/library/nevis-search-api:runtime 0.0s done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Network nevis_search  Creating
 Network nevis_search  Created
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Volume "nevis_opensearch-data"  Creating
 Volume "nevis_opensearch-data"  Created
 Volume "nevis_ollama-models"  Creating
 Volume "nevis_ollama-models"  Created
 Container nevis-ollama-1  Creating
 Container nevis-opensearch-1  Creating
 Container nevis-ollama-1  Created
 Container nevis-opensearch-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Starting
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
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0, 192 s)
```

```text
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED         STATUS                   PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          3 minutes ago   Up 2 minutes (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       3 minutes ago   Up 3 minutes (healthy)   11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   3 minutes ago   Up 3 minutes (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0, 1 s)
```

```text
$ docker compose ps --format '{{.Service}} {{.Ports}}'
api 127.0.0.1:8000->8000/tcp
ollama 11434/tcp
opensearch 9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0, 1 s)
```

```text
$ docker image ls --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E '^(opensearchproject/opensearch|ollama/ollama|nevis-search-api):'
nevis-search-api:runtime 209MB
nevis-search-api:eval 209MB
nevis-search-api:dev 358MB
ollama/ollama:0.40.19 5.09GB
opensearchproject/opensearch:<none> 1.69GB
(exit 0, 0 s)
```

```text
$ docker system df -v | grep -E 'nevis_|^opensearchproject|^ollama|^nevis-search-api'
nevis-search-api                     runtime        95319b21906f   2 hours ago     209MB     208.9MB       104.5kB       1
nevis-search-api                     eval           aa80a9aa021b   5 hours ago     209MB     208.9MB       103.3kB       0
nevis-search-api                     dev            c60ff57c172e   2 days ago      358MB     162.9MB       195.2MB       0
ollama/ollama                        0.40.19        3b49fee2c2c3   11 days ago     5.09GB    0B            5.092GB       1
nevis_opensearch-data                                              1         789.6MB
nevis_ollama-models                                                1         986.1MB
(exit 0, 1 s)
```

```text
$ docker compose logs api --no-log-prefix | grep -E '"logger": "app.bootstrap' | grep -vE 'progress|pulling [0-9a-f]' | cut -c1-260
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Waiting up to 120.0 s for OpenSearch to report yellow or green", "timestamp": "2026-12-08T23:28:32.010560+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "OpenSearch cluster is green", "timestamp": "2026-12-08T23:28:32.025753+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Set cluster setting plugins.ml_commons.only_run_on_ml_node to false", "timestamp": "2026-12-08T23:28:32.149374+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Set cluster setting action.auto_create_index to -client-emails*,-clients*,-documents*,+*", "timestamp": "2026-12-08T23:28:32.254793+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Registering embedding model huggingface/sentence-transformers/all-MiniLM-L6-v2 version 1.0.2", "timestamp": "2026-12-08T23:28:32.314580+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 1, task CREATED); retrying in 0.5 s", "timestamp": "2026-12-08T23:28:33.089621+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 2, task CREATED); retrying in 1.0 s", "timestamp": "2026-12-08T23:28:33.599893+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 3, task CREATED); retrying in 2.0 s", "timestamp": "2026-12-08T23:28:34.608661+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 4, task CREATED); retrying in 4.0 s", "timestamp": "2026-12-08T23:28:36.619637+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 5, task CREATED); retrying in 5.0 s", "timestamp": "2026-12-08T23:28:40.631965+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 6, task CREATED); retrying in 5.0 s", "timestamp": "2026-12-08T23:28:45.642786+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task -ev8V6IB_wkGBJ9txJ_z not ready (attempt 7, task CREATED); retrying in 5.0 s", "timestamp": "2026-12-08T23:28:50.654116+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Deploying embedding model --v8V6IB_wkGBJ9ty58C", "timestamp": "2026-12-08T23:28:55.680884+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task _ev9V6IB_wkGBJ9tHZ-R not ready (attempt 1, task CREATED); retrying in 0.5 s", "timestamp": "2026-12-08T23:28:55.757242+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task _ev9V6IB_wkGBJ9tHZ-R not ready (attempt 2, task RUNNING); retrying in 1.0 s", "timestamp": "2026-12-08T23:28:56.267550+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task _ev9V6IB_wkGBJ9tHZ-R not ready (attempt 3, task RUNNING); retrying in 2.0 s", "timestamp": "2026-12-08T23:28:57.277652+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task _ev9V6IB_wkGBJ9tHZ-R not ready (attempt 4, task RUNNING); retrying in 4.0 s", "timestamp": "2026-12-08T23:28:59.288352+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task _ev9V6IB_wkGBJ9tHZ-R not ready (attempt 5, task RUNNING); retrying in 5.0 s", "timestamp": "2026-12-08T23:29:03.299852+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task _ev9V6IB_wkGBJ9tHZ-R not ready (attempt 6, task RUNNING); retrying in 5.0 s", "timestamp": "2026-12-08T23:29:08.324212+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model --v8V6IB_wkGBJ9ty58C is deployed", "timestamp": "2026-12-08T23:29:13.410434+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.pipelines", "event": "Created ingest pipeline documents-ingest version 3 with model --v8V6IB_wkGBJ9ty58C", "timestamp": "2026-12-08T23:29:13.903649+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.pipelines", "event": "Created search pipeline documents-hybrid version 1 with model --v8V6IB_wkGBJ9ty58C", "timestamp": "2026-12-08T23:29:14.031801+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Created index client-emails-v1 with alias client-emails at schema version 1", "timestamp": "2026-12-08T23:29:14.402809+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Created index clients-v1 with alias clients at schema version 1", "timestamp": "2026-12-08T23:29:14.704087+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Created index documents-v2 with alias documents at schema version 2", "timestamp": "2026-12-08T23:29:15.072682+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling summary model qwen2.5:1.5b into Ollama (up to 900.0 s)", "timestamp": "2026-12-08T23:29:15.124712+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling manifest", "timestamp": "2026-12-08T23:29:15.136115+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: verifying sha256 digest", "timestamp": "2026-12-08T23:30:42.204511+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: writing manifest", "timestamp": "2026-12-08T23:30:44.367481+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: success", "timestamp": "2026-12-08T23:30:44.369662+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulled summary model qwen2.5:1.5b", "timestamp": "2026-12-08T23:30:44.455246+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T23:30:44.455705+00:00"}
(exit 0, 1 s)
```

```text
$ docker compose logs api --no-log-prefix | grep -E 'Startup check passed|is deployed|Pulled|pull' | head -n 12 | cut -c1-260
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model --v8V6IB_wkGBJ9ty58C is deployed", "timestamp": "2026-12-08T23:29:13.410434+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling manifest", "timestamp": "2026-12-08T23:29:15.136115+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589", "timestamp": "2026-12-08T23:29:16.241400+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 115 of 986 MB (12%)", "timestamp": "2026-12-08T23:29:26.261040+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 232 of 986 MB (24%)", "timestamp": "2026-12-08T23:29:36.281014+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 350 of 986 MB (35%)", "timestamp": "2026-12-08T23:29:46.300547+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 467 of 986 MB (47%)", "timestamp": "2026-12-08T23:29:56.320957+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 585 of 986 MB (59%)", "timestamp": "2026-12-08T23:30:06.340886+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 702 of 986 MB (71%)", "timestamp": "2026-12-08T23:30:16.360835+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 820 of 986 MB (83%)", "timestamp": "2026-12-08T23:30:26.380963+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 937 of 986 MB (95%)", "timestamp": "2026-12-08T23:30:36.400627+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 66b9ea09bd5b", "timestamp": "2026-12-08T23:30:40.937610+00:00"}
(exit 0, 1 s)
```


### 3.2 Seed

```text
$ make seed
docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
{"id": "39c73143-2abd-46c1-b804-80be86e18ae4", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}
{"id": "bc168d6a-df9b-40bc-a9b0-316f659b20b2", "first_name": "Anika", "last_name": "Patel", "email": "anika.patel@example.com", "description": "Retired teacher in Leeds, moving to a balanced portfolio", "social_links": []}
{"id": "6cdc515b-1cac-4732-8484-ae62110ecbd3", "first_name": "Mary", "last_name": "Smith", "email": "mary.smith@example.com", "description": "Sent a utility bill as proof of her new address", "social_links": []}
{"id": "671d7c97-e70e-405d-b81b-683baefd71ee", "client_id": "bc168d6a-df9b-40bc-a9b0-316f659b20b2", "title": "Electricity bill, March 2026", "created_at": "2026-12-08T23:31:07.252721Z", "summary": "Ms Anika Patel's electricity bill for the period from 1 to 31 March 2026, with usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and total amount due of £103.43 collected by direct debit on 15 April 2026."}
{"id": "e74e595c-c3e9-4345-86bc-798185ee139c", "client_id": "bc168d6a-df9b-40bc-a9b0-316f659b20b2", "title": "Passport scan", "created_at": "2026-12-08T23:31:11.478902Z", "summary": "The document is a passport scan for Anika Patel, a British citizen born on May 12, 1984, in Leeds, with a passport number 533401872, valid from June 3, 2021, to June 3, 2031, issued by HMPO."}
{"id": "37066097-fa35-4791-9ee6-2045cd93a9df", "client_id": "bc168d6a-df9b-40bc-a9b0-316f659b20b2", "title": "Portfolio review, first quarter 2026", "created_at": "2026-12-08T23:31:16.624849Z", "summary": "The portfolio as of March 31, 2026, includes 58% in global equity funds, 22% in UK government gilts, 12% in corporate bonds, and 8% in cash. The return for the quarter was 2.4%, which was 0.3% higher than the benchmark. The recommendation is to reduce equities by 3 points and increase the allocation to gilts. The next review is scheduled for July 2026."}
{"id": "852e2e1e-928b-4714-8a97-98480a50782e", "client_id": "bc168d6a-df9b-40bc-a9b0-316f659b20b2", "title": "Garden maintenance notes", "created_at": "2026-12-08T23:31:19.258376Z", "summary": "Trim the beech hedge back in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out."}
(exit 0, 24 s)
```

```text
$ make seed
docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
Client John Doe: 409. The stack already holds the seed data; `make clean` deletes it, then `make up` and `make seed` start again.

make: *** [Makefile:60: seed] Error 1
(exit 2, 2 s)
```

```text
$ curl -sS 'http://127.0.0.1:9200/clients/_count'; echo; curl -sS 'http://127.0.0.1:9200/documents/_count'
{"count":3,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
{"count":4,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}(exit 0, 0 s)
```


### 3.3 Start check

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
#8 transferring context: 3.18kB 0.6s done
#8 DONE 0.7s

#9 [base 2/3] WORKDIR /app
#9 CACHED

#10 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#10 CACHED

#11 [runtime 2/4] WORKDIR /app
#11 CACHED

#12 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#12 CACHED

#13 [base 3/3] COPY pyproject.toml uv.lock ./
#13 CACHED

#14 [build 1/1] RUN uv sync --locked --no-dev
#14 CACHED

#15 [runtime 1/4] RUN useradd --system --uid 10001 app
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:95319b21906f853aa8cbadeea207533e70be4de97831acf08c1f3e452d693c72 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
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
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0, 13 s)
```


### 3.4 QUICKSTART steps 3 to 5

```text
$ KEY=$(grep '^API_KEYS=' .env | cut -d= -f2 | cut -d, -f1)
(exit 0, 0 s)
```

```text
$ echo "$KEY"
<key>
(exit 0, 0 s)
```

```text
$ curl -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth' -w '\nHTTP %{http_code}\n'
  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
                                 Dload  Upload   Total   Spent    Left  Speed
  0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0100   242  100   242    0     0    929      0 --:--:-- --:--:-- --:--:--   930
[{"type":"client","client":{"id":"39c73143-2abd-46c1-b804-80be86e18ae4","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -o /dev/null -w 'HTTP %{http_code} %{content_type}\n' http://127.0.0.1:8000/docs
HTTP 200 text/html; charset=utf-8
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/openapi.json | grep -oE '"securitySchemes":\{[^}]*\}\}|HTTP [0-9]+'
"securitySchemes":{"ApiKey":{"type":"apiKey","in":"header","name":"X-API-Key"}}
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS http://127.0.0.1:8000/openapi.json | grep -oE '"paths":\{"[^"]*"|"(/clients|/clients/\{client_id\}/documents|/search|/health)":\{"(get|post)"' | sort -u
"/clients":{"post"
"/clients/{client_id}/documents":{"post"
"/search":{"get"
"paths":{"/health"
(exit 0, 0 s)
```


### 3.5 README: the utility bill search

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=utility%20bill'
[{"type":"client","client":{"id":"6cdc515b-1cac-4732-8484-ae62110ecbd3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"671d7c97-e70e-405d-b81b-683baefd71ee","client_id":"bc168d6a-df9b-40bc-a9b0-316f659b20b2","title":"Electricity bill, March 2026","created_at":"2026-12-08T23:31:07.252721Z","summary":"Ms Anika Patel's electricity bill for the period from 1 to 31 March 2026, with usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and total amount due of £103.43 collected by direct debit on 15 April 2026."}}]
HTTP 200
(exit 0, 0 s)
```


### 3.6 docs/examples.md: the four searches

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"39c73143-2abd-46c1-b804-80be86e18ae4","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=address%20proof'
[{"type":"client","client":{"id":"6cdc515b-1cac-4732-8484-ae62110ecbd3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=utility%20bill'
[{"type":"client","client":{"id":"6cdc515b-1cac-4732-8484-ae62110ecbd3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"671d7c97-e70e-405d-b81b-683baefd71ee","client_id":"bc168d6a-df9b-40bc-a9b0-316f659b20b2","title":"Electricity bill, March 2026","created_at":"2026-12-08T23:31:07.252721Z","summary":"Ms Anika Patel's electricity bill for the period from 1 to 31 March 2026, with usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and total amount due of £103.43 collected by direct debit on 15 April 2026."}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'
[]
HTTP 200
(exit 0, 1 s)
```


### 3.7 Uses lines and similarity probes (score = (1 + cosine) / 2)

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search' -d '{"size": 10, "_source": ["id", "title", "uses", "summary"], "query": {"match_all": {}}}'
{"took":7,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":1.0,"hits":[{"_index":"documents-v2","_id":"671d7c97-e70e-405d-b81b-683baefd71ee","_score":1.0,"_source":{"summary":"Ms Anika Patel's electricity bill for the period from 1 to 31 March 2026, with usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and total amount due of £103.43 collected by direct debit on 15 April 2026.","uses":["Record of payment","billing information","utility usage"],"id":"671d7c97-e70e-405d-b81b-683baefd71ee","title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"e74e595c-c3e9-4345-86bc-798185ee139c","_score":1.0,"_source":{"summary":"The document is a passport scan for Anika Patel, a British citizen born on May 12, 1984, in Leeds, with a passport number 533401872, valid from June 3, 2021, to June 3, 2031, issued by HMPO.","uses":["Identification","travel authorization","document validity"],"id":"e74e595c-c3e9-4345-86bc-798185ee139c","title":"Passport scan"}},{"_index":"documents-v2","_id":"37066097-fa35-4791-9ee6-2045cd93a9df","_score":1.0,"_source":{"summary":"The portfolio as of March 31, 2026, includes 58% in global equity funds, 22% in UK government gilts, 12% in corporate bonds, and 8% in cash. The return for the quarter was 2.4%, which was 0.3% higher than the benchmark. The recommendation is to reduce equities by 3 points and increase the allocation to gilts. The next review is scheduled for July 2026.","uses":["Portfolio performance analysis","investment strategy adjustment","financial report"],"id":"37066097-fa35-4791-9ee6-2045cd93a9df","title":"Portfolio review, first quarter 2026"}},{"_index":"documents-v2","_id":"852e2e1e-928b-4714-8a97-98480a50782e","_score":1.0,"_source":{"summary":"Trim the beech hedge back in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out.","uses":["instructions","maintenance schedule","gardening tasks"],"id":"852e2e1e-928b-4714-8a97-98480a50782e","title":"Garden maintenance notes"}}]}}(exit 0, 0 s)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search?filter_path=hits.hits._score,hits.hits._source.title' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "k": 100}}}}}}'
{"hits":{"hits":[{"_score":0.6427453,"_source":{"title":"Electricity bill, March 2026"}},{"_score":0.6161745,"_source":{"title":"Passport scan"}},{"_score":0.61036146,"_source":{"title":"Garden maintenance notes"}},{"_score":0.5957929,"_source":{"title":"Portfolio review, first quarter 2026"}}]}}(exit 0, 0 s)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search?filter_path=hits.hits._score,hits.hits._source.title' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "k": 100}}}}}}'
{"hits":{"hits":[{"_score":0.8273676,"_source":{"title":"Electricity bill, March 2026"}},{"_score":0.63490427,"_source":{"title":"Portfolio review, first quarter 2026"}},{"_score":0.6027571,"_source":{"title":"Garden maintenance notes"}},{"_score":0.59333086,"_source":{"title":"Passport scan"}}]}}(exit 0, 0 s)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search?filter_path=hits.hits._score,hits.hits._source.title' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "holiday in Portugal", "k": 100}}}}}}'
{"hits":{"hits":[{"_score":0.6177755,"_source":{"title":"Passport scan"}},{"_score":0.5859132,"_source":{"title":"Garden maintenance notes"}},{"_score":0.53867716,"_source":{"title":"Electricity bill, March 2026"}},{"_score":0.53112006,"_source":{"title":"Portfolio review, first quarter 2026"}}]}}(exit 0, 0 s)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search?filter_path=hits.hits._score,hits.hits._source.title' -d '{"size": 10, "_source": ["title"], "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "NevisWealth", "k": 100}}}}}}'
{"hits":{"hits":[{"_score":0.6190903,"_source":{"title":"Electricity bill, March 2026"}},{"_score":0.610411,"_source":{"title":"Passport scan"}},{"_score":0.54916406,"_source":{"title":"Garden maintenance notes"}},{"_score":0.5292899,"_source":{"title":"Portfolio review, first quarter 2026"}}]}}(exit 0, 0 s)
```


### 3.8 The chunk unit: simulate the ingest pipeline

```text
$ WORDS=$(seq -f 'w%g' 1 300 | tr '\n' ' '); curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/_ingest/pipeline/documents-ingest/_simulate?filter_path=docs.doc._source.embedding_chunks' -d "{\"docs\": [{\"_source\": {\"title\": \"T\", \"content\": \"$WORDS\"}}]}" | grep -oE '"[^"]*"' | grep -v embedding_chunks | awk '{print NR": "NF" words, first "$1", last "$NF}'
1: 1 words, first "docs", last "docs"
2: 1 words, first "doc", last "doc"
3: 1 words, first "_source", last "_source"
4: 150 words, first "T\n\nw1, last "
5: 151 words, first "w120, last "
6: 62 words, first "w240, last "
(exit 0, 0 s)
```

```text
$ CJK=$(printf '文%.0s' $(seq 1 300)); curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/_ingest/pipeline/documents-ingest/_simulate?filter_path=docs.doc._source.embedding_chunks' -d "{\"docs\": [{\"_source\": {\"title\": \"T\", \"content\": \"$CJK\"}}]}" | grep -oE '"[^"]*"' | grep -v embedding_chunks | awk '{print NR": "NF" words, "length($0)-2" characters"}'
1: 1 words, 4 characters
2: 1 words, 3 characters
3: 1 words, 7 characters
4: 1 words, 154 characters
5: 1 words, 150 characters
6: 1 words, 61 characters
(exit 0, 0 s)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/_ingest/pipeline/documents-ingest?filter_path=*.processors.text_chunking'
{"documents-ingest":{"processors":[{"text_chunking":{"algorithm":{"fixed_token_length":{"token_limit":150,"overlap_rate":0.2}},"field_map":{"embedding_source":"embedding_chunks"}}}]}}(exit 0, 0 s)
```


### 3.9 QUICKSTART step 6: create a client and upload a document

```text
$ EMAIL="tomasz.nowak.$(date +%s)@example.com"
(exit 0, 0 s)
```

```text
$ RESPONSE=$(curl -sS -w '\n%{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d "{\"first_name\": \"Tomasz\", \"last_name\": \"Nowak\", \"email\": \"$EMAIL\"}")
(exit 0, 0 s)
```

```text
$ echo "$RESPONSE"
{"id":"0447ba7e-025f-497f-a4d3-d26d49eab6ec","first_name":"Tomasz","last_name":"Nowak","email":"tomasz.nowak.1796772713@example.com","description":null,"social_links":[]}
201
(exit 0, 0 s)
```

```text
$ CLIENT=$(echo "$RESPONSE" | grep -o '"id":"[^"]*"' | cut -d'"' -f4)
(exit 0, 0 s)
```

```text
$ echo CLIENT=$CLIENT
CLIENT=0447ba7e-025f-497f-a4d3-d26d49eab6ec
(exit 0, 0 s)
```

```text
$ curl -sS -w '\n%{http_code}\n' -X POST "http://127.0.0.1:8000/clients/$CLIENT/documents" -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title": "Pension transfer note", "content": "Tomasz Nowak asks to move his workplace pension from Harbour Life to a self-invested personal pension. Transfer value 48,200 GBP. No exit fee."}'
{"id":"578ed964-f551-4b35-a11a-81eb0aa6ec6e","client_id":"0447ba7e-025f-497f-a4d3-d26d49eab6ec","title":"Pension transfer note","content":"Tomasz Nowak asks to move his workplace pension from Harbour Life to a self-invested personal pension. Transfer value 48,200 GBP. No exit fee.","created_at":"2026-12-08T23:31:55.688113Z","summary":"Tomasz Nowak is transferring his workplace pension from Harbour Life to a self-invested personal pension, valued at 48,200 GBP, with no exit fee."}
201
(exit 0, 3 s)
```

```text
$ curl -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=pension%20transfer' -w '\nHTTP %{http_code}\n'
  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
                                 Dload  Upload   Total   Spent    Left  Speed
  0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0100   362  100   362    0     0   3608      0 --:--:-- --:--:-- --:--:--  3620
[{"type":"document","document":{"id":"578ed964-f551-4b35-a11a-81eb0aa6ec6e","client_id":"0447ba7e-025f-497f-a4d3-d26d49eab6ec","title":"Pension transfer note","created_at":"2026-12-08T23:31:55.688113Z","summary":"Tomasz Nowak is transferring his workplace pension from Harbour Life to a self-invested personal pension, valued at 48,200 GBP, with no exit fee."}}]
HTTP 200
(exit 0, 0 s)
```


### 3.10 QUICKSTART step 6 hints: a status other than 201, and an empty CLIENT

```text
$ curl -sS -w '\n%{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: wrong" -H "Content-Type: application/json" -d "{\"first_name\": \"Tomasz\", \"last_name\": \"Nowak\", \"email\": \"$EMAIL\"}"
{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}
401
(exit 0, 0 s)
```

```text
$ curl -sS -w '\n%{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d "{\"first_name\": \"Tomasz\", \"last_name\": \"Nowak\", \"email\": \"$EMAIL\"}"
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
409
(exit 0, 0 s)
```

```text
$ curl -sS -w '\n%{http_code}\n' -X POST "http://127.0.0.1:8000/clients//documents" -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title": "Pension transfer note", "content": "Tomasz Nowak asks to move his workplace pension."}'
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
404
(exit 0, 0 s)
```


### 3.11 docs/api.md: clients

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
HTTP 409
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"first_name": "John", "last_name": "Doe", "email": "John.Doe@NevisWealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'
{"type":"about:blank","title":"Conflict","status":409,"detail":"A client with this email already exists"}
HTTP 409
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"first_name": "Jane", "last_name": "Roe", "email": "jane.roe.l66@example.com", "social_links": ["@johndoe"]}'
{"type":"about:blank","title":"Unprocessable Content","status":422,"detail":"The request is not valid","errors":[{"loc":["body","social_links",0],"msg":"Value error, must be an http(s) URL with a host"}]}
HTTP 422
(exit 0, 0 s)
```


### 3.12 docs/api.md: documents

```text
$ ANIKA=$(curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/clients/_search?filter_path=hits.hits._id' -d '{"query": {"match": {"first_name": "Anika"}}}' | grep -o '"_id":"[^"]*"' | cut -d'"' -f4); echo ANIKA=$ANIKA
ANIKA=bc168d6a-df9b-40bc-a9b0-316f659b20b2
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients/$ANIKA/documents -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title": "Electricity bill, March 2026", "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."}'
{"id":"0232b24a-13f8-4909-8a2d-46e6a4f7fc41","client_id":"bc168d6a-df9b-40bc-a9b0-316f659b20b2","title":"Electricity bill, March 2026","content":"Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.","created_at":"2026-12-08T23:31:59.583193Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and a total amount due of £103.43, collected by direct debit on 15 April 2026."}
HTTP 201
(exit 0, 4 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients/00000000-0000-4000-8000-000000000000/documents -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title": "T", "content": "C"}'
{"type":"about:blank","title":"Not Found","status":404,"detail":"Client not found"}
HTTP 404
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients/$(echo $ANIKA | tr a-f A-F)/documents -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title": "T", "content": "C"}'
{"type":"about:blank","title":"Not Found","status":404,"detail":"Client not found"}
HTTP 404
(exit 0, 0 s)
```


### 3.13 docs/api.md: search rules

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=%20%20'
{"type":"about:blank","title":"Unprocessable Content","status":422,"detail":"The request is not valid","errors":[{"loc":["query","q"],"msg":"String should have at least 1 character"}]}
HTTP 422
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=a%20b%20c%20d%20e%20f%20g%20h%20i%20j%20k'
{"type":"about:blank","title":"Unprocessable Content","status":422,"detail":"The request is not valid","errors":[{"loc":["query","q"],"msg":"Value error, must have at most 10 words"}]}
HTTP 422
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" "http://127.0.0.1:8000/search?q=$(printf 'a%.0s' $(seq 1 257))"
{"type":"about:blank","title":"Unprocessable Content","status":422,"detail":"The request is not valid","errors":[{"loc":["query","q"],"msg":"String should have at most 256 characters"}]}
HTTP 422
(exit 0, 0 s)
```


### 3.14 docs/api.md: errors and authentication

```text
$ curl -sS -D - -o /dev/null 'http://127.0.0.1:8000/search?q=NevisWealth' | grep -iE '^HTTP|^www-authenticate'; curl -sS 'http://127.0.0.1:8000/search?q=NevisWealth'; echo
HTTP/1.1 401 Unauthorized
www-authenticate: ApiKey
{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{bad'
{"type":"about:blank","title":"Bad Request","status":400,"detail":"The request body is not valid JSON"}
HTTP 400
(exit 0, 0 s)
```

```text
$ head -c 300000 /dev/zero | tr '\0' 'a' | curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: application/json" --data-binary @-
{"type":"about:blank","title":"Content Too Large","status":413,"detail":"Content Too Large"}
HTTP 413
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -X POST http://127.0.0.1:8000/clients -H "X-API-Key: $KEY" -H "Content-Type: text/plain" -d '{}'
{"type":"about:blank","title":"Unsupported Media Type","status":415,"detail":"Content-Type must be application/json"}
HTTP 415
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/nope'
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
HTTP 404
(exit 0, 0 s)
```

```text
$ curl -sS -D - -X DELETE -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=x' | grep -iE '^HTTP|^allow|detail'
HTTP/1.1 405 Method Not Allowed
allow: GET
{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0, 0 s)
```


### 3.15 State after the documented writes

```text
$ curl -sS 'http://127.0.0.1:9200/clients/_count'; echo; curl -sS 'http://127.0.0.1:9200/documents/_count'
{"count":4,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
{"count":6,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}(exit 0, 0 s)
```


### 3.16 Restart: make down, make up, then /health and one search at once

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
#8 DONE 0.6s

#9 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#9 CACHED

#10 [runtime 2/4] WORKDIR /app
#10 CACHED

#11 [base 2/3] WORKDIR /app
#11 CACHED

#12 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#12 CACHED

#13 [base 3/3] COPY pyproject.toml uv.lock ./
#13 CACHED

#14 [build 1/1] RUN uv sync --locked --no-dev
#14 CACHED

#15 [runtime 1/4] RUN useradd --system --uid 10001 app
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:95319b21906f853aa8cbadeea207533e70be4de97831acf08c1f3e452d693c72 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Recreate
 Container nevis-api-1  Recreated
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
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0, 12 s)
```

```text
$ KEY=$(grep '^API_KEYS=' .env | cut -d= -f2 | cut -d, -f1)
(exit 0, 0 s)
```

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
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0, 4 s)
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
#5 transferring context: 33B 0.0s
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 3.18kB 0.5s done
#8 DONE 0.6s

#9 [base 3/3] COPY pyproject.toml uv.lock ./
#9 CACHED

#10 [runtime 2/4] WORKDIR /app
#10 CACHED

#11 [base 2/3] WORKDIR /app
#11 CACHED

#12 [build 1/1] RUN uv sync --locked --no-dev
#12 CACHED

#13 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#13 CACHED

#14 [runtime 1/4] RUN useradd --system --uid 10001 app
#14 CACHED

#15 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:95319b21906f853aa8cbadeea207533e70be4de97831acf08c1f3e452d693c72 done
#17 naming to docker.io/library/nevis-search-api:runtime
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
 Container nevis-opensearch-1  Created
 Container nevis-ollama-1  Created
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
docker compose up -d --wait
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0, 48 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"39c73143-2abd-46c1-b804-80be86e18ae4","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0, 1 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=address%20proof'
[{"type":"client","client":{"id":"6cdc515b-1cac-4732-8484-ae62110ecbd3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ docker compose logs api --no-log-prefix | grep -E 'app.bootstrap.(runner|steps.embedding_model)|Startup check passed' | cut -c1-250
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model --v8V6IB_wkGBJ9ty58C not ready (attempt 1, model not loaded on any node); retrying in 0.5 s", "timestamp": "2026-12-08T23:33:20.294688+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model --v8V6IB_wkGBJ9ty58C not ready (attempt 2, model not loaded on any node); retrying in 1.0 s", "timestamp": "2026-12-08T23:33:20.810588+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model --v8V6IB_wkGBJ9ty58C not ready (attempt 3, model not loaded on any node); retrying in 2.0 s", "timestamp": "2026-12-08T23:33:21.823716+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model --v8V6IB_wkGBJ9ty58C not ready (attempt 4, model DEPLOYING); retrying in 4.0 s", "timestamp": "2026-12-08T23:33:23.837158+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model --v8V6IB_wkGBJ9ty58C not ready (attempt 5, model DEPLOYING); retrying in 5.0 s", "timestamp": "2026-12-08T23:33:27.856896+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model --v8V6IB_wkGBJ9ty58C is deployed", "timestamp": "2026-12-08T23:33:32.875906+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T23:33:32.953635+00:00"}
(exit 0, 1 s)
```

```text
$ docker compose logs api --no-log-prefix | grep -cE '"level": "(ERROR|WARNING)"'
0
(exit 1, 0 s)
```


## 4. Without make (phase 4)

The script sets a trap on EXIT, INT, TERM and HUP that moves `.env.l66-aside` back to `.env`. It ran the restore itself after 4.1, then cleared the trap. The hash prefix of `.env` is the same before (4.1) and after (4.2). `make clean` first, so the path without make starts as on a new checkout and the seed command loads the data. `make seed` in 4.2 then stops with `409`, as documented.

### 4.1 Without make, from a reset stack, with .env set aside

```text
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
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Volume nevis_opensearch-data  Removing
 Volume nevis_ollama-models  Removing
 Network nevis_search  Removing
 Network nevis_llm  Removing
 Volume nevis_opensearch-data  Removed
 Volume nevis_ollama-models  Removed
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0, 3 s)
```

```text
$ sha256sum .env | cut -c1-12
0d6006c96a4e
(exit 0, 0 s)
```

```text
$ mv .env .env.l66-aside && ls -a | grep "^\.env"
.env.example
.env.l66-aside
(exit 0, 0 s)
```

```text
$ [ -f .env ] || cp .env.example .env
(exit 0, 0 s)
```

```text
$ docker compose up -d --build --wait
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
#8 DONE 0.6s

#9 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#9 CACHED

#10 [base 2/3] WORKDIR /app
#10 CACHED

#11 [build 1/1] RUN uv sync --locked --no-dev
#11 CACHED

#12 [runtime 2/4] WORKDIR /app
#12 CACHED

#13 [base 3/3] COPY pyproject.toml uv.lock ./
#13 CACHED

#14 [runtime 1/4] RUN useradd --system --uid 10001 app
#14 CACHED

#15 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:95319b21906f853aa8cbadeea207533e70be4de97831acf08c1f3e452d693c72 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Network nevis_search  Creating
 Network nevis_search  Created
 Volume "nevis_ollama-models"  Creating
 Volume "nevis_ollama-models"  Created
 Volume "nevis_opensearch-data"  Creating
 Volume "nevis_opensearch-data"  Created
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
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0, 164 s)
```

```text
$ docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
{"id": "20d76819-df1a-41d3-a3dc-28c0399849fb", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}
{"id": "240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19", "first_name": "Anika", "last_name": "Patel", "email": "anika.patel@example.com", "description": "Retired teacher in Leeds, moving to a balanced portfolio", "social_links": []}
{"id": "ddd5fb3e-3fb6-40b7-9853-a1490e01d033", "first_name": "Mary", "last_name": "Smith", "email": "mary.smith@example.com", "description": "Sent a utility bill as proof of her new address", "social_links": []}
{"id": "cb937d68-11a0-4920-a31a-fdf191042e45", "client_id": "240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19", "title": "Electricity bill, March 2026", "created_at": "2026-12-08T23:36:44.567533Z", "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and a total amount due of £103.43 collected by direct debit on April 15, 2026."}
{"id": "b28fc11b-dfaf-4d34-a296-1a7b8b01836c", "client_id": "240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19", "title": "Passport scan", "created_at": "2026-12-08T23:36:48.815901Z", "summary": "The document is a passport scan for Anika Patel, a British citizen born on May 12, 1984, in Leeds, with a passport number 533401872, valid from June 3, 2021, to June 3, 2031, issued by HMPO."}
{"id": "5f6501e6-1f4f-4bd9-ae1c-ac5424c347cb", "client_id": "240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19", "title": "Portfolio review, first quarter 2026", "created_at": "2026-12-08T23:36:53.813684Z", "summary": "The portfolio as of March 31, 2026, includes 58% in global equity, 22% in UK government gilts, 12% in corporate bonds, and 8% in cash. The return for the quarter was 2.4%, compared to a benchmark of 2.1%. The recommendation is to reduce equities by 3 points and increase gilts. The next review is scheduled for July 2026."}
{"id": "01fcec42-c1ef-4489-a29e-0fd4fffeb1ca", "client_id": "240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19", "title": "Garden maintenance notes", "created_at": "2026-12-08T23:36:56.708530Z", "summary": "Trim the beech hedge back to shape in late summer, clear the clippings from the borders, sow tomato and pepper seedlings indoors in early spring, and harden them off before planting out."}
(exit 0, 24 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"20d76819-df1a-41d3-a3dc-28c0399849fb","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=address%20proof'
[{"type":"client","client":{"id":"ddd5fb3e-3fb6-40b7-9853-a1490e01d033","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"cb937d68-11a0-4920-a31a-fdf191042e45","client_id":"240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19","title":"Electricity bill, March 2026","created_at":"2026-12-08T23:36:44.567533Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6p per kWh, standing charge of £14.20, and a total amount due of £103.43 collected by direct debit on April 15, 2026."}}]
HTTP 200
(exit 0, 1 s)
```

```text
$ curl -sS -H 'Content-Type: application/json' 'http://127.0.0.1:9200/documents/_search?filter_path=hits.hits._source' -d '{"size": 10, "_source": ["title", "uses"], "query": {"match_all": {}}}'
{"hits":{"hits":[{"_source":{"uses":["Proof of payment","proof of address","billing information"],"title":"Electricity bill, March 2026"}},{"_source":{"uses":["Identification","travel authorization","document validity"],"title":"Passport scan"}},{"_source":{"uses":["Financial report","investment strategy adjustment","performance analysis"],"title":"Portfolio review, first quarter 2026"}},{"_source":{"uses":["instructions","maintenance schedule","gardening tasks"],"title":"Garden maintenance notes"}}]}}(exit 0, 0 s)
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
 Network nevis_search  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0, 3 s)
```

trap: .env restored

### 4.2 .env restored, then make up

```text
$ ls -a | grep "^\.env"
.env
.env.example
(exit 0, 0 s)
```

```text
$ sha256sum .env | cut -c1-12
0d6006c96a4e
(exit 0, 0 s)
```

```text
$ ! grep -q "^API_KEYS=replace-with-a-random-key" .env && echo real-key-restored
real-key-restored
(exit 0, 0 s)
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
#8 transferring context: 3.18kB 0.7s done
#8 DONE 0.7s

#9 [base 3/3] COPY pyproject.toml uv.lock ./
#9 CACHED

#10 [base 2/3] WORKDIR /app
#10 CACHED

#11 [runtime 1/4] RUN useradd --system --uid 10001 app
#11 CACHED

#12 [runtime 2/4] WORKDIR /app
#12 CACHED

#13 [build 1/1] RUN uv sync --locked --no-dev
#13 CACHED

#14 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#14 CACHED

#15 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:95319b21906f853aa8cbadeea207533e70be4de97831acf08c1f3e452d693c72 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Network nevis_search  Creating
 Network nevis_search  Created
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
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0, 48 s)
```

```text
$ make seed
docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
Client John Doe: 409. The stack already holds the seed data; `make clean` deletes it, then `make up` and `make seed` start again.

make: *** [Makefile:60: seed] Error 1
(exit 2, 2 s)
```

```text
$ KEY=$(grep '^API_KEYS=' .env | cut -d= -f2 | cut -d, -f1)
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H "X-API-Key: $KEY" 'http://127.0.0.1:8000/search?q=NevisWealth'
[{"type":"client","client":{"id":"20d76819-df1a-41d3-a3dc-28c0399849fb","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
HTTP 200
(exit 0, 0 s)
```

```text
$ curl -sS -w '\nHTTP %{http_code}\n' -H 'X-API-Key: replace-with-a-random-key' 'http://127.0.0.1:8000/search?q=NevisWealth'
{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}
HTTP 401
(exit 0, 0 s)
```

```text
$ curl -sS 'http://127.0.0.1:9200/clients/_count'; echo; curl -sS 'http://127.0.0.1:9200/documents/_count'
{"count":3,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
{"count":4,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}(exit 0, 1 s)
```

```text
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          48 seconds ago   Up 22 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       48 seconds ago   Up 48 seconds (healthy)   11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   48 seconds ago   Up 48 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0, 0 s)
```


## 5. Tests (phase 5)

### 5.1 make check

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
collected 1358 items / 82 deselected / 1276 selected

tests/component/test_app.py ........                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ............                              [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ...........................     [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 22%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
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
tests/unit/test_health.py ........................                       [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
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
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1276 passed, 82 deselected in 57.04s =====================
(exit 0, 71 s)
```


### 5.2 The eval commands, without a run

```text
$ make -n eval
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/local/minilm-uses-true-run1
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/local/minilm-uses-true-run1/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/local/minilm-uses-true-run1 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/local/minilm-uses-true-run1/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status
(exit 0, 0 s)
```

```text
$ make -n eval-report
ls meta/evaluation/local/*/run.json >/dev/null 2>&1 || { \
	echo "No evaluation runs in meta/evaluation/local. Run make eval, or report on the recorded runs: make eval-report EVAL_RESULTS=meta/evaluation/0050"; \
	exit 1; }
docker compose run --rm tools python -m scripts.evaluation.report meta/evaluation/local
(exit 0, 0 s)
```

```text
$ ls meta/evaluation/
0047
0050
(exit 0, 0 s)
```

```text
$ make eval-report
No evaluation runs in meta/evaluation/local. Run make eval, or report on the recorded runs: make eval-report EVAL_RESULTS=meta/evaluation/0050
make: *** [Makefile:112: eval-report] Error 1
(exit 2, 0 s)
```

```text
$ make eval-report EVAL_RESULTS=meta/evaluation/0050
docker compose run --rm tools python -m scripts.evaluation.report meta/evaluation/0050
## Quality

| Run | Default T | Errors at T (of judged) | Brief-example errors | Gap (lowest rel - highest irr) | Tuned T, errors, margin | Tuned on 0022's five -> errors on new |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 0.45 | 62 of 526 | 4 | 0.2807 - 1.0000 = -0.7193 | 0.564, 33, 0.0053 | 0.5636 (5 on 0022's) -> 28 of 418 |
| minilm-uses-true-run2 | 0.45 | 66 of 526 | 5 | 0.2391 - 1.0000 = -0.7609 | 0.564, 36, 0.0053 | 0.5636 (8 on 0022's) -> 28 of 418 |
| minilm-uses-true-run3 | 0.45 | 60 of 526 | 4 | 0.2261 - 1.0000 = -0.7739 | 0.569, 35, 0.0003 | 0.5593 (6 on 0022's) -> 31 of 418 |

## Latency

| Run | Uploads ok | Upload wall s (median / p90 / max) | summary_seconds | uses_seconds | save_seconds | Warm /search ms (median of 10) |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 25 of 25 | 6.02 / 7.21 / 8.02 | 4.12 / 5.42 / 5.78 | 1.13 / 1.85 / 2.42 | 0.540 / 1.046 / 1.129 | 24.5 |
| minilm-uses-true-run2 | 25 of 25 | 6.02 / 8.02 / 8.02 | 4.03 / 5.72 / 5.86 | 1.17 / 1.77 / 2.70 | 0.560 / 1.040 / 1.186 | 24.5 |
| minilm-uses-true-run3 | 25 of 25 | 6.02 / 8.02 / 8.02 | 4.06 / 5.74 / 5.87 | 1.14 / 1.77 / 1.87 | 0.737 / 1.085 / 1.189 | 25.2 |

## Memory (MiB, docker stats: last in phase (peak in phase))

| Run | ollama-1 idle | ollama-1 after_ingest | ollama-1 search | opensearch-1 idle | opensearch-1 after_ingest | opensearch-1 search |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 116 (116) | 1676 (1677) | 1676 (1676) | 3049 (3049) | 3249 (3249) | 3288 (3288) |
| minilm-uses-true-run2 | 116 (117) | 1673 (1673) | 1673 (1673) | 3065 (3065) | 3246 (3246) | 3301 (3302) |
| minilm-uses-true-run3 | 179 (179) | 1671 (1672) | 1671 (1671) | 3032 (3032) | 3197 (3197) | 3297 (3298) |

## Gap per query (lowest relevant - highest irrelevant)

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | -0.6471 | -0.6710 | -0.6621 |
| utility bill | 0.0703 | 0.0703 | 0.0703 |
| proof of address | -0.7013 | -0.6672 | -0.6869 |
| proof of residence | -0.1270 | -0.3302 | -0.2863 |
| proof of income | -0.5094 | -0.5094 | -0.5094 |
| evidence of earnings | -0.0089 | 0.0000 | 0.0000 |
| salary | -0.1161 | -0.0693 | 0.0000 |
| proof of identity | -0.5999 | -0.5999 | -0.5999 |
| identity document | -0.0191 | -0.0256 | -0.0779 |
| source of wealth | -0.1595 | -0.1595 | -0.2142 |
| tax document | 0.0409 | -0.1400 | 0.0898 |
| insurance cover | 0.5327 | 0.1474 | 0.1727 |
| bank statement | 0.0203 | 0.0203 | 0.0095 |
| electricity bill | 0.1413 | 0.1413 | 0.1413 |
| pension | 0.1349 | 0.1408 | 0.1508 |
| property sale | 0.2306 | 0.0748 | 0.2705 |
| rental agreement | 0.1959 | 0.2633 | 0.2909 |
| investment performance | 0.3080 | 0.2737 | 0.4129 |
| vehicle maintenance | 0.3598 | 0.1116 | 0.3598 |

## Documents returned at the default threshold, GET /search

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | 0001 0023 0017 0007 0003 0014 0013 0008 0011 | 0003 0007 0017 0012 0023 0011 0014 0006 0013 0008 | 0007 0006 0001 0023 0003 0014 0008 0013 0011 |
| utility bill | 0001 0017 | 0001 0017 0018 | 0001 0017 |
| NevisWealth | none | none | none |
| cryptocurrency mining rig | none | none | none |
| holiday in Portugal | none | none | none |

## Documents returned at the tuned threshold, the app's document query

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | 0001 0023 0017 0007 0003 0014 | 0003 0007 0017 0012 0023 0011 0014 | 0007 0006 0001 0023 0003 0014 |
| utility bill | 0001 | 0001 | 0001 |
| NevisWealth | none | none | none |
| cryptocurrency mining rig | none | none | none |
| holiday in Portugal | none | none | none |

## Errors

- **minilm-uses-true-run1** at 0.45: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0012 Mortgage offer (irrelevant, 0.4572); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4701); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5505); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5171); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4527); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); proof of income -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4778); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5419); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0013 Annual pension statement 2025 (irrelevant, 0.5027); proof of identity -> 0001 Electricity bill, March 2026 (irrelevant, 0.4595); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 0.4595); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 0.4577); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4562); proof of identity -> 0017 Gas bill, January 2026 (irrelevant, 0.4595); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4595); identity document -> 0007 Current account statement, February 2026 (irrelevant, 0.4760); identity document -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0004 Passport scan (irrelevant, 0.4926); tax document -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.5587); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5493); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5579); bank statement -> 0012 Mortgage offer (irrelevant, 0.4944); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5493); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5536); bank statement -> 0021 Car service invoice (irrelevant, 0.4895); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); bank statement -> 0024 Theatre booking confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865)
  - at the tuned 0.564: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4569); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
  - new 20 at 0022's tuned 0.5636: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
- **minilm-uses-true-run2** at 0.45: address proof -> 0001 Electricity bill, March 2026 (relevant, 0.2766); address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0001 Electricity bill, March 2026 (relevant, 0.3328); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0021 Car service invoice (irrelevant, 0.4701); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4572); proof of residence -> 0001 Electricity bill, March 2026 (relevant, 0.2391); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0021 Car service invoice (irrelevant, 0.5171); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5265); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4527); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5296); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.5367); proof of income -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4778); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5419); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); evidence of earnings -> 0017 Gas bill, January 2026 (irrelevant, 0.4670); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0013 Annual pension statement 2025 (irrelevant, 0.4559); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 0.4595); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4562); proof of identity -> 0017 Gas bill, January 2026 (irrelevant, 0.4595); proof of identity -> 0021 Car service invoice (irrelevant, 0.4595); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4577); identity document -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0010 Home contents insurance renewal (irrelevant, 0.4777); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); tax document -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.5587); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5485); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5579); bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4983); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5493); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5485); bank statement -> 0021 Car service invoice (irrelevant, 0.5493); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865); property sale -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5336); vehicle maintenance -> 0002 Garden maintenance notes (irrelevant, 0.6304)
  - at the tuned 0.564: address proof -> 0001 Electricity bill, March 2026 (relevant, 0.2766); address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.4610); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0001 Electricity bill, March 2026 (relevant, 0.3328); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.5059); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0001 Electricity bill, March 2026 (relevant, 0.2391); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4503); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5287); vehicle maintenance -> 0002 Garden maintenance notes (irrelevant, 0.6304)
  - new 20 at 0022's tuned 0.5636: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.4610); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.5059); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5287)
- **minilm-uses-true-run3** at 0.45: address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4701); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5505); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5171); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4843); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); proof of identity -> 0001 Electricity bill, March 2026 (irrelevant, 0.4595); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 1.0000); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5139); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4595); identity document -> 0003 Council tax bill 2026/27 (irrelevant, 0.4760); identity document -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.4760); identity document -> 0012 Mortgage offer (irrelevant, 0.4760); identity document -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5348); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.3043); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0004 Passport scan (irrelevant, 0.4926); tax document -> 0010 Home contents insurance renewal (irrelevant, 0.4777); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5493); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4668); bank statement -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5493); bank statement -> 0009 Payslip, March 2026 (irrelevant, 0.5526); bank statement -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4884); bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4983); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5687); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5687); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); bank statement -> 0024 Theatre booking confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865)
  - at the tuned 0.569: address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 1.0000); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4569); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.3043); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
  - new 20 at 0022's tuned 0.5593: address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5687); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5687); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)

## Stored uses lines

| Document | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| 0001 Electricity bill, March 2026 | ['Proof of payment', 'proof of address', 'billing information'] | ['Record of electricity usage', 'billing details', 'payment method'] | ['Proof of payment', 'proof of address', 'bill summary'] |
| 0002 Garden maintenance notes | ['Garden maintenance records', 'daily tasks', 'plant care instructions'] | ['Maintenance records', 'daily tasks', 'gardening log'] | ['Garden maintenance records', 'daily routine', 'plant care instructions'] |
| 0003 Council tax bill 2026/27 | ['Proof of address', 'proof of payment', 'record of charges'] | ['Proof of address', 'proof of payment', 'record of charges'] | ['Proof of payment', 'proof of address', 'proof of identity'] |
| 0004 Passport scan | ['Identification', 'travel authorization', 'document validity'] | ['Identification', 'travel authorization', 'passport validity'] | ['Identification', 'travel authorization', 'document validity'] |
| 0005 Portfolio review, first quarter 2026 | ['Portfolio performance analysis', 'investment strategy adjustment', 'financial report'] | ['Portfolio performance analysis', 'investment strategy adjustment', 'financial report'] | ['Record of investment performance', 'financial analysis', 'market recommendations'] |
| 0006 Assured shorthold tenancy agreement | ['Document type: Assured shorthold tenancy agreement'] | ['Proof of tenancy agreement', 'proof of rent', 'record of property details', 'protection of deposits', 'obligations of both parties'] | ['Proof of tenancy agreement', 'proof of rent', 'proof of payment', 'proof of address', 'proof of identity'] |
| 0007 Current account statement, February 2026 | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address', 'proof of identity'] | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address'] | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address'] |
| 0008 P60 End of Year Certificate, tax year to 5 April 2026 | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return preparation', 'claim tax credits'] | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return', 'claim tax credits'] | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return', 'claim tax credits'] |
| 0009 Payslip, March 2026 | ['Record of earnings', 'tax information', 'deductions', 'net pay'] | ['Record of earnings', 'tax information', 'deductions', 'net pay'] | ['Record of earnings', 'financial information', 'payroll details'] |
| 0010 Home contents insurance renewal | ['document renewal notification', 'premium details', 'policy information', 'policy renewal', 'insurance coverage'] | ['document renewal notice', 'policy details', 'premium information', 'no-claims discount', 'policy renewal process'] | ['document renewal notice', 'policy details', 'premium information', 'renewal process'] |
| 0011 HMRC tax calculation, 2024 to 2025 | ['Proof of income', 'proof of employment', 'record of transactions', 'record of tax payment', 'proof of identity'] | ['Proof of income', 'proof of employment', 'record of transactions', 'proof of address', 'proof of identity'] | ['Proof of income', 'proof of employment', 'record of transactions', 'tax calculation', 'repayment notice'] |
| 0012 Mortgage offer | ['Proof of income', 'proof of purchase', 'record of loan details', 'product fee information', 'mortgage offer details'] | ['Proof of income', 'proof of address', 'loan offer', 'mortgage terms', 'product fee'] | ['Proof of income', 'proof of identity', 'mortgage offer details', 'product fee', 'repayment charges'] |
| 0013 Annual pension statement 2025 | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate of future earnings'] | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate of retirement income'] | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate', 'guarantee'] |
| 0014 Driving licence, photocard | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] |
| 0015 Birth certificate | ['Identification', 'family history', 'registration record'] | ['Proof of identity', 'evidence of birth', 'family relationships', 'registration process'] | ['Proof of identity', 'record of birth', 'family history'] |
| 0016 Completion of sale, Flat 3, 22 Quayside | ['Proof of sale', 'completion date', "seller's ownership history", 'net proceeds', 'tax implications'] | ['Proof of sale', 'completion date', 'property details', "seller's ownership history", 'transaction details'] | ['Proof of sale', 'completion date', 'transaction details', "seller's ownership history", "buyer's identity"] |
| 0017 Gas bill, January 2026 | ['Proof of payment', 'proof of address', 'record of consumption'] | ['Proof of payment', 'proof of address', 'bill summary', 'financial record'] | ['Record of gas usage', 'billing information', 'payment details'] |
| 0018 Mobile phone bill, February 2026 | ['Record of payment', 'billing information', 'financial transaction'] | ['Record of mobile phone usage', 'payment', 'data usage', 'billing details'] | ['Record of mobile phone usage', 'payment details', 'data usage'] |
| 0019 Chickpea and spinach curry | ['Recipe', 'cooking instructions', 'food preparation'] | ['Recipe', 'cooking instructions', 'food preparation', 'meal planning'] | ['Recipe', 'cooking instructions', 'food preparation', 'recipe for curry'] |
| 0020 Team meeting notes, 3 March 2026 | ['Plan', 'task', 'decision', 'action', 'review'] | ['Plan', 'tasks', 'decisions', 'updates', 'meeting records'] | ['Plan', 'task', 'decision', 'action', 'review'] |
| 0021 Car service invoice | ['Record of vehicle maintenance', 'invoice details', 'payment history'] | ['Record of vehicle maintenance', 'proof of payment', 'invoice details'] | ['Record of vehicle maintenance', 'invoice details', 'payment method'] |
| 0022 School report, autumn term 2025 | ['Record of academic performance', 'behavior assessment', 'educational targets'] | ['Record of school performance', 'targets for improvement', 'teacher feedback'] | ['Record of academic performance', 'behavior assessment', 'targets for improvement'] |
| 0023 Gym membership confirmation | ['Proof of membership', 'proof of payment', 'record of gym classes', 'proof of address'] | ['Proof of membership', 'proof of payment', 'record of gym usage', 'proof of address'] | ['Proof of membership', 'proof of payment', 'record of gym usage', 'proof of address'] |
| 0024 Theatre booking confirmation | ['Proof of ticket purchase', 'proof of payment', 'performance details', 'exchange policy', 'theatre information'] | ['Proof of purchase', 'confirmation of event', 'schedule', 'ticket details', 'performance information'] | ['Proof of ticket purchase', 'confirmation of performance details', 'proof of payment', 'scheduling information'] |
| 0025 Stocks and shares ISA annual statement | ['Record of investment performance', 'tax-free returns', 'ISA allowance usage'] | ['Record of investment performance', 'tax-free returns', 'ISA allowance usage'] | ['Record of investment performance', 'tax-exempt gains', 'ISA allowance usage'] |
(exit 0, 1 s)
```


### 5.3 make test-integration

```text
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1358 items / 1276 deselected / 82 selected

tests/integration/test_client_mapping.py ...................             [ 23%]
tests/integration/test_clients.py ..                                     [ 25%]
tests/integration/test_documents.py ...                                  [ 29%]
tests/integration/test_documents_repository.py .......                   [ 37%]
tests/integration/test_embedding_model.py ...                            [ 41%]
tests/integration/test_health.py .                                       [ 42%]
tests/integration/test_indices.py ..........                             [ 54%]
tests/integration/test_pipelines.py ....                                 [ 59%]
tests/integration/test_radial_search.py .                                [ 60%]
tests/integration/test_repositories.py ............                      [ 75%]
tests/integration/test_search.py ..........                              [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ...                                 [ 96%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 82 passed, 1276 deselected in 167.56s (0:02:47) ================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Network nevis-test_llm  Removing
 Network nevis-test_search  Removing
 Volume nevis-test_opensearch-data  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0, 201 s)
```

```text
$ docker compose ps --format "{{.Service}} {{.Status}}"
api Up 5 minutes (healthy)
ollama Up 5 minutes (healthy)
opensearch Up 5 minutes (healthy)
(exit 0, 0 s)
```


## 6. Fixes (phase 6) and the review items

Each claim found wrong, and each item from the epic's reviews, with the
change. Lines are the lines before the change.

| # | Where | Was | Now | Evidence |
|---|---|---|---|---|
| 1 | `README.md` "API at a glance" | Only `utility bill`; "three more searches, with `NevisWealth`" | One line each for the brief's two examples (`NevisWealth` returns John Doe; `address proof` returns Mary Smith, not the bill in the recorded run, with a link to Key limitations), and a link to `docs/examples.md`. 149 lines | 3.6 |
| 2 | `README.md` 44, `docs/api.md` 78, `docs/operations.md` 180; design 2.4; explainer 5.6 and 13 | "chunks of 150 words"; design "Why 150 words", "The chunker counts words"; explainer 13 "did not verify the tokenizer" | "150 tokens" everywhere; a token is one English word or one CJK character; design 2.4 heading and bullets; explainer 5.6 states it, and the item in 13 is removed | `documents-ingest.v3.json:14`; 3.8 `_simulate`: 150 words or 150 CJK characters per chunk |
| 3 | `docs/evaluation.md` 18, `docs/operations.md` 26 | "does not touch the stack" | "does not change the stack from `make up` or its data" | terms table: "stack" is the development project |
| 4 | `docs/operations.md` 86-92 | Searches fail "in that time" (the 8 s of the stored record) | Searches and uploads fail until the redeploy ends; the load took up to about 17 s; the stored record read `DEPLOYED` for its first 8 s | 0059 validation 1.3, 4.2 |
| 5 | `docs/operations.md` 94-96, `docs/trade-offs-and-next-steps.md` 302-308, explainer 3.5 and 8.2, design 8.7 | "about 40 s" alone; "the model load was about 17 s of that time"; design "about 15–20 s here" | Each gives "about 40 s in all: about 24 s until OpenSearch answered, then about 17 s for the model load", and the 8 s as the stored record's part of the load | 0059 validation 4.2 (22:00:01 restart, 22:00:25 OpenSearch answers, 22:00:42 `200`) |
| 6a | Design 6.6, `make eval-report` | default `meta/evaluation/0047` | default `meta/evaluation/local`, git-ignored; stops with a hint when empty | `Makefile:9, 111-115`; 5.2 |
| 6b | Design 6.1 layout | no `tests/evaluation/` | `evaluation/  # an empty package (__init__.py only); no tests yet` | `tests/evaluation/__init__.py` is the only file |
| 7a | Explainer 12 | "the only place in the explainer that names tickets as history" | sentence removed (3.5, 6.8, 8.2 and others name tickets) | grep |
| 7b | Explainer 1.4 | the fourth wait "the load on a node" | "the live state", as in 3.5 | explainer 3.5 |
| 7c | Explainer 8.2 | "it does not read up before searches work" (phrasal verb) | "it gives `200` only when searches work" | STE |
| 8 | `QUICKSTART.md` step 6 | "If the status is not `201`, `CLIENT` is empty: check `KEY` (step 3)." | The `detail` gives the cause; `401`: check `KEY`; `503`: see If something fails. After the upload command: an empty `CLIENT` gets `404` with the detail `Not Found`; fix the cause and run the first four commands again. 98 lines, STE clean | 3.10: `401`, `409`, and `POST /clients//documents` gives `404` `Not Found` |
| 9 | `README.md`, `docs/examples.md`, `docs/api.md`, `QUICKSTART.md` outputs | 0057's IDs, times and summaries; `utility bill` 0.572; "address proof" with the bill (0.948) as "this run" | This run's responses (IDs shortened as before); `utility bill` 0.655; "address proof": Mary Smith only, uses line "Record of payment, billing information, utility usage", 0.285; the 0057 run (0.948, bill found) is now the "earlier run" | 3.4-3.7, 3.12 |
| 10 | Explainer 6.8 "The weak point" | "In the README's real run ... 0.277" | the run in Example queries: "Record of payment, billing information, utility usage", 0.285 | 3.7 |

Not changed, and why:

- `docs/api.md` 84 "about 5 to 8 s" for a one-page bill: this run took
  about 3 to 5 s (3.12, the seed times), inside "about".
- The design and the ADRs: no other figure that a user-facing document
  cites was wrong (threshold 0.56, timeouts, `start_period` 45 m, the
  37-minute worst case, the 0.3/0.7 weights).
- No code bug was found. The `503` after a restart that 0057 saw on the
  path without make did not occur (4.1: the placeholder key searched with
  `200` at once), as 0059's fix intends.


## 7. Final checks (phase 7)

7.1 found one blocking sentence in the README (26 words), fixed before 7.6. The explainer 3.5 lines were also wrapped again; 7.6 reruns the checks on both.

### 7.1 STE check

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md
README.md: LENGTH [descriptive 26>25] The ingest pipeline divides the title and the content into chunks of 150 tokens (about 150 English words), and makes one chunk for each uses phrase.
README.md: LENGTH 1
QUICKSTART.md: clean
docs/api.md: clean
docs/configuration.md: PHRASAL [start in] The API does not start in these conditions:
docs/configuration.md: PASSIVE [are malformed] Examples are malformed JSON and invalid UTF-8.
docs/configuration.md: PASSIVE 1, PHRASAL 1
docs/development.md: PHRASAL [end through] In a Claude Code session, CODE runs the next ticket from start to end through agents.
docs/development.md: PHRASAL 1
docs/evaluation.md: clean
docs/examples.md: ING [billing] In this run, the uses line was "Record of payment, billing information, utility usage".
docs/examples.md: ING 1
docs/operations.md: PASSIVE [are versioned] Both pipelines are versioned files in CODE.
docs/operations.md: PASSIVE 1
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: ING 1
blocking findings (LENGTH, CONTRACTION): 1

(exit 1, 1 s)
```

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l66:/l66:ro tools python /checks/ste_check.py /l66/sections/intro.md /l66/sections/s1.3.md /l66/sections/s1.4.md /l66/sections/s10.1.md /l66/sections/s10.2.md /l66/sections/s11.md /l66/sections/s12.md /l66/sections/s2.1.md /l66/sections/s2.7.md /l66/sections/s3.5.md /l66/sections/s5.5.md /l66/sections/s6.5.md /l66/sections/s7.3.md /l66/sections/s7.4.md /l66/sections/s8.1.md /l66/sections/s8.2.md /l66/sections/s8.4.md /l66/sections/s9.2.md 
/l66/sections/intro.md: clean
/l66/sections/s1.3.md: clean
/l66/sections/s1.4.md: clean
/l66/sections/s10.1.md: clean
/l66/sections/s10.2.md: clean
/l66/sections/s11.md: ING [learning] The OpenSearch plugin that hosts machine-learning models.
/l66/sections/s11.md: ING [masking] The removal or masking of sensitive values in log lines.
/l66/sections/s11.md: ING 2
/l66/sections/s12.md: clean
/l66/sections/s2.1.md: clean
/l66/sections/s2.7.md: clean
/l66/sections/s3.5.md: clean
/l66/sections/s5.5.md: clean
/l66/sections/s6.5.md: clean
/l66/sections/s7.3.md: clean
/l66/sections/s7.4.md: clean
/l66/sections/s8.1.md: clean
/l66/sections/s8.2.md: PASSIVE [is cancelled] 503; the other search is cancelled
/l66/sections/s8.2.md: PASSIVE 1
/l66/sections/s8.4.md: clean
/l66/sections/s9.2.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0, 1 s)
```


### 7.2 Link check, no pending list

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/link_check.py README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md
ok: README.md:7 -> QUICKSTART.md
ok: README.md:7 -> docs/api.md
ok: README.md:7 -> docs/trade-offs-and-next-steps.md
ok: README.md:8 -> docs/configuration.md
ok: README.md:8 -> docs/operations.md
ok: README.md:12 -> docs/api.md#clients
ok: README.md:13 -> docs/api.md#documents
ok: README.md:14 -> docs/api.md#search
ok: README.md:15 -> docs/api.md#health
ok: README.md:66 -> QUICKSTART.md
ok: README.md:67 -> docs/operations.md
ok: README.md:72 -> docs/trade-offs-and-next-steps.md#deployment
ok: README.md:82 -> docs/evaluation.md
ok: README.md:87 -> QUICKSTART.md#3-get-the-api-key
ok: README.md:114 -> docs/examples.md
ok: README.md:116 -> #key-limitations
ok: README.md:119 -> docs/api.md
ok: README.md:137 -> docs/trade-offs-and-next-steps.md#known-limitations
ok: README.md:141 -> QUICKSTART.md#where-to-look-in-the-code
ok: README.md:142 -> docs/trade-offs-and-next-steps.md
ok: README.md:145 -> docs/api.md
ok: README.md:145 -> docs/examples.md
ok: README.md:146 -> docs/configuration.md
ok: README.md:146 -> docs/operations.md
ok: README.md:147 -> docs/evaluation.md
ok: README.md:147 -> docs/development.md
ok: README.md:148 -> meta/research/2026-12-01-search-api-architecture.md
ok: README.md:149 -> meta/decisions/
ok: QUICKSTART.md:3 -> README.md
ok: QUICKSTART.md:3 -> docs/api.md
ok: QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md
ok: QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md#deployment
ok: QUICKSTART.md:35 -> docs/examples.md
ok: QUICKSTART.md:45 -> docs/examples.md
ok: QUICKSTART.md:52 -> #if-something-fails
ok: QUICKSTART.md:96 -> docs/operations.md#health
ok: QUICKSTART.md:96 -> docs/operations.md#startup-check
ok: QUICKSTART.md:96 -> docs/operations.md#logs
ok: QUICKSTART.md:98 -> #requirements
ok: docs/api.md:6 -> ../QUICKSTART.md
ok: docs/api.md:14 -> configuration.md#authentication
ok: docs/api.md:48 -> operations.md#logs
ok: docs/api.md:82 -> configuration.md#the-uses-line
ok: docs/api.md:92 -> #errors
ok: docs/api.md:92 -> configuration.md#document-limits
ok: docs/api.md:128 -> evaluation.md#the-similarity-threshold
ok: docs/api.md:138 -> ../README.md#api-at-a-glance
ok: docs/api.md:139 -> examples.md
ok: docs/api.md:147 -> operations.md#errors-in-detail
ok: docs/api.md:152 -> #authentication
ok: docs/api.md:167 -> operations.md#health
ok: docs/configuration.md:24 -> operations.md#logs
ok: docs/configuration.md:158 -> api.md#documents
ok: docs/configuration.md:176 -> operations.md#errors-in-detail
ok: docs/configuration.md:191 -> ../QUICKSTART.md
ok: docs/configuration.md:197 -> #redaction
ok: docs/development.md:5 -> ../CLAUDE.md
ok: docs/development.md:14 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md:15 -> ../meta/decisions/
ok: docs/development.md:21 -> ../.claude/skills/orchestrate/SKILL.md
ok: docs/evaluation.md:41 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md:67 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/examples.md:14 -> api.md#search
ok: docs/examples.md:53 -> trade-offs-and-next-steps.md#known-limitations
ok: docs/operations.md:14 -> #health
ok: docs/operations.md:14 -> #startup-check
ok: docs/operations.md:29 -> evaluation.md
ok: docs/operations.md:109 -> #logs
ok: docs/operations.md:177 -> #health
ok: docs/operations.md:210 -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md:260 -> configuration.md#logging
ok: docs/trade-offs-and-next-steps.md:5 -> #trade-offs
ok: docs/trade-offs-and-next-steps.md:5 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:6 -> #known-limitations
ok: docs/trade-offs-and-next-steps.md:6 -> #next-steps
ok: docs/trade-offs-and-next-steps.md:7 -> ../QUICKSTART.md
ok: docs/trade-offs-and-next-steps.md:8 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/trade-offs-and-next-steps.md:9 -> ../meta/decisions/
ok: docs/trade-offs-and-next-steps.md:28 -> ../meta/decisions/ADR-0001-python-fastapi-stack.md
ok: docs/trade-offs-and-next-steps.md:44 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:45 -> ../meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: docs/trade-offs-and-next-steps.md:65 -> ../meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: docs/trade-offs-and-next-steps.md:82 -> ../meta/decisions/ADR-0004-local-embedding-model.md
ok: docs/trade-offs-and-next-steps.md:84 -> ../meta/notes/2026-12-06-0022-brief-address-proof-example.md
ok: docs/trade-offs-and-next-steps.md:88 -> ../meta/notes/2026-12-08-0045-embedding-model-probe.md
ok: docs/trade-offs-and-next-steps.md:90 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:91 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:103 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:118 -> ../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: docs/trade-offs-and-next-steps.md:119 -> ../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md
ok: docs/trade-offs-and-next-steps.md:120 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:136 -> ../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: docs/trade-offs-and-next-steps.md:137 -> operations.md#startup-check
ok: docs/trade-offs-and-next-steps.md:150 -> ../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: docs/trade-offs-and-next-steps.md:151 -> configuration.md#authentication
ok: docs/trade-offs-and-next-steps.md:167 -> ../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check
ok: docs/trade-offs-and-next-steps.md:168 -> ../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
ok: docs/trade-offs-and-next-steps.md:188 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:189 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:190 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:191 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:192 -> configuration.md#the-uses-line
ok: docs/trade-offs-and-next-steps.md:206 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:209 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:227 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:228 -> api.md
ok: docs/trade-offs-and-next-steps.md:238 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:239 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:240 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:241 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:242 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:243 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:248 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:248 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:249 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:249 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:264 -> evaluation.md
ok: docs/trade-offs-and-next-steps.md:279 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:283 -> configuration.md#document-limits
ok: docs/trade-offs-and-next-steps.md:293 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:309 -> operations.md#health
ok: docs/trade-offs-and-next-steps.md:316 -> operations.md#startup-check
links checked: 128, broken: 0, pending: 0
(exit 0, 3 s)
```


### 7.3 Line counts

```text
$ wc -l QUICKSTART.md README.md
   98 QUICKSTART.md
  149 README.md
  247 total
(exit 0, 0 s)
```


### 7.4 Terms, ticket numbers and meta paths

```text
$ grep -nEi '\b(the app|the service|lexical|full-text|vector search|cut-off|minimum score|the LLM|bootstrap|spin up|bring up|shut down|launch|wipe|token)\b' README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md | grep -vE '`[^`]*(bootstrap|token)[^`]*`|app/bootstrap|_token|max_token|tokens'
docs/configuration.md:152:- the cap with a full title can exceed the analyser token limit of the
(exit 0, 0 s)
```

```text
$ grep -nE '\b00[0-9]{2}\b' README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md | grep -v 'ADR-00' | grep -vE '00000000|0050\b.*evaluation|meta/(notes|evaluation)/'
(exit 1, 0 s)
```

```text
$ grep -nE 'meta/(tickets|plans|validations)' README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md
(exit 1, 0 s)
```

```text
$ grep -nE '150 (words|tokens)' README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md meta/research/2026-12-08-system-explainer.md meta/research/2026-12-01-search-api-architecture.md
README.md:44:divides the title and the content into chunks of 150 tokens (about 150
docs/operations.md:183:   chunks of 150 tokens with 20% overlap, and embeds each chunk. A token is
docs/trade-offs-and-next-steps.md:72:  and the content into chunks of 150 tokens (about 150 English words) and
meta/research/2026-12-08-system-explainer.md:1105:chunk holds up to 150 tokens, with a 20% overlap with the next chunk. A token
meta/research/2026-12-08-system-explainer.md:1109:**Why 150 tokens.** MiniLM reads at most 256 subword tokens, two of them
meta/research/2026-12-08-system-explainer.md:1859:| chunk | One piece of a document's text, up to 150 tokens, or one phrase of the uses line. Each chunk gets one vector. |
meta/research/2026-12-01-search-api-architecture.md:456:**Why 150 tokens (about 150 English words):**
meta/research/2026-12-01-search-api-architecture.md:468:- 150 tokens leaves room for about 1.7 subwords per word; the 20% overlap
(exit 0, 0 s)
```

```text
$ grep -nE '15.20 s|about 8 s|about 17 s|about 40 s|first 8 s' README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md meta/research/2026-12-08-system-explainer.md meta/research/2026-12-01-search-api-architecture.md
docs/operations.md:89:ends. In tests, the model load took up to about 17 s after OpenSearch
docs/operations.md:90:answered. For the first 8 s of the load, the stored record still read
docs/operations.md:98:test, this took about 40 s in all: about 24 s until OpenSearch answered,
docs/operations.md:99:then about 17 s for the model load.
docs/operations.md:161:   about 40 s and a 90 MB download, and `make logs` shows each task. It
docs/trade-offs-and-next-steps.md:306:  answer `503`. In a test, this took about 40 s in all: about 24 s until
docs/trade-offs-and-next-steps.md:307:  OpenSearch answered, then about 17 s for the model load. After a stop
meta/research/2026-12-08-system-explainer.md:589:the model again. In the 0059 tests, the load took up to about 17 s after
meta/research/2026-12-08-system-explainer.md:590:OpenSearch answered. For the first 8 s of the load, the record still read `DEPLOYED`,
meta/research/2026-12-08-system-explainer.md:1594:  redeploy ends. In the 0059 test, this took about 40 s in all: about 24 s
meta/research/2026-12-08-system-explainer.md:1595:  until OpenSearch answered, then about 17 s for the model load. `/health`
meta/research/2026-12-01-search-api-architecture.md:2128:  took up to about 17 s after OpenSearch answered, and the model's stored
meta/research/2026-12-01-search-api-architecture.md:2129:  state read `DEPLOYED` for its first 8 s; a restart of OpenSearch alone
meta/research/2026-12-01-search-api-architecture.md:2130:  gave about 40 s of `503` in all (about 24 s until OpenSearch answered,
meta/research/2026-12-01-search-api-architecture.md:2137:  failed for about 17 s after OpenSearch first answered; nothing was
(exit 0, 0 s)
```


### 7.5 Explainer references and make check

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l65:/l65:ro tools python /l65/refs.py meta/research/2026-12-08-system-explainer.md
references: 308, missing or out of range: 0
(exit 0, 25 s)
```

```text
$ git status --short
 M QUICKSTART.md
 M README.md
 M docs/api.md
 M docs/evaluation.md
 M docs/examples.md
 M docs/operations.md
 M docs/trade-offs-and-next-steps.md
 M meta/plans/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/research/2026-12-08-system-explainer.md
 M meta/tickets/0066-accuracy-review-on-a-fresh-stack.md
(exit 0, 6 s)
```

```text
$ git diff --stat
 QUICKSTART.md                                      |  6 ++--
 README.md                                          | 25 ++++++++--------
 docs/api.md                                        |  9 +++---
 docs/evaluation.md                                 |  4 +--
 docs/examples.md                                   | 33 ++++++++++------------
 docs/operations.md                                 | 20 +++++++------
 docs/trade-offs-and-next-steps.md                  | 11 ++++----
 ...-12-08-0066-accuracy-review-on-a-fresh-stack.md |  1 +
 .../research/2026-12-01-search-api-architecture.md | 23 +++++++++------
 meta/research/2026-12-08-system-explainer.md       | 31 ++++++++++----------
 .../0066-accuracy-review-on-a-fresh-stack.md       | 26 +++++++++++++++++
 11 files changed, 113 insertions(+), 76 deletions(-)
(exit 0, 1 s)
```

```text
$ make check 2>&1 | tail -n 8

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1276 passed, 82 deselected in 58.41s =====================
(exit 0, 72 s)
```


### 7.6 Recheck after the last two fixes

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md
README.md: clean
QUICKSTART.md: clean
docs/api.md: clean
docs/configuration.md: PHRASAL [start in] The API does not start in these conditions:
docs/configuration.md: PASSIVE [are malformed] Examples are malformed JSON and invalid UTF-8.
docs/configuration.md: PASSIVE 1, PHRASAL 1
docs/development.md: PHRASAL [end through] In a Claude Code session, CODE runs the next ticket from start to end through agents.
docs/development.md: PHRASAL 1
docs/evaluation.md: clean
docs/examples.md: ING [billing] In this run, the uses line was "Record of payment, billing information, utility usage".
docs/examples.md: ING 1
docs/operations.md: PASSIVE [are versioned] Both pipelines are versioned files in CODE.
docs/operations.md: PASSIVE 1
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: ING 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0, 1 s)
```

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l66:/l66:ro tools python /checks/ste_check.py /l66/sections/s3.5.md
/l66/sections/s3.5.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0, 2 s)
```

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/link_check.py README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md | tail -n 1
links checked: 128, broken: 0, pending: 0
(exit 0, 2 s)
```

```text
$ wc -l QUICKSTART.md README.md
   98 QUICKSTART.md
  149 README.md
  247 total
(exit 0, 0 s)
```

```text
$ grep -c $'\r' README.md QUICKSTART.md docs/examples.md meta/research/2026-12-08-system-explainer.md
README.md:0
QUICKSTART.md:0
docs/examples.md:0
meta/research/2026-12-08-system-explainer.md:0
(exit 1, 0 s)
```

```text
$ curl -sS 'http://127.0.0.1:9200/clients/_count'; echo; curl -sS 'http://127.0.0.1:9200/documents/_count'
{"count":3,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}
{"count":4,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0}}(exit 0, 1 s)
```

```text
$ docker compose ps --format '{{.Service}} {{.Status}}'
api Up 7 minutes (healthy)
ollama Up 8 minutes (healthy)
opensearch Up 8 minutes (healthy)
(exit 0, 0 s)
```

```text
$ docker compose -p nevis-test ps -a --format '{{.Name}}'
(exit 0, 1 s)
```

## 8. Listed STE findings that stay

| Document | Finding | Reason |
|---|---|---|
| `docs/configuration.md` | PHRASAL "start in" | Not a phrasal verb: "start" then "in these conditions" |
| `docs/configuration.md` | PASSIVE "are malformed" | "malformed" is an adjective here |
| `docs/development.md` | PHRASAL "end through" | Not a phrasal verb: "from start to end", then "through agents" |
| `docs/examples.md` | ING "billing" | Quoted API output (the uses line) |
| `docs/operations.md` | PASSIVE "are versioned" | Adjective: versioned files |
| `docs/trade-offs-and-next-steps.md` | ING "mining" | Quoted query text |
| explainer 11 | ING "learning", "masking" | Technical names; kept by 0065 |
| explainer 8.2 | PASSIVE "is cancelled" | A table cell; kept by 0065 |

## 9. Plan checks

| Plan check | Run? | Where recorded | Result |
|---|---|---|---|
| 1. Claim inventory (`claims.py`) | Yes | 1.1, 1.2, 10 | 888 claims; every row has a result |
| 2. Variables and defaults | Yes | 1.1, 10 | all in `.env.example` and `app/config.py`; defaults agree |
| 2. `make` targets | Yes | 1.1, 3.1 (`make help`) | all in `.PHONY`; planned ones named as planned |
| 2. Paths exist | Yes | 1.2 | 0 missing (relative names checked by hand) |
| 2. Log strings in `app/` | Yes | 1.1, 10 | found; details also seen live (3.10-3.14) |
| 2. Evaluation figures | Yes | 1.3, 5.2 | agree with the notes and the 0050 report |
| 2. Link check, no pending | Yes | 7.2, 7.6 | 128 links, 0 broken, 0 pending |
| 3. `make clean`, `make up` (timed), `make seed` | Yes | 3.1, 3.2 | 192 s; 3 clients, 4 documents |
| 3. `QUICKSTART.md` commands in order | Yes | 3.1-3.4, 3.9, 5.1, 5.3, 4.1 | all as documented; step 6 `201`, `201`, `200` |
| 3. Every request in `README.md`, `docs/api.md`, `docs/examples.md` | Yes | 3.5-3.7, 3.11-3.14 | status codes as documented; outputs recaptured |
| 3. `/docs`, `/openapi.json`, `X-API-Key` scheme | Yes | 3.4 | `200`, `200`, `ApiKey` in header `X-API-Key` |
| 3. Restart: `make down`, `make up`, `/health`, one search | Yes | 3.16 | 48 s; `200`, `200` at once |
| 4. Without make, `.env` set aside with a trap, restored | Yes | 4.1, 4.2 | `200`s with the placeholder key; hash `0d6006c96a4e` before and after; `401` for the placeholder after |
| 5. `make check` | Yes | 5.1, 7.5 | exit 0, 1276 passed, 100% |
| 5. `make test-integration` | Yes | 5.3 | exit 0, 82 passed |
| 5. `make -n eval`, `make -n eval-report` | Yes | 5.2 | the documented commands; no run |
| 6. Fixes and recapture | Yes | 6 | 10 rows |
| 6a. Review items 1-8 | Yes | 6 (rows 1-8) | all fixed |
| 7. `ste_check.py` on all documents in scope | Yes | 7.1, 7.6 | 0 blocking after the README fix |
| 7. Terms grep, ticket numbers, meta paths | Yes | 7.4 | only "analyser token limit" (a technical name); 0 ticket numbers; 0 meta paths |
| 7. `wc -l` | Yes | 7.3, 7.6 | `QUICKSTART.md` 98, `README.md` 149 |
| 7. Explainer references | Yes | 7.5 | 308, 0 missing |
| End state | Yes | 4.2, 7.6 | dev stack healthy, 3 clients and 4 documents from `data/seed.json`; no `nevis-test` containers |

## 10. The claim table

Generated by `claims.py table` before the fixes (line numbers are the
lines at `7820e2b`). `found` means the number is in the configuration,
the code or the records; section 1.3 gives the source and the result of
each one. Rows marked `MISSING`, `check`, `CHECK`, `manual` or `planned`
are resolved in 1.2.

| Document | Line | Kind | Claim | Source | Result |
|---|---|---|---|---|---|
| README.md | 7 | link | `QUICKSTART.md` | file system | ok |
| README.md | 7 | link | `docs/api.md` | file system | ok |
| README.md | 7 | link | `docs/trade-offs-and-next-steps.md` | file system | ok |
| README.md | 8 | link | `docs/configuration.md` | file system | ok |
| README.md | 8 | link | `docs/operations.md` | file system | ok |
| README.md | 12 | endpoint | `/clients` | app/api/routes | ok |
| README.md | 12 | link | `docs/api.md#clients` | file system | ok |
| README.md | 13 | endpoint | `/clients/{client_id}/documents` | app/api/routes | MISSING |
| README.md | 13 | link | `docs/api.md#documents` | file system | ok |
| README.md | 14 | endpoint | `/search` | app/api/routes | ok |
| README.md | 14 | link | `docs/api.md#search` | file system | ok |
| README.md | 15 | endpoint | `/health` | app/api/routes | ok |
| README.md | 15 | link | `docs/api.md#health` | file system | ok |
| README.md | 16 | endpoint | `/docs` | FastAPI default | ok |
| README.md | 44 | number | `150 words` | app/config.py | found |
| README.md | 46 | status | `201` | app/ grep; live run | ok |
| README.md | 58 | number | `6 GB` | app/config.py | found |
| README.md | 60 | make | `make up` | Makefile .PHONY | ok |
| README.md | 61 | make | `make seed` | Makefile .PHONY | ok |
| README.md | 62 | make | `make down` | Makefile .PHONY | ok |
| README.md | 63 | make | `make clean` | Makefile .PHONY | ok |
| README.md | 65 | make | `make up` | Makefile .PHONY | ok |
| README.md | 65 | number | `4.5 GB` | meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md | found |
| README.md | 65 | number | `1 GB` | app/config.py | found |
| README.md | 66 | make | `make up` | Makefile .PHONY | ok |
| README.md | 66 | link | `QUICKSTART.md` | file system | ok |
| README.md | 67 | link | `docs/operations.md` | file system | ok |
| README.md | 72 | link | `docs/trade-offs-and-next-steps.md#deployment` | file system | ok |
| README.md | 76 | make | `make check` | Makefile .PHONY | ok |
| README.md | 77 | make | `make test-integration` | Makefile .PHONY | ok |
| README.md | 78 | make | `make eval` | Makefile .PHONY | ok |
| README.md | 80 | make | `make check` | Makefile .PHONY | ok |
| README.md | 81 | path | `tests/integration/test_search.py` | file system | ok |
| README.md | 82 | make | `make eval` | Makefile .PHONY | ok |
| README.md | 82 | link | `docs/evaluation.md` | file system | ok |
| README.md | 86 | make | `make up` | Makefile .PHONY | ok |
| README.md | 87 | link | `QUICKSTART.md#3-get-the-api-key` | file system | ok |
| README.md | 89 | endpoint | `/clients` | app/api/routes | ok |
| README.md | 90 | status | `201` | app/ grep; live run | ok |
| README.md | 91 | status | `409` | app/ grep; live run | ok |
| README.md | 92 | endpoint | `/clients/{client_id}/documents` | app/api/routes | MISSING |
| README.md | 92 | status | `201` | app/ grep; live run | ok |
| README.md | 94 | endpoint | `/search` | app/api/routes | ok |
| README.md | 94 | status | `200` | app/ grep; live run | ok |
| README.md | 96 | endpoint | `/health` | app/api/routes | ok |
| README.md | 96 | status | `200` | app/ grep; live run | ok |
| README.md | 96 | status | `503` | app/ grep; live run | ok |
| README.md | 98 | make | `make seed` | Makefile .PHONY | ok |
| README.md | 108 | number | `312 kWh` | data/seed.json | found |
| README.md | 114 | link | `docs/examples.md` | file system | ok |
| README.md | 118 | link | `docs/api.md` | file system | ok |
| README.md | 128 | number | `25 documents` | app/config.py | found |
| README.md | 136 | link | `docs/trade-offs-and-next-steps.md#known-limitations` | file system | ok |
| README.md | 140 | link | `QUICKSTART.md#where-to-look-in-the-code` | file system | ok |
| README.md | 141 | link | `docs/trade-offs-and-next-steps.md` | file system | ok |
| README.md | 144 | link | `docs/api.md` | file system | ok |
| README.md | 144 | link | `docs/examples.md` | file system | ok |
| README.md | 145 | link | `docs/configuration.md` | file system | ok |
| README.md | 145 | link | `docs/operations.md` | file system | ok |
| README.md | 146 | link | `docs/evaluation.md` | file system | ok |
| README.md | 146 | link | `docs/development.md` | file system | ok |
| README.md | 147 | link | `meta/research/2026-12-01-search-api-architecture.md` | file system | ok |
| README.md | 148 | link | `meta/decisions/` | file system | ok |
| QUICKSTART.md | 3 | link | `README.md` | file system | ok |
| QUICKSTART.md | 3 | link | `docs/api.md` | file system | ok |
| QUICKSTART.md | 3 | link | `docs/trade-offs-and-next-steps.md` | file system | ok |
| QUICKSTART.md | 3 | link | `docs/trade-offs-and-next-steps.md#deployment` | file system | ok |
| QUICKSTART.md | 8 | number | `4.5 GB` | meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md | found |
| QUICKSTART.md | 8 | number | `7 GB` | Dockerfile | found |
| QUICKSTART.md | 8 | number | `6 GB` | app/config.py | found |
| QUICKSTART.md | 10 | number | `1 GB` | app/config.py | found |
| QUICKSTART.md | 14 | make | `make up` | Makefile .PHONY | ok |
| QUICKSTART.md | 20 | make | `make seed` | Makefile .PHONY | ok |
| QUICKSTART.md | 22 | path | `data/seed.json` | file system | ok |
| QUICKSTART.md | 22 | make | `make clean` | Makefile .PHONY | ok |
| QUICKSTART.md | 22 | make | `make up` | Makefile .PHONY | ok |
| QUICKSTART.md | 22 | make | `make seed` | Makefile .PHONY | ok |
| QUICKSTART.md | 22 | number | `1 GB` | app/config.py | found |
| QUICKSTART.md | 22 | status | `409` | app/ grep; live run | ok |
| QUICKSTART.md | 26 | variable | `API_KEYS` | .env.example, app/config.py | ok |
| QUICKSTART.md | 29 | variable | `CLIENT` | QUICKSTART shell | ok |
| QUICKSTART.md | 35 | link | `docs/examples.md` | file system | ok |
| QUICKSTART.md | 45 | link | `docs/examples.md` | file system | ok |
| QUICKSTART.md | 47 | variable | `EMAIL` | QUICKSTART shell | ok |
| QUICKSTART.md | 48 | variable | `RESPONSE` | QUICKSTART shell | ok |
| QUICKSTART.md | 48 | variable | `EMAIL` | QUICKSTART shell | ok |
| QUICKSTART.md | 49 | variable | `RESPONSE` | QUICKSTART shell | ok |
| QUICKSTART.md | 50 | variable | `CLIENT` | QUICKSTART shell | ok |
| QUICKSTART.md | 50 | variable | `RESPONSE` | QUICKSTART shell | ok |
| QUICKSTART.md | 52 | variable | `CLIENT` | QUICKSTART shell | ok |
| QUICKSTART.md | 52 | variable | `CLIENT` | QUICKSTART shell | ok |
| QUICKSTART.md | 52 | status | `201` | app/ grep; live run | ok |
| QUICKSTART.md | 52 | status | `201` | app/ grep; live run | ok |
| QUICKSTART.md | 54 | variable | `CLIENT` | QUICKSTART shell | ok |
| QUICKSTART.md | 56 | status | `201` | app/ grep; live run | ok |
| QUICKSTART.md | 64 | make | `make check` | Makefile .PHONY | ok |
| QUICKSTART.md | 65 | make | `make test-integration` | Makefile .PHONY | ok |
| QUICKSTART.md | 67 | make | `make check` | Makefile .PHONY | ok |
| QUICKSTART.md | 67 | make | `make test-integration` | Makefile .PHONY | ok |
| QUICKSTART.md | 67 | path | `tests/integration/test_search.py` | file system | ok |
| QUICKSTART.md | 67 | number | `1 GB` | app/config.py | found |
| QUICKSTART.md | 71 | make | `make down` | Makefile .PHONY | ok |
| QUICKSTART.md | 71 | make | `make up` | Makefile .PHONY | ok |
| QUICKSTART.md | 72 | make | `make clean` | Makefile .PHONY | ok |
| QUICKSTART.md | 72 | make | `make up` | Makefile .PHONY | ok |
| QUICKSTART.md | 76 | make | `make up` | Makefile .PHONY | ok |
| QUICKSTART.md | 88 | path | `app/search/queries.py` | file system | ok |
| QUICKSTART.md | 88 | path | `app/search/rrf.py` | file system | ok |
| QUICKSTART.md | 89 | path | `app/services/` | file system | ok |
| QUICKSTART.md | 89 | path | `app/repositories/` | file system | ok |
| QUICKSTART.md | 90 | path | `app/summarizer/ollama.py` | file system | ok |
| QUICKSTART.md | 91 | path | `app/bootstrap/resources/` | file system | ok |
| QUICKSTART.md | 92 | path | `tests/integration/test_search.py` | file system | ok |
| QUICKSTART.md | 92 | path | `test_client_mapping.py` | file system | MISSING |
| QUICKSTART.md | 96 | make | `make ps` | Makefile .PHONY | ok |
| QUICKSTART.md | 96 | make | `make logs` | Makefile .PHONY | ok |
| QUICKSTART.md | 96 | link | `docs/operations.md#health` | file system | ok |
| QUICKSTART.md | 96 | link | `docs/operations.md#startup-check` | file system | ok |
| QUICKSTART.md | 96 | link | `docs/operations.md#logs` | file system | ok |
| QUICKSTART.md | 97 | status | `503` | app/ grep; live run | ok |
| QUICKSTART.md | 97 | status | `200` | app/ grep; live run | ok |
| docs/api.md | 6 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 6 | link | `../QUICKSTART.md` | file system | ok |
| docs/api.md | 10 | endpoint | `/docs` | FastAPI default | ok |
| docs/api.md | 11 | endpoint | `/openapi.json` | FastAPI default | ok |
| docs/api.md | 11 | endpoint | `/health` | app/api/routes | ok |
| docs/api.md | 11 | variable | `API_KEYS` | .env.example, app/config.py | ok |
| docs/api.md | 12 | status | `401` | app/ grep; live run | ok |
| docs/api.md | 13 | log/detail | `Missing or invalid API key` | app/ grep | ok |
| docs/api.md | 14 | link | `configuration.md#authentication` | file system | ok |
| docs/api.md | 18 | endpoint | `/clients` | app/api/routes | ok |
| docs/api.md | 18 | status | `201` | app/ grep; live run | ok |
| docs/api.md | 19 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 32 | status | `422` | app/ grep; live run | ok |
| docs/api.md | 37 | number | `100 characters` | scripts/evaluation/report.py | found |
| docs/api.md | 38 | number | `254 characters` | app/schemas/clients.py | found |
| docs/api.md | 39 | number | `2000 characters` | app/schemas/clients.py | found |
| docs/api.md | 40 | number | `2048 characters` | app/schemas/clients.py | found |
| docs/api.md | 40 | status | `422` | app/ grep; live run | ok |
| docs/api.md | 44 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 45 | status | `409` | app/ grep; live run | ok |
| docs/api.md | 46 | status | `409` | app/ grep; live run | ok |
| docs/api.md | 48 | link | `operations.md#logs` | file system | ok |
| docs/api.md | 48 | status | `503` | app/ grep; live run | ok |
| docs/api.md | 52 | endpoint | `/clients/{client_id}/documents` | app/api/routes | MISSING |
| docs/api.md | 54 | status | `201` | app/ grep; live run | ok |
| docs/api.md | 57 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 58 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 58 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 63 | number | `312 kWh` | data/seed.json | found |
| docs/api.md | 67 | number | `312 kWh` | data/seed.json | found |
| docs/api.md | 68 | number | `312 kWh` | data/seed.json | found |
| docs/api.md | 81 | link | `configuration.md#the-uses-line` | file system | ok |
| docs/api.md | 84 | number | `8 s` | Dockerfile | found |
| docs/api.md | 85 | number | `50 s` | meta/notes/2026-12-06-0022-brief-address-proof-example.md | found |
| docs/api.md | 88 | status | `404` | app/ grep; live run | ok |
| docs/api.md | 90 | status | `404` | app/ grep; live run | ok |
| docs/api.md | 91 | link | `configuration.md#document-limits` | file system | ok |
| docs/api.md | 95 | endpoint | `/search` | app/api/routes | ok |
| docs/api.md | 105 | variable+default | `SEARCH_QUERY_MAX_CHARS (256)` | .env.example, app/config.py | ok |
| docs/api.md | 106 | variable+default | `SEARCH_QUERY_MAX_TERMS (10)` | .env.example, app/config.py | ok |
| docs/api.md | 107 | status | `422` | app/ grep; live run | ok |
| docs/api.md | 121 | variable+default | `SEARCH_DOCUMENT_MIN_SIMILARITY (0.56)` | .env.example, app/config.py | ok |
| docs/api.md | 125 | number | `25 documents` | app/config.py | found |
| docs/api.md | 125 | number | `22 queries` | data/seed.json | found |
| docs/api.md | 127 | link | `evaluation.md#the-similarity-threshold` | file system | ok |
| docs/api.md | 131 | variable+default | `SEARCH_MAX_CLIENTS (10)` | .env.example, app/config.py | ok |
| docs/api.md | 132 | variable+default | `SEARCH_MAX_DOCUMENTS (10)` | .env.example, app/config.py | ok |
| docs/api.md | 133 | variable | `SEARCH_RRF_K` | .env.example, app/config.py | ok |
| docs/api.md | 134 | variable+default | `SEARCH_MAX_RESULTS (20)` | .env.example, app/config.py | ok |
| docs/api.md | 135 | status | `503` | app/ grep; live run | ok |
| docs/api.md | 137 | link | `../README.md#api-at-a-glance` | file system | ok |
| docs/api.md | 138 | link | `examples.md` | file system | ok |
| docs/api.md | 139 | make | `make seed` | Makefile .PHONY | ok |
| docs/api.md | 146 | link | `operations.md#errors-in-detail` | file system | ok |
| docs/api.md | 150 | status | `400` | app/ grep; live run | ok |
| docs/api.md | 151 | status | `401` | app/ grep; live run | ok |
| docs/api.md | 152 | variable+default | `REQUEST_BODY_MAX_BYTES (262144)` | .env.example, app/config.py | ok |
| docs/api.md | 152 | number | `262144 bytes` | app/config.py | found |
| docs/api.md | 152 | number | `256 KiB` | app/config.py | found |
| docs/api.md | 152 | status | `413` | app/ grep; live run | ok |
| docs/api.md | 153 | status | `415` | app/ grep; live run | ok |
| docs/api.md | 154 | status | `422` | app/ grep; live run | ok |
| docs/api.md | 155 | status | `404` | app/ grep; live run | ok |
| docs/api.md | 155 | status | `405` | app/ grep; live run | manual |
| docs/api.md | 156 | status | `503` | app/ grep; live run | ok |
| docs/api.md | 157 | status | `503` | app/ grep; live run | ok |
| docs/api.md | 157 | status | `504` | app/ grep; live run | ok |
| docs/api.md | 157 | status | `502` | app/ grep; live run | ok |
| docs/api.md | 158 | status | `500` | app/ grep; live run | ok |
| docs/api.md | 162 | endpoint | `/health` | app/api/routes | ok |
| docs/api.md | 163 | status | `200` | app/ grep; live run | ok |
| docs/api.md | 166 | link | `operations.md#health` | file system | ok |
| docs/configuration.md | 4 | path | `app/config.py` | file system | ok |
| docs/configuration.md | 5 | make | `make up` | Makefile .PHONY | ok |
| docs/configuration.md | 6 | make | `make logs` | Makefile .PHONY | ok |
| docs/configuration.md | 11 | make | `make logs` | Makefile .PHONY | ok |
| docs/configuration.md | 18 | variable | `LOG_LEVEL` | .env.example, app/config.py | ok |
| docs/configuration.md | 18 | constant | `DEBUG` | app/ or Makefile | ok |
| docs/configuration.md | 18 | constant | `INFO` | app/ or Makefile | ok |
| docs/configuration.md | 18 | constant | `WARNING` | app/ or Makefile | ok |
| docs/configuration.md | 18 | constant | `ERROR` | app/ or Makefile | ok |
| docs/configuration.md | 19 | constant | `INFO` | app/ or Makefile | ok |
| docs/configuration.md | 19 | constant | `WARNING` | app/ or Makefile | ok |
| docs/configuration.md | 24 | link | `operations.md#logs` | file system | ok |
| docs/configuration.md | 37 | constant | `REDACTED` | app/ or Makefile | ok |
| docs/configuration.md | 39 | log/detail | `Request handled` | app/ grep | ok |
| docs/configuration.md | 51 | variable | `LOG_REDACT_FIELDS` | .env.example, app/config.py | ok |
| docs/configuration.md | 56 | constant | `REDACTED` | app/ or Makefile | ok |
| docs/configuration.md | 58 | variable | `LOG_REDACT_HMAC_KEY` | .env.example, app/config.py | ok |
| docs/configuration.md | 91 | constant | `REDACTED` | app/ or Makefile | ok |
| docs/configuration.md | 95 | constant | `REDACTED` | app/ or Makefile | ok |
| docs/configuration.md | 96 | constant | `REDACTED` | app/ or Makefile | ok |
| docs/configuration.md | 100 | constant | `REDACTED` | app/ or Makefile | ok |
| docs/configuration.md | 119 | log/detail | `Log record could not be redacted` | app/ grep | ok |
| docs/configuration.md | 123 | variable | `SUMMARY_MODEL` | .env.example, app/config.py | ok |
| docs/configuration.md | 126 | variable+default | `SUMMARY_NUM_CTX (8192)` | .env.example, app/config.py | ok |
| docs/configuration.md | 127 | variable+default | `SUMMARY_MAX_TOKENS (150)` | .env.example, app/config.py | ok |
| docs/configuration.md | 127 | variable | `SUMMARY_NUM_CTX` | .env.example, app/config.py | ok |
| docs/configuration.md | 128 | variable+default | `SUMMARY_TEMPERATURE (0.2)` | .env.example, app/config.py | ok |
| docs/configuration.md | 129 | variable+default | `SUMMARY_TIMEOUT_SECONDS (110)` | .env.example, app/config.py | ok |
| docs/configuration.md | 132 | variable | `SUMMARY_MAX_TOKENS` | .env.example, app/config.py | ok |
| docs/configuration.md | 132 | status | `502` | app/ grep; live run | ok |
| docs/configuration.md | 136 | status | `502` | app/ grep; live run | ok |
| docs/configuration.md | 137 | status | `502` | app/ grep; live run | ok |
| docs/configuration.md | 140 | status | `503` | app/ grep; live run | ok |
| docs/configuration.md | 140 | status | `504` | app/ grep; live run | ok |
| docs/configuration.md | 141 | variable | `SUMMARY_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/configuration.md | 145 | number | `200 characters` | scripts/evaluation/run.py | found |
| docs/configuration.md | 146 | variable+default | `DOCUMENT_CONTENT_MAX_CHARS (20000)` | .env.example, app/config.py | ok |
| docs/configuration.md | 148 | status | `422` | app/ grep; live run | ok |
| docs/configuration.md | 150 | variable | `REQUEST_BODY_MAX_BYTES` | .env.example, app/config.py | ok |
| docs/configuration.md | 157 | variable+default | `DOCUMENT_USES_EXPANSION (true)` | .env.example, app/config.py | ok |
| docs/configuration.md | 158 | link | `api.md#documents` | file system | ok |
| docs/configuration.md | 166 | variable | `API_KEYS` | .env.example, app/config.py | ok |
| docs/configuration.md | 170 | make | `make env` | Makefile .PHONY | ok |
| docs/configuration.md | 170 | make | `make up` | Makefile .PHONY | ok |
| docs/configuration.md | 174 | variable | `REQUEST_BODY_MAX_BYTES` | .env.example, app/config.py | ok |
| docs/configuration.md | 174 | status | `413` | app/ grep; live run | ok |
| docs/configuration.md | 176 | link | `operations.md#errors-in-detail` | file system | ok |
| docs/configuration.md | 179 | status | `400` | app/ grep; live run | ok |
| docs/configuration.md | 180 | status | `404` | app/ grep; live run | ok |
| docs/configuration.md | 181 | status | `405` | app/ grep; live run | manual |
| docs/configuration.md | 182 | status | `401` | app/ grep; live run | ok |
| docs/configuration.md | 185 | endpoint | `/health` | app/api/routes | ok |
| docs/configuration.md | 191 | link | `../QUICKSTART.md` | file system | ok |
| docs/configuration.md | 193 | make | `make env` | Makefile .PHONY | ok |
| docs/development.md | 5 | path | `CLAUDE.md` | file system | ok |
| docs/development.md | 5 | link | `../CLAUDE.md` | file system | ok |
| docs/development.md | 14 | link | `../meta/research/2026-12-01-search-api-architecture.md` | file system | ok |
| docs/development.md | 15 | path | `meta/decisions/` | file system | ok |
| docs/development.md | 15 | link | `../meta/decisions/` | file system | ok |
| docs/development.md | 21 | path | `.claude/skills/orchestrate/SKILL.md` | file system | ok |
| docs/development.md | 21 | link | `../.claude/skills/orchestrate/SKILL.md` | file system | ok |
| docs/development.md | 21 | word | `SKILL` | meta/validations/2026-12-06-0010-orchestrate-skill.md | ok |
| docs/development.md | 21 | word | `SKILL` | meta/validations/2026-12-06-0010-orchestrate-skill.md | ok |
| docs/development.md | 43 | path | `meta/notes/unattended-run-log.md` | file system | ok |
| docs/development.md | 45 | path | `meta/` | file system | ok |
| docs/evaluation.md | 5 | make | `make eval` | Makefile .PHONY | ok |
| docs/evaluation.md | 5 | variable | `DOCUMENT_USES_EXPANSION` | .env.example, app/config.py | ok |
| docs/evaluation.md | 9 | path | `data/evaluation/` | file system | ok |
| docs/evaluation.md | 11 | endpoint | `/search` | app/api/routes | ok |
| docs/evaluation.md | 13 | path | `run.json` | file system | MISSING |
| docs/evaluation.md | 13 | path | `memory.tsv` | file system | MISSING |
| docs/evaluation.md | 13 | path | `api.log` | file system | MISSING |
| docs/evaluation.md | 14 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| docs/evaluation.md | 17 | path | `meta/evaluation/local` | file system | MISSING |
| docs/evaluation.md | 17 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| docs/evaluation.md | 18 | make | `make eval` | Makefile .PHONY | ok |
| docs/evaluation.md | 20 | make | `make test-integration` | Makefile .PHONY | ok |
| docs/evaluation.md | 22 | make | `make eval-report` | Makefile .PHONY | ok |
| docs/evaluation.md | 22 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| docs/evaluation.md | 29 | path | `meta/evaluation/0050` | file system | ok |
| docs/evaluation.md | 30 | path | `meta/evaluation/0047` | file system | ok |
| docs/evaluation.md | 35 | make | `make eval-report` | Makefile .PHONY | ok |
| docs/evaluation.md | 35 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| docs/evaluation.md | 37 | make | `make eval` | Makefile .PHONY | ok |
| docs/evaluation.md | 37 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| docs/evaluation.md | 41 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/evaluation.md | 46 | variable+default | `SEARCH_DOCUMENT_MIN_SIMILARITY (0.56)` | .env.example, app/config.py | ok |
| docs/evaluation.md | 50 | number | `526 pairs` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/evaluation.md | 52 | number | `25 documents` | app/config.py | found |
| docs/evaluation.md | 52 | number | `22 queries` | data/seed.json | found |
| docs/evaluation.md | 67 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/examples.md | 3 | make | `make clean` | Makefile .PHONY | ok |
| docs/examples.md | 3 | make | `make up` | Makefile .PHONY | ok |
| docs/examples.md | 4 | make | `make seed` | Makefile .PHONY | ok |
| docs/examples.md | 4 | make | `make seed` | Makefile .PHONY | ok |
| docs/examples.md | 4 | path | `data/seed.json` | file system | ok |
| docs/examples.md | 14 | link | `api.md#search` | file system | ok |
| docs/examples.md | 38 | number | `312 kWh` | data/seed.json | found |
| docs/examples.md | 56 | link | `trade-offs-and-next-steps.md#known-limitations` | file system | ok |
| docs/examples.md | 67 | number | `312 kWh` | data/seed.json | found |
| docs/operations.md | 11 | make | `make help` | Makefile .PHONY | ok |
| docs/operations.md | 12 | make | `make build` | Makefile .PHONY | ok |
| docs/operations.md | 13 | make | `make env` | Makefile .PHONY | ok |
| docs/operations.md | 14 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 14 | make | `make env` | Makefile .PHONY | ok |
| docs/operations.md | 15 | make | `make down` | Makefile .PHONY | ok |
| docs/operations.md | 16 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 17 | make | `make seed` | Makefile .PHONY | ok |
| docs/operations.md | 17 | path | `data/seed.json` | file system | ok |
| docs/operations.md | 17 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 17 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 17 | status | `409` | app/ grep; live run | ok |
| docs/operations.md | 18 | make | `make logs` | Makefile .PHONY | ok |
| docs/operations.md | 19 | make | `make ps` | Makefile .PHONY | ok |
| docs/operations.md | 20 | make | `make shell` | Makefile .PHONY | ok |
| docs/operations.md | 21 | make | `make lint` | Makefile .PHONY | ok |
| docs/operations.md | 22 | make | `make format` | Makefile .PHONY | ok |
| docs/operations.md | 23 | make | `make typecheck` | Makefile .PHONY | ok |
| docs/operations.md | 24 | make | `make test-unit` | Makefile .PHONY | ok |
| docs/operations.md | 25 | make | `make test-component` | Makefile .PHONY | ok |
| docs/operations.md | 26 | make | `make test-integration` | Makefile .PHONY | ok |
| docs/operations.md | 26 | number | `1 GB` | app/config.py | found |
| docs/operations.md | 27 | make | `make check` | Makefile .PHONY | ok |
| docs/operations.md | 28 | make | `make lock` | Makefile .PHONY | ok |
| docs/operations.md | 28 | path | `uv.lock` | file system | ok |
| docs/operations.md | 28 | path | `pyproject.toml` | file system | ok |
| docs/operations.md | 29 | make | `make eval` | Makefile .PHONY | ok |
| docs/operations.md | 29 | make | `make eval-report` | Makefile .PHONY | ok |
| docs/operations.md | 29 | link | `evaluation.md` | file system | ok |
| docs/operations.md | 31 | make | `make test-integration` | Makefile .PHONY | ok |
| docs/operations.md | 35 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 36 | number | `46 MB` | meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md | found |
| docs/operations.md | 41 | make | `make build` | Makefile .PHONY | ok |
| docs/operations.md | 50 | endpoint | `/docs` | FastAPI default | ok |
| docs/operations.md | 54 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 56 | make | `make ps` | Makefile .PHONY | ok |
| docs/operations.md | 57 | make | `make logs` | Makefile .PHONY | ok |
| docs/operations.md | 58 | make | `make down` | Makefile .PHONY | ok |
| docs/operations.md | 59 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 61 | make | `make env` | Makefile .PHONY | ok |
| docs/operations.md | 61 | make | `make env` | Makefile .PHONY | ok |
| docs/operations.md | 62 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 62 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 63 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 64 | number | `4.5 GB` | meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md | found |
| docs/operations.md | 64 | number | `7 GB` | Dockerfile | found |
| docs/operations.md | 65 | number | `6 GB` | app/config.py | found |
| docs/operations.md | 78 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 78 | status | `200` | app/ grep; live run | ok |
| docs/operations.md | 79 | status | `503` | app/ grep; live run | ok |
| docs/operations.md | 82 | constant | `DEPLOYED` | app/ or Makefile | ok |
| docs/operations.md | 83 | endpoint | `/_plugins/_ml/profile/models/` | app/ (OpenSearch call) | check |
| docs/operations.md | 84 | variable | `SUMMARY_MODEL` | .env.example, app/config.py | ok |
| docs/operations.md | 87 | make | `make down` | Makefile .PHONY | ok |
| docs/operations.md | 87 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 89 | constant | `DEPLOYED` | app/ or Makefile | ok |
| docs/operations.md | 89 | number | `8 s` | Dockerfile | found |
| docs/operations.md | 91 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 92 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 95 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 95 | status | `503` | app/ grep; live run | ok |
| docs/operations.md | 96 | number | `40 s` | app/logging/redaction.py | found |
| docs/operations.md | 98 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 99 | variable+default | `HEALTH_CHECK_TIMEOUT_SECONDS (5)` | .env.example, app/config.py | ok |
| docs/operations.md | 100 | number | `30 s` | docker-compose.yml | found |
| docs/operations.md | 101 | variable | `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 103 | variable | `HEALTH_CHECK_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 108 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 108 | make | `make ps` | Makefile .PHONY | ok |
| docs/operations.md | 108 | number | `5 s` | app/config.py | found |
| docs/operations.md | 110 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 110 | log/detail | `Request handled` | app/ grep | ok |
| docs/operations.md | 110 | status | `200` | app/ grep; live run | ok |
| docs/operations.md | 111 | make | `make logs` | Makefile .PHONY | ok |
| docs/operations.md | 111 | constant | `DEBUG` | app/ or Makefile | ok |
| docs/operations.md | 113 | number | `45 minutes` | docker-compose.yml | found |
| docs/operations.md | 114 | number | `37 minutes` | meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md | found |
| docs/operations.md | 116 | variable | `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 117 | variable | `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 118 | variable | `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 120 | number | `8 minutes` | Dockerfile | found |
| docs/operations.md | 121 | variable | `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 123 | path | `docker-compose.yml` | file system | ok |
| docs/operations.md | 131 | variable | `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 135 | variable+default | `OPENSEARCH_REQUEST_TIMEOUT_SECONDS (15)` | .env.example, app/config.py | ok |
| docs/operations.md | 156 | variable | `EMBEDDING_MODEL_NAME` | .env.example, app/config.py | ok |
| docs/operations.md | 158 | make | `make logs` | Makefile .PHONY | ok |
| docs/operations.md | 158 | number | `40 s` | app/logging/redaction.py | found |
| docs/operations.md | 158 | number | `90 MB` | app/config.py | found |
| docs/operations.md | 159 | variable | `EMBEDDING_MODEL_CONTENT_HASH` | .env.example, app/config.py | ok |
| docs/operations.md | 162 | variable | `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 163 | word | `DEPLOY_FAILED` | meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md | ok |
| docs/operations.md | 173 | constant | `DEPLOYED` | app/ or Makefile | ok |
| docs/operations.md | 180 | number | `150 words` | app/config.py | found |
| docs/operations.md | 186 | path | `app/bootstrap/resources/pipelines/` | file system | ok |
| docs/operations.md | 197 | path | `app/bootstrap/resources/mappings/` | file system | ok |
| docs/operations.md | 206 | link | `../meta/research/2026-12-01-search-api-architecture.md#21-clients` | file system | ok |
| docs/operations.md | 216 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 218 | variable | `SUMMARY_MODEL` | .env.example, app/config.py | ok |
| docs/operations.md | 219 | number | `986 MB` | meta/notes/2026-12-06-0009-first-make-up-checks.md | found |
| docs/operations.md | 220 | number | `90 s` | app/config.py | found |
| docs/operations.md | 221 | number | `10 s` | app/config.py | found |
| docs/operations.md | 226 | variable | `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| docs/operations.md | 228 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 228 | variable | `SUMMARY_MODEL` | .env.example, app/config.py | ok |
| docs/operations.md | 229 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 232 | status | `503` | app/ grep; live run | ok |
| docs/operations.md | 233 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 236 | number | `2 s` | app/config.py | found |
| docs/operations.md | 241 | variable | `EMBEDDING_MODEL_NAME` | .env.example, app/config.py | ok |
| docs/operations.md | 242 | variable | `EMBEDDING_MODEL_VERSION` | .env.example, app/config.py | ok |
| docs/operations.md | 242 | variable | `EMBEDDING_MODEL_CONTENT_HASH` | .env.example, app/config.py | ok |
| docs/operations.md | 243 | make | `make clean` | Makefile .PHONY | ok |
| docs/operations.md | 243 | path | `config.json` | file system | MISSING |
| docs/operations.md | 246 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 248 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 249 | make | `make up` | Makefile .PHONY | ok |
| docs/operations.md | 250 | make | `make ps` | Makefile .PHONY | ok |
| docs/operations.md | 251 | make | `make logs` | Makefile .PHONY | ok |
| docs/operations.md | 251 | log/detail | `Startup check passed` | app/ grep | ok |
| docs/operations.md | 256 | link | `configuration.md#logging` | file system | ok |
| docs/operations.md | 259 | log/detail | `Request handled` | app/ grep | ok |
| docs/operations.md | 260 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 260 | status | `200` | app/ grep; live run | ok |
| docs/operations.md | 261 | constant | `DEBUG` | app/ or Makefile | ok |
| docs/operations.md | 262 | constant | `ERROR` | app/ or Makefile | ok |
| docs/operations.md | 273 | log/detail | `Document not saved` | app/ grep | ok |
| docs/operations.md | 273 | constant | `ERROR` | app/ or Makefile | ok |
| docs/operations.md | 275 | log/detail | `Document save outcome unknown; it may be stored` | app/ grep | ok |
| docs/operations.md | 276 | log/detail | `Client search` | app/ grep | ok |
| docs/operations.md | 276 | variable | `LOG_LEVEL` | .env.example, app/config.py | ok |
| docs/operations.md | 276 | constant | `DEBUG` | app/ or Makefile | ok |
| docs/operations.md | 277 | log/detail | `Document search` | app/ grep | ok |
| docs/operations.md | 280 | log/detail | `Dependency down` | app/ grep | ok |
| docs/operations.md | 280 | constant | `WARNING` | app/ or Makefile | ok |
| docs/operations.md | 281 | log/detail | `Unhandled error` | app/ grep | ok |
| docs/operations.md | 285 | log/detail | `Dependency error` | app/ grep | ok |
| docs/operations.md | 285 | constant | `ERROR` | app/ or Makefile | ok |
| docs/operations.md | 290 | variable | `LOG_REDACT_FIELDS` | .env.example, app/config.py | ok |
| docs/operations.md | 298 | status | `413` | app/ grep; live run | ok |
| docs/operations.md | 299 | log/detail | `Content Too Large` | app/ grep | ok |
| docs/operations.md | 301 | status | `413` | app/ grep; live run | ok |
| docs/operations.md | 304 | status | `400` | app/ grep; live run | ok |
| docs/operations.md | 304 | status | `415` | app/ grep; live run | ok |
| docs/operations.md | 304 | status | `422` | app/ grep; live run | ok |
| docs/operations.md | 305 | status | `415` | app/ grep; live run | ok |
| docs/operations.md | 305 | status | `400` | app/ grep; live run | ok |
| docs/operations.md | 305 | status | `415` | app/ grep; live run | ok |
| docs/operations.md | 309 | status | `422` | app/ grep; live run | ok |
| docs/operations.md | 312 | endpoint | `/docs` | FastAPI default | ok |
| docs/operations.md | 314 | status | `422` | app/ grep; live run | ok |
| docs/operations.md | 315 | status | `400` | app/ grep; live run | ok |
| docs/operations.md | 315 | status | `413` | app/ grep; live run | ok |
| docs/operations.md | 315 | status | `415` | app/ grep; live run | ok |
| docs/operations.md | 316 | status | `401` | app/ grep; live run | ok |
| docs/operations.md | 317 | endpoint | `/clients` | app/api/routes | ok |
| docs/operations.md | 317 | status | `409` | app/ grep; live run | ok |
| docs/operations.md | 317 | status | `503` | app/ grep; live run | ok |
| docs/operations.md | 318 | endpoint | `/clients/{client_id}/documents` | app/api/routes | MISSING |
| docs/operations.md | 318 | status | `404` | app/ grep; live run | ok |
| docs/operations.md | 318 | status | `502` | app/ grep; live run | ok |
| docs/operations.md | 318 | status | `503` | app/ grep; live run | ok |
| docs/operations.md | 318 | status | `504` | app/ grep; live run | ok |
| docs/operations.md | 319 | endpoint | `/health` | app/api/routes | ok |
| docs/operations.md | 319 | endpoint | `/search` | app/api/routes | ok |
| docs/operations.md | 319 | status | `503` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 7 | link | `../QUICKSTART.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 8 | link | `../meta/research/2026-12-01-search-api-architecture.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 9 | link | `../meta/decisions/` | file system | ok |
| docs/trade-offs-and-next-steps.md | 23 | number | `14 hours` | data/seed.json | found |
| docs/trade-offs-and-next-steps.md | 26 | status | `400` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 26 | status | `415` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 27 | status | `422` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 28 | link | `../meta/decisions/ADR-0001-python-fastapi-stack.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 44 | link | `../meta/decisions/ADR-0007-opensearch-single-store.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 45 | link | `../meta/decisions/ADR-0002-postgres-pgvector-storage.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 65 | link | `../meta/decisions/ADR-0003-hybrid-search-strategy.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 71 | number | `384 dimensions` | app/bootstrap/resources/mappings/documents.v2.json | found |
| docs/trade-offs-and-next-steps.md | 72 | number | `150 tokens` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 81 | link | `../meta/decisions/ADR-0004-local-embedding-model.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 83 | link | `../meta/notes/2026-12-06-0022-brief-address-proof-example.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 87 | link | `../meta/notes/2026-12-08-0045-embedding-model-probe.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 89 | link | `../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 94 | endpoint | `/search` | app/api/routes | ok |
| docs/trade-offs-and-next-steps.md | 102 | link | `../meta/decisions/ADR-0005-unified-search-response.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 115 | number | `6.0 s` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/trade-offs-and-next-steps.md | 116 | number | `50 s` | meta/notes/2026-12-06-0022-brief-address-proof-example.md | found |
| docs/trade-offs-and-next-steps.md | 117 | link | `../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 118 | link | `../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 119 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 124 | status | `502` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 124 | status | `503` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 124 | status | `504` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 132 | number | `6 GB` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 134 | make | `make clean` | Makefile .PHONY | ok |
| docs/trade-offs-and-next-steps.md | 135 | link | `../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 136 | link | `operations.md#startup-check` | file system | ok |
| docs/trade-offs-and-next-steps.md | 141 | endpoint | `/docs` | FastAPI default | ok |
| docs/trade-offs-and-next-steps.md | 141 | endpoint | `/openapi.json` | FastAPI default | ok |
| docs/trade-offs-and-next-steps.md | 141 | endpoint | `/health` | app/api/routes | ok |
| docs/trade-offs-and-next-steps.md | 143 | variable | `API_KEYS` | .env.example, app/config.py | ok |
| docs/trade-offs-and-next-steps.md | 149 | link | `../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 150 | link | `configuration.md#authentication` | file system | ok |
| docs/trade-offs-and-next-steps.md | 156 | variable | `SEARCH_DOCUMENT_MIN_SIMILARITY` | .env.example, app/config.py | ok |
| docs/trade-offs-and-next-steps.md | 166 | link | `../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check` | file system | ok |
| docs/trade-offs-and-next-steps.md | 167 | link | `../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 186 | number | `2 s` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 187 | link | `../meta/notes/2026-12-08-0045-uses-expansion-probe.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 188 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 189 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 190 | link | `evaluation.md#the-similarity-threshold` | file system | ok |
| docs/trade-offs-and-next-steps.md | 191 | link | `configuration.md#the-uses-line` | file system | ok |
| docs/trade-offs-and-next-steps.md | 197 | status | `409` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 204 | status | `409` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 205 | link | `operations.md#logs` | file system | ok |
| docs/trade-offs-and-next-steps.md | 208 | link | `../meta/decisions/ADR-0007-opensearch-single-store.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 216 | endpoint | `/health` | app/api/routes | ok |
| docs/trade-offs-and-next-steps.md | 216 | make | `make eval` | Makefile .PHONY | ok |
| docs/trade-offs-and-next-steps.md | 223 | status | `201` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 226 | link | `../meta/decisions/ADR-0005-unified-search-response.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 227 | link | `api.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 231 | number | `25 documents` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 231 | number | `22 queries` | data/seed.json | found |
| docs/trade-offs-and-next-steps.md | 237 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 238 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 239 | link | `../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 240 | link | `../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 241 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 242 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 243 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 244 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 245 | link | `../meta/notes/2026-12-08-0045-uses-expansion-probe.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 245 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 245 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 246 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 246 | number | `4.0 s` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/trade-offs-and-next-steps.md | 246 | number | `6.0 s` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/trade-offs-and-next-steps.md | 247 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 247 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 247 | number | `24.5–25.2 ms` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/trade-offs-and-next-steps.md | 247 | number | `48.5–53.8 ms` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/trade-offs-and-next-steps.md | 248 | link | `../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 248 | link | `../meta/notes/2026-12-08-0047-evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 248 | number | `25 documents` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 248 | number | `3,197–3,249 MiB` | meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md | found |
| docs/trade-offs-and-next-steps.md | 248 | number | `1,670 MiB` | meta/notes/2026-12-08-0047-evaluation.md | found |
| docs/trade-offs-and-next-steps.md | 263 | link | `evaluation.md` | file system | ok |
| docs/trade-offs-and-next-steps.md | 278 | link | `evaluation.md#the-similarity-threshold` | file system | ok |
| docs/trade-offs-and-next-steps.md | 281 | status | `502` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 282 | link | `configuration.md#document-limits` | file system | ok |
| docs/trade-offs-and-next-steps.md | 284 | number | `100 chunks` | scripts/evaluation/report.py | found |
| docs/trade-offs-and-next-steps.md | 287 | status | `503` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 290 | status | `409` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 292 | link | `operations.md#logs` | file system | ok |
| docs/trade-offs-and-next-steps.md | 299 | number | `2 GiB` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 300 | status | `503` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 302 | status | `503` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 304 | endpoint | `/health` | app/api/routes | ok |
| docs/trade-offs-and-next-steps.md | 305 | number | `40 s` | app/logging/redaction.py | found |
| docs/trade-offs-and-next-steps.md | 305 | status | `503` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 306 | number | `17 s` | meta/notes/2026-12-06-0022-brief-address-proof-example.md | found |
| docs/trade-offs-and-next-steps.md | 307 | make | `make down` | Makefile .PHONY | ok |
| docs/trade-offs-and-next-steps.md | 307 | make | `make up` | Makefile .PHONY | ok |
| docs/trade-offs-and-next-steps.md | 308 | link | `operations.md#health` | file system | ok |
| docs/trade-offs-and-next-steps.md | 309 | number | `10 s` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 312 | make | `make up` | Makefile .PHONY | ok |
| docs/trade-offs-and-next-steps.md | 312 | number | `2 s` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 315 | link | `operations.md#startup-check` | file system | ok |
| docs/trade-offs-and-next-steps.md | 333 | make | `make test-eval` | Makefile .PHONY | MISSING |
| docs/trade-offs-and-next-steps.md | 333 | number | `25 documents` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 334 | number | `1 s` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 334 | number | `25 ms` | app/config.py | found |
| docs/trade-offs-and-next-steps.md | 344 | endpoint | `/clients/{id}` | app/api/routes | MISSING |
| docs/trade-offs-and-next-steps.md | 344 | status | `201` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 346 | constant | `DEBUG` | app/ or Makefile | ok |
| docs/trade-offs-and-next-steps.md | 353 | status | `201` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 355 | status | `502` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 368 | make | `make certs` | Makefile .PHONY | MISSING |
| docs/trade-offs-and-next-steps.md | 368 | make | `make test-deploy-smoke` | Makefile .PHONY | MISSING |
| docs/trade-offs-and-next-steps.md | 379 | make | `make clean` | Makefile .PHONY | ok |
| docs/trade-offs-and-next-steps.md | 381 | status | `409` | app/ grep; live run | ok |
| docs/trade-offs-and-next-steps.md | 382 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 24 | word | `REST` | meta/validations/2026-12-08-0058-design-and-adr-tidy.md | ok |
| meta/research/2026-12-08-system-explainer.md | 25 | endpoint | `/clients` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 62 | status | `502` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 62 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 62 | status | `504` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 67 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 67 | number | `25 documents` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 68 | number | `22 queries` | data/seed.json | found |
| meta/research/2026-12-08-system-explainer.md | 120 | path | `docker-compose.yml:75-77` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 123 | number | `1 GB` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 125 | make | `make clean` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 129 | path | `docker-compose.test.yml:14-20` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 130 | path | `docker-compose.eval.yml:23-29` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 134 | path | `docker-compose.yml:21-22` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 136 | path | `docker-compose.yml:58-69` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 141 | constant | `WARNING` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 142 | path | `docker-compose.yml:43` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 142 | word | `DISABLE_SECURITY_PLUGIN` | docker-compose.yml | ok |
| meta/research/2026-12-08-system-explainer.md | 150 | path | `docker-compose.yml:51-56` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 151 | path | `docker-compose.yml:64-69` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 152 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 153 | path | `docker-compose.yml:31-36` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 153 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 157 | path | `docker-compose.yml:26-30` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 158 | path | `docker-compose.yml:36` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 161 | number | `37 minutes` | meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md | found |
| meta/research/2026-12-08-system-explainer.md | 163 | variable | `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 163 | number | `120 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 164 | number | `300 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 165 | variable | `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 167 | number | `900 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 168 | variable | `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 170 | number | `8 minutes` | Dockerfile | found |
| meta/research/2026-12-08-system-explainer.md | 224 | path | `app/asgi.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 225 | path | `app/asgi.py:6-11` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 232 | path | `app/main.py:49-80` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 234 | path | `app/main.py:34-46` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 236 | endpoint | `/docs` | FastAPI default | ok |
| meta/research/2026-12-08-system-explainer.md | 237 | path | `app/main.py:26-31` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 238 | path | `app/main.py:71` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 238 | constant | `ERROR_HANDLERS` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 240 | path | `app/main.py:75` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 242 | path | `app/main.py:76-79` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 242 | constant | `BUSINESS_ROUTERS` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 244 | constant | `BUSINESS_ROUTERS` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 245 | path | `app/main.py:21-25` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 247 | variable | `DOCUMENT_CONTENT_MAX_CHARS` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 248 | path | `app/api/routes/documents.py:15-45` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 251 | word | `CAUTION` | - | manual |
| meta/research/2026-12-08-system-explainer.md | 252 | constant | `BUSINESS_ROUTERS` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 253 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 356 | path | `app/services/errors.py:5-43` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 357 | constant | `ERROR_HANDLERS` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 358 | path | `app/api/errors.py:117-127` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 362 | log/detail | `Client not found` | app/ grep | ok |
| meta/research/2026-12-08-system-explainer.md | 369 | log/detail | `An unexpected error occurred` | app/ grep | ok |
| meta/research/2026-12-08-system-explainer.md | 375 | path | `app/api/errors.py:45-50` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 377 | log/detail | `Content Too Large` | app/ grep | ok |
| meta/research/2026-12-08-system-explainer.md | 378 | path | `app/api/errors.py:24` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 380 | log/detail | `Dependency error` | app/ grep | ok |
| meta/research/2026-12-08-system-explainer.md | 380 | constant | `ERROR` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 381 | path | `app/api/errors.py:97-112` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 383 | number | `100 characters` | scripts/evaluation/report.py | found |
| meta/research/2026-12-08-system-explainer.md | 384 | path | `app/api/errors.py:90-93` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 385 | path | `app/api/errors.py:94` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 390 | path | `app/api/errors.py:130-154` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 544 | path | `app/bootstrap/steps/embedding_model.py:17-67` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 545 | path | `huggingface/sentence-transformers/all-MiniLM-L6-v2` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 546 | path | `app/config.py:118-122` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 551 | path | `app/bootstrap/steps/embedding_model.py:21-35` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 556 | path | `app/bootstrap/steps/embedding_model.py:37-47` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 557 | constant | `TORCH_SCRIPT` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 558 | path | `app/bootstrap/steps/embedding_model.py:53-55` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 560 | path | `app/bootstrap/steps/embedding_model.py:82-92` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 562 | variable | `EMBEDDING_MODEL_CONTENT_HASH` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 565 | path | `app/bootstrap/steps/embedding_model.py:65` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 567 | path | `app/bootstrap/steps/embedding_model.py:66` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 571 | path | `app/bootstrap/steps/embedding_model.py:12-13` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 575 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 576 | constant | `REGISTERED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 576 | constant | `UNDEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 576 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 577 | constant | `REGISTERING` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 577 | constant | `DEPLOYING` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 578 | word | `DEPLOY_FAILED` | meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md | ok |
| meta/research/2026-12-08-system-explainer.md | 580 | path | `app/bootstrap/steps/embedding_model.py:172-184` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 581 | constant | `COMPLETED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 582 | constant | `DEPLOYING` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 582 | constant | `COMPLETED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 583 | constant | `DEPLOYING` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 584 | constant | `CREATED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 584 | constant | `RUNNING` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 584 | constant | `COMPLETED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 585 | path | `app/bootstrap/steps/embedding_model.py:129-148` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 589 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 589 | number | `8 s` | Dockerfile | found |
| meta/research/2026-12-08-system-explainer.md | 591 | endpoint | `/_plugins/_ml/profile/models/` | app/ (OpenSearch call) | check |
| meta/research/2026-12-08-system-explainer.md | 592 | path | `app/bootstrap/opensearch.py:12-21` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 594 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 594 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 597 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 598 | path | `app/bootstrap/steps/embedding_model.py:111-126` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 599 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 600 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 601 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 602 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 605 | variable | `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 605 | number | `300 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1033 | path | `app/repositories/documents.py:25-37` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1039 | path | `app/repositories/documents.py:29-37` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1040 | path | `app/repositories/opensearch.py:14-22` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1044 | constant | `ERROR` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1050 | log/detail | `Document not saved` | app/ grep | ok |
| meta/research/2026-12-08-system-explainer.md | 1050 | path | `app/services/documents.py:61-63` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1050 | constant | `ERROR` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1052 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1055 | status | `400` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1056 | status | `500` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1057 | status | `429` | app/ grep; live run | manual |
| meta/research/2026-12-08-system-explainer.md | 1059 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1061 | word | `CAUTION` | - | manual |
| meta/research/2026-12-08-system-explainer.md | 1061 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1266 | path | `tests/integration/test_radial_search.py:56-74` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1268 | path | `tests/integration/test_radial_search.py:41-43` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1433 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1435 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1439 | path | `docker-compose.eval.yml` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1441 | path | `docker-compose.eval.yml:10-16` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1441 | variable+default | `DOCUMENT_USES_EXPANSION (docker-compose.eval.yml:10-16)` | .env.example, app/config.py | CHECK default docker-compose.eval.yml:10-16 vs true |
| meta/research/2026-12-08-system-explainer.md | 1442 | path | `scripts/evaluation/memory.sh` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1444 | path | `scripts/evaluation/memory.sh:1-12` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1449 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| meta/research/2026-12-08-system-explainer.md | 1449 | variable | `DOCUMENT_USES_EXPANSION` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 1450 | path | `meta/evaluation/local` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1450 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| meta/research/2026-12-08-system-explainer.md | 1452 | path | `meta/evaluation/0047` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1452 | path | `meta/evaluation/0050` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1453 | path | `meta/evaluation/0050` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1455 | word | `CAUTION` | - | manual |
| meta/research/2026-12-08-system-explainer.md | 1455 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| meta/research/2026-12-08-system-explainer.md | 1456 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1458 | path | `run.py` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1458 | path | `scripts/evaluation/run.py:83-181` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1460 | number | `15 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1463 | path | `scripts/evaluation/run.py:28-56` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1468 | path | `scripts/evaluation/run.py:59-80` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1470 | endpoint | `/search` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1472 | endpoint | `/search` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1475 | path | `run.json` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1477 | path | `report.py` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1479 | make | `make eval-report` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1479 | path | `report.py` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1479 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| meta/research/2026-12-08-system-explainer.md | 1480 | path | `*/run.json` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1482 | make | `make eval-report` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1482 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| meta/research/2026-12-08-system-explainer.md | 1485 | path | `scripts/evaluation/report.py:51-64` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1486 | path | `queries.json` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1487 | path | `scripts/evaluation/report.py:43-48` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1490 | path | `scripts/evaluation/report.py:67-76` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1492 | path | `scripts/evaluation/report.py:79-87` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1495 | path | `scripts/evaluation/report.py:101-113` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1499 | number | `0022 documents` | scripts/evaluation/report.py | found |
| meta/research/2026-12-08-system-explainer.md | 1500 | path | `scripts/evaluation/report.py:191-203` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1504 | endpoint | `/search` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1505 | path | `scripts/evaluation/report.py:217-304` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1549 | path | `app/bootstrap/steps/cluster.py:15-28` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1549 | number | `120 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1550 | path | `app/bootstrap/runner.py:61-66` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1551 | make | `make up` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1551 | path | `app/bootstrap/runner.py:77-89` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1552 | path | `app/bootstrap/steps/cluster.py:53-57` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1553 | path | `app/bootstrap/steps/embedding_model.py:37-64` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1554 | path | `app/bootstrap/steps/embedding_model.py:129-148` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1555 | path | `app/bootstrap/steps/embedding_model.py:111-126` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1556 | make | `make clean` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1556 | path | `app/bootstrap/steps/pipelines.py:31-45` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1556 | path | `app/bootstrap/steps/indices.py:42-50` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1557 | path | `app/bootstrap/steps/summary_model.py:38-47` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1558 | path | `app/bootstrap/steps/summary_model.py:50-93` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1559 | path | `app/asgi.py:6` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1559 | path | `app/config.py:110-176` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1563 | number | `15 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1564 | path | `app/bootstrap/opensearch.py:30-37` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1564 | variable+default | `OPENSEARCH_REQUEST_TIMEOUT_SECONDS (app/bootstrap/opensearch.py:30-37)` | .env.example, app/config.py | CHECK default app/bootstrap/opensearch.py:30-37 vs 15 |
| meta/research/2026-12-08-system-explainer.md | 1568 | endpoint | `/clients` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1568 | constant | `ERROR` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1568 | status | `409` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1569 | endpoint | `/clients` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1569 | constant | `ERROR` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1570 | status | `404` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1571 | constant | `ERROR` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1572 | endpoint | `/search` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1573 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1573 | number | `5 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1575 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1576 | path | `app/repositories/opensearch.py:32-52` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1577 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1578 | path | `app/repositories/opensearch.py:25-29` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1578 | path | `app/repositories/clients.py:44-56` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1584 | make | `make down` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1584 | make | `make up` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1586 | make | `make up` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1587 | status | `200` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1589 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1589 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1590 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1590 | number | `40 s` | app/logging/redaction.py | found |
| meta/research/2026-12-08-system-explainer.md | 1614 | status | `500` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1616 | log/detail | `Unhandled error` | app/ grep | ok |
| meta/research/2026-12-08-system-explainer.md | 1616 | path | `app/api/middleware.py:61-66` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1617 | status | `405` | app/ grep; live run | manual |
| meta/research/2026-12-08-system-explainer.md | 1617 | status | `404` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1618 | path | `app/api/errors.py:60-61` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1619 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1620 | path | `app/services/health.py:38-56` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1620 | variable+default | `HEALTH_CHECK_TIMEOUT_SECONDS (5)` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 1620 | number | `5 s` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1622 | path | `app/services/health.py:16-24` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1622 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1623 | constant | `DEPLOYED` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1625 | path | `app/services/health.py:27-32` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1628 | path | `app/api/routes/health.py:29-40` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1631 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1631 | status | `502` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1631 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1631 | status | `504` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1658 | path | `tests/fakes.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1661 | path | `tests/fakes.py:69-106` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1664 | path | `tests/fakes.py:316-339` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1666 | endpoint | `/health` | app/api/routes | ok |
| meta/research/2026-12-08-system-explainer.md | 1666 | path | `tests/fakes.py:109-293` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1668 | path | `tests/conftest.py:36-62` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1669 | word | `HANG` | tests/fakes.py | ok |
| meta/research/2026-12-08-system-explainer.md | 1670 | path | `tests/fakes.py:18-46` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1672 | path | `tests/fakes.py:367-381` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1674 | path | `tests/repository_scenarios.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1676 | path | `tests/unit/test_fake_repositories.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1677 | path | `tests/integration/test_repositories.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1734 | make | `make help` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1735 | make | `make build` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1736 | make | `make env` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1737 | make | `make up` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1738 | make | `make down` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1739 | make | `make clean` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1740 | make | `make seed` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1740 | path | `data/seed.json` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1741 | make | `make logs` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1741 | make | `make ps` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1742 | make | `make shell` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1743 | make | `make lint` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1743 | make | `make format` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1743 | make | `make typecheck` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1744 | make | `make test-unit` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1744 | make | `make test-component` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1745 | make | `make test-integration` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1746 | make | `make check` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1747 | make | `make lock` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1747 | path | `uv.lock` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1748 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1748 | make | `make eval-report` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1748 | path | `meta/evaluation/local` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1748 | variable | `EVAL_RESULTS` | Makefile ?= | ok |
| meta/research/2026-12-08-system-explainer.md | 1750 | make | `make up` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1754 | make | `make seed` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1754 | path | `scripts/seed.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1755 | path | `docker-compose.seed.yml` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1756 | word | `SEED_API_URL` | docker-compose.seed.yml | ok |
| meta/research/2026-12-08-system-explainer.md | 1757 | path | `docker-compose.seed.yml:1-8` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1758 | variable | `API_KEYS` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 1760 | status | `409` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1761 | make | `make clean` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1766 | path | `app/config.py:110-145` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1768 | path | `docker-compose.yml:18-20` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1775 | make | `make env` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1775 | word | `CAUTION` | - | manual |
| meta/research/2026-12-08-system-explainer.md | 1776 | path | `app/config.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1848 | constant | `ASGI` | app/ or Makefile | ok |
| meta/research/2026-12-08-system-explainer.md | 1853 | number | `150 tokens` | app/config.py | found |
| meta/research/2026-12-08-system-explainer.md | 1857 | path | `app/services/errors.py` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1884 | variable | `SEARCH_DOCUMENT_MIN_SIMILARITY` | .env.example, app/config.py | ok |
| meta/research/2026-12-08-system-explainer.md | 1898 | make | `make certs` | Makefile .PHONY | planned (design) |
| meta/research/2026-12-08-system-explainer.md | 1899 | make | `make deploy-env` | Makefile .PHONY | planned (design) |
| meta/research/2026-12-08-system-explainer.md | 1899 | make | `make test-deploy-smoke` | Makefile .PHONY | planned (design) |
| meta/research/2026-12-08-system-explainer.md | 1899 | make | `make test-eval` | Makefile .PHONY | planned (design) |
| meta/research/2026-12-08-system-explainer.md | 1900 | make | `make seed` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1900 | make | `make test` | Makefile .PHONY | planned (design) |
| meta/research/2026-12-08-system-explainer.md | 1901 | make | `make seed` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1904 | word | `OPENSEARCH_USERNAME` | meta/validations/2026-12-08-0058-design-and-adr-tidy.md | ok |
| meta/research/2026-12-08-system-explainer.md | 1904 | word | `OPENSEARCH_PASSWORD` | meta/validations/2026-12-08-0058-design-and-adr-tidy.md | ok |
| meta/research/2026-12-08-system-explainer.md | 1904 | word | `OPENSEARCH_CA_CERT` | meta/validations/2026-12-08-0058-design-and-adr-tidy.md | ok |
| meta/research/2026-12-08-system-explainer.md | 1906 | path | `app/config.py:110-145` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1907 | path | `app/bootstrap/opensearch.py:30-37` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1912 | path | `app/services/search.py:13-16` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1912 | path | `app/repositories/clients.py:60` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1913 | path | `app/repositories/documents.py:41-43` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1915 | path | `resources/` | file system | MISSING |
| meta/research/2026-12-08-system-explainer.md | 1917 | path | `docker-compose.eval.yml` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1917 | path | `scripts/evaluation/` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1920 | path | `tests/evaluation/` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1923 | make | `make test-eval` | Makefile .PHONY | planned (design) |
| meta/research/2026-12-08-system-explainer.md | 1924 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1925 | path | `scripts/evaluation/` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1925 | path | `data/evaluation/` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1927 | make | `make eval` | Makefile .PHONY | ok |
| meta/research/2026-12-08-system-explainer.md | 1932 | path | `tests/integration/test_radial_search.py:13` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1937 | path | `app/schemas/clients.py:62-64` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1942 | path | `app/api/dependencies.py:38-39` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1943 | path | `app/api/dependencies.py:42-43` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1947 | path | `app/bootstrap/pipelines.py:38-45` | file system | ok |
| meta/research/2026-12-08-system-explainer.md | 1950 | status | `500` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1950 | status | `503` | app/ grep; live run | ok |
| meta/research/2026-12-08-system-explainer.md | 1952 | path | `app/repositories/documents.py:29-37` | file system | ok |
