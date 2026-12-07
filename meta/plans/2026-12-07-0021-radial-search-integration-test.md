---
date: "2026-12-07T22:00:00+00:00"
type: plan
skill: create-plan
ticket: "0021"
status: complete
---

# 0021: Radial Search Integration Test Implementation Plan

## Changes After Review

Review 1 added a fourth check, after the three described below: the same
`hybrid` query at `BELOW_THE_GARDEN_NOTES = -0.5` cosine (Lucene 0.25, far
below both documents) returns both, the bill and the garden notes. Since
the lexical side returns nothing, this shows the neural side reaches the
garden notes, so their absence at 0.35 comes from the threshold. It also
puts the "far below" half of acceptance criterion 2 in the test itself.
The "Round 1 fixes" section of
`meta/validations/2026-12-07-0021-radial-search-integration-test.md`
records it, with a mutant that saves no garden notes and fails on the new
check.

## Overview

Turn 0012's hand-run finding into a lasting integration test (design 4.4,
7.3). On `nevis-test`, the test runs the startup check, saves 0012's two
documents through the `documents` alias (an electricity bill and garden
notes), and runs the 4.3 query for "utility bill":

1. the `multi_match` sub-query alone returns no documents, so only the
   neural side can find the bill;
2. the `hybrid` query with `min_score` at 0.35 cosine (Lucene 0.675)
   returns the bill alone;
3. the same query at 0.60 cosine (Lucene 0.80, above the bill's 0.7893)
   returns nothing, so the threshold is applied.

The ticket adds no production code: one test file, a line in design 7.3,
and a validation file.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first.** The agent writes the test and runs it
  through `make` before the resources it needs exist, keeping the output:
  a red run on a fresh `nevis-test` with the startup check's steps emptied
  by a scratch pytest plugin, so the `documents` alias is missing.
- **Phase 2** is the green run (`make test-integration` and `make check`)
  and the design line.
- **Phase 3 is checked by commands:** acceptance criterion 2 ("fails if the
  threshold is set far above or below") is a property of the test, which
  the test can't show about itself. Two runs with the threshold changed in
  a scratch copy of the test file, mounted over the real one, must fail.

No phase is configuration. Every command and its output, with `(exit N)`,
goes in `meta/validations/2026-12-07-0021-radial-search-integration-test.md`.

## Current State Analysis

- **The resources exist and are versioned.** Step 5 creates
  `documents-ingest` and `documents-hybrid` (v1) from
  `app/bootstrap/resources/pipelines/`, and step 6 creates `documents-v1`
  behind the `documents` alias from
  `app/bootstrap/resources/mappings/documents.v1.json`. They match 0012's
  definitions: the mapping's settings and properties are the same, the
  ingest pipeline has `script`, `text_chunking` (150 tokens, 0.2 overlap),
  `text_embedding`, `remove`, and the search pipeline has
  `neural_query_enricher` and min-max with weights `[0.3, 0.7]`.
- **Integration helpers** (`tests/integration/conftest.py`): `opensearch`,
  `ollama`, `without_the_indices` (deletes every index in `MAPPINGS`; their
  aliases go with them). `test_indices.py` has a `run_steps(opensearch,
  ollama)` that runs the full `STEPS` with
  `StartupContext(Settings(), opensearch, ollama=ollama)`, which
  `test_client_mapping.py` imports along with `alias_targets`
  (`test_pipelines.py` and `test_embedding_model.py` have their own
  variants, which return a value), and test files
  guard a write with `alias_targets(...)` so a red run never writes to a
  missing alias (0018).
- **Other tests write to `documents`.** `test_indices.py` saves "Quarterly
  energy statement" ("The electricity supply rate rose this month, so the
  direct debit changed.") through the alias, twice per run (the chunks
  test and the strict-mapping case, which is rejected). That text is close
  to "utility bill", so it would come back from the radial query and break
  "returns the bill alone" and "returns nothing".
- **No query builder yet.** The ticket says the query dict is built in the
  test; 4.3's builder is a later step and can reuse it. There is no
  `SEARCH_DOCUMENT_MIN_SIMILARITY` setting yet (`app/config.py`), so the
  test holds the threshold as a constant, with 4.4's conversion
  `(1 + cos) / 2`.
- **Design 7.3** already says the radial check is "kept as an integration
  test on the real resources (0021)", but names no test.

### Key Discoveries

Figures re-checked at planning on the dev stack (`nevis`, commit
`963735f`, OpenSearch 3.10.1, MiniLM `s1MdTKIBsNrceW0Dntz3`, both
pipelines at version 1), with a throwaway index `spike-0021-documents`
created from `documents.v1.json` as it is (so it uses `documents-ingest`
and `documents-hybrid` as default pipelines), 0012's two documents saved
in it, and the index deleted afterwards. Output in the session scratchpad
(`s21/check-output.txt`):

| Check | Result | 0012 |
|---|---|---|
| chunks / vectors | bill 1 × 384, garden notes 3 × 384, no `embedding_source` | same |
| `multi_match` "utility bill" alone (`2<75%`) | total 0 | (not run) |
| neural-only, `k: 10` | bill Lucene 0.7893356 (cosine 0.5787); garden notes 0.5036023 (cosine 0.0072) | same, to the last digit |
| `hybrid`, `min_score` 0.675 | bill alone, score 0.7 | (not run for this query) |
| `hybrid`, `min_score` 0.80 | total 0 | (not run) |
| `hybrid`, `min_score` 0.95 (cosine 0.9) | total 0 | |
| `hybrid`, `min_score` 0.25 (cosine −0.5) | both: bill 0.7, garden notes 0.0007 | |

- The bill's hybrid score is 0.7: the lexical side finds nothing, so only
  the neural weight counts (as for "address proof" in 0012).
- **The default search pipeline applies through the alias.** On the dev
  stack, the 0.675 query on `documents` returns `total 0` with no error,
  and with `?search_pipeline=_none` it fails with `model_id must be
  provided` (`s21/alias-output.txt`, `s21/alias2-output.txt`).
- **The thresholds are clear of the scores:** 0.675 is 0.114 below the
  bill and 0.171 above the garden notes. The 0.80 control is 0.011 above
  the bill: close, as the ticket's own example, but the scores are
  identical across 0012 and today.
- **0.60 cosine is exactly Lucene 0.80** (`(1 + 0.6) / 2`), so the test
  can hold both thresholds as cosine, like the setting will.
- **"utility" isn't in the bill.** `multi_match` is `best_fields`: per
  field, "utility bill" has two clauses, so `2<75%` needs both. "bill"
  matches `title` and, stemmed by the `english` analyzer from "Billing",
  `content`, but "utility" is in neither. (Corrected after review 1: this
  first said `content` had neither term.)
- **A scratch plugin can empty the steps.** A pytest plugin loaded with
  `-p` (mounted at `/red`, `PYTHONPATH=/red`) that sets
  `app.bootstrap.checks.STEPS = ()` in `pytest_configure` runs before the
  test modules are imported, so their `from app.bootstrap.checks import
  STEPS` gets `()` (checked: `STEPS seen by the test module: ()`,
  `s21/plugin-output.txt`). `run_startup_check` with no steps just logs
  `Startup check passed`.

## Desired End State

- `tests/integration/test_radial_search.py` (new) holds one test, passing
  in `make test-integration`.
- Design 7.3 names it.
- `meta/validations/2026-12-07-0021-radial-search-integration-test.md`
  holds the red run, the green runs and the two threshold runs.
- Nothing under `app/`, `Makefile` or the compose files changes
  (`git status --porcelain app/ Makefile docker-compose*.yml` empty).

## What We're NOT Doing

- **The brief's "address proof" example:** 0022 (the ticket says so).
- **A query builder or a `SEARCH_DOCUMENT_MIN_SIMILARITY` setting:** a
  later step (4.3, 6.7). The test holds its own query dict and constants.
- **Asserting exact scores** (0.7893, 0.7): the test checks which
  documents come back at each threshold, which is the behaviour. The
  scores are in the notes and in this plan.
- **A filter on the query** to keep out other tests' documents: it would
  change 4.3's query. The test empties the indices first instead (see
  Implementation Approach).
- **Other query pairs** ("electricity bill", "NevisWealth"): the ticket
  names one pair and one control.
- **Simplify, review and closing the ticket:** outside this plan.

## Implementation Approach

### One test, three checks in order

One test function, since the ticket describes one test whose first check
is a precondition ("the test confirms this first"):

1. the lexical sub-query alone returns `[]`;
2. `hybrid` at 0.35 returns `[bill_id]`;
3. `hybrid` at 0.60 returns `[]`.

A failure names its line. Splitting into three tests would save and embed
the documents three times for no extra coverage.

### Keeping out other tests' documents

The test uses the existing `without_the_indices` fixture, then runs the
steps, which create the three indices empty. The index then holds only the
test's two documents, so:

- "returns no documents" is meant literally, as the ticket says, and a
  stray document can't pass or fail the test;
- the query is 4.3's unchanged, with no filter;
- the set-up is 0012's (two documents), so the hybrid scores match the
  notes.

Alternatives considered: unique IDs with assertions restricted to the
test's IDs (weaker: "returns nothing" would become "returns none of ours",
and another test's energy statement could still pass the radial cut
unnoticed), and an `ids` filter (changes the query). Each document still
gets a fresh `uuid4` ID, as in the other integration tests. Deleting the
indices is safe: every other test runs `STEPS` first and saves its own
data, and `test_indices.py` already does the same.

### The query

Built in the test, shaped as 4.3:

```python
def lexical(text: str) -> dict[str, Any]:
    return {
        "multi_match": {
            "query": text,
            "fields": ["title^2", "content"],
            "minimum_should_match": "2<75%",
        }
    }


def hybrid(text: str, min_similarity: float) -> dict[str, Any]:
    return {
        "hybrid": {
            "queries": [
                lexical(text),
                {
                    "nested": {
                        "path": "embedding_chunks_vector",
                        "score_mode": "max",
                        "query": {
                            "neural": {
                                "embedding_chunks_vector.knn": {
                                    "query_text": text,
                                    "min_score": lucene_score(min_similarity),
                                }
                            }
                        },
                    }
                },
            ]
        }
    }
```

No `model_id` and no pipeline named: the index's default search pipeline
supplies both, which is part of what the test pins. `lucene_score(cos)`
is `(1 + cos) / 2` (4.4).

### Failing first

As in 0015–0020, the red run goes through `make test-integration` with a
scratch compose override passed through `TEST_COMPOSE`. Here the override
also mounts a scratch plugin that empties `STEPS`, and `PYTEST_ADDOPTS`
names the new file only. On the fresh `nevis-test` stack nothing is
created, so the alias guard raises `NotFoundError` (404) before anything
is written. The test file is the one that later passes, unchanged.

## Phase 1: The test, written first

### Overview

Write the test, then run it through `make` before the resources it needs
exist. Lint and type-check it.

### Changes Required

#### 1. `tests/integration/test_radial_search.py` (new)

Constants:

- `QUERY = "utility bill"`
- `MIN_SIMILARITY = 0.35` (4.4's default)
- `ABOVE_THE_BILL = 0.60` (Lucene 0.80; the bill is 0.579)
- `BILL_TITLE`, `BILL_CONTENT`: 0012's bill, word for word ("Northgrid
  Energy. Account number 4417 2290 18. … collected by direct debit on 15
  April 2026.", with `£`)
- `GARDEN_TITLE = "Garden maintenance notes"`, `GARDEN_PASSAGE`: 0012's
  passage; the content is the passage 10 times, joined by one space

Helpers, as in the other files:

- `run_steps(opensearch, ollama)`: full `STEPS`.
- `document(title, content)`: the six API fields (`id` a fresh `uuid4`,
  `client_id` a fresh `uuid4`, `summary` a fixed sentence, `created_at`
  `"2026-12-07T00:00:00Z"`).
- `lucene_score`, `lexical`, `hybrid` as above.
- `found(opensearch, query) -> list[str]`: `search(index="documents",
  body={"query": query})`, the hits' `_id`s.

The test:

```python
@pytest.mark.usefixtures("without_the_indices")
async def test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient
) -> None:
    await run_steps(opensearch, ollama)
    assert sorted(await opensearch.indices.get_alias(name="documents")) == ["documents-v1"]
    bill = document(BILL_TITLE, BILL_CONTENT)
    garden = document(GARDEN_TITLE, " ".join([GARDEN_PASSAGE] * 10))
    for body in (bill, garden):
        await opensearch.create(
            index="documents", id=body["id"], body=body, params={"refresh": "wait_for"}
        )

    assert await found(opensearch, lexical(QUERY)) == []
    assert await found(opensearch, hybrid(QUERY, MIN_SIMILARITY)) == [bill["id"]]
    assert await found(opensearch, hybrid(QUERY, ABOVE_THE_BILL)) == []
```

(The exact shape is the implementer's; the three checks, their order, the
alias guard before any write and the fixture are what the plan pins.)

#### 2. The red run (agent runs, records)

Scratch files in the session scratchpad (`$S`), not the repo:

- `$S/red/nevis_0021_no_steps.py`:

  ```python
  import app.bootstrap.checks as checks


  def pytest_configure(config):
      checks.STEPS = ()
  ```

- `$S/red.yml`:

  ```yaml
  services:
    tools:
      volumes:
        - $S/red:/red:ro
      environment:
        PYTHONPATH: /red
        PYTEST_ADDOPTS: -p nevis_0021_no_steps tests/integration/test_radial_search.py
  ```

  (with `$S` written out as the absolute WSL path)

Commands, in one WSL script from `/mnt/f/Nevis - Backend Home Assignment`:

```bash
git status --porcelain app/ Makefile docker-compose.yml docker-compose.test.yml
make test-integration TEST_COMPOSE="docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f $S/red.yml"
make lint
make typecheck
```

### Success Criteria

#### Automated Verification

- [x] `git status --porcelain app/ Makefile docker-compose.yml
      docker-compose.test.yml` is empty.
- [x] The red run collects one test, which fails at the alias guard with
      `NotFoundError` (404, `documents`); `make` exits 2. The output shows
      no document was written (the failure is before `create`).
- [x] `make lint` and `make typecheck` pass.
- [x] All outputs are in the validation file.

---

## Phase 2: Green run and the design

### Overview

Run the whole suite with the test, then name it in the design.

### Changes Required

#### 1. `meta/research/2026-12-01-search-api-architecture.md`, 7.3

In the "Radial search (4.4)" bullet, after "kept as an integration test on
the real resources (0021)", name the test:
`tests/integration/test_radial_search.py`. Add that it runs 4.3's query
for "utility bill" against an electricity bill and garden notes, at the
default threshold (bill alone) and above the bill's similarity (nothing).

### Success Criteria

#### Automated Verification

- [x] `make test-integration` passes, exit 0, with
      `test_radial_search.py` passing among the others.
- [x] `make check` passes.
- [x] `git status --porcelain` lists only the test file, the design, the
      plan and the validation file.

---

## Phase 3: Threshold checks (by commands)

### Overview

Show acceptance criterion 2: the test fails when its threshold is far
above or below the measured similarities. The repo's test file isn't
edited: a scratch copy with one constant changed is mounted over it.

### Commands

For each `VALUE` in `0.9` (far above the bill's 0.579; Lucene 0.95) and
`-0.5` (far below the garden notes' 0.0072; Lucene 0.25):

```bash
sed "s/^MIN_SIMILARITY = 0.35$/MIN_SIMILARITY = $VALUE/" tests/integration/test_radial_search.py > $S/mutant/test_radial_search.py
grep -n '^MIN_SIMILARITY' $S/mutant/test_radial_search.py
printf 'services:\n  tools:\n    volumes:\n      - %s/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro\n    environment:\n      PYTEST_ADDOPTS: tests/integration/test_radial_search.py\n' "$S" > $S/mutant.yml
make test-integration TEST_COMPOSE="docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f $S/mutant.yml"
```

`sha256sum tests/integration/test_radial_search.py` runs before the first
run and after the second, to show the repo's file is untouched (it's not
committed yet, so `git diff` can't show it).

### Success Criteria

#### Automated Verification

- [x] `0.9`: the test fails on the second check (`[] == [<bill id>]`),
      exit 2.
- [x] `-0.5`: the test fails on the second check (`[<bill id>, <garden
      id>] == [<bill id>]`), exit 2.
- [x] The repo's test file has the same `sha256sum` before and after.
- [x] Each command and its output, with `(exit N)`, is in the validation
      file.

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Integration Tests

- 0012's pair on the real resources, created by the startup check: the
  lexical side alone finds nothing; radial `min_score` inside `hybrid`, on
  the nested lucene `knn_vector`, through the default search pipeline
  reached via the alias, keeps the bill and drops the garden notes at the
  default threshold, and drops the bill above its similarity.

### Acceptance criteria → tests

| Criterion | Tests and checks |
|---|---|
| AC1: passes in `make test-integration` | Phase 2 green run |
| AC2: fails if the threshold is far above or below 0012's similarities | Phase 3 runs at 0.9 and −0.5; the test's own third check (0.60 → nothing); the fourth check (−0.5 → both documents, added after review 1), shown by the Round 1 no-garden mutant |
| AC3: design 7.3 names the test | Phase 2 change 1 |
| Req: startup check on `nevis-test`, two documents through `documents` | the test's set-up and alias guard |
| Req: `multi_match` alone returns nothing | first check |
| Req: `hybrid` at 0.35 returns the bill, not the garden notes | second check |
| Req: above the bill's score returns nothing | third check |
| Req: written to fail first, before the resources exist | Phase 1 red run |

## Performance Considerations

- The test adds a few seconds to `make test-integration`: recreating three
  empty indices and embedding four chunks.

## Migration Notes

- None: no production code or resource changes.
- If 0022 or a later ticket changes the model or the threshold, the pair
  and the control are re-checked against it (ticket's drafting notes); the
  test's constants are where they change.

## References

- Ticket: `meta/tickets/0021-radial-search-integration-test.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (4.3, 4.4,
  7.3)
- Decision: `meta/decisions/ADR-0003-hybrid-search-strategy.md`
- 0012: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
- Red-run pattern: `meta/plans/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md`
  (alias guard, `TEST_COMPOSE` override),
  `meta/validations/2026-12-07-0017-ingest-and-search-pipelines.md`
- Code: `tests/integration/conftest.py` (`without_the_indices`),
  `tests/integration/test_indices.py` (`run_steps`, `alias_targets`,
  the "Quarterly energy statement" document),
  `app/bootstrap/resources/mappings/documents.v1.json`,
  `app/bootstrap/resources/pipelines/`, `Makefile` (`test-integration`)
