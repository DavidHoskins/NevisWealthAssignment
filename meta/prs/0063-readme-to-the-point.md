---
date: "2026-12-08"
type: pr
ticket: "0063"
branch: ticket/0063-readme-to-the-point
---

# 0063: README Cut to the Point, API Detail to `docs/api.md`

## Summary

`README.md` is cut from 250 to 148 lines, in STE. It keeps what a Nevis
reviewer needs: what the system is, the endpoints, the diagram and both flows,
how to run it, the tests, one example search with its recorded response, five
key limitations and links. The API detail moves to a new `docs/api.md`
(166 lines, in STE). The quick start, trade-offs, limitations, future work
and code map are now links to `QUICKSTART.md` and
`docs/trade-offs-and-next-steps.md`. `QUICKSTART.md` takes the six minors from
the 0061 review (98 lines). Documentation only: no change to `app/`, `tests/`,
`scripts/`, `data/`, the `Makefile` or the compose files.

## Changes

- **`README.md` (rewritten).**
  - What: the order the ticket gives. These are the title and a link line,
    the endpoint table (with `GET /health` and `/docs`), How it works, Run
    it, Tests, API at a glance (the `utility bill` search and its recorded
    response), Key limitations and More documentation. Open review minors
    are fixed. "No `GET`" is now "no endpoint reads, changes or deletes one
    client or document". Clients match on name, email and description.
  - Why: the brief asks for a README with setup and example searches. The old
    README mixed that with an API reference and the design reasoning.
  - Effect: the README anchors `#authentication`, `#clients`, `#documents`,
    `#search`, `#errors`, `#health`, `#quick-start`, `#trade-offs` and
    `#known-limitations` are gone. `#how-it-works` stays (link contract).
    Three links in lane B files point at removed anchors. Ticket 0064
    repoints them, so they are correct when both lanes merge.
- **`docs/api.md` (new).**
  - What: Authentication, Clients (with the input rules stricter than the
    brief, from `app/schemas/clients.py`), Documents (with "after
    `make seed`, this request stores a second copy of the bill"), Search,
    Errors and Health. The content comes from the README, unchanged in
    substance.
  - Why: Swagger shows the request and response shapes but not the search
    rules, the upload time or the error format.
  - Effect: it keeps the link contract anchors that lane B and
    `QUICKSTART.md` link to.
- **`QUICKSTART.md` (six minors from the 0061 review).**
  - What: a unique email in step 6 (`date +%s`). Both `POST`s show the status
    code (`-w '\n%{http_code}\n'`). A note says that `KEY` and `CLIENT` exist
    only in the current terminal. The path without make uses
    `docker compose up -d --build --wait`. The guide shows
    `sudo sysctl -w vm.max_map_count=262144`. The reset steps give one
    instruction per sentence and say that the models download again.
  - Why: a second run of step 6 got `409` and left `CLIENT` empty. The text
    promised status codes that the commands did not show.
  - Effect: none outside the file.
- **Validation record**
  `meta/validations/2026-12-08-0063-readme-to-the-point.md` (new): the
  baseline, the fact check of the input rules and the quick start shell, the
  section map, the STE exceptions and the checks.

### Section map (old README to new place)

| Old heading | New place |
|---|---|
| Title, intro, endpoint table | README title, two sentences, endpoint table (links to `docs/api.md`) |
| How it works | README "How it works" (diagram unchanged); detail in `docs/api.md#documents` and `#search` |
| Trade-offs | `docs/trade-offs-and-next-steps.md#trade-offs`; design and ADR links in README "More documentation" |
| Where to look in the code | `QUICKSTART.md#where-to-look-in-the-code` |
| Deliberate extras beyond the brief | `docs/trade-offs-and-next-steps.md`; README "Key limitations", last bullet |
| Quick start | README "Run it" (short); `QUICKSTART.md` steps 1-8 and "Without make". "(else `make env`)" is removed, because `make up` creates `.env` |
| Authentication, Clients, Documents, Search, Errors, Health | `docs/api.md`, same headings; one line each in README "API at a glance" |
| Example queries | README "API at a glance" (`utility bill`); the others in `docs/examples.md` |
| Known limitations | README "Key limitations" (5 bullets); full list in `docs/trade-offs-and-next-steps.md#known-limitations` and `#evaluation-evidence` |
| Future work | `docs/trade-offs-and-next-steps.md#next-steps` |
| More documentation | README "More documentation", with the new files. The notes on each file are removed, because the link names say it |

The full map, by fact group, is in section 3 of the validation record.

## Tests and validation

Documentation with no code, checked by commands (all in the validation
record, and re-run at close):

- `wc -l`: `README.md` 148 (at most 150), `QUICKSTART.md` 98 (at most 100),
  `docs/api.md` 166.
- `ste_check.py README.md docs/api.md QUICKSTART.md`: 0 blocking findings.
  One exception is recorded: `ingest pipeline`, a technical name.
- `link_check.py --pending=…`: 125 links, 0 pending. 3 are broken, the known
  lane B links that 0064 repoints. Every link from the README,
  `QUICKSTART.md` and `docs/api.md` is `ok`.
- No ticket numbers or `meta/(tickets|plans|validations)` paths in the three
  files.
- Each input rule in `docs/api.md` maps to a line in `app/schemas/clients.py`.
  The step 6 body, the `CLIENT` capture with the status line, and the
  `422` cases ran in a `tools` container.
- `make check`: passes (1276 tests, 100% coverage).

Left for 0066 (fresh stack): run every command in the README, `docs/api.md`
and `QUICKSTART.md` after `make clean`.

## Review

One round (lean mode): `meta/reviews/prs/0063-readme-to-the-point-review-1.md`,
with the brief compliance, correctness, documentation and usability lenses.
Verdict: COMMENT, with 0 critical, 0 major, 6 minor and 7 suggestion
findings. Nothing was fixed, because lean mode fixes only blockers. The
correctness lens found no wrong claim.

Comments left, for 0066 to take if wanted:

- Quick start step 6: the non-`201` hint names only `KEY`, and an empty
  `CLIENT` gives a `404` on the upload that does not explain the cause.
- README: "address proof" is a passing test but a known limitation. The
  test uses a fixed uses line, and the README does not say so.
- README: "in any case" is ambiguous. `docs/api.md` says "the case of the
  letters".
- README: one example search only, no decision summary, no full Swagger URL,
  and the API key command is only in `QUICKSTART.md`.
- `docs/api.md`: "a stray email reservation" has no explanation, and "keeps
  the email as it was sent" means the letter case only.
- Chunk size "150 words" here against "150 tokens" in
  `docs/trade-offs-and-next-steps.md`.
- Quick start: repeated step 6 runs add duplicates, and `vm.max_map_count`
  is not kept after a restart.

## Commits on the branch

- `9c738f9` README cut to the point, API reference in docs/api.md, quick start fixes (ticket 0063)
