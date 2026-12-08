---
date: "2026-12-08"
type: plan
ticket: "0050"
status: approved
---

# 0050: Per-Phrase Uses Chunks (lean plan)

Embed each phrase of the uses line as its own chunk. The summariser still
returns one line; the repository splits it and stores the list as `uses`;
ingest pipeline version 3 appends every phrase to `embedding_chunks`. The
mapping, the search query and the API response don't change.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Tests first | Unit: `uses_phrases` (trim, trailing full stop, empty, duplicates, cap 5); `save` sends the list; the pipeline file is version 3 with `addAll`. Integration: the simulated pipeline gives one chunk per phrase; a saved document has one chunk per phrase; seeded with 0049's line, "address proof" returns the bill and "NevisWealth" no documents; a real upload's phrases are its last chunks; pipeline logs at version 3 | Red runs of `make check` and `make test-integration`, output kept |
| 2. Code | `app/repositories/documents.py` (`uses_phrases`, `save`); `documents-ingest.v3.json` (replaces v2) and `INGEST_PIPELINE` version 3 | `make check` and `make test-integration` green |
| 3. Docs | README: Documents, Search, Startup check upgrade note (`make clean`), Known limitations; design and ADR lines that describe the uses chunk | Read through |
| 4. Evaluation | `make eval DOCUMENT_USES_EXPANSION=true RUN=1..3 EVAL_RESULTS=meta/evaluation/0050`, `make eval-report`, compared with 0047's MiniLM uses-on runs at 0.45 | `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` |
| 5. Smoke test | `make clean && make up`, 0049's three clients and four documents, the four README searches; README Example queries updated; the stack left running | `meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md` |

Every command, its output and `(exit N)` go in the validation record.

## Not done

- No threshold change: the evaluation reports a recommendation.
- No prompt change and no mapping version bump.
