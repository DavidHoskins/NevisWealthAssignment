---
date: "2026-12-08"
type: pr
ticket: "0053"
plan: meta/plans/2026-12-08-0053-make-seed-with-the-readme-example-data.md
review: meta/reviews/prs/0053-make-seed-with-the-readme-example-data-review-1.md
---

# 0053: `make seed` with the README's Example Data

## Summary

`make seed` loads the README's example data into the running dev stack
through the public API: John Doe, Anika Patel and Mary Smith, then
Anika's four documents. It prints one JSON line per created item, never
the API key or any document's content. A stack that already holds the
data stops at the first client with a `409` and a message pointing to
`make clean`.

## Changes

- **`data/seed.json`** (new). What: the three clients and, under Anika,
  her four documents, with the 0050 smoke-test values. Why: the README's
  search results depend on those exact texts, which differ from
  `data/evaluation/documents.json`. Effect: the README's data is now
  reproducible; 0057 uses it for the Quick start and the recapture.
- **`scripts/seed.py`** (new). What: posts each client, then each
  document to the ID the API returned, with the first key of `API_KEYS`;
  prints each `201` body without `content` as one JSON line; a client
  `409` exits `1` with the recovery message, any other non-`201` exits `1`
  naming the item and status. Why: design 6.1 and 6.6 list it; leaving out
  `content` keeps document text off the terminal (review finding 1).
  Effect: no change to the API; the document lines 0057 copies into the
  README have no `content` field, so the README shows that request's
  content from the data file instead.
- **`docker-compose.seed.yml`** (new). What: puts `tools` on the `search`
  network, reads `.env` (`required: false`, like `api`) and sets
  `SEED_API_URL: http://api:8000`. Why: the base `tools` service can't
  reach `api`; an override leaves it, and the test and eval overrides,
  unchanged. Effect: only `make seed` uses it.
- **`Makefile`**. What: `SEED_COMPOSE`, a `seed: .env` target, `.PHONY`
  and a `make help` line. Effect: `make seed` creates `.env` first if
  missing; no other target changes.
- **`tests/unit/test_seed.py`** (new). Unit tests against
  `httpx.MockTransport`, and a test pinning `data/seed.json` to what the
  README needs.

## Tests and validation

Implementation (recorded in
`meta/validations/2026-12-08-0053-make-seed-with-the-readme-example-data.md`):
tests first, red (`ModuleNotFoundError`), then green, `make check` 1262
passed at 100%; `data/seed.json` equal to the 0050 smoke bodies; `make
help`, `make -n seed` and `config tools` with the override before and
after.

Review fix, run from WSL in `/mnt/f/Nevis-lanes/lane-a`:

```
$ docker compose run --rm tools pytest tests/unit/test_seed.py -q   # tests first
FAILED tests/unit/test_seed.py::test_each_created_body_is_printed_as_one_json_line
FAILED tests/unit/test_seed.py::test_no_output_holds_an_api_key_or_document_content[created]
FAILED tests/unit/test_seed.py::test_no_output_holds_an_api_key_or_document_content[bad_gateway_on_notes]
3 failed, 6 passed in 1.37s
(exit 1)

$ docker compose run --rm tools pytest tests/unit/test_seed.py -q   # after the fix
9 passed in 0.80s
(exit 0)

$ make check
All checks passed!
135 files already formatted
Success: no issues found in 130 source files
TOTAL    1551      0    272      0   100%
1265 passed, 81 deselected in 77.78s (0:01:17)
(exit 0)
```

The tests that cover the rule: `test_no_output_holds_an_api_key_or_document_content`,
over a full run, a client `409` and a `502` on the second document, asserts
neither key nor any document text appears in stdout or stderr.

Coverage is measured on `app/` only (`source = ["app"]`), so the 100%
doesn't include `scripts/seed.py`.

No live `make seed` run: the dev stack is in use and already holds this
data. 0057 runs it on a wiped stack.

## Review

One round (lean), lenses correctness, test coverage and code quality;
verdict COMMENT. Fixed:

- Major: a successful document upload printed the whole `201` body,
  `content` included. Now printed without `content`.
- Major: no test checked the API key is never printed. Added, with the
  content check, on the success, `409` and later-`502` paths.

Left as comments (not blockers: none leaks the key or content):

- Transport errors and timeouts, and a missing environment variable,
  end in a traceback rather than a one-line message.
- The `409` policy is keyed on the `/clients` URL inside `post`; a partial
  seed (a document failed) is reported as "already holds the seed data" on
  rerun.
- Test gaps: the `/clients` guard, the key `.strip()`, a fake error body
  that doesn't echo the request, a cwd-relative seed-file path, document
  texts not pinned, `scripts/` outside coverage.

## Commits on the branch

- `ab65e40` Add make seed with the README's example data (ticket 0053)
- Review fix, review and this document: uncommitted at the time of
  writing, committed by the orchestrator.
