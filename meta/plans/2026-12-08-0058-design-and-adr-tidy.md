---
date: "2026-12-08"
type: plan
ticket: "0058"
status: complete
---

# 0058: Design and ADR Tidy (lean plan)

Twelve small, section-scoped edits to the design and two dated notes on
ADRs. Documentation only, checked by `grep` before and after.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Baseline | WSL script: `grep -n` for each item's stale text (`_msearch`, `make certs`, `test-eval`, `OPENSEARCH_USERNAME`, `must_include`, `\.v1\.json`, `tests/evaluation`, "lowercased email", "moved `documents` and `documents-ingest` to 2", "get_email_reservations` in", "Document not saved", `11434`, "0.35" in 7.3); and every path in the 6.1 layout block tested with `test -e` | Output in the PR doc |
| 2. Design | 1.1 diagram: two `_search` calls. 1.2: ingest pipeline at version 3 (0050). 3.2 and 5.4: every OpenSearch failure on save is `503`; timeouts and dropped writes are "outcome unknown" and log the new line. 6.1: actual files (`documents.v2.json`, `documents-ingest.v3.json`, `docker-compose.eval.yml`, `docker-compose.seed.yml`, `scripts/evaluation/`, `scripts/seed.py`, `data/evaluation/`, `data/seed.json`, `tests/{unit,component,integration}`); deployment files marked planned; "later …" removed. 6.2: the four providers in `dependencies.py`. 6.6: `make seed` as built; `certs`, `deploy-env`, `test-deploy-smoke`, `test-eval`, `test` marked planned. 6.7: deployment variables marked planned. 7 and 7.4: `make eval` with `data/evaluation/` and its labels; the pytest suite and `SEED_DIR` as future work. 7.3: the radial test's threshold as it is after lane A. 8.2: Ollama's port (if 0054). Build-order step 5: `make seed` done | Phase 1 again (after) |
| 3. ADRs | ADR-0007: dated note, the reservation `_id` is `email_key` (NFKC, casefold, NFKC). ADR-0009: dated note, the deployment settings and HTTPS rule are planned, not built | `grep` after; `make check` |

## Not done

- Design 4.4 (0055 fixed it). No rewrite of history sections or of
  decisions.

## Decisions

- Planned deployment pieces are marked, not deleted: they are the
  recorded future option (design 8.5, 8.6).
- ADRs get dated notes, not edits to the decision text.
