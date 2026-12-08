# Evaluation

## Running an evaluation

`make eval DOCUMENT_USES_EXPANSION=true RUN=1` starts a fresh, separate
stack (`nevis-eval`, no ports, sharing `nevis-test-ollama-models`), uploads
the labelled documents in `data/evaluation/` through the API, and measures
each query–document cosine, `/search` results, latency and memory. It
writes `run.json`, `memory.tsv` and `api.log` to
`meta/evaluation/0047/minilm-uses-<true|false>-run<RUN>/` (set
`EVAL_RESULTS` to write elsewhere; the defaults overwrite the recorded
runs), then removes the stack. `make eval-report` prints the tables from
every run there. The dev stack isn't touched; don't run it alongside
`make test-integration`.

Results and method:
[the evaluation note](../meta/notes/2026-12-08-0047-evaluation.md).

## The similarity threshold

A document is found by meaning when one of its chunks reaches a cosine
similarity of `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.56) with the query. 0.56
comes from the evaluation of one chunk per uses phrase: the tuned value was
0.564–0.569 in three runs, 33–36 errors of 526 pairs, with a margin of
0.005 or less, on a small set (25 documents, 22 queries). No threshold
separates every pair.

The threshold is higher than the earlier evaluation's 0.45 because short
"proof of …" phrases match each other at 0.45–0.65 (for example "proof of
employment" scores 0.55 for "proof of residence"; 0.56 removes the weaker
ones, not all of them). The cost: "utility bill" no longer finds the gas
bill. It doesn't say "utility", so the keywords miss it, and its best
chunk scores 0.477.

Evidence:
[the per-phrase uses chunks note](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md).
