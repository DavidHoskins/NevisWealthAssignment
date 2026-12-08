---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0066-accuracy-review-on-a-fresh-stack (7820e2b...HEAD)"
pr_number: 0066
pr_title: "Accuracy Review on a Fresh Stack"
review_number: 1
verdict: COMMENT
lenses: [correctness, brief compliance, documentation]
status: complete
---

## Code Review: 0066 - Accuracy Review on a Fresh Stack

**Verdict:** COMMENT

No `critical` or `major` finding. The recaptured outputs in `README.md`,
`QUICKSTART.md`, `docs/api.md` and `docs/examples.md` match the validation
record field by field (IDs, `client_id`, `created_at`, summaries, the uses
line, 0.655 and 0.285 from score = (1 + cosine) / 2, and which items each
result holds). The recorded `_simulate` supports "150 tokens". The restart
figures match 0059 sections 1.3 and 4.2. Together, the README,
`QUICKSTART.md` and `docs/` meet every deliverable in the brief. What is
left is 8 minor findings and 4 suggestions: wording precision, line wraps,
terms slips and one leftover "150-word" in the design overview.

Diff: `git diff 7820e2b...HEAD`, without `meta/validations` (the validation
record was read directly as evidence). Lean mode: one round; only
`critical` and `major` findings are fixed.

### Cross-Cutting Themes

- **The chunk unit** (flagged by: correctness, documentation). The design
  overview (line 46) still says "150-word chunks". "A token is one English
  word, or one CJK character" reads as an exact rule. `_simulate` used
  synthetic words, and the standard analyser also splits numbers and
  hyphens. "CJK" is not explained. The README and the trade-offs document
  say "about 150 English words", which is safer.
- **Exact figures from polled measurements** (flagged by: correctness).
  "the first 8 s" where 0059 measured "about 8 s".

### Strengths

- ✅ Every recaptured response matches the record: README and examples
  `utility bill` (3.5, 3.6), `address proof` with Mary Smith only (3.6),
  the `docs/api.md` upload (3.12), the John Doe ID (3.4).
- ✅ The order of the recorded searches keeps the examples clean: they ran
  before the step 6 upload and the second copy of the bill.
- ✅ The `_simulate` output (3.8) gives 150 analyser tokens per chunk with a
  30-token overlap, for words and for CJK characters.
- ✅ Every place that gives the restart window now splits it the same way
  (24 s until OpenSearch answered, then about 17 s for the load, about 40 s
  in all; 8 s of a stale `DEPLOYED`). The old "15-20 s" is gone.
- ✅ `QUICKSTART.md` step 6 hints match the record (`401`, `409`, and
  `POST /clients//documents` gives `404` `Not Found`); 98 lines.
- ✅ "address proof" is reported honestly: this run (0.285, no bill) and the
  earlier run (0.948, bill found), as observations, with the README linking
  to Key limitations.
- ✅ "does not change the stack from `make up` or its data" removes the
  ambiguity next to the test and eval stacks.
- ✅ README 149 lines, `QUICKSTART.md` 98; no ticket numbers or `meta/`
  paths in the user-facing documents.

### Brief checklist (brief compliance lens)

| Brief deliverable | Where |
|---|---|
| Source code in a repository | `app/`, `tests/`, `scripts/` |
| docker-compose for reproducibility | `docker-compose.yml`, README "Run it", `QUICKSTART.md` "Without make" |
| Tests for core logic and edge cases | README "Tests", `QUICKSTART.md` step 7, `tests/integration/test_search.py` (the brief's examples) |
| README setup instructions | README "Run it", `QUICKSTART.md` |
| README example queries and responses | README `utility bill` with its response, one line each for the brief's two examples, `docs/examples.md` |
| API documentation | Swagger `/docs`, `docs/api.md` |
| REST conventions and HTTP codes | `docs/api.md` Errors (RFC 9457) |
| Extended model responses | `summary`, the `type` envelope in search results |
| Client search on email, name, description | `NevisWealth` → John Doe, shown |
| "address proof" → utility bill | Documented as not reliable: `docs/examples.md`, Key limitations, trade-offs hit rates |
| Optional summary | `docs/api.md` Documents |
| Deployment (a plus) | Not built; stated clearly |
| Design choices and trade-offs, limitations | `docs/trade-offs-and-next-steps.md`, README Key limitations |

## Findings

| # | Severity | Lens | File:line | Finding |
|---|---|---|---|---|
| 1 | minor | correctness, documentation | `meta/research/2026-12-01-search-api-architecture.md:46` | Design overview still says "150-word chunks"; section 2.4 now says 150 tokens |
| 2 | minor | correctness | `docs/operations.md:90-91` (also explainer :590, design :2129) | "the first 8 s" is exact; 0059 measured about 8 s with 2-3 s polling |
| 3 | minor | documentation, correctness | `docs/api.md:79`, `docs/operations.md:183-184`, explainer :1105 | "A token is one English word, or one CJK character" is too absolute (numbers, hyphens); "CJK" not explained |
| 4 | minor | documentation | `docs/api.md:78-81` | "It also makes" now follows "a token"; the paragraph is not re-wrapped |
| 5 | minor | documentation | `docs/operations.md:88-92` | Paragraph not re-wrapped; "the model" alone (terms table: embedding model) |
| 6 | minor | documentation | `docs/trade-offs-and-next-steps.md:73-74` | Ragged line break after the chunk-size edit |
| 7 | minor | documentation | `meta/research/2026-12-08-system-explainer.md:1386-1388` | "the model" alone (summary model); "Example queries" names a page title, not the file |
| 8 | minor | brief compliance | `README.md:114-116` | The README states the brief's `address proof` example fails in the recorded run with no success rate; the rates are only in the trade-offs document |
| 9 | suggestion | brief compliance | `README.md:98-100` | The only full example response is `utility bill`, not one of the brief's examples |
| 10 | suggestion | brief compliance | `QUICKSTART.md:56` | "Fix the cause" does not say it is the cause of the create command's status |
| 11 | suggestion | brief compliance | `README.md:7-8` | The top navigation omits Example queries |
| 12 | suggestion | documentation | `meta/tickets/0060-documentation-pass-epic.md` (terms table) | "token" now means the chunk unit; the terms table lists it only as Do-not-use for the API key |

## Inline Comments

### `meta/research/2026-12-01-search-api-architecture.md:46` — Design overview still says "150-word chunks"
**Severity**: minor | **Confidence**: high | **Lens**: correctness, documentation

🔵 Outside the diff hunks. This change fixed design 2.4 to "150 tokens
(about 150 English words)", and ticket item 2 asks every document to agree.
Suggestion: "150-token chunks (about 150 English words)".

---

### `docs/operations.md:90` — "the first 8 s" states an exact figure
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

🔵 0059 section 1.3: the stored record read `DEPLOYED` at 21:45:05, :08 and
:10 and `DEPLOYING` at :13, from 2-3 s polling. The 0059 findings, the old
text and the ticket say "about 8 s". The same phrasing is in explainer 3.5
(line 590) and design 8.7 (line 2129). Suggestion: "For about the first
8 s of the load".

---

### `docs/api.md:79` — Token definition too absolute; "CJK" not explained
**Severity**: minor | **Confidence**: medium | **Lens**: documentation, correctness

🔵 The standard analyser also makes tokens from each number group and
splits hyphenated words: the bill's "4417 2290 18" is three tokens. The
`_simulate` check (3.8) used synthetic words `w1 … w300` and CJK
characters. Also in `docs/operations.md` 183-184 and explainer line 1105.
Suggestion: "A token is about one English word (the standard analyser),
or one character in Chinese, Japanese or Korean."

---

### `docs/api.md:78` — "It also makes" points at "a token"; ragged wrap
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 Suggestion: "The ingest pipeline also makes one chunk for each uses
phrase.", then re-wrap lines 78-82.

---

### `docs/operations.md:88` — Not re-wrapped; "the model" alone
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 Line 91 holds only "`DEPLOYED`." Suggestion: re-wrap 88-94; "Searches
and uploads need the embedding model".

---

### `docs/trade-offs-and-next-steps.md:73` — Ragged line break
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 Line 74 holds only "sends only plain text.". Suggestion: re-wrap the
Decision bullet.

---

### `meta/research/2026-12-08-system-explainer.md:1386` — "the model" alone; vague reference
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

🔵 Suggestion: "In the run recorded in `docs/examples.md` (0066), the
summary model gave the bill ...".

---

### `README.md:114` — The brief's `address proof` example shown only as a failure
**Severity**: minor | **Confidence**: high | **Lens**: brief compliance

🔵 The Key limitations bullet (124-126) says only that it "does not work
each time". The hit rates (about 4 in 10, 6 of 6, 2 of 3) are only in
`docs/trade-offs-and-next-steps.md` line 246. A reviewer who reads only the
README may think the semantic use case does not work. Suggestion: give the
observed rates in the Key limitations bullet, and say that the integration
test checks the path with a fixed uses line, within 150 lines.

---

### `README.md:98` — The full example is not one of the brief's
**Severity**: suggestion | **Confidence**: medium | **Lens**: brief compliance

🔵 Suggestion: show `NevisWealth` and its one-line response first, or say in
the lead-in that the brief's examples, with full responses, are in Example
queries.

---

### `QUICKSTART.md:56` — "Fix the cause" is vague
**Severity**: suggestion | **Confidence**: medium | **Lens**: brief compliance

🔵 `docs/api.md` documents a different `404` detail (`Client not found`).
Suggestion: "Fix the cause of the status of the first command."

---

## General Findings

- 🔵 **Brief compliance** (suggestion): `README.md:7-8`, the top navigation
  links Quick start, API, Trade-offs, Configuration and Operations, not
  `docs/examples.md`. Adding it costs no line.
- 🔵 **Documentation** (suggestion): the epic's terms table has no row for
  "token" as the chunk unit; it lists "token" only as Do-not-use for the API
  key. A future terms grep for "token" flags the correct uses.

## Per-Lens Results

### Correctness

**Summary**: The recaptured outputs match the record field by field; the
similarities follow from the recorded scores; the prose notes agree with the
responses. `_simulate` (3.8) supports 150 analyser tokens per chunk (title
plus 149 words, then w120-w269, then w240-w300; the same for CJK). The
restart figures match 0059 1.3 and 4.2 (restart 22:00:01, OpenSearch
answers 22:00:25, `200` at 22:00:42; 24 + 17 = 41, "about 40"). The keyword
claim for the bill holds against `app/search/queries.py` (`2<75%`). One
factual miss: design line 46.

**Comments**: findings 2 and 3 above. **General**: finding 1.

### Brief compliance

**Summary**: Every brief deliverable is met (checklist above); no command
fails as written. The recaptured outputs agree across the four documents.
The points left are about presentation of the brief's two examples.

**Comments**: findings 8, 9, 10. **General**: finding 11.

### Documentation

**Summary**: The fixes hold together: the restart figures, the chunk unit,
the recaptured outputs, the line limits (149 and 98), and no ticket numbers
or `meta/` paths in the user-facing documents. Small slips: a pronoun, two
wraps, the token definition, terms slips, the design leftover.

**Comments**: findings 3, 4, 5, 6, 7. **General**: findings 1 and 12.

## Fixes in this round

None. No `critical` or `major` finding; in lean mode the minors and
suggestions stay as comments.
