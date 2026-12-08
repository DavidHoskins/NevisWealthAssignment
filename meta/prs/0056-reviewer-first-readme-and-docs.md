---
date: "2026-12-08"
type: pr
ticket: "0056"
branch: ticket/0056-reviewer-first-readme-and-docs
---

# 0056: Reviewer-First README and `docs/`

## Summary

The README is rewritten for a reviewer, going from 721 lines to 250. It
opens with what the service is, an ASCII diagram, the upload and search
flows, a trade-offs table linked to the ADRs and the design, "Where to look
in the code", and the deliberate extras and what's not built. Then come
Quick start, the three endpoints with examples, Errors, Health, Known
limitations and Future work. Operator detail moved to `docs/`. Ticket
numbers, ticket-dated note links and upgrade notes for old stacks are gone.
Docs only, no code change.

## Changes

- **README top section (new).** What: the two-sentence summary and endpoint
  table; "How it works" with the diagram (api on the `search` and `llm`
  networks, OpenSearch with the ingest and search pipelines, Ollama) and the
  two flows; Trade-offs (ADR-0001, 0003–0009, with 0002 replaced and 0010
  withdrawn); Where to look in the code; Deliberate extras beyond the brief.
  Why: the old README never linked the design or the ADRs, and it reached
  the first API example only at line 265. Effect: a reviewer sees the
  design and its costs first. Every claim was checked against `app/`,
  `docker-compose.yml`, `app/bootstrap/resources/` and the ADRs in review.
- **Moved to `docs/`, content kept:**
  - `docs/configuration.md`: configuration, logging, request IDs, redaction,
    summaries, document limits, the uses line, authentication details.
  - `docs/operations.md`: the developer workflow (`make` table, test stacks,
    volumes), running the stack, Health (the up rules, the restart caveat,
    timeouts, the compose check), the startup check, the log lines, and
    errors in detail.
  - `docs/evaluation.md`: `make eval`, `make eval-report`, and the
    similarity threshold with its evidence (the two evaluation notes).
  - `docs/development.md`: the project rules, the agent workflow, and the
    aiohttp `_retry_connection` upgrade note.
  - `docs/examples.md`: all four example searches with their responses.
    The README keeps the `utility bill` request and response, which shows
    both result item shapes.

  The section-by-section map is in the validation record.
- **README sections kept, trimmed:** Authentication (short), Clients,
  Documents, Search (as corrected in 0055), Errors (table), Health (short),
  Known limitations, Future work, and a "More documentation" line.
- **Removed, and why:**
  - Ticket numbers, the validation link in Example queries, and the
    `meta/tickets|plans|…` paths in the agent workflow: history, not
    something a reader needs.
  - The upgrade notes for stacks started before 0045/0050, including the
    `.env` 0.45 note: no fresh clone has such a stack.
  - "Design 8.3/2.1/8.7": these became the sentences they pointed to, or a
    link to a heading.
  - From Known limitations: the 0049 smoke-test figure, the council tax
    bill's "proof of employment", the second model call's cost (now "two
    model calls" in Trade-offs), the `<document>` escaping sentence, and
    "not in the example run" (that outcome is in `docs/examples.md`).
  - From Future work: "if search latency allows it" and the synonym
    examples.
  - From Health: the separate up/down JSON blocks (one line each now).
  - Small cuts the review noted as unlisted: the email reservation's removal
    with retries (Clients; the stuck-reservation `ERROR` line is in
    `docs/operations.md#logs`), "No threshold removes it" for a wrong use,
    and "split at its commas" for the uses line.
- **Not done here:** Quick start content and the example recapture (0057);
  design and ADR edits, 0052's outcome-unknown log line and 0054's Ollama
  port (0057/0058).

## Tests and validation

No code, so the checks are commands. They are recorded in
`meta/validations/2026-12-08-0056-reviewer-first-readme-and-docs.md`
(baseline, after the edits, and after the review fix):

- `wc -l README.md`: 250, inside 200–250.
- The ticket-number and `meta/(notes|validations|tickets|plans)` grep finds
  nothing in the README apart from ADR names. In `docs/` it finds only the
  two evaluation note links and the `Makefile`'s real default `EVAL_RESULTS`
  path.
- A link check over `README.md` and `docs/*.md` (relative files and
  `#anchors`): 48 links, 0 broken.
- All 17 old README headings are found as headings in the new files.
- `make check`: 1249 passed, 100% coverage (exit 0).

## Review

One round (lean mode) with three lenses: documentation, correctness and
brief compliance. Verdict COMMENT
(`meta/reviews/prs/0056-reviewer-first-readme-and-docs-review-1.md`).

- **Fixed (major, documentation and brief compliance):** the README had no
  example search response, but the brief asks for "README.md with: Example
  search queries and responses". The README now shows the `utility bill`
  request and its real response, a line on `NevisWealth`, and a link to all
  four searches. To stay at 250 lines without dropping facts, three things
  moved to `docs/`: the Health up rules and the restart caveat to
  `docs/operations.md#health`, and the aiohttp note to
  `docs/development.md#dependency-upgrades`. The fix also resolved two
  minor findings: `docs/operations.md#health` now defines "up", and the
  More documentation line now mentions tests.
- **Left as comments (minor and suggestion):**
  - "no `GET` … endpoints" reads as contradicting `GET /search` and
    `/health`.
  - The client search sentence in "How it works" names only email
    analysers.
  - The dense-content limitation applies "digits" to the chunk loss.
  - The Clients failure sentence leaves "reservation" unexplained.
  - "No threshold removes it" was cut.
  - `docs/configuration.md` links the uses line to `#documents`, not
    `#how-it-works`.
  - A few small cuts were missing from the Removed list; they are listed
    above.

## Commits on the branch

- `710bcff` Reviewer-first README and docs/ (ticket 0056)
- Uncommitted, for the orchestrator: the review fix (`README.md`,
  `docs/operations.md`, `docs/development.md`), the validation update, the
  review, this PR doc, and the ticket and plan status changes.
