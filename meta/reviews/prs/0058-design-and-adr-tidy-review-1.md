---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0058-design-and-adr-tidy (diff 67770e0...HEAD)"
pr_number: 0058
pr_title: "Design and ADR tidy"
review_number: 1
verdict: COMMENT
lenses: [correctness, documentation]
status: complete
---

## Code Review: 0058 - Design and ADR tidy

**Verdict:** COMMENT

The two lenses found no `critical` or `major` findings. The correctness
lens checked each changed claim against the code, Makefile, compose files,
`data/`, `scripts/` and `tests/`, and they hold. The documentation lens
found all twelve ticket items done. Planned deployment pieces are kept and
marked "planned, not built", and the ADRs get dated notes. What's left is
small: one leftover empty package, and the planned items are named slightly
differently in a few places.

Known and accepted, not reviewed: the design's health and readiness text
(1.2 row 3, 5.1, 8.7 and so on) waits for ticket 0059.

### Cross-Cutting Themes

- **What's planned should be complete and marked the same everywhere**
  (documentation; correctness touches it through `tests/evaluation/`).
  `make deploy-up` is missing from 6.6. One bootstrap failure clause and the
  "no skip verify" sentence aren't clearly on the planned side. The layout
  leaves out the empty `tests/evaluation/` package.

### Strengths

- ✅ The 3.2 and 5.4 save-failure text matches `app/services/documents.py`.
  Both log lines are as written, and every failure ends as `503`.
- ✅ The 6.5 `cause` field and the `SerializationError` mapping match
  `app/api/errors.py`.
- ✅ The 6.2 text names exactly the four providers in
  `app/api/dependencies.py`.
- ✅ ADR-0007's `email_key` note matches `app/schemas/clients.py`: NFKC,
  casefold, NFKC.
- ✅ Every "planned, not built" marker is right. No such make targets, no
  credential settings, no deploy compose file, no `opensearch/security/`,
  no `certs/`.
- ✅ 7.3 matches `tests/integration/test_radial_search.py` (0.56, 0.60,
  -0.5, `document_query`).
- ✅ The 7.4 and 6.6 claims about seed and eval are right: 3 clients and 4
  documents; 25 documents and 22 queries with relevant and ambiguous labels.
- ✅ 8.2 is right: Ollama's port isn't published.
- ✅ The build order, 7.4, 6.6, Open Questions and the README agree on what's
  built and what's future work.
- ✅ The 6.1 layout is checked mechanically, with output before and after in
  the validation record.

### General Findings

- 🔵 **Documentation** (suggestion): Edits beyond the twelve items (the 6.5
  `cause` field, the `SerializationError` clause, a second ADR-0007 note on
  the security plugin) are not listed in the ticket or plan. All three are
  accurate. List them in the PR doc.

## Inline Comments

### `meta/research/2026-12-01-search-api-architecture.md:1310` — Layout drops tests/evaluation/, which still exists
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

The tests line is now `unit/, component/, integration/`, but
`tests/evaluation/__init__.py` is still in the tree as an empty package. The
layout check tests only listed paths. Delete the package, or list it as
planned (`make test-eval`, 7.4).

---

### `meta/research/2026-12-01-search-api-architecture.md:175` — Bootstrap row 1: planned TLS/auth fail-fast is not marked
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The Resource column is marked "in deployment, planned, not built". The
failure column's "TLS or authentication failure (fails immediately, no
retry)" isn't marked, and nothing in `app/bootstrap` handles it.

---

### `meta/research/2026-12-01-search-api-architecture.md:1941-1946` — The planned deployment targets are listed differently in 8.5, 6.6, the build order and ADR-0009
**Severity**: minor | **Confidence**: high | **Lens**: documentation

8.5 lists `certs`, `deploy-env`, `deploy-up` and `test-deploy-smoke`. 6.6
has no `deploy-up` row, and neither does build order step 6. The ADR-0009
note names only `certs` and `test-deploy-smoke`.

---

### `meta/research/2026-12-01-search-api-architecture.md:1628-1631` — 6.7 Validation paragraph: unclear whether 'no skip verify option' is planned or built
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The sentence sits between the planned clause and the built one. Today
`app/config.py` accepts an `https://` URL with no credentials or CA.

---

### `meta/research/2026-12-01-search-api-architecture.md:1568` — `make test` is marked planned but has no home in future work
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

The other planned rows point to a section. This one points nowhere, and no
future-work list records it.

---

### `meta/research/2026-12-01-search-api-architecture.md:83-86` — 1.1 summary: awkward planned clause, and 'debug ports' is now one port
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

"OpenSearch security is off locally; on for deployment, checked by a
deployment smoke test, is planned, not built (8.5)." is hard to parse. Since
8.2, 9200 is the only debugging port, but the bullet above it still says
"debug ports".

---

### `meta/research/2026-12-01-search-api-architecture.md:1797-1805` — 7.4 dropped 'reviewers can add their own labelled queries'
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

The old line was lost in the rewrite, but it is still true of
`data/evaluation/queries.json`.

---

### `meta/decisions/ADR-0007-opensearch-single-store.md:120` — 'The client keeps the email as sent' leaves out whitespace stripping
**Severity**: suggestion | **Confidence**: high | **Lens**: correctness

The `Email` type strips leading and trailing whitespace, so the email is
kept as sent apart from trimming.

## Per-Lens Results

### Correctness

**Summary**: Nearly every changed claim is accurate against the code,
Makefile, compose files, data, scripts and tests. Two small issues: the
layout leaves out the empty `tests/evaluation/` package, and the ADR-0007
wording on the stored email is loose.

**Comments**: minor at design:1310; suggestion at ADR-0007:120.

**General Findings**: none.

### Documentation

**Summary**: All twelve ticket items are done. The planned pieces are kept
and marked, and the ADRs get dated notes. The gaps left are small
consistency issues and some awkward wording.

**Comments**: minor at design:175, design:1941-1946 and design:1628-1631;
suggestions at design:1568, design:83-86 and design:1797-1805.

**General Findings**: one suggestion (the extra edits aren't listed in the
ticket or plan).

---
*Review generated by /review-pr*
