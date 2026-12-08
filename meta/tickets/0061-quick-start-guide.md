---
ticket_id: 0061
title: "Quick Start Guide"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0060"
tags: [documentation, quick-start, ste]
---

# 0061: Quick Start Guide

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Write `QUICKSTART.md` at the repository root: a short, standalone guide.
A reviewer can start the stack, load the example data, search with curl
and in Swagger, create a client, upload a document, run the tests, stop or
reset the stack, and find the important code. They do not need to read any
other document. Written in STE.

## Context

The quick start is now a section of the README (`README.md:79-97`). It
reaches a first search, but the reviewer must read the README to find the
tests, Swagger's key, the create and upload calls, and the code map. Open
comments from the 0057 review: the Swagger route does not show how to print
the key; "(else `make env`)" is confusing on the path without make; `cp
.env.example .env` overwrites an existing `.env`; the README names no test
command; the README's upload example, run after `make seed`, stores a
second bill. The full-codebase review: the brief's example tests run only
in `make test-integration`, and nothing says so.

## Requirements

- At most 100 lines. Numbered steps, one command or one instruction each.
  No theory: one line on what the system is, then links.
- Sections, in this order:
  1. **Requirements:** Docker with Compose 2.24.4 or later, GNU make,
     Linux (tested on WSL Ubuntu), about 4.5 GB of images (about 7 GB on
     disk), about 6 GB of Docker memory, `vm.max_map_count` at least
     262144 (with the command that shows it), a first start of a few
     minutes with a download of about 1 GB.
  2. **Start:** `make up`. Say what it does in one sentence and when it
     returns.
  3. **Load the example data:** `make seed`: three clients, four
     documents. A second run gets `409`.
  4. **Get the API key:** one command that reads the key from `.env` into
     `KEY`, and `echo "$KEY"` for Swagger.
  5. **Search:** the `NevisWealth` curl with `$KEY` and its recorded
     response (0057 validation). Links to the other example searches in
     `docs/examples.md`.
  6. **Swagger:** open `http://127.0.0.1:8000/docs`, press
     **Authorize**, paste the key, use **Try it out**.
  7. **Create a client and upload a document:** a new client (not a seeded
     one, so no `409`), then one upload to it. The client ID comes from the
     first response with a shell command, not `jq`. The response is
     described in words (status, fields, the upload time), not invented.
     Say that this adds data, so later searches can differ from
     `docs/examples.md`.
  8. **Run the tests:** `make check` (no stack needed) and `make
     test-integration` (its own stack; the brief's two examples are in
     `tests/integration/test_search.py`).
  9. **Stop or reset:** `make down` keeps the data, and a later `make up`
     waits until the embedding model is loaded again. `make clean` deletes
     all data and models.
  10. **Without make:** create `.env` from `.env.example` only if `.env`
      does not exist, start with `docker compose up -d --wait`, seed with
      the compose command `make seed` runs. The API key is then
      `replace-with-a-random-key`: for local use only.
  11. **Where to look in the code:** a short table (from the README's
      current list).
  12. **If something fails:** `make logs`, `make ps`, `503` from searches
      just after a restart of OpenSearch, `vm.max_map_count`. Links to
      `docs/operations.md`.
- No hosted instance exists. Say so in one sentence and link
  `docs/trade-offs-and-next-steps.md#deployment`.
- STE and the epic's terms list. Commands as code blocks.

## Acceptance Criteria

- [x] `wc -l QUICKSTART.md` is at most 100.
- [ ] Each step above is present; each procedural sentence has one
      instruction. (Steps present; line 22 has three instructions in one
      sentence: review 1 minor 7, left as a comment.)
- [x] The STE check on `QUICKSTART.md` has no blocking finding; the
      listed findings were read and each kept one has a reason.
- [x] The link check has 0 broken links (links to lane B's contract are
      `pending`).
- [x] Each command was checked against the `Makefile`, the compose files
      and the 0057 and 0059 validation records; each shown output is a
      recorded output.
- [x] `make check` passes.

## Open Questions

- None for the plan. 0066 runs every command on a fresh stack.

## Dependencies

- Blocked by: none
- Blocks: 0063, 0066

## Drafting Notes

- Lane A. Lean `/orchestrate` mode.
- A separate file at the root, not a README section, so the reviewer finds
  it in the file list and the README stays short.
- "Where to look in the code" moves here from the README (the README
  links to it), because the reviewer uses it while trying the API.
- The new client and document use data that does not match the example
  searches (for example a pension transfer note), so `docs/examples.md`
  stays close to true after step 7.

## References

- `README.md:61-97`; `Makefile`; `docker-compose.yml`;
  `docker-compose.seed.yml`; `data/seed.json`
- `meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md`
- `meta/prs/0057-quick-start-to-a-first-search.md` (Review)
- Epic 0060: terms, STE rules, checks, link contract
