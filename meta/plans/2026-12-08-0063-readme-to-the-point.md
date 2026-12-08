---
date: "2026-12-08"
type: plan
ticket: "0063"
status: approved
---

# 0063: README Cut to the Point, API Detail to `docs/api.md` (lean plan)

Restructure first, then rewrite in STE. Every fact stays, moves, or is
listed as removed. Documentation only, checked by commands. No stack.

## Target README (about 140 lines)

| Section | Lines | Source |
|---|---|---|
| Title, what it is, link line | 6 | current lines 1-5 |
| Endpoint table | 8 | current; adds `/health`, `/docs` |
| How it works: diagram, upload, search | 32 | current lines 13-44, client sentence fixed |
| Run it | 18 | current lines 79-97, short; `QUICKSTART.md` |
| Tests | 8 | `docs/operations.md` make table |
| API at a glance, `utility bill` example | 35 | current lines 99-216, cut |
| Key limitations (5 bullets) | 12 | current lines 218-234, cut |
| More documentation | 8 | current lines 246-250, with new files |

## Target `docs/api.md` (about 160 lines)

| Section | Source |
|---|---|
| Authentication | `README.md:99-104` |
| Clients | `README.md:106-124`; `app/schemas/clients.py` (stricter rules) |
| Documents | `README.md:126-148`; `README.md:36-39` (uses line) |
| Search | `README.md:150-192` |
| Errors | `README.md:194-210` |
| Health | `README.md:212-216` |

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Baseline | Old README headings, line count, fact groups; `ste_check.py README.md` | Output in the validation record |
| 2. `docs/api.md` | Write it from the README sections above, in STE; add the client input rules from `app/schemas/clients.py` | Read-through; each rule mapped to a schema line |
| 3. README | Write the target structure; fix the 0056 and 0057 minors (see the ticket) | Read-through |
| 3b. `QUICKSTART.md` minors (scope addition) | Fix the six 0061 review minors listed in the ticket: a unique email in step 6, `-w '\n%{http_code}\n'` on the two `POST`s, `--build` without make, the reset steps one per sentence, `sysctl -w` for `vm.max_map_count`, `KEY` and `CLIENT` only in the current terminal | Schema and shell checks in the `tools` container; `wc -l` at most 100; STE check |
| 4. Section map | Each old heading and fact group → new place or "removed, because" | Map in the validation record |
| 5. Checks | `wc -l`; `ste_check.py README.md docs/api.md QUICKSTART.md`; `link_check.py --pending=… README.md QUICKSTART.md docs/*.md`; ticket-number grep; terms grep; `make check` | Output in the validation record |

## Not done

- No change to `docs/` files other than the new `docs/api.md` (lane B).
- No new example outputs: the `utility bill` response is the recorded one
  (0057). 0066 recaptures.

## Decisions

- The README keeps one example search with its response, as the brief
  asks; the other three stay in `docs/examples.md`.
- "Not built" wording: "no endpoint to read, change or delete one client
  or document" instead of "no `GET`".
- The documents example moves to `docs/api.md` and keeps the recorded
  response for Anika's bill, with one sentence: after `make seed`, it
  stores a second copy of the bill. A new client would need output that
  is not recorded yet; `QUICKSTART.md` already shows the new-client path.
- The validation record is
  `meta/validations/2026-12-08-0063-readme-to-the-point.md`.
