---
date: "2026-12-08"
type: plan
ticket: "0057"
status: approved
---

# 0057: Quick Start to a First Search, Recaptured Examples (lean plan)

Rewrite Quick start, align the `POST` examples with `data/seed.json`, then
rebuild the dev stack, seed it and paste the real responses. Documentation
and live commands; no code.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Quick start | Requirements list first (see ticket); `make up`; `make seed`; `curl -H "X-API-Key: $(grep API_KEYS .env | cut -d= -f2)" 'http://127.0.0.1:8000/search?q=NevisWealth'`; `/docs` and **Authorize**; "Without make" with the fallback and the seed command; the `.env.example` advice in `docs/configuration.md` reworded | Read-through |
| 2. Examples aligned | `POST /clients`: John Doe as seeded, plus "after `make seed` this email is taken: `409`". `POST /clients/{client_id}/documents`: the seeded electricity bill under Anika. Example queries: data from `make seed` (`data/seed.json`), not `data/evaluation/` | Read-through |
| 3. Recapture (stack turn, **user gate**: wipes the dev stack) | WSL script: `make clean`, `make up`, `make seed` (its JSON lines give the `POST` responses), the four searches with status codes; paste into the README, IDs shortened; re-check each note under a search, including whether "address proof" returned the bill this time | Every command and output in the PR doc |
| 4. Fallback | `make down`; `.env` moved aside; `cp .env.example .env && docker compose up -d --wait`; `curl /health`; one search with the placeholder key; `docker compose down`; `.env` restored; `make up` | Outputs in the PR doc |
| 5. Checks | `wc -l README.md` within 200–250; every `curl` in the README matched to a recorded output; `make check` | Output in the PR doc |

## Not done

- No change to `make seed` or its data (0053); a mismatch found here goes
  back to lane A as a finding.
- No design edits (0058).

## Decisions

- The fallback uses the placeholder key on purpose (one command, local
  only); the README says to use `make env` for anything else.
- The fallback check runs on the dev project after the recapture, with
  `.env` restored afterwards, since ports 8000 and 9200 rule out a second
  stack beside it.
- "address proof" varies by upload; the README states what this run gave
  rather than re-running until the bill appears.
