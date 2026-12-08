---
date: "2026-12-08"
type: validation
ticket: "0045"
plan: meta/plans/2026-12-08-0045-document-uses-expansion.md
---

# 0045: Document Uses Expansion (validation, lean)

Run in WSL Ubuntu through `make`, from scripts in the session scratchpad
(`…/scratchpad/t45`, one numbered output file per script).

| Step | Command | Result | Output |
|---|---|---|---|
| Red tests | `make test-unit`, `make test-component` | 44 unit and 4 component failures, all on the new behaviour (uses call, `save(document, uses)`, version 2 files) | `o09.txt` |
| v2 files match v1 except the change | `python3 -c …` comparisons | first ingest step equal; mapping differs only by `uses` and `schema_version` 2 | `o10.txt` |
| Green | `make check` | 1223 passed, coverage 100%, ruff and mypy clean | `o11.txt` |
| Integration | `make test-integration` | 79 passed, **1 failed**: the real upload's uses line was "Record of electricity usage, billing information, payment method", so "address proof" found nothing | `o12.txt`, `o13.txt` (`int-13.log`) |
| Stability | repeat Ollama calls on the dev stack | 4 of 10 bill lines name "proof of address"; greedy never does | `o14.txt`, `o16.txt`, probe note "Stability" |
| `DOCUMENT_USES_EXPANSION` red | `make test-unit`, `make test-component` | 5 unit and 1 component failures (setting, service, repository, route) | `o17.txt` |
| Green with the switch | `make check` | 1227 passed, coverage 100%, ruff and mypy clean | `o18.txt` |
| Integration with the switch | `make test-integration` | 81 passed, including the real upload this time; it passes by chance (about 4 in 10), so it is flaky | `o18.txt` (`int-18.log`) |
| Final, real-upload test made deterministic | `make check`, `make test-integration` | 1227 passed, coverage 100%; 81 integration passed | `o19.txt` (`int-19.log`) |

The real-upload test now checks the mechanism, not the model's wording:
the stored uses line is the last chunk, a search for its first phrase finds
the bill, and "NevisWealth" finds no documents. "address proof" → bill is
asserted on the seeded test, with the probe's uses line.

Dev stack: `make up` now stops at the startup check (`o14.txt`, `make: ***
[Makefile:39: up] Error 1`), as designed: it still has `documents-v1` and
the version 1 ingest pipeline. It needs `make clean` before the next
`make up`; not run, to keep the user's data until the outcome is decided.
