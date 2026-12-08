---
date: "2026-12-08T23:59:00+00:00"
type: pr
ticket: "0065"
branch: ticket/0065-system-explainer-up-to-date
base: 1b93cd0
---

# 0065: System Explainer Up to Date After 0052-0059

## Summary

`meta/research/2026-12-08-system-explainer.md` now agrees with the code
at `1b93cd0` after tickets 0052-0064. Only the sections that were out of
date changed, and they stay in ASD-STE100. Every `file:line` reference
is in range. In the files that changed since `63a7846`, each reference
also points to the code it names.

## Changes

- **Startup and the live model state (1.3, 1.4, 3.5, glossary).** Ollama
  publishes no port. The api `start_period` is 45 minutes, and the worst
  case is 37 minutes, with four waits. 3.5 adds the wait for the live
  state in the ML Commons profile API before the model ID is set. The
  glossary has a "live state" entry.
- **Faults and health (2.7, 5.5, 8.2, 8.4).** A cause that is not a
  `TransportError` is logged by its type name only. The document save
  uses `opensearch_errors(write=True)`. The startup check and `/health`
  wait for the redeploy. Only a restart of OpenSearch under an API that
  is up still gives `503`.
- **Evaluation (7.3, 7.4).** `EVAL_RESULTS` defaults to
  `meta/evaluation/local`, which git ignores. `make eval-report` stops
  when that folder has no runs. The runs behind 0.56 are in
  `meta/evaluation/0050`.
- **Running (10.1, 10.2, 10.3, 6.5).** A `make seed` row. The `.env`
  caution no longer names a `.env` from before 0050. The radial test
  uses `document_query`.
- **Section 12.** The ten differences stay as history. Each says which
  ticket fixed it. One small gap in item 4 stays open.
- **Front matter and references.** `git_commit: 1b93cd0`, a
  `last_updated` line, and the references in the moved files updated.

The change touches only internal documents. No code, design or ADR
changed.

## Tests and validation

Documentation only, so it is checked by commands. The record is
`meta/validations/2026-12-08-0065-system-explainer-up-to-date.md`.

- Stale-text grep, by line and with the lines joined: only the
  diagram's internal `HTTP :11434`, the 0047 folder as a recorded
  folder, and `63a7846` in section 12 stay.
- `refs.py`: 308 references, 0 missing or out of range (exit 0).
- `ste_check.py` on the 18 changed sections: 0 blocking findings
  (exit 0). The three listed findings that stay have a reason in the
  record.
- `git check-ignore` matches a run under `meta/evaluation/local/`.
- `make check`: exit 0, 1276 passed, 100% coverage, in the build and
  again at close.

## Review

One round (lean mode), with two lenses: correctness and documentation.
The review is `meta/reviews/prs/0065-system-explainer-up-to-date-review-1.md`.
The verdict is COMMENT. There are no critical or major findings, so
nothing was fixed. The correctness lens opened 64 updated references,
and all are correct. These comments stay:

- Minor: section 12 says it is the only place that names tickets as
  history, but 3.5, 7 and 8.2 also do.
- Minor: 1.4 and 3.5 give two names for the fourth model wait, and
  "the settle" uses a verb as a noun.
- Minor: "it does not read up" in 8.2 is a phrasal verb.
- Minor: 3.5, 8.2 and design 8.7 give 8 s, 40 s and 15-20 s for
  different parts of the restart window, and do not name them.
- Minor: "The deploy path waits twice" in 3.5 reads against the four
  waits that follow.
- Minor: the 0059 test used compose commands on `nevis-test`, not
  `make up`.
- Suggestions: the type prefix in the logged health reason, the count
  line in section 12, a "Why:" marker in 1.3, and the seed override in
  1.2.

## Commits on the branch

- `3be9a4d` Bring the system explainer up to date (ticket 0065)
- To come: the review, the close edits and this document.
