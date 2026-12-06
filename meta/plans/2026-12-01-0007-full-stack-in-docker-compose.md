---
date: "2026-12-01T23:30:00+00:00"
type: plan
skill: create-plan
ticket: "0007"
status: complete
---

# 0007: Full Stack in Docker Compose Implementation Plan

## Overview

Add the `opensearch`, `ollama` and `api` services to `docker-compose.yml`
with two isolated networks, ports bound to `127.0.0.1`, named volumes and
health checks. Put `tools` in a Compose profile. Add `.env.example`,
`make env` and the stack targets `up`, `down`, `clean`, `logs` and `ps`, and
a "Running the stack" section in the README. Everything here is
configuration with no code to test, so each change is proved by commands run
before and after it (CLAUDE.md rule 3), recorded in
`meta/validations/2026-12-01-0007-full-stack-in-docker-compose.md`.

## Current State Analysis

- `docker-compose.yml` has `name: nevis` and one service, `tools` (`dev`
  target, `image: nevis-search-api:dev`, repo mounted at `/app`).
- `Makefile:21` `build` runs `docker compose build` and a separate
  `docker build --target runtime -t nevis-search-api:runtime .`.
- The `runtime` image runs `uvicorn app.main:app` on `0.0.0.0:8000`
  (`Dockerfile:30`) as UID 10001. The app (`app/main.py`) is a bare
  `FastAPI()` and reads no settings yet.
- `.env` is already in `.gitignore` and `.dockerignore`. There is no
  `.env.example`.
- Checked in WSL Ubuntu on 2026-12-01 (Docker 28.3.2, Compose v2.38.2):
  - Digests (`docker buildx imagetools inspect`, both multi-arch indexes):
    - `opensearchproject/opensearch:3.10.1` →
      `sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464`
    - `ollama/ollama:0.40.19` →
      `sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4`
  - The OpenSearch image (Amazon Linux 2023, runs as `opensearch`, UID 1000)
    has `curl`, `bash` and `getent`.
  - The Ollama image (Ubuntu 24.04, runs as root, `OLLAMA_HOST=0.0.0.0:11434`)
    has `ollama`, `bash` and `getent`, but no `curl` or `wget`.
  - Ports 8000, 9200 and 11434 are free in WSL.
  - `vm.max_map_count` is `1048576` (OpenSearch needs at least 262144).

### Key Discoveries:

- **A required `env_file` breaks Compose without `.env`.** With
  `env_file: .env`, `docker compose config` (and so `up`, `ps`, `down`)
  fails with `env file … not found`. `docker compose run tools` still works.
  Decided: `required: false`, so Compose always works; the app enforces
  `API_KEYS` when it starts reading it (a later ticket).
- **`tools` must not start with the stack.** The `dev` image has no
  long-running command, so `up` would start it, it would exit, and
  `up --wait` would fail. Decided: `profiles: [tools]`. Checked in a
  throwaway project:
  - `docker compose run --rm tools …` works without enabling the profile,
    so every quality-gate target is unchanged.
  - Plain `docker compose build` then skips `tools`;
    `docker compose build tools api` builds both.
- **`api` waits for both dependencies.** The startup check (design 1.2,
  step 7) fails at once if Ollama is unreachable, with no retry. Decided:
  `api` waits for `opensearch` **and** `ollama` to be healthy (the ticket
  and design 1.1 said only `opensearch`; updated in the plan commit).
- **`make up` rebuilds `api`.** The `runtime` image bakes the code in, so
  without a rebuild `make up` would serve old code. Decided:
  `up -d --build --wait`. `--wait` returns once every started service is
  running and, where it has a health check, healthy; it fails if one exits.
- **The key comes from the `tools` container** (rule 5), with `-T`:
  `docker compose run` allocates a TTY by default when the terminal has
  one, which would end the captured key with `\r`.
- **`.env` is a make file target with no prerequisites,** so make only runs
  its recipe when `.env` doesn't exist and never overwrites it. The key is
  generated first; `.env` is written only if that succeeds.
- **Disk:** the WSL distro's virtual disk was on C:, which filled up while
  pulling the images (Docker failed with `Input/output error`). With the
  user's approval, `docker system prune` reclaimed 5.9 GB and the distro was
  moved to `F:\WSL\Ubuntu` (`wsl --manage Ubuntu --move`). Both pinned
  images are now pulled.
- **For 0009:** `vm.max_map_count` is already above OpenSearch's minimum,
  so no host change looks needed. 0009 confirms it on a running node.

## Desired End State

```
docker-compose.yml   tools (profile tools), api, opensearch, ollama;
                     networks search, llm; volumes opensearch-data,
                     ollama-models
.env.example         API_KEYS placeholder
Makefile             + env up down clean logs ps; build names tools and api
README.md            + stack targets in the table, "Running the stack"
```

- `docker compose config` validates, with or without `.env`.
- `make env` creates `.env` with a random 64-character hex key, and
  leaves an existing `.env` alone.
- `make up` builds `api`, starts the three services and returns when
  `opensearch` and `ollama` are healthy. `tools` isn't started.
- OpenSearch and Ollama can't reach each other; `api` reaches both.
- Ports 8000, 9200 and 11434 listen on `127.0.0.1` only.
- `make down` keeps the volumes; `make clean` removes them.
- `make check` still passes, with the stack up or down.

## What We're NOT Doing

- No `api` health check: `GET /health` is a later feature ticket, which adds
  it.
- No settings in the app, and no variables in `.env.example` besides
  `API_KEYS`: only what something reads (ticket technical notes). The app
  doesn't read `API_KEYS` yet either; the auth ticket does.
- No model download, ML Commons setup or index creation (the startup check,
  step 1).
- No `test-integration` or `-p nevis-test` project (0008).
- No `vm.max_map_count` change (0009; already high enough).
- No deployment configuration, certificates or OpenSearch security (8.5).
- No memory limits on the containers. Resource problems get flagged, not
  worked around (design 1.5).

## Implementation Approach

Config-only, as in 0006: for each phase the agent runs the checks before the
change (recording the failure) and after it (recording the pass), and writes
each command and its output to the validation file. All commands run in WSL
Ubuntu from `/mnt/f/Nevis - Backend Home Assignment`, through a script file
(`wsl -d Ubuntu -- bash <script>`), because PowerShell mangles nested quotes.

**Plan commit** (on `ticket/0007-full-stack-in-docker-compose`, before any
implementation): this plan, plus these document updates for the decisions
above (rule 7):

- Ticket 0007, Requirements:
  - `api`: "starts after `opensearch` and `ollama` are healthy; reads `.env`
    if present (`required: false`)".
  - `tools`: "is put in a `tools` profile so `make up` doesn't start it;
    `make build` builds `tools` and `api`".
  - `up` is `docker compose up -d --build --wait`.
- Design 1.1 (`meta/research/2026-12-01-search-api-architecture.md`):
  - `ollama` row: image `ollama/ollama:0.40.19` (pinned, 8.1), not "stock
    image".
  - `api` row: "Starts after `opensearch` and `ollama` report healthy".
- Design 6.6:
  - `tools` bullet: "in a `tools` profile, so `make up` doesn't start it".
  - `make up` row: "Build `api` and start the stack, waiting until it's
    healthy".

## Phase 1: Services, Networks, Volumes and `make build`

### Overview

Add the three services, put `tools` in its profile, and build both images
through Compose.

### Changes Required:

#### 1. Compose file

**File**: `docker-compose.yml`

```yaml
name: nevis

services:
  tools:
    profiles: [tools]
    build:
      context: .
      target: dev
    image: nevis-search-api:dev
    volumes:
      - .:/app

  api:
    build:
      context: .
      target: runtime
    image: nevis-search-api:runtime
    env_file:
      - path: .env
        required: false
    ports:
      - 127.0.0.1:8000:8000
    networks:
      - search
      - llm
    depends_on:
      opensearch:
        condition: service_healthy
      ollama:
        condition: service_healthy

  opensearch:
    image: opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464
    environment:
      discovery.type: single-node
      OPENSEARCH_JAVA_OPTS: -Xms2g -Xmx2g
      DISABLE_SECURITY_PLUGIN: "true"
      DISABLE_INSTALL_DEMO_CONFIG: "true"
    volumes:
      - opensearch-data:/usr/share/opensearch/data
    ports:
      - 127.0.0.1:9200:9200
    networks:
      - search
    healthcheck:
      test: ["CMD", "curl", "-fsS", "http://localhost:9200/_cluster/health?wait_for_status=yellow&timeout=5s"]
      interval: 10s
      timeout: 10s
      retries: 30
      start_period: 30s

  ollama:
    image: ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4
    volumes:
      - ollama-models:/root/.ollama
    ports:
      - 127.0.0.1:11434:11434
    networks:
      - llm
    healthcheck:
      test: ["CMD", "ollama", "list"]
      interval: 10s
      timeout: 5s
      retries: 10
      start_period: 10s

networks:
  search:
  llm:

volumes:
  opensearch-data:
  ollama-models:
```

Notes (for the user; the file has no comments, rule 1):

- Each image has both the tag and the digest. Docker uses the digest; the
  tag is there for people.
- **OpenSearch health check:** `wait_for_status=yellow&timeout=5s` makes
  OpenSearch answer `408` while the cluster is red, and `curl -f` fails on
  it, so `healthy` means `yellow` or `green`. A single node is `yellow` as
  soon as an index has replicas.
- **Retries:** failures during `start_period` don't count. That gives
  OpenSearch up to 30 s + 30 × 10 s before it's marked unhealthy.
- **Ollama health check:** `ollama list` asks the local server for its
  models, so it fails until the server answers. The image has no `curl`.
- **`discovery.type: single-node`** forms a one-node cluster and skips the
  production bootstrap checks.
- **Without `DISABLE_INSTALL_DEMO_CONFIG`**, the entrypoint would install the
  demo certificates and require `OPENSEARCH_INITIAL_ADMIN_PASSWORD`.
- **Networks:** user-defined bridges, not `internal`. `tools` names no
  network, so `docker compose run tools` keeps using `nevis_default`, as
  today.
- **Volume mounts:** Compose prefixes the named volumes with the project
  (`nevis_opensearch-data`, `nevis_ollama-models`). The mount paths are each
  image's data directory: `/usr/share/opensearch/data`, and
  `/root/.ollama` (Ollama runs as root).

#### 2. Makefile `build`

**File**: `Makefile`

```make
build:
	docker compose build tools api
```

This replaces both lines: the `api` service now builds the `runtime` target
and tags it `nevis-search-api:runtime`, the same tag as before.

### Commands (before and after)

```bash
docker compose config --services
docker compose --profile tools config --services
docker compose config --images
make build; echo "exit $?"
docker images nevis-search-api --format '{{.Tag}} {{.ID}} {{.CreatedSince}}'
make check; echo "exit $?"
git status --porcelain
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before: `config --services` lists only `tools`.
- [x] After, with no `.env`: `docker compose config` exits 0;
      `config --services` lists `api`, `ollama`, `opensearch` (no `tools`);
      `--profile tools` adds `tools`.
- [x] `config --images` shows both pinned images with their digests.
- [x] `make build` exits 0, its output shows `tools Built` and `api Built`,
      and both `dev` and `runtime` images have just been created.
- [x] `make check` exits 0 (`tools` still runs through its profile).
- [x] `git status --porcelain` shows only `docker-compose.yml` and
      `Makefile`.

#### Manual Verification:

- [ ] The user reviews the change and the recorded output.
- [x] The agent commits after the user's OK.

---

## Phase 2: `.env.example` and `make env`

### Overview

A committed template, and a target that turns it into `.env` with a random
key without ever overwriting it.

### Changes Required:

#### 1. Template

**File**: `.env.example` (new)

```
API_KEYS=replace-with-a-random-key
```

#### 2. Makefile

**File**: `Makefile` (`env` added to `.PHONY`)

```make
env: .env

.env:
	key=$$(docker compose run --rm -T tools python -c 'import secrets; print(secrets.token_hex(32))') && \
		sed "s/^API_KEYS=.*/API_KEYS=$$key/" .env.example > .env
```

Notes:

- `env` is phony and only depends on the file `.env`. When `.env` exists,
  make has nothing to do and prints `Nothing to be done for 'env'`.
- `$$` passes a single `$` to the shell.
- `-T` stops `docker compose run` from allocating a TTY, which would add a
  `\r` to the key.
- If the container fails, `&&` stops before `sed`, so no `.env` is left
  behind.
- A hex key has no characters that are special to `sed`.
- `sed` runs in make's shell, like `printf` in `help`. Only the key needs
  Python, and that runs in the container.

### Commands (before and after)

```bash
make env; echo "exit $?"
grep -Ex 'API_KEYS=[0-9a-f]{64}' .env; echo "match $?"
grep -c . .env
sha256sum .env
make env; echo "exit $?"
sha256sum .env
mv .env /tmp/env1; make env; cmp -s .env /tmp/env1 && echo same || echo different; rm /tmp/env1
git status --porcelain
docker compose config >/dev/null; echo "exit $?"
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before: `make env` exits 2 with `No rule to make target 'env'`.
- [x] After: `make env` exits 0, and `.env` has exactly one line matching
      `API_KEYS=[0-9a-f]{64}`.
- [x] A second `make env` prints `Nothing to be done for 'env'`, and the
      checksum is unchanged.
- [x] A fresh `.env` gets a different key (`different`).
- [x] `git status --porcelain` shows `.env.example` and `Makefile`, but
      not `.env`.
- [x] `docker compose config` still validates with `.env` present.

#### Manual Verification:

- [x] The user runs `make env` twice and looks at `.env`.
- [x] The agent commits after the user's OK.

---

## Phase 3: Stack Targets and the Acceptance Checks

### Overview

Add the lifecycle targets, then prove every acceptance criterion against the
running stack.

### Changes Required:

**File**: `Makefile` (`up down clean logs ps` added to `.PHONY`)

```make
up:
	docker compose up -d --build --wait

down:
	docker compose down

clean:
	docker compose down -v

logs:
	docker compose logs -f

ps:
	docker compose ps
```

Notes:

- `up` doesn't depend on `.env` (it's optional). The README says to run
  `make env` first.
- `down` and `clean` also remove `nevis_default`, the network that
  `tools` runs use.

### Commands

`OS` and `OL` are the container IPs, read with
`docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'`.

```bash
# before
make up; echo "exit $?"
# after
make up; echo "exit $?"
make ps
docker compose ps -a --format '{{.Service}}'
curl -s http://127.0.0.1:9200/_cluster/health
curl -s http://127.0.0.1:11434/api/version
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/openapi.json
# isolation: by name and by IP, both directions
docker compose exec opensearch curl -sS -m 5 http://ollama:11434; echo "exit $?"
docker compose exec opensearch curl -sS -m 5 http://$OL:11434; echo "exit $?"
docker compose exec ollama getent hosts opensearch; echo "exit $?"
docker compose exec ollama timeout 5 bash -c "</dev/tcp/$OS/9200"; echo "exit $?"
# positive control: api reaches both
docker compose exec api python -c "import urllib.request as u; print(u.urlopen('http://opensearch:9200').status, u.urlopen('http://ollama:11434').status)"
# outbound internet for model downloads
docker compose exec opensearch curl -sSI -m 10 https://huggingface.co -o /dev/null -w '%{http_code}\n'
docker compose exec ollama timeout 10 bash -c '</dev/tcp/registry.ollama.ai/443'; echo "exit $?"
ss -ltn | grep -E ':(8000|9200|11434)\b'
timeout 5 make logs | head -5
make check; echo "exit $?"
make down; docker compose ps -a; docker volume ls --filter label=com.docker.compose.project=nevis
make up; make ps
make clean; docker volume ls --filter label=com.docker.compose.project=nevis
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before: `make up` exits 2 with `No rule to make target 'up'`.
- [x] `make up` exits 0. `make ps` shows `opensearch` and `ollama` as
      `healthy` and `api` as `Up`; `tools` isn't listed.
- [x] Cluster health is `green` or `yellow`; Ollama reports `0.40.19`;
      `/openapi.json` returns `200`.
- [x] From `opensearch`, `ollama` doesn't resolve, and its IP can't be
      reached. From `ollama`, `opensearch` doesn't resolve, and its IP can't
      be reached.
- [x] From `api`, both answer `200`.
- [x] Both `opensearch` and `ollama` reach the internet.
- [x] `ss -ltn` shows the three ports on `127.0.0.1` only.
- [x] `make logs` streams lines from the services.
- [x] `make check` passes while the stack runs.
- [x] `make down` removes the containers and keeps both volumes; a second
      `make up` comes back healthy.
- [x] `make clean` removes `nevis_opensearch-data` and
      `nevis_ollama-models`.

#### Manual Verification:

- [ ] The user runs `make up`, `make ps` and `make logs`.
- [ ] The user opens `http://localhost:8000/docs` in a Windows browser (WSL
      forwards localhost ports).
- [x] The agent commits after the user's OK.

---

## Phase 4: README and `make help`

### Overview

Document the new targets and how to run the stack, with the local-only
warning.

### Changes Required:

#### 1. `make help`

**File**: `Makefile`, new lines after `make build`:

```make
		'make env             Create .env with a random API key (never overwrites)' \
		'make up              Build the api image and start the stack, waiting until it is healthy' \
		'make down            Stop the stack, keeping data' \
		'make clean           Stop the stack and delete all data and models' \
		'make logs            Follow the service logs' \
		'make ps              Show service status' \
```

#### 2. README

**File**: `README.md`: the same six rows in the target table, after
`make build`, and a new section after "Developer workflow":

```markdown
## Running the stack

The stack is three services:

| Service | Address | Role |
|---|---|---|
| `api` | http://127.0.0.1:8000 (docs at `/docs`) | The search API |
| `opensearch` | http://127.0.0.1:9200 | Data store and search engine |
| `ollama` | http://127.0.0.1:11434 | Local LLM for document summaries |

    make env    # once: creates .env with a random API key
    make up     # builds the api image, starts the stack, waits until healthy
    make ps     # status
    make logs   # follow the logs
    make down   # stop; data is kept
    make clean  # stop and delete all data and models

The first `make up` downloads about 4.5 GB of images (about 7 GB on disk).
The stack needs about 6 GB of Docker memory.

> **For local use only.** OpenSearch runs with its security plugin
> disabled: no TLS and no users, so anything that can reach port 9200 has
> full admin access. All ports are bound to `127.0.0.1`, so they can't be
> reached from other machines. Don't expose this setup.
```

### Success Criteria:

#### Automated Verification:

- [x] `make lint` still passes (ruff ignores `README.md`).
- [x] Every target in the README table appears in `make help`, and the
      reverse.

#### Manual Verification:

- [ ] The user reads the README section and agrees with it.
- [x] Ticket 0007 and this plan are marked complete; the agent commits
      after the user's OK.
- [x] A fresh agent runs the `simplify` skill on the change (rule 4).

---

## Testing Strategy

No code changes, so no tests (rule 3). Every behaviour is proved by commands
before and after, recorded in the validation file. Negative checks
(isolation, ports on `127.0.0.1` only, `.env` not overwritten) each have a
positive control, so a failure can't pass just because a service is down.

## Performance Considerations

- OpenSearch heap is 2 GB, about 3 GB in total; Ollama is small until a
  model loads. WSL has about 15 GB.
- The first `make up` builds `runtime` and pulls nothing (images already
  pulled); later `--build` runs are cache hits.

## Migration Notes

- `make build` keeps the `nevis-search-api:runtime` tag, now from Compose.
- Existing setups have no named volumes yet, so nothing to migrate.

## References

- Ticket: `meta/tickets/0007-full-stack-in-docker-compose.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.1, 1.2,
  1.5, 6.6, 6.7, 8.1, 8.2, 8.3, 8.5)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Previous plan: `meta/plans/2026-12-01-0006-tools-service-and-quality-gates.md`
