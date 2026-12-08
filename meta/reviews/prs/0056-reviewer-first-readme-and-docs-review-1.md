---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0056-reviewer-first-readme-and-docs (36bdc6f...710bcff)"
pr_number: "0056"
pr_title: "Reviewer-first README and docs/"
review_number: 1
verdict: COMMENT
lenses: [documentation, correctness, brief-compliance]
status: complete
---

## Code Review: 0056 - Reviewer-first README and docs/

**Verdict:** COMMENT

The restructure works for a reviewer: the README opens with what the service
is, an accurate diagram, the upload and search flows, a trade-offs table
linked to the right ADRs and a code map; operator detail sits in four
task-based `docs/` files, and all 48 relative links resolve. Every factual
claim checked against `app/`, `docker-compose.yml`, the bootstrap resources
and the ADRs is correct. One major finding, raised by two lenses: the README
no longer held any example search response, which the brief names as a
README deliverable. It was fixed in this round (see "Fixes" below). The rest
are minor wording points and stay as comments (lean mode).

### Cross-Cutting Themes

- **Example search responses moved out of the README** (flagged by:
  documentation, brief-compliance) - the brief's "README.md with: Example
  search queries and responses" was met only by `docs/examples.md`. Fixed.

### Strengths

- ✅ The diagram matches `docker-compose.yml`: api on `search` and `llm`, opensearch only on `search`, ollama only on `llm`, api bound to `127.0.0.1:8000`.
- ✅ The upload flow matches `app/services/documents.py` (client check, summary, uses line, save with `refresh=wait_for`); the chunking (title + content, then one chunk per uses phrase) matches `documents-ingest.v3.json`.
- ✅ The search flow matches `app/services/search.py`, `app/search/queries.py` and `app/search/rrf.py`.
- ✅ Every trade-off row links an existing ADR with a matching title; ADR-0002 is shown as replaced and ADR-0010 as withdrawn.
- ✅ Every path in "Where to look in the code" exists and does what it says.
- ✅ "Design 8.3/2.1/8.7" references are resolved into sentences or a working heading link.
- ✅ Moved text was corrected where the old text was wrong ("title and content" chunks).
- ✅ The validation record maps every old section to its new place and lists what was removed; all 17 old headings are found again.
- ✅ Known limitations keeps the honest admission that the brief's "address proof" example isn't met reliably, with figures.

### General Findings

- 🔵 **Documentation** (suggestion): a few small cuts are not in the validation's Removed list: the "email reserved first, then the client saved, removal retried" detail (Clients), "No threshold removes it" (Known limitations), and "split at its commas" (Documents).

## Inline Comments

### `README.md:176-181` - Example search queries and responses moved out of README.md
**Severity**: major | **Confidence**: high | **Lens**: brief-compliance, documentation

The brief's deliverables say "README.md with: Example search queries and
responses". The README's Example queries section was a single prose sentence
with no request and no JSON response; all four searches were only in
`docs/examples.md`, which was also the only place to see the shape of a
result item. The approved plan kept "Search, Example queries" in the README
(~50 lines), and ticket 0057 expects the searches there. Suggestion: keep at
least one real request and response in the README (`utility bill` shows both
item shapes), the rest in `docs/examples.md`, trimming elsewhere to stay
within 250 lines.

**Status: fixed** (see Fixes).

---

### `README.md:75-77` - "no `GET` ... endpoints" contradicts `GET /search` and `GET /health`
**Severity**: minor | **Confidence**: high | **Lens**: correctness

Meant: no endpoint reads a single client or document back. Suggested: "no
endpoints to read, update or delete a client or document".

---

### `README.md:41-44` - Client search sentence implies only emails get prefix and fragment matching
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

`client_query` also matches `full_name.prefix`, `full_name.trigram`, fuzzy
`full_name` and `description`. The detailed Search section is correct.

---

### `README.md:223-226` - Merged dense-content limitation applies "digits" to the chunk-folding loss
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

"Digits" qualified only the summary-context refusal; the ~40% loss near the
cap was stated for CJK and emoji. Keep the two qualifiers apart.

---

### `README.md:116-119` - Clients failure sentence is a fragment; "reservation" unexplained
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The README never says the email is reserved before the client is saved, and
the "reservation removed, with retries" detail was dropped without being
listed as removed.

---

### `README.md:211-220` - Uses-line limitations lose "no threshold removes it"; "the example run" unlinked
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The "example run" mention was removed in the fix round (its outcome is in
`docs/examples.md`); "no threshold removes it" remains cut.

---

### `docs/operations.md:77-85` - Health section refers to "up" without defining it
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The up/down rules lived only in the README. Resolved as a side effect of the
fix: the rules moved to the top of `docs/operations.md#health`.

---

### `README.md:245-248` - How to run the tests isn't findable from the README
**Severity**: minor | **Confidence**: medium | **Lens**: brief-compliance

Resolved as a side effect of the fix: the Operations link now reads
"(`make`, tests, the stack, startup check, logs)".

---

### `docs/configuration.md:124-125` - Uses-line link points to a README section that no longer explains it
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

Link to `../README.md#how-it-works` instead of `#documents`.

## Fixes (round 1)

- **README Example queries:** one real request and response (`utility bill`:
  Mary Smith as a client item, the electricity bill as a document item, taken
  verbatim from `docs/examples.md`), then one line on `NevisWealth` and a
  link to all four searches.
- To stay at 250 lines, no fact dropped:
  - Health: the up rules and the `A dependency is down` detail moved to the
    top of `docs/operations.md#health`; the README keeps the 200/503 bodies.
  - The "just after an OpenSearch restart" limitation moved to
    `docs/operations.md#health`.
  - The aiohttp `_retry_connection` limitation moved to
    `docs/development.md#dependency-upgrades`.
  - "not in the example run" removed from the first limitation; the run is
    described in `docs/examples.md`.
  - More documentation reflowed to three lines (and "tests" added).
- Checks re-run: README 250 lines; no ticket numbers; 48 links, 0 broken;
  17 old headings found; `make check` passes (1249 passed, 100% coverage).

## Per-Lens Results

### Documentation

**Summary**: The restructure works well for a reviewer; operator detail is in
four task-oriented `docs/` files; 48 links resolve. Main gap: no example
search responses in the README. Other findings small.

**Comments**: README.md:176-181 (major); docs/operations.md:77-85 (minor);
docs/configuration.md:124-125 (suggestion); README.md:116-119 (minor);
README.md:211-220 (minor).

**General Findings**: small cuts missing from the Removed list (suggestion).

### Correctness

**Summary**: The diagram, networks, flows, every ADR number and link, every
code path and the trade-off costs are correct; moved facts keep their
meaning. Three minor wording issues.

**Comments**: README.md:75-77, README.md:41-44, README.md:223-226 (all minor).

### Brief compliance

**Summary**: Setup, API documentation (Markdown and Swagger), trade-offs
linked to ADRs, limitations and future work are all met. The README's
example search queries and responses had moved to `docs/` only.

**Comments**: README.md:176-181 (major); README.md:245-248 (minor).
