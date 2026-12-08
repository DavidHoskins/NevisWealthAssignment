---
adr_id: ADR-0009
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [security, authentication, opensearch, tls]
---

# ADR-0009: API Keys Everywhere; OpenSearch Security Plugin for Deployment

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

The service stores client personal data (names, emails, descriptions,
documents). The brief's bonus asks for a deployment with credentials.
OpenSearch's Docker image either runs its security plugin with a *demo*
configuration (whose TLS private keys ship publicly in the image), or with
the plugin disabled, in which case anyone who can reach port 9200 has full
admin rights. Turning the plugin on locally means certificates and
credentials for every local call (app, tests, curl debugging), which slows
development.

## Decision Drivers

- Protect client personal data in any deployment, at the API *and* at the database
- Development speed within the 10–14 hour budget
- Least privilege for the application in deployment
- Fail loudly on missing or invalid security configuration (ADR-0008)

## Considered Options

1. **API keys and OpenSearch security in every environment** — closest to production; slower development
2. **API keys everywhere; OpenSearch security off locally, on for deployment** — fast local development; two OpenSearch configurations to keep in step
3. **No auth locally; everything on only for deployment** — fastest, but the API's auth path would go untested locally

## Decision

We will use option 2.

**API keys (every environment):** the business endpoints require an
`X-API-Key` header.

- Keys come from `API_KEYS` (several allowed, for rotation) and are compared
  in constant time.
- A missing or invalid key → `401` + `WWW-Authenticate: ApiKey`.
- `/docs`, `/openapi.json` and `/health` (up/down only) stay open.
- Startup fails if no keys are configured. `make env` writes a random
  development key.

**OpenSearch security plugin:**

- **Local and test:** disabled (`DISABLE_SECURITY_PLUGIN=true`, no demo
  configuration). The risk is contained by binding 9200 to `127.0.0.1` and
  by the bridge-network separation. Documented as local-only.
- **Deployment** (`docker-compose.deploy.yml`): enabled with **our own CA
  and certificates** (`make certs`, in a container, never committed).
  - The app connects over HTTPS with certificate verification always on, as
    the **`nevis_app` user with a least-privilege role**: our index patterns
    plus only the cluster permissions the startup check needs.
  - `admin` is for people only.
  - With resources set up in advance in production, the app role can be
    narrowed to read and write only.
- **Configuration check:** an `https://` OpenSearch URL requires a username,
  password and CA certificate, or startup fails. There's no "skip verify"
  option.

**Drift mitigation:** `make test-deploy-smoke` brings up the deployment
configuration locally and checks that the app user can do what it needs, and
can't read the security index, delete indices or read other indices, before
any deployment.

Secrets (API keys, passwords, the HMAC key) live only in `.env` /
environment variables, are git-ignored, and are never logged.

## Consequences

### Positive

- Fast local development: no certificates or credentials for local OpenSearch calls
- The API's auth path is exercised in every environment and every test suite
- Deployed client data is protected at both layers, encrypted in transit to the database, with a least-privilege app user

### Negative

- Two OpenSearch configurations that can drift; permission problems surface only in the smoke test or deployment
- Locally, anything that can reach `127.0.0.1:9200` has full OpenSearch access

### Neutral

- Future work: OpenSearch security in every environment; per-key tenant identity; rate limiting; OAuth2/OIDC for real users; document-level security per tenant

## Implementation Notes

- **2026-12-08:** the API keys and the local half (security plugin
  disabled, 9200 bound to `127.0.0.1`, bridge-network separation) are
  built as decided. The deployment half is planned, not built:
  `docker-compose.deploy.yml`, the certificates (`make certs`), the
  `nevis_app` user and role, the `OPENSEARCH_USERNAME`,
  `OPENSEARCH_PASSWORD` and `OPENSEARCH_CA_CERT` settings, the rule that an
  `https://` URL requires them, and `make test-deploy-smoke` don't exist
  yet. The deployment itself was cut from scope (design 8.5, 8.6, build
  order step 6).

## References

- `meta/research/2026-12-01-search-api-architecture.md` — sections 8.2, 8.4 and 8.5
- `meta/decisions/ADR-0007-opensearch-single-store.md` — The store being secured
- `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md` — Fail-loudly on missing configuration
