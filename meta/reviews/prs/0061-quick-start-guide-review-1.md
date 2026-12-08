---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0061-quick-start-guide"
pr_number: 0061
pr_title: "Quick Start Guide"
review_number: 1
verdict: COMMENT
lenses: [usability, correctness, documentation]
status: complete
---

## Code Review: 0061 - Quick Start Guide

**Verdict:** COMMENT

`QUICKSTART.md` is correct and a cold reader can follow it from start to end. Every command, path, make target and figure matches the `Makefile`, the compose files, `.env.example`, `scripts/seed.py`, `app/` and `data/seed.json`. The `NevisWealth` response is the recorded 0057 output, word for word. The `KEY` and `CLIENT` extractions work on the `.env` format the `Makefile` writes and on the API's compact JSON. The `pension transfer` claim holds: a two-word keyword query needs both words (`2<75%`), and the title has both. All 12 sections are present and in order, in 97 lines, and no "Do not use" term appears in prose. The validation record agrees with itself. No finding is `critical` or `major`. The remaining findings are friction or small STE style points.

Known and accepted, not findings: the step 6 responses and the Swagger labels are not run yet (0066 runs them).

### Cross-cutting themes

- **A second run of step 6** (usability, correctness): the client email is unique, so a second run gets `409`. `CLIENT` is then empty, and the upload goes to `/clients//documents` and gives an unrelated error.
- **Memory with two stacks** (usability, correctness): `make test-integration` starts a second OpenSearch (2 GB heap) and Ollama next to a running stack. The 6 GB figure is for one stack.

### Strengths

- ✅ The steps are in a sound order. Each variable is set before use, and the quoting is correct.
- ✅ The `.env` guard and the first-key extraction match the `Makefile` and `seed.py`.
- ✅ The open 0057 comments are fixed: the Swagger key, the `.env` guard, the test commands, and where the brief's examples are tested.
- ✅ The terms table is followed. Sentences are short, active and have no contractions.

## Findings

| # | Severity | Lens | File:line | Finding |
|---|---|---|---|---|
| 1 | minor | usability, correctness | `QUICKSTART.md:47-51` | A second run of step 6 gets `409`, leaves `CLIENT` empty, and the upload fails with an unrelated error. Say that step 6 works once per stack. |
| 2 | minor | usability, correctness | `QUICKSTART.md:63-66` | `make test-integration` next to a running stack needs more than the stated 6 GB. Suggest `make down` first, or give the figure for two stacks. |
| 3 | minor | usability | `QUICKSTART.md:47-53` | The text says `201`, but `curl -sS` does not show the status. A `401` body looks like a result at a glance. |
| 4 | minor | usability | `QUICKSTART.md:26-29` | `KEY` and `CLIENT` exist only in the current shell. Say to keep the same terminal. |
| 5 | minor | correctness | `QUICKSTART.md:77-79` | "Without make" does not rebuild the API image as `make up` does. With an old image, the stack runs old code. Use `docker compose up -d --build --wait`. |
| 6 | minor | documentation | `QUICKSTART.md:41` | The Swagger step has eight instructions in one paragraph, not a list. Two sentences start with a place, not the verb. |
| 7 | minor | documentation | `QUICKSTART.md:22` | "To start again, run `make clean`, `make up` and `make seed`" has three instructions, and "start" here does not mean `make up` (terms table). It does not say that the models download again. |
| 8 | minor | documentation | `QUICKSTART.md:97` | The guide shows how to read `vm.max_map_count` but not how to set it (`sudo sysctl -w vm.max_map_count=262144`). |
| 9 | suggestion | usability | `QUICKSTART.md:7-14` | `curl` is not in the requirements. Steps 1-8 do not say to run from the repository root. |
| 10 | suggestion | documentation | `QUICKSTART.md:35` | "The response is John Doe" is not exact: the response has one result, the client John Doe. |
| 11 | suggestion | documentation | `QUICKSTART.md:3` | "the search API" differs from the term "the API". |
| 12 | suggestion | documentation | `QUICKSTART.md:71` | "deletes all data, with the summary model and the embedding model": "with" can read as "keeps". |
| 13 | suggestion | documentation | `QUICKSTART.md:87-88` | The code map could use "keyword search" and "semantic search", and name the flows. |
| 14 | suggestion | documentation | `QUICKSTART.md:9,22,95,97` | Four procedural sentences start with a purpose or condition clause, not the verb. Keep them as an exception, or put the verb first. |

## Disposition

Lean mode: only `critical` and `major` findings are fixed. There are none, so nothing changed. Findings 1-14 stay as comments for 0063 or 0066 to take if wanted.
