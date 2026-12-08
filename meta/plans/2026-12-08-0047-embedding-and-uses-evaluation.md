---
date: "2026-12-08"
type: plan
ticket: "0047"
status: complete
---

# 0047: Embedding Model and Uses Line Evaluation (lean plan, spike)

Compare `EMBEDDING_MODEL` (`minilm`, `bge-m3`) × `DOCUMENT_USES_EXPANSION`
(`false`, `true`) on the real stack, with a labelled set written before any
model output is seen, and recommend the defaults. The user picks the
defaults; phase 5 runs only if they do.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Dataset | `data/evaluation/documents.json`: 20 new synthetic documents (`set: new`) plus 0022's five (`set: 0022`, copied verbatim with their source). `data/evaluation/queries.json`: 22 queries (the brief's two examples, the three negatives, KYC needs, paraphrases, topics), each labelling documents `relevant` (with a reason) or `ambiguous`, every other pair `irrelevant`; the labelling rules are in the file. No stack, no model calls. The agent stops here and the orchestrator commits the dataset on its own | Review of the files; the commit hash goes in the notes |
| 2. Harness | `docker-compose.eval.yml` (project `nevis-eval`, no ports, the two settings passed to the api, Ollama models in the external volume `nevis-test-ollama-models`); `make eval EMBEDDING_MODEL=… DOCUMENT_USES_EXPANSION=… RUN=…`; `scripts/evaluation/run.py` (seed through the public API, raw `neural` cosines per pair, `/search` checks, latencies, stored uses lines, into JSON), `scripts/evaluation/report.py` (errors, gaps, tuned thresholds, tables from the JSON files); memory sampled in WSL beside the run with `docker stats` and 0033's cgroup method | Test first for `report.py`: `tests/unit/test_evaluation_report.py` on a tiny hand-made set, red then green through `make check`. The harness by a dry run on 3 documents |
| 3. Runs | minilm/off ×1, minilm/on ×3, bge-m3/off ×1, bge-m3/on ×3, one stack at a time, each on a fresh `nevis-eval` stack torn down after | Every command, output and exit code in the notes |
| 4. Report | `meta/notes/2026-12-08-0047-evaluation.md`: per combination, errors at its default threshold (brief's examples called out), separation gap, tuned threshold on the whole set and tuned on 0022's five then checked on the new 20, `/search` for the examples and negatives, ingest and search latency, memory, stored uses lines; recommendation with caveats | Spike check by the orchestrator |
| 5. Defaults (only if the user picks) | `app/config.py`, `.env.example`, README, design 4.4 and open question 2. **Done:** the user picked MiniLM, the uses line on and `SEARCH_DOCUMENT_MIN_SIMILARITY=0.45`, and asked for bge-m3 to be removed. The threshold went from 0.35 to 0.45 test first. 0046's code was reverse-applied to restore the MiniLM-only startup, keeping 0045's and 0047's work. `make eval` now takes only `DOCUMENT_USES_EXPANSION`. ADR-0010 is withdrawn, with a line in ADR-0004. The README and design are back to MiniLM only and note 0047's outcome | Test first: default assertions in `tests/unit/test_config.py` changed and run red, then the config; `make check`, `make test-integration`. Recorded in `meta/validations/2026-12-08-0047-embedding-and-uses-evaluation.md` |

## Method details

- **Cosine per pair:** a `neural` query on the `documents` alias (nested,
  `score_mode: max`, `k` above the chunk count), cosine = 2 × score − 1, as
  0022. Pairs a query doesn't return count as below every threshold.
- **Errors at a threshold T:** relevant with cosine < T, irrelevant with
  cosine ≥ T; ambiguous pairs are left out.
- **Gap:** lowest relevant − highest irrelevant, overall and per query.
- **Tuned threshold:** the value with the fewest errors, at the midpoint of
  the widest interval that reaches that minimum; its margin is half that
  interval's width.
- **Uses-on runs:** three runs each; the report gives each run and the
  median, because the uses line is sampled.

## Not done

`make seed`, `make test-eval`, the 7.4 seed set, prompt changes to the uses
line, other models, query expansion.
