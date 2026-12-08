---
date: "2026-12-08"
type: pr
ticket: "0061"
branch: ticket/0061-quick-start-guide
---

# 0061: Quick Start Guide

## Summary

A new `QUICKSTART.md` at the repository root (97 lines, in STE). It is a standalone guide for a reviewer. It covers the requirements, then eight steps: start, load the example data, get the API key, search, Swagger, create a client and upload a document, run the tests, and stop or reset. After the steps come the commands without make, a code map and a short list of fixes for failures. Documentation only: no change to `app/`, `tests/`, `scripts/`, `data/`, the `Makefile` or the compose files.

## Changes

- **`QUICKSTART.md` (new).**
  - What: the 12 sections the ticket lists, in its order. Commands come from the `Makefile` and the compose files. The only output shown is the recorded `NevisWealth` response (0057 validation). Step 6 describes its responses in words.
  - Why: the quick start was a README section. To find the tests, the Swagger key, the create and upload calls and the code map, a reviewer had to read the whole README. It also fixes the open 0057 review comments: the Swagger key, the `.env` guard on the path without make, the test commands, and where the brief's examples are tested.
  - Effect: 0063 removes the README's quick start section and links here. The code map moves here from the README (link contract anchor `#where-to-look-in-the-code`). Three links are pending in the link contract: `docs/api.md` (0063), and `docs/trade-offs-and-next-steps.md` and its `#deployment` anchor (0062).
- **Check-script tuning (session scratchpad, not in the repository).**
  - What: the epic's draft `ste_check.py` and `link_check.py` were tuned on the README baseline and on a fixture.
    - `ste_check.py`: it finds contractions with a curly apostrophe. `PASSIVE` skips words that only look like participles (`open`, `then`, `between`). `ING` allows the nouns `meaning`, `reasoning` and `warning`. Seven more imperative verbs get the procedural limit.
    - `link_check.py`: it skips links in inline code and reports a link outside the repository as broken instead of crashing. `pending.txt` takes comments, and the label is now `pending (link contract)`.
    - `pending.txt` (new) holds the epic's link contract.
  - Why: the draft gave false passives, missed `doesn’t`, and crashed on a link that resolves outside the repository.
  - Effect: tickets 0062-0066 use the tuned scripts. Their final source is in the validation record.
- **Validation record** `meta/validations/2026-12-08-0061-quick-start-guide.md` (new): the baseline, the tuning, a fact-check table (each command and figure with its source), and the checks.

## Tests and validation

Documentation with no code, checked by commands (all in the validation record):

- `wc -l QUICKSTART.md`: 97 (at most 100).
- `ste_check.py QUICKSTART.md`: clean, 0 blocking findings, no exceptions.
- `link_check.py --pending=…`: 10 links, 0 broken, 3 pending (link contract).
- No ticket numbers or `meta/` paths. The terms grep finds only the code path `app/bootstrap/resources/`.
- Each command and figure is mapped to its source. The shell extractions (`KEY`, `CLIENT`), the `.env` guard and both request bodies were run in a `tools` container.
- `make check`: passed (1276 tests, 100% coverage), and passed again at close.

Left for 0066 (fresh stack): the step 6 responses, the upload time, the `pension transfer` search, the Swagger labels, and every other step after `make clean`.

## Review

One round (lean mode): `meta/reviews/prs/0061-quick-start-guide-review-1.md`, with the usability, correctness and documentation lenses. Verdict: COMMENT, with 0 critical, 0 major, 8 minor and 6 suggestion findings. Nothing was fixed, because lean mode fixes only blockers.

Comments left, for 0063 or 0066 to take if wanted:

- A second run of step 6 gets `409` and leaves `CLIENT` empty.
- Two stacks at once need more than 6 GB.
- The curls do not show status codes.
- The variables exist only in the current shell.
- "Without make" does not rebuild the API image.
- STE style points: the Swagger step is a paragraph, not a list; "To start again" has three instructions; some sentences put a clause before the verb; and some wording is not exact.

## Commits on the branch

- `9b64ecd` Add short quick start guide (ticket 0061)
