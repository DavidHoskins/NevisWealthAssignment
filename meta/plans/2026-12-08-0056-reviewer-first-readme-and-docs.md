---
date: "2026-12-08"
type: plan
ticket: "0056"
status: approved
---

# 0056: Reviewer-First README and `docs/` (lean plan)

Restructure, don't rewrite the facts: every fact in the README either stays,
moves to `docs/`, or is listed as removed. Documentation only, checked by
commands.

## Target README (about 230 lines)

| Section | Lines | Source |
|---|---|---|
| Title, two-sentence summary, endpoint table | 12 | current |
| How it works: ASCII diagram; ingest flow; query flow | 35 | new, from design 1.1, 3.2, 4 |
| Trade-offs (table: decision, why, cost, ADR link) | 25 | ADR-0001, 0003–0009; 0002 superseded by 0007, 0010 withdrawn; link to the design |
| Where to look in the code | 15 | `app/search/queries.py`, `rrf.py`, `app/services/`, `app/repositories/`, `app/summarizer/ollama.py`, `app/bootstrap/resources/`, `tests/integration/test_search.py`, `test_client_mapping.py` |
| Deliberate extras beyond the brief; not built | 15 | review major 7 and minors (no `GET`, stricter client rules) |
| Quick start | 15 | current (0057 rewrites) |
| Authentication (short) | 8 | current, details to `docs/configuration.md` |
| Clients, Documents (examples, status codes) | 35 | current, trimmed |
| Search, Example queries | 50 | current, as corrected in 0055, ticket numbers out |
| Errors (table only) | 18 | current |
| Health (short) | 8 | current |
| Known limitations (short) | 25 | current, ticket numbers out |
| Future work, More documentation | 15 | current, links to `docs/` |

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Baseline | Script in WSL: list the old README's headings, line count, and every ticket number and `meta/` path | Output in the PR doc |
| 2. `docs/` | `docs/configuration.md`: Configuration, logging, request IDs, redaction, summaries, document limits, `DOCUMENT_USES_EXPANSION`, authentication details, `.env.example`. `docs/operations.md`: the `make` table, running the stack, `vm.max_map_count`, test stacks and volumes, startup check, health internals (with design 8.3 resolved to a sentence), the document save's log lines including 0052's outcome-unknown line. `docs/evaluation.md`: `make eval`, `make eval-report`, the threshold and its evidence (links to the two evaluation notes allowed). `docs/development.md`: project rules and the agent workflow. Ticket numbers and the pre-0045/0050 upgrade notes removed | Read-through |
| 3. README | Write the target structure. If 0054 is merged, the service table drops `11434` | Read-through |
| 4. Checks | Re-run phase 1's script: `wc -l` 200–250; no ticket numbers or `meta/notes|validations|tickets|plans` in the README; only the evaluation note links in `docs/`; a link check over `README.md` and `docs/*.md` (relative files and `#anchors`); old headings each found in the new files or listed as removed; `make check` | Output in the PR doc |

## Not done

- Quick start content and the example responses (0057). Design and ADR
  edits (0058).
- No new facts: anything not in the current README, the design or the ADRs
  stays out.

## Decisions

- Four `docs/` files by reader task (configure, operate, evaluate, develop)
  rather than one long file.
- "Design 8.3/2.1/8.7" references become plain sentences or links to the
  design's headings.
- ASCII diagram (see the ticket). Trade-offs as a table: one row per ADR
  keeps it to 25 lines.
- The README keeps Known limitations' substance (the "address proof"
  reliability above all), shortened, because it's what a reviewer checks
  against the brief.
