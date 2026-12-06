---
date: "2026-12-06"
type: validation
ticket: "0007"
plan: meta/plans/2026-12-01-0007-full-stack-in-docker-compose.md
---

# 0007: Full Stack in Docker Compose — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`. Long outputs are filtered with `grep` or `tail`, shown in
the command.

## Phase 1: Services, Networks, Volumes and `make build`

### Before (only `tools`; `build` runs two commands)

```
$ docker compose config --services
tools
(exit 0)

$ docker compose --profile tools config --services
tools
(exit 0)

$ docker compose config --images
nevis-search-api:dev
(exit 0)

$ make build 2>&1 | grep -E '^docker|Built|naming to'
docker compose build
#13 naming to docker.io/library/nevis-search-api:dev done
 tools  Built
docker build --target runtime -t nevis-search-api:runtime .
#16 naming to docker.io/library/nevis-search-api:runtime done
(exit 0)

$ docker images nevis-search-api --format '{{.Tag}} {{.ID}} {{.CreatedSince}}'
runtime a50c711a637d 2 seconds ago
dev c60ff57c172e 8 seconds ago
(exit 0)

$ make check 2>&1 | tail -3
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
============================== 5 passed in 1.62s ===============================
(exit 0)

$ git status --porcelain
(exit 0)
```

### After

```
$ ls -a .env
ls: cannot access '.env': No such file or directory
(exit 2)

$ docker compose config >/dev/null
(exit 0)

$ docker compose config --services
ollama
opensearch
api
(exit 0)

$ docker compose --profile tools config --services
ollama
opensearch
api
tools
(exit 0)

$ docker compose config --images
ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4
nevis-search-api:runtime
opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464
(exit 0)

$ make build 2>&1 | grep -E '^docker|Built|naming to'
docker compose build tools api
#16 naming to docker.io/library/nevis-search-api:runtime done
#20 naming to docker.io/library/nevis-search-api:dev done
 tools  Built
 api  Built
(exit 0)

$ docker images nevis-search-api --format '{{.Tag}} {{.ID}} {{.CreatedSince}}'
runtime a50c711a637d 28 seconds ago
dev c60ff57c172e 34 seconds ago
(exit 0)

$ make check 2>&1 | tail -3
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
============================== 5 passed in 1.56s ===============================
(exit 0)

$ git status --porcelain
 M Makefile
 M docker-compose.yml
(exit 0)
```

Compose validates without `.env`. `tools` only appears with its profile.
One `docker compose build tools api` now builds and tags both images. The
image IDs are the same as the before run: the source didn't change, so
every layer came from the cache, and Compose produced the same images the
two separate commands did. `make check` still runs `tools` through
`docker compose run` without enabling the profile.

## Phase 2: `.env.example` and `make env`

The key is cut to its first 8 characters in the recorded output, so the
secret isn't committed. The `grep -Ex` matches the full line.

### Before (no `.env.example`, no `env` target)

```
$ ls -a .env .env.example
ls: cannot access '.env': No such file or directory
ls: cannot access '.env.example': No such file or directory
(exit 2)

$ make env
make: *** No rule to make target 'env'.  Stop.
(exit 2)
```

### After

```
$ ls -a .env
ls: cannot access '.env': No such file or directory
(exit 2)

$ make env
key=$(docker compose run --rm -T tools python -c 'import secrets; print(secrets.token_hex(32))') && \
	sed "s/^API_KEYS=.*/API_KEYS=$key/" .env.example > .env
(exit 0)

$ grep -Ex 'API_KEYS=[0-9a-f]{64}' .env | sed -E 's/=(.{8}).*/=\1…/'
API_KEYS=54ab962f…
(exit 0)

$ grep -c . .env
1
(exit 0)

$ sha256sum .env
374612da79c5ed256a1eadb441a3b5f90b825e58ef53ed72bf585dbd92ac693b  .env
(exit 0)

$ make env
make: Warning: File '.env' has modification time 0.067 s in the future
make: Nothing to be done for 'env'.
make: warning:  Clock skew detected.  Your build may be incomplete.
(exit 0)

$ sha256sum .env
374612da79c5ed256a1eadb441a3b5f90b825e58ef53ed72bf585dbd92ac693b  .env
(exit 0)

$ mv .env /tmp/env1; make env >/dev/null 2>&1; cmp -s .env /tmp/env1 && echo same || echo different; rm /tmp/env1
different
(exit 0)

$ git status --porcelain
 M Makefile
?? .env.example
(exit 0)

$ docker compose config >/dev/null
(exit 0)
```

`.env` holds one line with a 64-character hex key. A second `make env`
does nothing, and the checksum is unchanged. A fresh `.env` gets a
different key. `.env` is ignored by git, and Compose still validates with
it present. The clock-skew warning comes from the repo being on `/mnt/f`:
the Windows file system's timestamps run a few milliseconds ahead of the
WSL clock. It doesn't change the result.

## Phase 3: Stack Targets and the Acceptance Checks

`docker compose exec` runs with `-T`, since the script has no terminal.
`OS` and `OL` are the `opensearch` and `ollama` container IPs, read with
`docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'`.
The `make up` output is filtered to the container status lines.

### Before (no `up` target)

```
$ make up
make: *** No rule to make target 'up'.  Stop.
(exit 2)
```

### After

```
$ make up 2>&1 | grep -vE '^ *#|^\s*$' | tail -12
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
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.main:ap…"   api          27 seconds ago   Up 1 second               127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       27 seconds ago   Up 27 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   27 seconds ago   Up 27 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ docker compose ps -a --format '{{.Service}}'
api
ollama
opensearch
(exit 0)

OS=172.20.0.2 OL=172.21.0.2

$ curl -s http://127.0.0.1:9200/_cluster/health; echo
{"cluster_name":"docker-cluster","status":"green","timed_out":false,"number_of_nodes":1,"number_of_data_nodes":1,"discovered_master":true,"discovered_cluster_manager":true,"active_primary_shards":1,"active_shards":1,"relocating_shards":0,"initializing_shards":0,"unassigned_shards":0,"delayed_unassigned_shards":0,"number_of_pending_tasks":0,"number_of_in_flight_fetch":0,"task_max_waiting_in_queue_millis":0,"active_shards_percent_as_number":100.0}
(exit 0)

$ curl -s http://127.0.0.1:11434/api/version; echo
{"version":"0.40.19"}
(exit 0)

$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/openapi.json
200
(exit 0)

$ docker compose exec -T opensearch curl -sS -m 5 http://ollama:11434
curl: (6) Could not resolve host: ollama
(exit 6)

$ docker compose exec -T opensearch curl -sS -m 5 http://172.21.0.2:11434
curl: (28) Connection timed out after 5003 milliseconds
(exit 28)

$ docker compose exec -T ollama getent hosts opensearch
(exit 2)

$ docker compose exec -T ollama timeout 5 bash -c '</dev/tcp/172.20.0.2/9200'
(exit 124)

$ docker compose exec -T api python -c "import urllib.request as u; print(u.urlopen('http://opensearch:9200').status, u.urlopen('http://ollama:11434').status)"
200 200
(exit 0)

$ docker compose exec -T opensearch curl -sSI -m 10 https://huggingface.co -o /dev/null -w '%{http_code}\n'
200
(exit 0)

$ docker compose exec -T ollama timeout 10 bash -c '</dev/tcp/registry.ollama.ai/443'
(exit 0)

$ ss -ltn | grep -E ':(8000|9200|11434)\b'
LISTEN 0      4096        127.0.0.1:9200       0.0.0.0:*          
LISTEN 0      4096        127.0.0.1:11434      0.0.0.0:*          
LISTEN 0      4096        127.0.0.1:8000       0.0.0.0:*          
(exit 0)

$ timeout 5 make logs | head -5
docker compose logs -f
ollama-1      | Couldn't find '/root/.ollama/id_ed25519'. Generating new private key.
ollama-1      | Your new public key is: 
ollama-1      | 
ollama-1      | ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKcx4WnaOjZcK859MFqNpDnTano7cNSm2OupTmdLsalP
make: *** [Makefile:38: logs] Error 255
(exit 2)

$ make check 2>&1 | tail -2
Required test coverage of 90.0% reached. Total coverage: 100.00%
============================== 5 passed in 1.58s ===============================
(exit 0)

$ make down 2>&1 | tail -8
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Network nevis_search  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)

$ docker compose ps -a
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS
(exit 0)

$ docker volume ls --filter label=com.docker.compose.project=nevis
DRIVER    VOLUME NAME
local     nevis_ollama-models
local     nevis_opensearch-data
(exit 0)

$ make up 2>&1 | grep -vE '^ *#|^\s*$' | tail -5
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.main:ap…"   api          23 seconds ago   Up 1 second               127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       23 seconds ago   Up 22 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   23 seconds ago   Up 22 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ make clean 2>&1 | tail -10
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Volume nevis_opensearch-data  Removing
 Network nevis_llm  Removing
 Volume nevis_ollama-models  Removing
 Network nevis_search  Removing
 Volume nevis_opensearch-data  Removed
 Volume nevis_ollama-models  Removed
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0)

$ docker volume ls --filter label=com.docker.compose.project=nevis
DRIVER    VOLUME NAME
(exit 0)

$ git status --porcelain
 M Makefile
(exit 0)
```

- `make up` starts `api` only after `opensearch` and `ollama` are healthy.
  `api` has no health check, so `--wait` reports it `Healthy` as soon as
  it runs. `tools` isn't started.
- The cluster is `green` (its only index has no replicas). Ollama is
  `0.40.19`, and the API serves `/openapi.json`.
- Isolation: from `opensearch`, `ollama` doesn't resolve (curl 6) and its
  IP times out (curl 28). From `ollama`, `opensearch` doesn't resolve
  (`getent` exit 2) and its IP times out (`timeout` exit 124). The control:
  `api` gets `200` from both.
- Both services reach the internet, for model downloads.
- The three ports listen on `127.0.0.1` only.
- `make logs` streams the logs. The exit code is `timeout` stopping it
  after 5 s.
- `make check` passes with the stack up.
- `make down` removes the containers and networks and keeps both volumes,
  and a second `make up` comes back healthy. `make clean` removes the
  volumes.

## Phase 4: README and `make help`

```
$ make lint 2>&1 | tail -3
All checks passed!
docker compose run --rm tools ruff format --check
11 files already formatted
(exit 0)

$ diff <(make help | awk '{print $2}' | sort) <(grep -oE '^\| `make [a-z-]+' README.md | awk '{print $3}' | sort) && echo identical
7d6
< help
(exit 1)

$ make help | awk '{print $2}' | sort | tr '\n' ' '; echo
build check clean down env format help lint lock logs ps shell test-component test-unit typecheck up 
(exit 0)

$ docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E 'opensearch|ollama'
ollama/ollama:0.40.19 5.09GB
opensearchproject/opensearch:<none> 1.69GB
(exit 0)
```

The only difference is `help`: the README lists it as `` `make` / `make
help` ``, which the `grep` pattern doesn't match. Every other target is in
both.

The plan said the first `make up` downloads about 1.5 GB. The compressed
`amd64` layers, summed from the registry manifests
(`docker buildx imagetools inspect --raw`), are larger:

```
opensearchproject/opensearch:3.10.1 1.16 GB compressed
ollama/ollama:0.40.19 3.43 GB compressed
```

The README says about 4.5 GB to download and about 7 GB on disk.
