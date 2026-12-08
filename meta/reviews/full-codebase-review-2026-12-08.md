---
date: "2026-12-08"
type: pr-review
skill: review-pr
target: "Whole codebase, master @ 63a7846 (diff from the empty tree)"
verdict: send after fixing the README's account of document search, and making the README reviewer-first
lenses: [correctness, security, test-coverage, architecture, code-quality, documentation, usability, brief-compliance]
status: complete
---

# Whole-codebase review: Nevis Search API

**Verdict: send after fixing X.** X is mainly the README: (1) its explanation of how
documents are selected (the "utility bill" example and the "keywords don't bring it back"
claim) is wrong against `app/search/queries.py`; (2) it has no short architecture and
trade-offs overview, doesn't link the ADRs, and buries the API under about 300 lines of
operator detail and internal ticket numbers. Two small code fixes are also worth making
before sending: the duplicated `get_documents` dependency and the document save's separate
error handling. Nothing is critical. The code itself is correct, secure for local use and
well tested.

Scope: `app`, `tests`, `scripts`, `Dockerfile`, the three compose files, `Makefile`,
`pyproject.toml`, `.env.example` and `README.md` (17,698 diff lines, 150 files), judged
against `Nevis - Assignment.txt`, the design, the ADRs and `CLAUDE.md`. Accepted limitations
in README "Known limitations" are not reported again: the "address proof" example depends on
the LLM's uses line, the 0.56 threshold rests on a small evaluation set, and deployment isn't
done.

Note on method: the empty-tree hash in the request (`...8fbebedcb`) is not git's empty tree;
the diff was made with `git hash-object -t tree /dev/null` (`4b825dc642cb6eb9a060e54bf8d69288fbee4904`).

## Gap table against the brief

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1 | Python or Java/Kotlin | Met | Python 3.12 + FastAPI (`pyproject.toml`, ADR-0001) |
| 2 | Client search on email/name/description; "NevisWealth" finds john.doe@neviswealth.com | Met | `app/search/queries.py:20-57` (exact email, email parts, prefix, fuzzy, trigram, description); README 426-436 real response; automated in `tests/integration/test_search.py:113-121` and `tests/integration/test_client_mapping.py` (integration suite only, not `make check`) |
| 3 | Document search by similar terms; "address proof" returns "utility bill" docs | Partly (accepted limitation) | Hybrid BM25 + neural with one chunk per LLM uses phrase (`queries.py:64-95`, `documents-ingest.v3.json`); `test_search.py:130-137` passes with a fixed uses line; README's live example doesn't return the bill |
| 4 | Optional: document summary | Met | Summary at upload via Ollama (`app/summarizer/ollama.py`), returned on `Document` and in search items |
| 5 | Use LLMs | Met | Summary and uses line through Ollama; LLM-assisted development (README "Agent workflow") |
| 6 | `POST /clients` per schema, `201` Client | Met (stricter) | `app/schemas/clients.py:87-105`; 409 on duplicate email in any case. Stricter than the brief and not stated in README: unknown fields 422, `social_links` must be http(s) URLs (max 10), name/description length caps |
| 7 | `POST /clients/{id}/documents` per schema, `201` Document with id, client_id, title, content, created_at | Met (extended) | `app/api/routes/documents.py:41-53`, plus `summary`; path param named `client_id` (no wire change); 404 for unknown or non-canonical id |
| 8 | `GET /search?q=` q required, `200` array | Met (shape extended) | `app/api/routes/search.py:33-44`; items `{type, client|document}` (ADR-0005), documents without `content`; blank/missing/oversized q is 422 |
| 9 | REST conventions, proper HTTP codes | Met | 201/400/401/404/405/409/413/415/422/502/503/504 as RFC 9457 problem+json (README 329-385). No `Location` header on 201 (no GET routes exist) |
| 10 | API documented (Swagger or Markdown), responses extended where needed | Met | `/docs` with every error response per route; README endpoint sections. Swagger lacks title/description/param docs (`app/main.py:60-64`) |
| 11 | Source in a repo | Met | git repo |
| 12 | docker-compose for reproducibility | Partly | Digest-pinned images, health-gated start (`docker-compose.yml`). Documented only via GNU make on Linux/WSL; plain `docker compose up` fails without `.env`; ~4.5 GB images, 6 GB RAM, ~1 GB model pull stated after Quick start (README 99-104) |
| 13 | Tests for core logic and edge cases | Met (over-delivered) | ~540 tests, unit/component/integration, 90% gate (`make check`); not signposted for a reviewer |
| 14 | README: setup instructions | Met | README 13-24 |
| 15 | README: example search queries and responses | Partly | README 414-478 has four real calls, but the "utility bill" explanation is wrong (see Major 1), the data can't be reproduced from the README (no seed step), and the `POST /clients` example creates a different John Doe than the one the search example returns |
| 16 | Deploy with credentials (plus) | Missing (accepted limitation) | README Future work |
| 17 | Balance correctness, clarity, simplicity; proportionate to 10-14 h | Partly | Correctness strong. ~2.8k app lines / 42 files, ~12.1k test lines / 71 files, 717-line README, `app/bootstrap` ~760 lines, redaction 186 app + 765 test + ~85 README lines; the core search/ingest is under 300 lines and not signposted |

## Strengths

- Clean layering: thin routes, services hold the rules, repositories and summariser behind Protocols, pure `queries.py` and `rrf.py` (architecture, code quality).
- Client creation handles every outcome of the two-step write (reserve email, save, guarded release with `if_seq_no`), tested down to 10 parallel POSTs giving one 201 and nine 409s (correctness, tests).
- Consistent problem+json errors with no echoed input; every error documented per route in `/docs` (usability, documentation).
- Router-level API key with constant-time compare; structured DSL so `q` can't inject; non-root image; ports on 127.0.0.1 (security).
- README values match the code and config in nearly every detail checked, and Known limitations is candid (documentation).
- ADR bookkeeping is accurate (ADR-0002 superseded by ADR-0007, ADR-0010 withdrawn) (architecture).

## Findings

### Critical

None.

### Major

1. **README misdescribes how documents are selected; the "utility bill" example credits a match the query can't make.** (correctness, documentation, brief-compliance; verified)
   `README.md:469-470` says the electricity bill matched "utility bill" on "bill" in its title. The keyword clause (`app/search/queries.py:72-76`) uses `minimum_should_match: "2<75%"` with default `best_fields`, so both words must be in one field, and no bill in `data/evaluation/documents.json` contains "utility" (only the tenancy agreement, line 48). The bill must have come through the semantic branch. `README.md:678-681` also says "Keywords don't bring it back, since a document is returned only when a chunk reaches the threshold"; in the code `min_score` is only on the nested `neural` sub-query and `hybrid` returns the union, so keyword-only hits are returned. `README.md:397-401` gives a third version. The gas bill is missed because it has no "utility" and its best chunk is 0.477, not because keywords are filtered. The same claim is in `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md:113-117`.
   *Why it matters:* the Nevis reviewers work on search and know OpenSearch; the flagship explanation contradicting the query is the kind of thing they check first, and it undermines trust in the rest. The code is right; only the docs need fixing.

2. **No architecture and trade-offs overview; ADRs and design not linked; reviewer content buried.** (brief-compliance, documentation, architecture)
   `README.md:1-24` goes from endpoint table to Quick start, then Developer workflow, Evaluation, Running the stack and ~85 lines of logging/redaction (`README.md:111-197`). The first API example is at line 265, search at 387 of 717. "design 8.3/2.1/8.7" (`README.md:521, 584, 611`) are never resolved, and `meta/decisions/` is never linked.
   *Why it matters:* the brief says it tests "decision-making tradeoffs"; the repo's best evidence of that (ten ADRs, the design) is unreachable from the README, and an hour-long read ends in operator detail.

3. **Internal ticket numbers, meta paths and author-only upgrade notes in user-facing docs.** (brief-compliance, documentation)
   "0045 probe", "0047's evaluation", "0049", "0050's smoke test", "ticket 0023", "MiniLM's failed in 0022", and links to ticket-dated notes/validations (`README.md:72-77, 401-404, 424, 589-598, 646-681, 693-703`). `README.md:589-598` explains stacks "started before 0045/0050" and a `.env` from before 0050, which no fresh clone has.
   *Why it matters:* reads as a development log; the threshold and address-proof reasoning becomes hard to follow for an outsider.

4. **Quick start stops before a first query; no seed; prerequisites buried; no make-less path.** (usability, documentation, brief-compliance)
   `README.md:13-24`. No command loads the example data (`data/evaluation/documents.json` exists; design 6.1 lists `scripts/seed.py`/`make seed`, which don't exist). The `POST /clients` example (`README.md:265-275`) creates `John.Doe@NevisWealth.com` with no description, but the search example returns lowercase email and "Advisor at Nevis Wealth". Size (4.5 GB images, 6 GB RAM, `vm.max_map_count`) is at `README.md:99-104`, after Quick start. Plain `docker compose up` fails without `.env`, and `README.md:253-255` discourages copying `.env.example`.
   *Why it matters:* "docker-compose for reproducibility" and "example queries and responses" are deliverables; a reviewer on macOS or with Docker Desktop defaults may fail or give up, and can't reproduce the shown responses in one step.

5. **Duplicate `get_documents` dependency splits the DI seam.** (architecture, code-quality; verified)
   `app/api/routes/documents.py:17` and `app/api/dependencies.py:36` define identical functions; FastAPI overrides by function identity, so `tests/component/test_documents.py` and `tests/component/test_search.py` override different ones. `get_summarizer` (`routes/documents.py:21`) also lives outside `dependencies.py`, contrary to design 6.2.
   *Why it matters:* a two-minute fix that a reviewer will spot immediately as duplication.

6. **Document save bypasses the shared OpenSearch error translation.** (code-quality, correctness, architecture; verified)
   `app/repositories/documents.py:28-46` catches `ConnectionTimeout`/`TransportError` itself instead of `opensearch_errors(write=True)`, so a timed-out or dropped-connection write is a plain `DependencyUnavailable` (the client path raises `WriteOutcomeUnknown`), a dropped connection is reported as a definite failure, a 4xx from the ingest pipeline becomes 503, and `result == "created"` isn't checked. Also a second `OPENSEARCH` constant (line 12) and `fields`/`type_of` helpers.
   *Why it matters:* inconsistent handling of the same failure mode across entities; small and visible.

7. **Proportionality: log redaction and overall size outweigh the brief.** (code-quality, brief-compliance, architecture)
   `app/logging/redaction.py` (~190 lines: recursive walker, mask/redact/HMAC-hash strategies, IBAN/Luhn/E.164 regexes), `tests/unit/test_redaction.py` (765 lines), config in `app/config.py:46-63,103-107,171-176`, ~85 README lines. With `app/bootstrap` (~760 lines) these dominate a ~2.8k-line app whose core is under 300 lines.
   *Why it matters:* the brief asks for simplicity in 10-14 h. Recommendation from all three lenses: don't delete working, tested code now; signpost it ("Where to look", "Deliberate extras beyond the brief") and move its documentation out of the README.

### Minor

- **No way to read a document's content after upload.** (usability) `app/schemas/search.py:27-31`: search omits `content` and there is no GET route. Defensible within the brief's three endpoints; say so in the README.
- **Results carry no score or match reason; ranking strictly alternates client/document.** (usability) `app/search/rrf.py:4-12`.
- **Upload blocks on two sequential LLM calls (worst case > 200 s) with no idempotency.** (usability, security) `app/services/documents.py:37-45`; also no concurrency limit on the Ollama-backed route.
- **Ollama published on 127.0.0.1:11434 without need, and not in the README's local-only warning.** (security) `docker-compose.yml:62-63`.
- **Threshold test copies the production query at a stale 0.35.** (test-coverage) `tests/integration/test_radial_search.py:9-73` doesn't call `document_query` and doesn't bracket 0.56.
- **Address-proof test has no control without a uses line; client ranking/clause coverage untested.** (test-coverage) `tests/integration/test_search.py:113-137`.
- **Document keyword match needs all words in one field (`best_fields`).** (correctness) `app/search/queries.py:72-76`; "Northgrid bill" with words split between title and content gets no keyword match. `cross_fields` would fix it.
- **Settings-driven limits applied two ways; documents router mutates `__annotations__`.** (code-quality) `app/api/routes/documents.py:25-39` vs `app/api/routes/search.py:18-30`; `RouterSource` union in `app/main.py`.
- **`unexpected()` loses the cause of malformed-response errors.** (code-quality) `app/repositories/opensearch.py:32-52`.
- **Prompt-marker escaping regex built from every Unicode code point.** (code-quality) `app/summarizer/ollama.py:20-30`; hard to read without comments.
- **LLM uses-line parsing lives in the repository.** (architecture) `app/repositories/documents.py:69-75`.
- **Swagger has no title, description or parameter docs** ("FastAPI 0.1.0"). (documentation) `app/main.py:60-64`.
- **Client input rules stricter than the brief are undocumented.** (brief-compliance) `app/schemas/clients.py:51-55, 87-94`; `"social_links": ["@johndoe"]` gets 422.
- **Design section 6 drifted from the code** (seed script, resource versions, provider location). (architecture) `meta/research/2026-12-01-search-api-architecture.md` 6.1/6.2.
- **Startup check (100 README lines) and Evaluation (before "Running the stack") are runbook material.** (brief-compliance) `README.md:65-77, 525-624`.
- **"Agent workflow" section is aimed at the author.** (brief-compliance) `README.md:707-716`.
- **`meta/` (~243 files) shipped without an index.** (brief-compliance)
- **Brief-example tests only run in `make test-integration`, not signposted.** (test-coverage, brief-compliance)
- **Evaluation report labels refer to ticket history.** (code-quality) `scripts/evaluation/report.py:217-304`.

### Suggestions

- 201 responses without `Location` (usability, `app/api/routes/clients.py:15-18`).
- Normalise upper-case UUIDs instead of 404 (usability, `app/services/documents.py:35-36`).
- `make env` builds the full dev image to make a key (usability, `Makefile:42-44`).
- Redirect `/` to `/docs` (usability).
- api container: `read_only`, `cap_drop: [ALL]`, `no-new-privileges` (security, `docker-compose.yml:13-25`).
- Cache or split `/health` (security).
- Remove the `uses_expansion` flag now the design is settled, or inject a no-op summariser (code-quality, `app/services/documents.py:27-45`).
- Log-and-rethrow gives two ERROR lines per failure (code-quality, `app/services/documents.py:56-60`, `app/services/clients.py:27-41`).
- Name the double NFKC casefold in `email_key`; two different `_blank_as_none` (code-quality, `app/schemas/clients.py:62-64`).
- Domain errors live in `app.services.errors` but are imported by repositories and the summariser; `config.py` imports bootstrap (architecture).
- State the "optional summary gates the required upload" trade-off explicitly (brief-compliance).

## Cross-cutting themes

- **The README is accurate in detail but wrong in shape** (documentation, brief-compliance, usability, architecture): reviewer-first content (overview, trade-offs, how search works, examples) is buried under operator and history detail.
- **Document-search explanation vs code** (correctness, documentation, brief-compliance): three lenses independently found the same contradiction.
- **Two inconsistencies in otherwise consistent code** (architecture, code-quality, correctness): duplicate `get_documents` and the document save's error path.
- **Tradeoff, hardening vs simplicity:** security and correctness credit the redaction, bootstrap checks and request limits; brief-compliance and code-quality see them as gold-plating. Resolution: keep the code, signpost it as deliberate extras, move its docs out of the README.

## Top 5 things to fix before sending

| # | Fix | Effort |
|---|---|---|
| 1 | Correct the document-search explanation: threshold applies only to the meaning branch; keyword hits are always returned and need all words of a 1-2 word query in one field; re-attribute the "utility bill" result to its semantic match; fix README 397-404, 469-470, 678-681 and the 0050 note | 30 min |
| 2 | Add a reviewer-first top section to the README: what it is, a small diagram, ingest and query flow, 5-8 trade-offs each linked to its ADR, link to the design, "Where to look in the code", and "Deliberate extras beyond the brief" | 1-2 h |
| 3 | Slim the README: move logging/redaction, startup check, health internals, evaluation and agent workflow to `docs/`; remove ticket numbers and pre-0045/0050 upgrade notes; aim for ~200-250 lines | 1-2 h |
| 4 | Make Quick start reach a first search: requirements up front (memory, disk, first-start time), a `make seed` (or listed curl calls) that creates exactly the README's example data, align the `POST /clients` example with the search example, and a `cp .env.example .env && docker compose up -d --wait` fallback | 1-2 h |
| 5 | Two code fixes: delete the duplicate `get_documents` (move `get_summarizer` to `dependencies.py`); route the document save through `opensearch_errors(write=True)` with the `result == "created"` check | 30-60 min, test-first |

## Per-lens summaries

- **Correctness:** core logic sound (reservation flow, RRF determinism, fan-out cancellation, status mapping). Main problem is the README's wrong description of the hybrid query; minor `best_fields` and document-save error classification issues.
- **Security:** strong for local use (router-level key, constant-time compare, SecretStr, DSL-only queries, bounded input, generic errors, redaction, non-root digest-pinned images). Minor: Ollama port, no limit on LLM-backed uploads, container hardening.
- **Test coverage:** brief examples pinned deterministically; email uniqueness, RRF, validation boundaries and failure paths well covered. Gaps: stale copied threshold query, no uses-line control case, client ranking untested; ~540 tests hide the core ones.
- **Architecture:** layering matches design 6.2 and is proportionate; ADRs accurate. Issues: duplicate DI provider, divergent error boundary, uses parsing in the repository, design 6 drift, no code map in the README.
- **Code quality:** small focused functions, Protocols, central error mapping. Issues: duplicate dependency, document save inconsistency, annotation mutation, lost error causes, cryptic regexes, redaction disproportionate.
- **Documentation:** accurate defaults, codes and timings; problem is audience, length, ticket jargon, irreproducible examples, the wrong "utility bill" story, thin Swagger metadata.
- **Usability:** clean predictable API and errors; friction after search (no content, no score), time to first search, synchronous LLM upload.
- **Brief compliance:** nearly every requirement met or exceeded; partly on reproducibility, examples and "clarity and simplicity"; deployment missing (accepted).
