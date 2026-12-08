# Evaluation

## Running an evaluation

`make eval DOCUMENT_USES_EXPANSION=true RUN=1` does one evaluation run:

1. It starts a fresh, separate stack, `nevis-eval`. This stack has no
   ports, and shares the volume `nevis-test-ollama-models`.
2. It uploads the labelled documents in `data/evaluation/` through the
   API.
3. It measures the similarity of each query and document, the `/search`
   results, the latency and the memory.
4. It writes `run.json`, `memory.tsv` and `api.log` to
   `<EVAL_RESULTS>/minilm-uses-<true|false>-run<RUN>/`.
5. It removes the `nevis-eval` stack.

`EVAL_RESULTS` is `meta/evaluation/local` by default. Git ignores this
folder, so a new run does not change the recorded runs. `make eval` does
not change the stack from `make up` or its data. Do not run it at the same
time as `make test-integration`.

`make eval-report` prints the tables from every run in `EVAL_RESULTS`. If
the folder has no runs, the command says so and stops.

## Recorded runs

| Folder | Runs |
|---|---|
| `meta/evaluation/0050` | Three MiniLM runs with one chunk per uses phrase. The 0.56 threshold comes from these runs |
| `meta/evaluation/0047` | Earlier MiniLM and bge-m3 runs, with the uses line off and on. In these runs, the whole uses line was one chunk |

To print the tables for the runs behind the 0.56 threshold, run this
command. It needs no stack.

    make eval-report EVAL_RESULTS=meta/evaluation/0050

Do not set `EVAL_RESULTS` to one of these folders for `make eval`. A new
run with the same name overwrites the recorded run.

Results and method:
[the evaluation note](../meta/notes/2026-12-08-0047-evaluation.md).

## The similarity threshold

Semantic search finds a document when one of its chunks has a similarity
of at least `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.56) with the query. The
value 0.56 comes from the evaluation of one chunk per uses phrase:

- the tuned value was 0.564 to 0.569 in three runs;
- these values gave 33 to 36 errors of 526 pairs;
- the margin was 0.005 or less;
- the set is small: 25 documents and 22 queries.

No threshold separates every pair.

The threshold is higher than the 0.45 of the earlier evaluation. The
reason is that short "proof of …" phrases match each other at 0.45 to
0.65. For example, "proof of employment" has a similarity of 0.55 with
"proof of residence". 0.56 removes the weaker matches, but not all of
them.

The cost: "utility bill" no longer finds the gas bill. The gas bill does
not contain the word "utility", so keyword search does not find it. Its
best chunk has a similarity of 0.477.

Evidence:
[the per-phrase uses chunks note](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md).
