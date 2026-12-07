Log of an unattended /orchestrate run started 2026-12-07. Entries marked REVIEW need the user's attention.

## 0025: JSON Logging

- Plan approved by the orchestrator, unchanged, including capping the
  `opensearch` logger (a fix of fact to the ticket and design 6.5: it is
  the opensearch-py logger that writes request and response bodies).
- Simplify was run by a fresh agent inside implementation (no change), then
  again after the round 1 fixes (one change, `tests/unit/conftest.py`).
- Review: round 1 had 1 major (the README's traceback claim), fixed; round 2
  had no critical or major; minors and suggestions left as comments.
- Open: startup and shutdown tracebacks land in `event`, not `exception`.
  Logging the error in the lifespan before re-raising would add an
  `exception` field but duplicate the traceback. Left as is.
- Open: `isolated_logging` drops pytest's session-level `--log-file` and
  `--log-cli-level` handlers for later tests (round 2 minor). Left as is.
- Open: the dev stack's containers stopped once during implementation,
  cause not found; `make up` restored it.
- `hide_input_in_errors` was added to ticket 0026's requirements.
