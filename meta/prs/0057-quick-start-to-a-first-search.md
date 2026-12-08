---
date: "2026-12-08"
type: pr
ticket: "0057"
branch: ticket/0057-quick-start-to-a-first-search
---

# 0057: Quick Start to a First Search, Recaptured Examples

## Summary

The README's Quick start now reaches a first search. It lists the
requirements first, then runs `make up`, `make seed`, and one `curl` for
`NevisWealth` that returns John Doe. It also gives a fallback without make.
The `POST` examples now use the seeded records, and every example response
in the README and `docs/examples.md` was recaptured on a stack rebuilt with
`make clean`, `make up` and `make seed`. The change is docs only.

## Changes

- **Quick start (`README.md`).** What: the requirements come first (Compose
  2.24.4+, GNU make, Linux/WSL, about 4.5 GB of images and 7 GB on disk,
  about 6 GB of memory, `vm.max_map_count` ≥ 262144, a first start of a few
  minutes). Then `make up`, `make seed`, a search with the key read from
  `.env`, Swagger, and the fallback without make (`cp .env.example .env &&
  docker compose up -d --wait` and the seed command). The review fix added a
  clause on the restart window. Why: the old Quick start stopped at `/docs`
  and listed the needs after it. Effect: a reviewer reaches a real result
  in three commands.
- **Examples aligned (`README.md`).** What: `POST /clients` shows the seeded
  John Doe, and a note says that after `make seed` it gets `409` in either
  case of the email. `POST /clients/{client_id}/documents` shows the seeded
  electricity bill under Anika. The search example's IDs come from the
  recapture. Why: the examples and the search results came from different
  data. Effect: all the README's examples are one dataset.
- **`docs/examples.md`.** What: the four searches recaptured. The data is
  `make seed`'s, and the notes are rechecked. This time "address proof"
  returned the bill: the uses line "Proof of payment, proof of address, bill
  summary", cosine 0.948. Why: the earlier run came from
  `data/evaluation/`. Effect: the examples match what a reviewer gets.
- **`docs/configuration.md`.** What: "Don't copy `.env.example`" now says
  that copying it is for local use only, and to use `make env` or a random
  key anywhere else. Why: the fallback copies it.
- **`docs/operations.md`.** What: a `make seed` row; Ollama is "Not
  published" (0054); the `Document save outcome unknown; it may be stored`
  log line (0052). The review fix rewrote the restart caveat in Health and
  corrected startup step 3, which had said "the api waits for it". Why: the
  docs had fallen behind 0052 and 0054, and the validation record disproved
  the claim about waiting.
- **Ticket.** The recapture requirement was reworded: the documents
  response comes from the README's own `curl`, because `make seed` prints
  documents without `content`.

## Tests and validation

There is no code, so the checks are commands. They are all recorded in
`meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md`:

- `make clean`, `make up`, `make seed` (exit 0). Ollama shows `11434/tcp`
  with no host port.
- The Quick start `curl` as written: `200`, John Doe. The four searches all
  match `docs/examples.md`. `holiday in Portugal` returns `[]`.
- The README's `POST /clients`: `409` in either case of the email. The
  README's documents `POST`: `201`, the response pasted in the README. That
  extra bill was then deleted, so the stack again holds exactly
  `data/seed.json` (4 documents, 3 clients).
- Fallback without make, run as written, twice. `/health` was `200` both
  times. The placeholder-key search got `503` at first, inside the restart
  window, and returned John Doe about 30 s later (section 7). `.env` was
  restored, and the real key then searches while the placeholder gets
  `401`.
- `wc -l README.md`: 250 (still 250 after the review fix).
- `make check`: 1268 passed, 100% coverage (exit 0), both before the review
  and after the review fix.

## Review

One round (lean mode). Three reviewers: documentation/usability,
correctness and brief compliance. Verdict COMMENT
(`meta/reviews/prs/0057-quick-start-to-a-first-search-review-1.md`).

- **Open, for the user (major, code):** after a restart on existing data,
  the startup check and `/health` read the embedding model's stored
  `model_state`, which still says `DEPLOYED` from before the stop. Both
  report ready while ML Commons is still redeploying the model, so searches
  and uploads return `503` for about 30 s. This is a bug, not a cache: the
  app caches nothing. The recommended fix is to check the model's runtime
  state through the ML Commons profile API, or a one-text `_predict`, in
  `check_opensearch`, and to poll for the same state in the startup step.
  This needs tests first and a ticket.
- **Fixed (major, docs):** `docs/operations.md` said the api waits for the
  redeploy and understated the window. The Health section and step 3 are
  corrected.
- **Fixed (major for brief compliance, minor for the other two lenses):**
  the README now warns that searches can return `503` for about 30 s after a
  later `make up`. A Known limitations bullet was rewrapped, with the same
  words, to keep the README at 250 lines.
- **Left as comments (minor and suggestion):**
  - The document `curl` after `make seed` stores a second bill, and the
    pasted response is that second upload.
  - "(else `make env`)" is confusing on the path without make, and `cp`
    overwrites an existing `.env`.
  - Windows (WSL) and macOS framing.
  - The Swagger route doesn't show how to print the key.
  - The `make up` row in `docs/operations.md`.
  - The fallback criterion was met only after the window.
  - "address proof" isn't shown working in the README.
  - A rule in `docs/examples.md` is generalised from two runs.
  - Quick start's position on the page.
  - The README names no test command.

## Commits on the branch

- `ca47ea7` Quick start to a first search with recaptured examples (ticket 0057)
- `ef3e9b6` Merge master (0054 complete) into ticket 0057
- Uncommitted, for the orchestrator: the review fix (`README.md`,
  `docs/operations.md`), the review, this PR doc, and the ticket and plan
  status changes.
