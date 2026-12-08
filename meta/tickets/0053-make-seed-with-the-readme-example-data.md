---
ticket_id: 0053
title: "make seed with the README's Example Data"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0051"
tags: [seed, makefile, docker, readme]
---

# 0053: `make seed` with the README's Example Data

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `make seed`, which loads the README's example data into the running dev
stack through the public API: John Doe, Anika Patel and Mary Smith, and
Anika's four documents, exactly as the README's examples use them.

## Context

The README's search examples come from data that no command creates: the
0050 smoke test made it by hand with `curl`. Design 6.1 and 6.6 list
`scripts/seed.py` and `make seed`, which don't exist. The `POST /clients`
example creates a different John Doe from the one the search example
returns. (Review major 4.)

## Requirements

- `data/seed.json` holds the three clients and, under Anika, her four
  documents, with the values of the 0050 smoke test
  (`meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`,
  `smoke/03`–`09`): John Doe `john.doe@neviswealth.com`, "Advisor at Nevis
  Wealth", his LinkedIn link; Anika Patel; Mary Smith, "Sent a utility bill
  as proof of her new address"; the electricity bill, passport scan,
  portfolio review and garden notes.
- `scripts/seed.py` posts each client, then each of its documents to the
  ID the API returned, with the first key of `API_KEYS`. It prints each
  `201` body as one JSON line, so the README's responses can be copied
  from its output. Document bodies are printed without `content` (review
  finding 1): the script never prints the key or document text.
- A `409` on a client stops it before any document, exiting `1` with a
  message that the stack already holds the seed data and `make clean`
  starts again (design 7.4). Any other non-`201` exits `1`, naming the item
  and the status, never the document text.
- `make seed` runs it in the `tools` container through a new
  `docker-compose.seed.yml` that puts `tools` on the `search` network and
  gives it `.env` and the API's address. It's listed in `make help`.
- Tests first for the script; the Makefile and compose override are
  checked by commands.

## Acceptance Criteria

- [x] Unit tests (against `httpx.MockTransport`): order of the calls, the
      key header, documents posted to the returned client ID, one JSON line
      per `201`, the `409` stop with its message and exit code, another
      failure's exit code and message without document text.
- [x] A unit test pins `data/seed.json` to what the README's examples need:
      John Doe's lowercase email and description, Mary's description, and
      Anika's four document titles.
- [x] `make help` lists `make seed`; `docker compose -f docker-compose.yml
      -f docker-compose.seed.yml config` shows `tools` on `search` with the
      API address (commands, before and after).
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: 0057 (Quick start and the recapture), 0058 (design 6.1, 6.6, 7.4)

## Assumptions

- The live run of `make seed` is in 0057, on a dev stack wiped with
  `make clean`; the user's dev stack is in use now and already holds this
  data, so `make seed` there would stop at the `409`.

## Drafting Notes

- Lane A. Lean `/orchestrate` mode.
- No `SEED_DIR` and no synthetic dataset: design 7.4's larger seed stays
  future work. 0058 updates the design to say so.
- The data is a separate file, not keys into `data/evaluation/documents.json`:
  the smoke test's bill has an extra "Customer: Ms Anika Patel" and its
  garden notes are one passage, not ten, so the README's results depend on
  these exact texts.

## References

- Review: major finding 4, top-5 fix 4
- Design: 6.1, 6.6, 7.4
- Validation: `meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`
