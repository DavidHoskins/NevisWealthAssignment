---
date: "2026-12-08"
type: pr
ticket: "0058"
branch: ticket/0058-design-and-adr-tidy
---

# 0058: Design and ADR Tidy

## Summary

The README links the design and the ADRs for reviewers, so they now match
the code. All twelve differences in the ticket are fixed in place. The
deployment pieces that were never built are kept and marked "planned, not
built (8.5)" rather than deleted. ADR-0007 and ADR-0009 get dated
implementation notes, and their decision text is unchanged. Docs only.

## Changes

- **Design 1.1 and 1.2
  (`meta/research/2026-12-01-search-api-architecture.md`).**
  - What: the diagram shows two `_search` calls, not `_msearch`. The
    ingest pipeline is at version 3. OpenSearch security for deployment is
    marked planned.
  - Why: the code makes two calls, and 0050 moved the pipeline to v3.
  - Effect: the overview a reviewer reads first is accurate.
- **Design 3.2, 5.4 and 6.5.**
  - What: every OpenSearch failure on a document save is `503`. Timeouts
    and dropped writes log `Document save outcome unknown; it may be stored`.
    Other failures log `Document not saved`.
  - Also fixed under rule 7, beyond the twelve items: the `cause` field logs
    only the type name (`Type: status_code error` for `TransportError`), and
    a `SerializationError` maps to `DependencyUnavailable`.
  - Why: the design had fallen behind 0052 and `app/api/errors.py`.
- **Design 6.1 layout.**
  - What: the real files are listed: `documents.v2.json`,
    `documents-ingest.v3.json`, `docker-compose.eval.yml`,
    `docker-compose.seed.yml`, `scripts/evaluation/`, `scripts/seed.py`,
    `data/evaluation/`, `data/seed.json` and the three test folders.
    `docker-compose.deploy.yml`, `opensearch/security/` and `certs/` are
    marked planned. The "later …" notes are removed.
  - Effect: a script checks every path in the layout. Each one exists, or
    is marked planned and doesn't exist.
- **Design 6.2.** The four providers in `dependencies.py`:
  `get_clients`, `get_email_reservations`, `get_documents`,
  `get_summarizer`.
- **Design 6.6, 6.7 and the startup table.**
  - `make seed` is listed as built.
  - Marked planned: `certs`, `deploy-env`, `test-deploy-smoke`,
    `test-eval`, `test`, the `OPENSEARCH_USERNAME`, `OPENSEARCH_PASSWORD`
    and `OPENSEARCH_CA_CERT` settings, the HTTPS rule, and TLS on the
    OpenSearch row of the startup table.
- **Design 7, 7.3 and 7.4, and build-order step 5.**
  - What: evaluation is `make eval` and `make eval-report` over
    `data/evaluation/` (25 documents, 22 queries, relevant and ambiguous
    labels). The radial test uses the default 0.56, plus 0.60 and -0.5.
    `make seed` is done.
  - Future work: the pytest suite, `SEED_DIR`, the synthetic dataset and the
    calibration report.
- **Design 8.2.** Ollama's port is no longer published (0054).
- **ADR-0007 (`meta/decisions/ADR-0007-opensearch-single-store.md`).**
  - What: a dated note. The `client-emails` `_id` is `email_key`
    (`email-validator`'s normalised address, then NFKC, casefold, NFKC), not
    the lowercased email. A second note says the deployment with security
    enabled is planned.
- **ADR-0009 (`meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`).**
  - What: a dated note. The API keys and the local half of the decision
    are built. The deployment half is planned, not built: the compose
    override, certificates, the app user, the credential settings, the
    HTTPS rule and the smoke test.

## Tests and validation

There is no code, so the checks are commands. They are recorded in
`meta/validations/2026-12-08-0058-design-and-adr-tidy.md`:

- `checks.sh`, run before and after: `grep -n` for each item's stale text
  and for the new text. Before, the stale strings were present. After, each
  one is gone or marked "planned, not built", and the new text (`email_key`,
  the outcome-unknown line, the planned markers) is present.
- `layout.sh` over the 6.1 layout block:
  - before: 3 paths missing or wrongly marked (exit 3);
  - after: 0 (exit 0).
- `make check`: 1268 passed, 100% coverage (exit 0). It also passed at
  close (see below).

## Review

One round (lean mode), with correctness and documentation lenses. Verdict
COMMENT, with no `critical` or `major` findings
(`meta/reviews/prs/0058-design-and-adr-tidy-review-1.md`). Nothing was
fixed. The design's health and readiness text was not reviewed, as agreed:
it waits for 0059. These comments are left:

- **Minor:**
  - The layout leaves out the empty `tests/evaluation/` package, which is
    still in the tree.
  - The TLS and authentication fail-fast clause in startup row 1 isn't
    marked planned.
  - The planned deployment targets are named differently in 8.5, 6.6, the
    build order and ADR-0009 (`make deploy-up`).
  - In 6.7, it is unclear whether "no skip verify" is planned or built.
- **Suggestions:**
  - `make test` has no future-work home.
  - The wording of the 1.1 planned clause, and "debug ports" is now one
    port.
  - 7.4 dropped "reviewers can add their own labelled queries".
  - ADR-0007's "kept as sent" leaves out the trimming.
  - The extra rule-7 fixes weren't listed in the ticket. This doc lists
    them.

## Commits on the branch

- `077bfbf` Design and ADR tidy (ticket 0058)
- Uncommitted, for the orchestrator: the review, this PR doc, and the
  ticket and plan status changes.
