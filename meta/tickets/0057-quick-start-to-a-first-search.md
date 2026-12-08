---
ticket_id: 0057
title: "Quick Start to a First Search, Recaptured Examples"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0051"
tags: [readme, seed, documentation]
---

# 0057: Quick Start to a First Search, Recaptured Examples

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Make the README's Quick start reach a first search: requirements first,
`make up`, `make seed`, one search. Add a make-less fallback. Align the
`POST` examples with the seeded data, then re-run every README example on a
stack loaded by `make seed` and paste the real responses.

## Context

Quick start (`README.md:13-24`) stops at `/docs`; the size, memory and
`vm.max_map_count` needs come after it (`README.md:99-104`); plain `docker
compose up` fails without `.env`, and the README discourages copying
`.env.example`. The `POST /clients` example creates
`John.Doe@NevisWealth.com` with no description, while the search example
returns `john.doe@neviswealth.com`, "Advisor at Nevis Wealth". The
examples say their documents come from `data/evaluation/documents.json`,
but the smoke test's bill and garden notes differ from it. (Review major 4.)

## Requirements

- **Requirements first:** Docker with Compose 2.24.4 or later and GNU
  make, on Linux (tested on WSL Ubuntu); about 4.5 GB of images (about
  7 GB on disk), about 6 GB of Docker memory, `vm.max_map_count` at least
  262144, and a first start of a few minutes including a ~1 GB model
  download.
- **Steps:** `make up`, `make seed`, then one `curl` search for
  `NevisWealth` with the key from `.env`.
- **Fallback without make:** `cp .env.example .env && docker compose up -d
  --wait`; the key is then the placeholder `replace-with-a-random-key`,
  for local use only; and the `docker compose … run --rm tools python -m
  scripts.seed` line `make seed` runs. The README's "Don't copy
  `.env.example`" advice (moved to `docs/configuration.md` by 0056) is
  reworded to match.
- **Examples aligned:** `POST /clients` shows the seeded John Doe (and
  says a second run gets `409`); `POST /clients/{client_id}/documents`
  shows the seeded electricity bill under Anika; Example queries say the
  data is `make seed`'s (`data/seed.json`).
- **Recaptured:** on the dev stack after `make clean`, `make up` and
  `make seed`, the `POST /clients` response (from `make seed`'s output),
  the `POST /clients/{client_id}/documents` response (from the README's
  own `curl`, since `make seed` prints documents without `content`) and
  the four searches are pasted as returned (IDs shortened as now). The
  four searches go in `docs/examples.md` (moved there by 0056) and the
  `utility bill` one in the README too. The notes under each search are
  checked against the new responses and 0055's wording; "address proof"
  says whether the bill came back this time.
- **Ollama's address:** `docs/operations.md` says Ollama isn't published
  (0054) and lists 0052's `Document save outcome unknown; it may be
  stored` log line.
- **Fallback checked:** with `.env` set aside, the fallback starts the
  stack, `/health` is `200`, and a search with the placeholder key
  answers; `.env` is then restored.

## Acceptance Criteria

- [ ] Quick start lists the requirements before the first command and
      ends with a search that returns John Doe (read-through and the
      recapture).
- [ ] Every request in the README and `docs/examples.md` was run on the
      reseeded stack, and its response matches the docs apart from IDs
      and times (commands, outputs in the PR doc).
- [ ] The fallback was run as written (commands, outputs in the PR doc).
- [ ] README stays within 200–250 lines; `make check` passes.

## Open Questions

- None for the plan. **User gate at run time:** the recapture runs
  `make clean` on the dev stack, deleting the user's test data; the
  orchestrator asks before that step.

## Dependencies

- Blocked by: 0053, 0056
- Blocks: none

## Drafting Notes

- Lane B. Lean `/orchestrate` mode.
- The `POST` examples use the seeded records rather than a new client, so
  every example in the README is one dataset; the `409` note doubles as
  the duplicate-email example.

## References

- Review: major finding 4, top-5 fix 4; gap table rows 12 and 15
- Tickets: 0053
