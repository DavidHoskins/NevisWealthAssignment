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
