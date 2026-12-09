---
ticket_id: 0060
title: "Documentation Pass: Quick Start, Lean README, Trade-offs, STE"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: epic
status: done
priority: high
parent: ""
tags: [documentation, readme, quick-start, ste, review]
---

# 0060: Documentation Pass: Quick Start, Lean README, Trade-offs, STE

**Type**: Epic
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Make the documentation short, correct and easy to use for a Nevis
reviewer. Add a standalone quick start guide. Cut the README to the
important notes. Move the trade-offs, the known limitations and the future
work to one new document that says what we do next and why. Write the
user-facing documents in ASD-STE100 Simplified Technical English (STE)
where possible. Then verify every claim against the code and a fresh
stack.

## Context

The user asked: "a pass run on the documentation with my preference
towards ASD-STE100 if possible normal steps so a review on this to confirm
everything is accurate to the best of our ability. In addition I'd like a
short quick start guide [...] allowing them to deploy, test and checkout
whatever they want without having to consume the entire document, lets
also keep the document to the point as much as possible and keep only the
important notes (deployment etc.) with a separate document which covers
what we'd like to do next and why trade offs were made."

State on `master` (`3638357`), after epic 0051:

- `README.md` is 250 lines. It mixes reviewer content (diagram,
  trade-offs, limitations, future work) with an API reference (Clients,
  Documents, Search, Errors, Health). The quick start is a section at line
  79.
- `docs/` holds `configuration.md`, `operations.md`, `evaluation.md`,
  `development.md` and `examples.md` (about 560 lines). A rough baseline
  count finds about 36 sentences over 25 words and 39 lines with
  contractions in the README and `docs/`.
- The system explainer (`meta/research/2026-12-08-system-explainer.md`)
  is in STE but describes the code at `63a7846`, before tickets 0052-0059.
- Open documentation comments from the 0056, 0057 and 0059 reviews and
  the full-codebase review are not done (listed per ticket).

## Requirements

- `QUICKSTART.md` at the repository root: start, seed, search, Swagger,
  create and upload, tests, stop and reset, where to look in the code. At
  most 100 lines. Steps first, no theory.
- `README.md` at most 150 lines: what it is, a link to the quick start,
  how to run it, the API at a glance with one example search and its
  response (the brief asks for this), the key limitations, and links
  (the code map moves to `QUICKSTART.md`).
- `docs/api.md`: the API detail that leaves the README (authentication,
  the three endpoints, search rules, errors, health).
- `docs/trade-offs-and-next-steps.md`: each trade-off with its reason and
  cost, the evaluation evidence, all known limitations, and the next steps
  in priority order with the reason for each. Links to the ADRs and the
  evaluation notes.
- STE scope (see "STE scope" below): the README, `QUICKSTART.md`,
  `docs/*.md` and the explainer's changed sections.
- No fact is lost: each fact that leaves the README goes to a named place,
  or is listed as removed with a reason.
- One term for one meaning, from the terms list below, in every document
  in scope.
- An accuracy review on a fresh stack, as its own last ticket.

## Acceptance Criteria

- [x] Tickets 0061-0066 are done.
- [x] `wc -l`: `QUICKSTART.md` at most 100, `README.md` at most 150.
- [x] The STE check finds no sentence over the limits and no contraction
      in the documents in scope, apart from the exceptions listed in the
      validation records.
- [x] The link check over `README.md`, `QUICKSTART.md` and `docs/*.md`
      finds 0 broken links and anchors.
- [x] On a stack after `make clean`, every command in `QUICKSTART.md`,
      `README.md`, `docs/api.md` and `docs/examples.md` gives the
      documented result (IDs and times aside).
- [x] `make check` and `make test-integration` pass on `master`.

## Outcome

Done on 2026-12-08, in lean mode (one review round each, no critical or
major finding left open):

- 0061: `QUICKSTART.md`, 98 lines.
- 0062: `docs/trade-offs-and-next-steps.md`.
- 0063: `README.md` cut to 149 lines; the API detail in `docs/api.md`.
- 0064: STE pass and open review comments on `docs/`; the `make eval`
  default is `meta/evaluation/local`.
- 0065: the system explainer up to date after 0052-0059.
- 0066: accuracy review on a fresh stack. Every documented command run,
  outputs recaptured, 9 wrong claims and 8 review items fixed.
  `make check` (1276 passed, 100%) and `make test-integration` (82
  passed) on the 0066 branch, which holds all of `master`; `make check`
  runs again on `master` at the merge.

Minor comments left open are in each ticket's PR doc (`meta/prs/0061-*`
to `meta/prs/0066-*`).

## Open Questions

- **STE scope (user decision).** Recommendation: the README,
  `QUICKSTART.md`, `docs/*.md` (including the two new files) in full; the
  explainer only where it is out of date; the design and the ADRs not
  rewritten, only fixed where the accuracy review finds a clear factual
  error. Reasons in "STE scope".
- **Decided: the `make eval` default.** `EVAL_RESULTS` defaulted to
  `meta/evaluation/0047`, which holds the runs before per-phrase chunks,
  so a default run overwrote them. The user approved the fix, and 0064
  makes it: the default is now `meta/evaluation/local`, which git ignores,
  and `make eval-report` stops with a message when that folder has no
  runs.
- **Out of scope:** the Swagger text in `app/main.py` and the route
  `summary=` strings are not in STE. Changing them is a code change with
  tests.

## Dependencies

- Blocked by: none (epic 0051 is done)
- Blocks: sending the assignment

## Assumptions

- Lean `/orchestrate` mode: short plans, one review round, blockers only,
  no simplify.
- Documents only. No change to `app/`, `tests/`, `scripts/`, `data/` or
  the compose files. The one `Makefile` change is the `make eval` default
  in 0064 (see Open Questions), with its `.gitignore` entry.
- Tickets 0061-0065 do not use the dev stack. They take command outputs
  from the recorded validations (0057, 0059). Only 0066 runs the stack.
- The dev stack can be reset (`make clean`) in 0066 once the user agrees.

## Technical Notes

| # | Type | Lane | Title | Blocked by |
|---|---|---|---|---|
| 0061 | task | A | Quick start guide (`QUICKSTART.md`) | none |
| 0062 | task | B | Trade-offs and next steps document | none |
| 0063 | task | A | README cut to the point, API detail to `docs/api.md` | 0061, 0062 |
| 0064 | task | B | STE pass and open review comments on `docs/` | none |
| 0065 | task | B | System explainer up to date after 0052-0059 | none |
| 0066 | task | all | Accuracy review on a fresh stack | 0061-0065 |

**Lanes share no files.**

- Lane A: `QUICKSTART.md` (new), `README.md`, `docs/api.md` (new).
- Lane B: `docs/trade-offs-and-next-steps.md` (new),
  `docs/configuration.md`, `docs/operations.md`, `docs/evaluation.md`,
  `docs/development.md`, `docs/examples.md`,
  `meta/research/2026-12-08-system-explainer.md`.
- 0066 touches any of them, after both lanes are merged.

**Merge order:** ticket number. The numbers alternate between the lanes,
so neither lane waits long. 0063 starts after 0061 and 0062 are merged,
because it deletes README sections whose content those two tickets carry.

**Stack turns:** only 0066 (dev stack, user gate for `make clean`, then
`make test-integration`).

### Link contract between the lanes

Each lane keeps these files and anchors, so links across lanes stay
valid. A lane's link check lists a link to the other lane's contract as
`pending` until the merge, not as broken. The list goes in a file for
`link_check.py --pending=`.

| Kept by | Target |
|---|---|
| A | `QUICKSTART.md`, `QUICKSTART.md#where-to-look-in-the-code`; `README.md#how-it-works`; `docs/api.md#authentication`, `#clients`, `#documents`, `#search`, `#errors`, `#health` |
| B | `docs/operations.md#developer-workflow`, `#running-the-stack`, `#health`, `#startup-check`, `#logs`, `#errors-in-detail`; `docs/configuration.md#authentication`, `#document-limits`, `#the-uses-line`; `docs/evaluation.md#the-similarity-threshold`; `docs/examples.md`; `docs/trade-offs-and-next-steps.md#trade-offs`, `#evaluation-evidence`, `#known-limitations`, `#next-steps`, `#deployment` |

Links that move:

- `docs/configuration.md` → `../README.md#documents` becomes
  `api.md#documents` (0064).
- `docs/examples.md` → `../README.md#search` becomes `api.md#search`, and
  `../README.md#known-limitations` becomes
  `trade-offs-and-next-steps.md#known-limitations` (0064).

### Terms (one term for one meaning)

Code, commands, variables and endpoint names stay as they are.

| Use | For | Do not use (outside code) |
|---|---|---|
| the API | the FastAPI service (`api` for the container) | the app, the service |
| create (a client) | `POST /clients` | add, register |
| upload (a document) | `POST /clients/{client_id}/documents` | add, ingest |
| keyword search | the BM25 part of a query | lexical, full-text |
| semantic search | the `neural` part: chunk embeddings and similarity | "by meaning", vector search |
| similarity | the cosine similarity of a chunk and the query | closeness, score (for a cosine) |
| threshold | `SEARCH_DOCUMENT_MIN_SIMILARITY` | cut-off, minimum score |
| summary model | `qwen2.5:1.5b` in Ollama | the LLM, the model (alone) |
| embedding model | MiniLM in ML Commons | the model (alone) |
| uses line, uses phrase | the generated line and each of its phrases | uses expansion (except the variable) |
| stack | the development Compose project | environment |
| test stack | the `nevis-test` project | |
| start, stop, reset | `make up`, `make down`, `make clean` | launch, bring up, spin up, shut down, wipe |
| deploy | run on a server: not built | (do not use for `make up`) |
| startup check | the seven steps before the API serves | bootstrap (in prose) |
| API key | the `X-API-Key` value | token, the key (before first use) |
| token | the chunk unit of the standard analyser: about one English word (added in 0067). Qualify other uses: "subword token" (MiniLM), "the context of 8192 tokens" (summary model), `SUMMARY_MAX_TOKENS` | (do not use for the API key) |

### STE rules used

From ASD-STE100, where possible:

- Descriptive sentences: at most 25 words. Procedural sentences: at most
  20 words, one instruction each, imperative verb first.
- Active voice, simple tenses. No "-ing" verb forms, no phrasal verbs, no
  contractions.
- One term for one meaning (table above).
- Lists for steps and for more than two items.
- Exceptions: technical names (`embedding`, `chunking`, `logging`), code,
  commands, table cells that are not sentences, and quoted API output.
  Each other exception goes in the ticket's validation record with its
  reason.

### Checks used by every ticket

Run in Docker, with the scripts mounted from the session scratchpad:

    docker compose run --rm -v "<scratchpad>/checks:/checks:ro" tools \
      python /checks/ste_check.py <files>
    docker compose run --rm -v "<scratchpad>/checks:/checks:ro" tools \
      python /checks/link_check.py --pending=/checks/pending.txt <files>

- `ste_check.py`: sentence length (`LENGTH`) and contractions
  (`CONTRACTION`) block; `-ing` forms, phrasal verbs and passive voice are
  listed for a read-through. The draft is in the epic's draft folder; the
  first ticket to use it runs it on the baseline and adjusts it. Its final
  source goes into that ticket's validation record.
- `link_check.py`: relative links and `#anchors`, GitHub slugs.
- `wc -l`; a grep for ticket numbers (`\b00[0-9]{2}\b` without `ADR-`) and
  `meta/(tickets|plans|validations)` paths; a grep for the "Do not use"
  terms; `make check`.

## STE scope

| Document | In scope | Reason |
|---|---|---|
| `README.md`, `QUICKSTART.md`, `docs/*.md` | Yes, in full | The reviewer reads these. They are short (about 800 lines in all). |
| `docs/trade-offs-and-next-steps.md` | Yes, written in STE | New. |
| System explainer | Only the stale sections | It is already in STE (0 contractions); 0065 updates its facts. |
| Design doc (2,200 lines) | No | Internal, a working record with ticket history by intent, and just tidied by 0058. A full rewrite costs days and risks new errors. The new trade-offs document gives the reviewer the same reasoning in STE. 0066 fixes clear factual errors only. |
| ADRs | No | Records of decisions at a date. Rewording them changes the record. Dated notes already mark what changed (0058). |
| `meta/` tickets, plans, notes, validations, reviews, PR docs | No | History. |
| Swagger text in `app/` | No | Code with tests; a separate ticket if wanted. |

## Drafting Notes

- `docs/api.md` is in lane A: the README cut and the destination of the
  API detail are one change, so one ticket can prove no fact is lost.
- `docs/examples.md` stays in lane B: its notes are explanation, and 0064
  fixes them with the other `docs/` files.
- The quick start shows only output already recorded (0057 validation).
  New steps (create a client, upload a document) describe the response in
  words. 0066 runs them and adds real output if useful.
- Review comments folded in: 0056 minors 1-6, 0057 minors 1-4 and 10,
  0059's two `docs/operations.md` minors and its explainer comment, the
  full-codebase review's minors on undocumented client rules, the README
  "no `GET`" wording, the unsignposted brief-example tests and the
  "optional summary gates the required upload" suggestion.
- Not taken: 0057's Windows and macOS framing (the docs say Linux or WSL
  Ubuntu, as tested), design 8.7's restart-window figure (a minor figure).

## References

- Request: the user's message for this build step (quoted in Context)
- Review: `meta/reviews/full-codebase-review-2026-12-08.md`
- PR docs: `meta/prs/0052-*` to `meta/prs/0059-*`
- Explainer: `meta/research/2026-12-08-system-explainer.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md`, 8.6,
  8.7, Future Work, Open Questions (build order)
- Decisions: ADR-0001 to ADR-0010
- Evidence: `meta/notes/2026-12-08-0045-*`, `0047-evaluation.md`,
  `0050-per-phrase-uses-chunks.md`; `meta/evaluation/0047/`, `0050/`
