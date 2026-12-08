---
date: "2026-12-08"
type: plan
ticket: "0053"
status: approved
---

# 0053: `make seed` with the README's Example Data (lean plan)

A small script posts `data/seed.json` through the public API: three
clients, then Anika's four documents. `make seed` runs it in the `tools`
container on the `search` network, with the key from `.env`.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Tests first | `tests/unit/test_seed.py` against `httpx.MockTransport`: clients posted in file order with `X-API-Key` (first entry of `API_KEYS`); each document posted to its client's returned ID; one JSON line printed per `201`; a `409` on a client stops before any document and exits `1` with "already holds the seed data … `make clean`"; a `502` on a document exits `1` naming its title and status, with no content in the output; the data file has John Doe (`john.doe@neviswealth.com`, "Advisor at Nevis Wealth", LinkedIn link), Mary Smith's description and Anika's four titles | Red `make check` (`ModuleNotFoundError`), output kept |
| 2. Code and data | `data/seed.json` (`{"clients": [{…, "documents": [{title, content}]}]}`) with the 0050 smoke-test values (`smoke/03`–`09`). `scripts/seed.py`: `main(path, api_url, api_key, transport=None) -> int`, `httpx.Client(timeout=300)` (an upload can take ~50 s), `if __name__ == "__main__"` reads `SEED_API_URL` and `API_KEYS` | Green `make check` |
| 3. Configuration | `docker-compose.seed.yml`: `tools` on `[search]`, `env_file: .env`, `SEED_API_URL: http://api:8000`. `Makefile`: `seed: .env` running `docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json`; `.PHONY` and `make help` line | Before and after: `make help`, `make -n seed`, `docker compose -f docker-compose.yml -f docker-compose.seed.yml config tools` (no stack needed) |

Every command, its output and `(exit N)` go in the PR doc.

## Not done

- No live `make seed` run: the dev stack is in use and already holds this
  data. 0057 runs it on a wiped stack.
- No `SEED_DIR`, synthetic dataset or `make test-eval` (design 7.4, future
  work). No README or design edits (0057, 0058).

## Decisions

- Its own data file, not keys into `data/evaluation/documents.json`: the
  smoke test's bill and garden notes differ from those texts, and the
  README's responses come from the smoke test's.
- A compose override, not a change to the base `tools` service: the test
  and eval overrides already set `tools` networks, and the base stays as
  it is.
- Printing each `201` body gives 0057 the README's `POST` responses
  without extra calls.
- Python with `httpx` (already a dependency), so it's tested and
  type-checked through `tests/` like `scripts/evaluation`.
