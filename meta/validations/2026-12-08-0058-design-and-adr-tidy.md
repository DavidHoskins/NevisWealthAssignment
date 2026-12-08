---
date: "2026-12-08"
type: validation
ticket: "0058"
---

# 0058: Design and ADR tidy (validation)

Docs only, so the checks are commands. They ran in WSL Ubuntu, in the main
checkout on branch `ticket/0058-design-and-adr-tidy` (from `master`
`67770e0`), with the edits uncommitted. Two scripts were run before and
after the edits, through `phase.sh`, which prints each script's output
and exit code:

- `checks.sh`: `grep -n` for each stale string in the design, ADR-0007 and
  ADR-0009, and for the new text (`planned, not built`, `email_key`, the
  outcome-unknown log line). A grep with no match exits 1.
- `layout.sh`: reads the 6.1 layout block, rebuilds each path from the
  tree's indentation, and runs `test -e` on it. A path whose comment says
  "planned, not built" must not exist; any other must. It exits with the
  number of failures.

## Scripts

`checks.sh`:

```bash
#!/usr/bin/env bash
export LC_ALL=C.UTF-8
cd "/mnt/f/Nevis - Backend Home Assignment" || exit 1
D=meta/research/2026-12-01-search-api-architecture.md
A7=meta/decisions/ADR-0007-opensearch-single-store.md
A9=meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md

show() {
  local file=$1 pattern=$2 flags=${3:--nF}
  printf "\$ grep %s -- '%s' %s\n" "$flags" "$pattern" "$file"
  grep "$flags" -- "$pattern" "$file"
  printf '(exit %s)\n\n' "$?"
}

printf '$ git branch --show-current && git status --short\n'
git branch --show-current && git status --short
printf '(exit %s)\n\n' "$?"

for p in \
  '_msearch' \
  'make certs' \
  'deploy-env' \
  'test-deploy-smoke' \
  'test-eval' \
  '`make test`' \
  'OPENSEARCH_USERNAME' \
  'docker-compose.deploy.yml' \
  'must_include' \
  '.v1.json' \
  'tests/evaluation' \
  'evaluation/  ' \
  'SEED_DIR' \
  'later clients.py' \
  'later the services' \
  'moved `documents` and `documents-ingest` to 2' \
  'get_email_reservations` in' \
  'Document not saved' \
  'Document save outcome unknown; it may be stored' \
  'Type: message' \
  '11434' \
  '0.35' \
  'at the default threshold'
do
  show "$D" "$p"
done

show "$D" 'planned, not built' -niF
show "$A7" 'lowercased email'
show "$A7" 'email_key'
show "$A9" 'OPENSEARCH_'
show "$A9" 'make certs'
show "$A9" 'planned, not built' -niF
```

`layout.sh`:

```bash
#!/usr/bin/env bash
export LC_ALL=C.UTF-8
cd "/mnt/f/Nevis - Backend Home Assignment" || exit 1
D=meta/research/2026-12-01-search-api-architecture.md

block=$(awk '/^### 6.1 Layout/{s=1} /^### 6.2/{s=0} s' "$D" | awk '/^```/{f=!f; next} f')
declare -a stack
missing=0
while IFS= read -r line; do
  [ "$line" = "." ] && continue
  depth=0
  while :; do
    case "${line:0:4}" in
      "│   "|"    ") depth=$((depth + 1)); line="${line:4}" ;;
      "├── "|"└── ") line="${line:4}"; break ;;
      *) break ;;
    esac
  done
  comment=""
  case "$line" in *"#"*) comment="${line#*#}" ;; esac
  names="${line%%#*}"
  names="${names//,/ }"
  first=""
  for name in $names; do
    [ -z "$first" ] && first=$name
    path=""
    for ((i = 0; i < depth; i++)); do path+="${stack[$i]}"; done
    path+="$name"
    if [[ "${comment,,}" == *"planned, not built"* ]]; then
      if [ -e "$path" ]; then echo "planned, but exists: $path"; missing=$((missing + 1)); else echo "planned: $path"; fi
    elif [ -e "$path" ]; then
      echo "ok: $path"
    else
      echo "MISSING: $path"
      missing=$((missing + 1))
    fi
  done
  stack[$depth]="$first"
done <<< "$block"
echo "missing or wrongly marked: $missing"
exit "$missing"
```

`phase.sh`:

```bash
#!/usr/bin/env bash
S="/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l58"
out="$S/$1.txt"
{
  printf '$ bash checks.sh\n'
  bash "$S/checks.sh"
  printf '(exit %s)\n\n' "$?"
  printf '$ bash layout.sh\n'
  bash "$S/layout.sh"
  printf '(exit %s)\n' "$?"
} > "$out" 2>&1
cat "$out"
```

## 1. Before the edits

The layout check finds the three deployment paths missing; the greps find every stale string.

```text
$ bash phase.sh before
$ bash checks.sh
$ git branch --show-current && git status --short
ticket/0058-design-and-adr-tidy
(exit 0)

$ grep -nF -- '_msearch' meta/research/2026-12-01-search-api-architecture.md
149:                            │ index / _msearch (plain text, no vectors)
798:  `ExceptionGroup` (0044). `_msearch` isn't used because how
(exit 0)

$ grep -nF -- 'make certs' meta/research/2026-12-01-search-api-architecture.md
1284:├── certs/                      # deployment certificates from `make certs`; git-ignored
1531:| `make certs` | **Deployment:** create the CA plus node and admin TLS certificates in `certs/`, with openssl in a container (won't overwrite) |
1931:1. **Certificates:** `make certs` creates a CA plus node and admin
2146:| 6 | Future work (scope cut, 2026-12-08): deployment security: OpenSearch security, `make certs`, `make deploy-env`, `make test-deploy-smoke` (8.5) |
(exit 0)

$ grep -nF -- 'deploy-env' meta/research/2026-12-01-search-api-architecture.md
1532:| `make deploy-env` | **Deployment:** generate OpenSearch passwords and `internal_users.yml` with bcrypt hashes (won't overwrite) |
1938:   - `internal_users.yml`: **generated** by `make deploy-env` from a template, with
2146:| 6 | Future work (scope cut, 2026-12-08): deployment security: OpenSearch security, `make certs`, `make deploy-env`, `make test-deploy-smoke` (8.5) |
(exit 0)

$ grep -nF -- 'test-deploy-smoke' meta/research/2026-12-01-search-api-architecture.md
1533:| `make test-deploy-smoke` | Bring up the deployment configuration (security on) locally and run the security checks (8.5) |
1731:  `make test-deploy-smoke` against the deployment configuration (8.5).
1916:  **Mitigation:** `make test-deploy-smoke` brings up the deployment
1973:**Deployment smoke test (`make test-deploy-smoke`):**
2016:test-deploy-smoke` passing before deployment.
2146:| 6 | Future work (scope cut, 2026-12-08): deployment security: OpenSearch security, `make certs`, `make deploy-env`, `make test-deploy-smoke` (8.5) |
(exit 0)

$ grep -nF -- 'test-eval' meta/research/2026-12-01-search-api-architecture.md
1542:| `make test-eval` | Relevance evaluation set (section 7.4) |
1628:| **Evaluation** (`make test-eval`) | Search *quality* on a labelled dataset | The real stack | Minutes |
1756:**`make test-eval`:**
2145:| 5 | Future work (scope cut, 2026-12-08): synthetic dataset, `make seed`, `make test-eval` and question 2's threshold calibration (7.4); 0047 set the threshold to 0.45 on its own held-out set, and 0050 to 0.56 on the same set with per-phrase uses chunks |
(exit 0)

$ grep -nF -- '`make test`' meta/research/2026-12-01-search-api-architecture.md
1544:| `make test` | All test suites |
(exit 0)

$ grep -nF -- 'OPENSEARCH_USERNAME' meta/research/2026-12-01-search-api-architecture.md
1572:| `OPENSEARCH_USERNAME` | _(unset locally)_ | App user (`nevis_app`) in deployment |
1962:5. **App connection:** HTTPS with basic auth (`OPENSEARCH_USERNAME`,
(exit 0)

$ grep -nF -- 'docker-compose.deploy.yml' meta/research/2026-12-01-search-api-architecture.md
1282:├── docker-compose.deploy.yml   # deployment override: OpenSearch security on (8.5)
1911:- **Deployment:** a compose override (`docker-compose.deploy.yml`, used by
2000:| **A. One EC2 instance running the compose stack** (leading candidate) | Terraform: VPC + subnet, security group (443 only), EC2 (about 8 GB, e.g. `t3.large`/`m7i.large`) with an encrypted EBS volume and Elastic IP, user-data that installs Docker and runs `docker compose -f docker-compose.yml -f docker-compose.deploy.yml up`, Caddy for public TLS | Reuses the exact stack and deployment override; cheapest; quickest; one machine to debug | No high availability; scaling means a bigger instance |
(exit 0)

$ grep -nF -- 'must_include' meta/research/2026-12-01-search-api-architecture.md
1742:| `data/queries.json` | About 20 labelled queries: `{q, must_include: [keys], must_exclude: [keys]}` |
(exit 0)

$ grep -nF -- '.v1.json' meta/research/2026-12-01-search-api-architecture.md
1281:│       └── resources/          # versioned JSON: mappings/*.v1.json, pipelines/*.v1.json
(exit 0)

$ grep -nF -- 'tests/evaluation' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'evaluation/  ' meta/research/2026-12-01-search-api-architecture.md
1288:    ├── unit/  component/  integration/  evaluation/      # section 7
(exit 0)

$ grep -nF -- 'SEED_DIR' meta/research/2026-12-01-search-api-architecture.md
1543:| `make seed` | Load the synthetic dataset into the dev stack through the API; `SEED_DIR=` for custom data (7.4) |
1753:  own directory: `make seed SEED_DIR=path/to/my-data` (same file format). The
(exit 0)

$ grep -nF -- 'later clients.py' meta/research/2026-12-01-search-api-architecture.md
1256:│   │   ├── routes/             # health.py; later clients.py, documents.py, search.py
(exit 0)

$ grep -nF -- 'later the services' meta/research/2026-12-01-search-api-architecture.md
1259:│   │   └── dependencies.py     # FastAPI Depends: settings, the startup context, the API key check; later the services
(exit 0)

$ grep -nF -- 'moved `documents` and `documents-ingest` to 2' meta/research/2026-12-01-search-api-architecture.md
212:    next version (0045 moved `documents` and `documents-ingest` to 2), so
(exit 0)

$ grep -nF -- 'get_email_reservations` in' meta/research/2026-12-01-search-api-architecture.md
1308:  context through `get_clients` and `get_email_reservations` in
(exit 0)

$ grep -nF -- 'Document not saved' meta/research/2026-12-01-search-api-architecture.md
639:by the service. A failed save logs `Document not saved` at `ERROR` with the
(exit 0)

$ grep -nF -- 'Document save outcome unknown; it may be stored' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'Type: message' meta/research/2026-12-01-search-api-architecture.md
1140:`Dependency error`, with `dependency`, `status`, `cause` (`Type: message`
1450:  other object in the context becomes its text (`Type: message` for an
(exit 0)

$ grep -nF -- '11434' meta/research/2026-12-01-search-api-architecture.md
144:                │ - validation, REST       │   (required; no     │ ollama :11434  │
1582:| `OLLAMA_URL` | `http://ollama:11434` | Ollama endpoint |
1812:| `11434` | ollama | Debugging |
2014:debugging ports 9200/11434 removed, secrets from SSM Parameter Store or
(exit 0)

$ grep -nF -- '0.35' meta/research/2026-12-01-search-api-architecture.md
888:  similarity** (default **0.56** since 0050; 0.45 from 0047, 0.35 before).
900:  while "NevisWealth" stays at 0.226, and 0.35 separates every judged pair
903:  reliably. The default stayed 0.35 (open question 2, 8.7; notes in
907:  separates every pair for any combination. With the uses line, 0.35 lets
(exit 0)

$ grep -nF -- 'at the default threshold' meta/research/2026-12-01-search-api-architecture.md
1702:  nothing; at the default threshold the bill comes back alone; just above
(exit 0)

$ grep -niF -- 'planned, not built' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'lowercased email' meta/decisions/ADR-0007-opensearch-single-store.md
77:  lowercased email as the record `_id`
(exit 0)

$ grep -nF -- 'email_key' meta/decisions/ADR-0007-opensearch-single-store.md
(exit 1)

$ grep -nF -- 'OPENSEARCH_' meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
(exit 1)

$ grep -nF -- 'make certs' meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
59:  and certificates** (`make certs`, in a container, never committed).
(exit 0)

$ grep -niF -- 'planned, not built' meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
(exit 1)

(exit 0)

$ bash layout.sh
ok: Makefile
ok: docker-compose.yml
ok: docker-compose.test.yml
ok: Dockerfile
ok: pyproject.toml
ok: uv.lock
ok: .env.example
ok: README.md
ok: app/
ok: app/main.py
ok: app/asgi.py
ok: app/config.py
ok: app/logging/
ok: app/api/
ok: app/api/routes/
ok: app/api/errors.py
ok: app/api/middleware.py
ok: app/api/dependencies.py
ok: app/schemas/
ok: app/services/
ok: app/services/clients.py
ok: app/services/documents.py
ok: app/services/errors.py
ok: app/services/health.py
ok: app/services/search.py
ok: app/search/
ok: app/search/queries.py
ok: app/search/rrf.py
ok: app/repositories/
ok: app/summarizer/
ok: app/bootstrap/
ok: app/bootstrap/context.py
ok: app/bootstrap/runner.py
ok: app/bootstrap/opensearch.py
ok: app/bootstrap/steps/
ok: app/bootstrap/indices.py
ok: app/bootstrap/ollama.py
ok: app/bootstrap/pipelines.py
ok: app/bootstrap/versioned.py
ok: app/bootstrap/resources/
MISSING: docker-compose.deploy.yml
MISSING: opensearch/security/
MISSING: certs/
ok: data/
ok: scripts/seed.py
ok: tests/
ok: tests/unit/
ok: tests/component/
ok: tests/integration/
ok: tests/evaluation/
ok: tests/fakes.py
ok: tests/logs.py
missing or wrongly marked: 3
(exit 3)
```

## 2. After the edits

Every stale string is gone or marked "planned, not built". What remains is
intended: `_msearch` only in 4.1 (why it isn't used); `make certs`,
`deploy-env`, `test-deploy-smoke` and `OPENSEARCH_USERNAME` in the planned
section 8.5 (now with a status line), 8.6 and the build-order table;
`.v1.json` as the real file names; `Document not saved` beside the new
outcome-unknown line; `11434` as Ollama's container port (diagram,
`OLLAMA_URL`, 8.2's note); `0.35` only in 4.4's history; `Type: message`
only in 6.5, where it describes the redaction of context objects
(`app/logging/redaction.py`), not the `cause` field. ADR-0007 keeps its
decision text, with the dated note naming `email_key`. Every 6.1 path
exists, or is marked planned and doesn't.

```text
$ bash phase.sh after
$ bash checks.sh
$ git branch --show-current && git status --short
ticket/0058-design-and-adr-tidy
 M meta/decisions/ADR-0007-opensearch-single-store.md
 M meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
 M meta/research/2026-12-01-search-api-architecture.md
(exit 0)

$ grep -nF -- '_msearch' meta/research/2026-12-01-search-api-architecture.md
805:  `ExceptionGroup` (0044). `_msearch` isn't used because how
(exit 0)

$ grep -nF -- 'make certs' meta/research/2026-12-01-search-api-architecture.md
1300:├── certs/                      # planned, not built: deployment certificates from make certs (8.5)
1555:| `make certs` | **Planned, not built (8.5).** Deployment: create the CA plus node and admin TLS certificates in `certs/`, with openssl in a container (won't overwrite) |
1978:1. **Certificates:** `make certs` creates a CA plus node and admin
2193:| 6 | Future work (scope cut, 2026-12-08): deployment security: OpenSearch security, `make certs`, `make deploy-env`, `make test-deploy-smoke` (8.5) |
(exit 0)

$ grep -nF -- 'deploy-env' meta/research/2026-12-01-search-api-architecture.md
1556:| `make deploy-env` | **Planned, not built (8.5).** Deployment: generate OpenSearch passwords and `internal_users.yml` with bcrypt hashes (won't overwrite) |
1945:certs`, `make deploy-env`, `make deploy-up` and `make test-deploy-smoke`
1985:   - `internal_users.yml`: **generated** by `make deploy-env` from a template, with
2193:| 6 | Future work (scope cut, 2026-12-08): deployment security: OpenSearch security, `make certs`, `make deploy-env`, `make test-deploy-smoke` (8.5) |
(exit 0)

$ grep -nF -- 'test-deploy-smoke' meta/research/2026-12-01-search-api-architecture.md
1557:| `make test-deploy-smoke` | **Planned, not built (8.5).** Bring up the deployment configuration (security on) locally and run the security checks |
1759:  `make test-deploy-smoke` against the deployment configuration (planned,
1945:certs`, `make deploy-env`, `make deploy-up` and `make test-deploy-smoke`
1963:  **Mitigation:** `make test-deploy-smoke` brings up the deployment
2020:**Deployment smoke test (`make test-deploy-smoke`):**
2063:test-deploy-smoke` passing before deployment.
2193:| 6 | Future work (scope cut, 2026-12-08): deployment security: OpenSearch security, `make certs`, `make deploy-env`, `make test-deploy-smoke` (8.5) |
(exit 0)

$ grep -nF -- 'test-eval' meta/research/2026-12-01-search-api-architecture.md
1566:| `make test-eval` | **Planned, not built (7.4).** Relevance checks on a labelled dataset as a pytest suite |
1799:- `make test-eval`: a pytest suite over a labelled set that fails the
2192:| 5 | Future work (scope cut, 2026-12-08): a larger synthetic dataset, `SEED_DIR`, `make test-eval` and question 2's calibration report (7.4). Done since: `make seed`, loading the README's example data from `data/seed.json`; 0047 set the threshold to 0.45 on its own held-out set, and 0050 to 0.56 on the same set with per-phrase uses chunks |
(exit 0)

$ grep -nF -- '`make test`' meta/research/2026-12-01-search-api-architecture.md
1568:| `make test` | **Planned, not built.** All test suites |
(exit 0)

$ grep -nF -- 'OPENSEARCH_USERNAME' meta/research/2026-12-01-search-api-architecture.md
1596:| `OPENSEARCH_USERNAME` | — | **Planned, not built (8.5).** App user (`nevis_app`) in deployment |
1943:`opensearch/security/`, `certs/`, the `OPENSEARCH_USERNAME`,
2009:5. **App connection:** HTTPS with basic auth (`OPENSEARCH_USERNAME`,
(exit 0)

$ grep -nF -- 'docker-compose.deploy.yml' meta/research/2026-12-01-search-api-architecture.md
1298:├── docker-compose.deploy.yml   # planned, not built: deployment override, OpenSearch security on (8.5)
1942:built (Future Work; build order, step 6).** None of `docker-compose.deploy.yml`,
1958:- **Deployment:** a compose override (`docker-compose.deploy.yml`, used by
2047:| **A. One EC2 instance running the compose stack** (leading candidate) | Terraform: VPC + subnet, security group (443 only), EC2 (about 8 GB, e.g. `t3.large`/`m7i.large`) with an encrypted EBS volume and Elastic IP, user-data that installs Docker and runs `docker compose -f docker-compose.yml -f docker-compose.deploy.yml up`, Caddy for public TLS | Reuses the exact stack and deployment override; cheapest; quickest; one machine to debug | No high availability; scaling means a bigger instance |
(exit 0)

$ grep -nF -- 'must_include' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- '.v1.json' meta/research/2026-12-01-search-api-architecture.md
1293:│           │   └── client-emails.v1.json, clients.v1.json, documents.v2.json
1295:│               └── documents-ingest.v3.json, documents-hybrid.v1.json
(exit 0)

$ grep -nF -- 'tests/evaluation' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'evaluation/  ' meta/research/2026-12-01-search-api-architecture.md
1302:│   ├── evaluation/             # the labelled evaluation set (7.4)
1306:│   ├── evaluation/             # make eval and make eval-report (7.4)
(exit 0)

$ grep -nF -- 'SEED_DIR' meta/research/2026-12-01-search-api-architecture.md
1803:- A larger synthetic dataset, and `make seed SEED_DIR=path/to/my-data` for
2192:| 5 | Future work (scope cut, 2026-12-08): a larger synthetic dataset, `SEED_DIR`, `make test-eval` and question 2's calibration report (7.4). Done since: `make seed`, loading the README's example data from `data/seed.json`; 0047 set the threshold to 0.45 on its own held-out set, and 0050 to 0.56 on the same set with per-phrase uses chunks |
(exit 0)

$ grep -nF -- 'later clients.py' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'later the services' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'moved `documents` and `documents-ingest` to 2' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'get_email_reservations` in' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -nF -- 'Document not saved' meta/research/2026-12-01-search-api-architecture.md
646:save `Document not saved`, both at `ERROR` with the client and document
(exit 0)

$ grep -nF -- 'Document save outcome unknown; it may be stored' meta/research/2026-12-01-search-api-architecture.md
645:`Document save outcome unknown; it may be stored`, and any other failed
1179:`Document save outcome unknown; it may be stored` (3.2). A write that failed while
(exit 0)

$ grep -nF -- 'Type: message' meta/research/2026-12-01-search-api-architecture.md
1474:  other object in the context becomes its text (`Type: message` for an
(exit 0)

$ grep -nF -- '11434' meta/research/2026-12-01-search-api-architecture.md
144:                │ - validation, REST       │   (required; no     │ ollama :11434  │
1606:| `OLLAMA_URL` | `http://ollama:11434` | Ollama endpoint |
1854:(`http://ollama:11434`). The debugging port is expected to be removed for
(exit 0)

$ grep -nF -- '0.35' meta/research/2026-12-01-search-api-architecture.md
895:  similarity** (default **0.56** since 0050; 0.45 from 0047, 0.35 before).
907:  while "NevisWealth" stays at 0.226, and 0.35 separates every judged pair
910:  reliably. The default stayed 0.35 (open question 2, 8.7; notes in
914:  separates every pair for any combination. With the uses line, 0.35 lets
(exit 0)

$ grep -nF -- 'at the default threshold' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

$ grep -niF -- 'planned, not built' meta/research/2026-12-01-search-api-architecture.md
86:    deployment smoke test, is planned, not built (8.5).
162:| `opensearch` | `opensearchproject/opensearch:3.10.1` | Data store, search engine and embedding model. Single node, security plugin **off** (on for deployment is planned, not built: 8.5), 2 GB heap, data kept in a named volume, health check on `_cluster/health` |
175:| 1 | OpenSearch reachable (in deployment, planned, not built: over TLS verified against our CA, with the app user), cluster `yellow`+ | bounded retry with backoff, then fail | continue | never becomes healthy; TLS or authentication failure (fails immediately, no retry) |
1298:├── docker-compose.deploy.yml   # planned, not built: deployment override, OpenSearch security on (8.5)
1299:├── opensearch/security/        # planned, not built: security plugin config for deployment (8.5)
1300:├── certs/                      # planned, not built: deployment certificates from make certs (8.5)
1555:| `make certs` | **Planned, not built (8.5).** Deployment: create the CA plus node and admin TLS certificates in `certs/`, with openssl in a container (won't overwrite) |
1556:| `make deploy-env` | **Planned, not built (8.5).** Deployment: generate OpenSearch passwords and `internal_users.yml` with bcrypt hashes (won't overwrite) |
1557:| `make test-deploy-smoke` | **Planned, not built (8.5).** Bring up the deployment configuration (security on) locally and run the security checks |
1566:| `make test-eval` | **Planned, not built (7.4).** Relevance checks on a labelled dataset as a pytest suite |
1568:| `make test` | **Planned, not built.** All test suites |
1596:| `OPENSEARCH_USERNAME` | — | **Planned, not built (8.5).** App user (`nevis_app`) in deployment |
1597:| `OPENSEARCH_PASSWORD` | — | **Planned, not built (8.5).** App user password in deployment |
1598:| `OPENSEARCH_CA_CERT` | — | **Planned, not built (8.5).** CA for verifying OpenSearch's certificate in deployment |
1628:**Validation:** planned, not built (8.5): if `OPENSEARCH_URL` is
(exit 0)

$ grep -nF -- 'lowercased email' meta/decisions/ADR-0007-opensearch-single-store.md
77:  lowercased email as the record `_id`
117:  `client-emails/_create/{email}`) is not the lowercased email but
(exit 0)

$ grep -nF -- 'email_key' meta/decisions/ADR-0007-opensearch-single-store.md
118:  `email_key`: `email-validator`'s normalised address, then NFKC,
(exit 0)

$ grep -nF -- 'OPENSEARCH_' meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
101:  `nevis_app` user and role, the `OPENSEARCH_USERNAME`,
102:  `OPENSEARCH_PASSWORD` and `OPENSEARCH_CA_CERT` settings, the rule that an
(exit 0)

$ grep -nF -- 'make certs' meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
59:  and certificates** (`make certs`, in a container, never committed).
100:  `docker-compose.deploy.yml`, the certificates (`make certs`), the
(exit 0)

$ grep -niF -- 'planned, not built' meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
99:  built as decided. The deployment half is planned, not built:
(exit 0)

(exit 0)

$ bash layout.sh
ok: Makefile
ok: docker-compose.yml
ok: docker-compose.test.yml
ok: Dockerfile
ok: pyproject.toml
ok: uv.lock
ok: .env.example
ok: README.md
ok: app/
ok: app/main.py
ok: app/asgi.py
ok: app/config.py
ok: app/logging/
ok: app/api/
ok: app/api/routes/
ok: app/api/errors.py
ok: app/api/middleware.py
ok: app/api/dependencies.py
ok: app/schemas/
ok: app/services/
ok: app/services/clients.py
ok: app/services/documents.py
ok: app/services/errors.py
ok: app/services/health.py
ok: app/services/search.py
ok: app/search/
ok: app/search/queries.py
ok: app/search/rrf.py
ok: app/repositories/
ok: app/summarizer/
ok: app/bootstrap/
ok: app/bootstrap/context.py
ok: app/bootstrap/runner.py
ok: app/bootstrap/opensearch.py
ok: app/bootstrap/steps/
ok: app/bootstrap/indices.py
ok: app/bootstrap/ollama.py
ok: app/bootstrap/pipelines.py
ok: app/bootstrap/versioned.py
ok: app/bootstrap/resources/
ok: app/bootstrap/resources/mappings/
ok: app/bootstrap/resources/mappings/client-emails.v1.json
ok: app/bootstrap/resources/mappings/clients.v1.json
ok: app/bootstrap/resources/mappings/documents.v2.json
ok: app/bootstrap/resources/pipelines/
ok: app/bootstrap/resources/pipelines/documents-ingest.v3.json
ok: app/bootstrap/resources/pipelines/documents-hybrid.v1.json
ok: docker-compose.eval.yml
ok: docker-compose.seed.yml
planned: docker-compose.deploy.yml
planned: opensearch/security/
planned: certs/
ok: data/
ok: data/evaluation/
ok: data/evaluation/documents.json
ok: data/evaluation/queries.json
ok: data/seed.json
ok: scripts/
ok: scripts/evaluation/
ok: scripts/evaluation/run.py
ok: scripts/evaluation/report.py
ok: scripts/evaluation/memory.sh
ok: scripts/seed.py
ok: tests/
ok: tests/unit/
ok: tests/component/
ok: tests/integration/
ok: tests/fakes.py
ok: tests/logs.py
missing or wrongly marked: 0
(exit 0)
```

## 3. make check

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
===================== 1268 passed, 81 deselected in 49.08s =====================
(exit 0)
```
