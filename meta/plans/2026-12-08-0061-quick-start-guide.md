---
date: "2026-12-08"
type: plan
ticket: "0061"
status: complete
---

# 0061: Quick Start Guide (lean plan)

Write `QUICKSTART.md` in STE from the README's quick start, the
`Makefile`, the compose files and the recorded outputs. Documentation
only, checked by commands. No stack.

## Outline (target about 90 lines)

| Section | Lines | Source |
|---|---|---|
| Title, one sentence, links (README, API, trade-offs) | 4 | new |
| Requirements (list) | 8 | `README.md:81-84`, `docs/operations.md:64-69` |
| 1-3: Start, seed, get the API key | 14 | `Makefile` `up`, `seed`, `.env` |
| 4: Search, with the recorded `NevisWealth` response | 10 | 0057 validation |
| 5: Swagger | 5 | 0057 review minor |
| 6: Create a client, upload a document, search for it | 14 | `docs/api.md` contract; `app/schemas/` |
| 7: Run the tests | 6 | `Makefile`, `tests/integration/test_search.py` |
| 8: Stop or reset | 5 | `docs/operations.md#health`, 0059 |
| Without make | 8 | `README.md:93-97`, `docker-compose.seed.yml` |
| Where to look in the code (table) | 9 | `README.md:61-69` |
| If something fails | 6 | `docs/operations.md` |

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Baseline and tools | Copy the epic's `ste_check.py` and `link_check.py` to the scratchpad; run `ste_check.py` on the current `README.md` to tune it (false positives out); write `pending.txt` from the epic's link contract | Output and final script source in the validation record |
| 2. Write | `QUICKSTART.md` to the outline; commands copied from the `Makefile` and compose files, not retyped | Read-through against the ticket's list |
| 3. Fact check | Each command and each figure mapped to its source (`Makefile` line, compose line, validation section) in a table | Table in the validation record |
| 4. Checks | `wc -l QUICKSTART.md`; `ste_check.py QUICKSTART.md`; `link_check.py --pending=… QUICKSTART.md`; the terms grep; `make check` | Output in the validation record |

## Not done

- No README change (0063 removes its quick start section and links here).
- No stack run: 0066 runs every command on a fresh stack and adds real
  output for step 6 if useful.
- No change to `make seed`, `make env` or the `Makefile`.

## Decisions

- The key goes in a shell variable (`KEY=$(grep '^API_KEYS=' .env | cut
  -d= -f2 | cut -d, -f1)`), so each curl stays short and the Swagger step
  can `echo` it.
- The client ID is read with `grep -o '"id":"[^"]*"' | cut -d'"' -f4`
  (FastAPI's compact JSON), because `jq` is not a stated requirement.
- The fallback without make guards `.env`: `[ -f .env ] || cp .env.example
  .env`, so it never overwrites a key (0057 minor).
- Step 6 uses a new client and a document unrelated to the example
  searches, and runs after the searches, so the example outputs stay
  valid until then.
- The validation record is `meta/validations/2026-12-08-0061-quick-start-guide.md`.
