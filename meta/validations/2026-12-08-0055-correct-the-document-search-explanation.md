---
date: "2026-12-08T23:45:00+00:00"
type: validation
ticket: "0055"
---

# 0055: Correct the Document-Search Explanation, Validation

Run in WSL Ubuntu on branch `ticket/0055-correct-the-document-search-explanation`
(from `master` `f8d99f5`), from scripts in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\l55\`,
each run as `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`. Each script
sources `pre.sh`, which `cd`s to the repo and defines
`run() { printf '$ %s\n' "$1"; eval "$1" 2>&1; printf '(exit %s)\n\n' "$?"; }`.
`s01-before.sh` wrote `o01`–`o04` before the edits; `s02-after.sh` wrote
`o05`–`o06` after them. Every WSL call exited 0. Each block below is the
output file, copied verbatim by `s03-validation.sh`. `grep -c` exits 1 when
it counts 0, which is the expected result there.

## Results

| Check | Expected | Got | Output |
|---|---|---|---|
| Old claims, before | found | README `:399`, `:679-680`; design `:923`; note `:113-114` | `o01` |
| "utility" in the bills' titles and content | 0 | 0 in the electricity bill (title, content), the gas bill (title, content) and the radial test's bill | `o02` |
| Keyword sub-query | `multi_match`, `title^2` + `content`, `2<75%` | as expected (`queries.py:72-76`, `:4`) | `o03` |
| Meaning sub-query | nested `neural`, `min_score` from the threshold | as expected (`queries.py:78-90`) | `o03` |
| Analyser, combination | `english`; min-max, 0.3 / 0.7 | as expected; default 0.56 in `.env.example` | `o03` |
| Radial test's keyword check | keyword sub-query alone finds nothing for "utility bill" | `test_radial_search.py:94` asserts `[]` | `o04` |
| Cosines | electricity bill 0.58, gas bill 0.477 | 0.5787 / 0.4772 (0050 note `:38`, validation `:1626`…, smoke `:2298`) | `o04` |
| Old claims, after | none | none (`grep` exit 1); new wording found | `o05` |
| Files changed | README, design, note | those three | `o05` |
| `make check` | pass | 1249 passed, 100% coverage | `o06` |

The evidence: "utility bill" has two words, so the keyword sub-query needs
both in one field (`2<75%`); neither bill says "utility", so neither has a
keyword match, as the radial test asserts. The electricity bill is returned
by meaning (0.58 ≥ 0.56); the gas bill's best chunk is 0.477, under the
threshold, so nothing returns it.

## Outputs

### `o01-claims-before.txt`

````
$ git rev-parse --abbrev-ref HEAD; git rev-parse --short HEAD; git status --short
ticket/0055-correct-the-document-search-explanation
f8d99f5
(exit 0)

$ grep -nE "Keywords don.t|keywords alone don.t|returned only when|counts only if" README.md meta/research/2026-12-01-search-api-architecture.md meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
README.md:399:  title and content words, or by meaning: a document counts only if one of
README.md:679:    chunk scores 0.477. Keywords don't bring it back, since a document is
README.md:680:    returned only when a chunk reaches the threshold
meta/research/2026-12-01-search-api-architecture.md:923:  reaches the gas bill (0.477, and keywords alone don't return a
meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md:113:- "utility bill" no longer reaches the gas bill (0.4772). Keywords don't
meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md:114:  return it either, since a document is returned only when one of its
(exit 0)

$ grep -n "Keywords:" README.md
469:Keywords: "utility bill" in Mary's description, "bill" in the document's
(exit 0)

````

### `o02-bill-texts.txt`

````
$ sed -n 12p data/evaluation/documents.json
      "title": "Electricity bill, March 2026",
(exit 0)

$ sed -n 12p data/evaluation/documents.json | grep -ci utility
0
(exit 1)

$ sed -n 13p data/evaluation/documents.json | grep -ci utility
0
(exit 1)

$ sed -n 124p data/evaluation/documents.json
      "title": "Gas bill, January 2026",
(exit 0)

$ sed -n 124p data/evaluation/documents.json | grep -ci utility
0
(exit 1)

$ sed -n 125p data/evaluation/documents.json | grep -ci utility
0
(exit 1)

$ sed -n "13,18p" tests/integration/test_radial_search.py | grep -ci utility
0
(exit 1)

````

### `o03-code.txt`

````
$ sed -n "64,95p" app/search/queries.py
def document_query(q: str, size: int, min_similarity: float) -> dict[str, Any]:
    return {
        "size": size,
        "_source": SUMMARY_FIELDS,
        "query": {
            "hybrid": {
                "queries": [
                    {
                        "multi_match": {
                            "query": q,
                            "fields": ["title^2", "content"],
                            "minimum_should_match": AT_LEAST_MOST_WORDS,
                        }
                    },
                    {
                        "nested": {
                            "path": "embedding_chunks_vector",
                            "score_mode": "max",
                            "query": {
                                "neural": {
                                    "embedding_chunks_vector.knn": {
                                        "query_text": q,
                                        "min_score": lucene_score(min_similarity),
                                    }
                                }
                            },
                        }
                    },
                ]
            }
        },
    }
(exit 0)

$ grep -n "AT_LEAST_MOST_WORDS =" app/search/queries.py
4:AT_LEAST_MOST_WORDS = "2<75%"
(exit 0)

$ grep -n "english" app/bootstrap/resources/mappings/documents.v2.json
30:        "analyzer": "english"
34:        "analyzer": "english"
(exit 0)

$ cat app/bootstrap/resources/pipelines/documents-hybrid.v1.json
{
  "description": "documents-hybrid v1",
  "version": 1,
  "request_processors": [
    {
      "neural_query_enricher": {
        "default_model_id": "<MODEL_ID>"
      }
    }
  ],
  "phase_results_processors": [
    {
      "normalization-processor": {
        "normalization": {
          "technique": "min_max"
        },
        "combination": {
          "technique": "arithmetic_mean",
          "parameters": {
            "weights": [0.3, 0.7]
          }
        }
      }
    }
  ]
}
(exit 0)

$ grep -n "SEARCH_DOCUMENT_MIN_SIMILARITY" .env.example app/config.py
.env.example:26:SEARCH_DOCUMENT_MIN_SIMILARITY=0.56
(exit 0)

````

### `o04-tests-and-cosines.txt`

````
$ sed -n "9,13p;42,52p;94,99p" tests/integration/test_radial_search.py
QUERY = "utility bill"
MIN_SIMILARITY = 0.35
ABOVE_THE_BILL = 0.60
BELOW_THE_GARDEN_NOTES = -0.5
BILL_TITLE = "Electricity bill, March 2026"
def lexical(text: str) -> dict[str, Any]:
    return {
        "multi_match": {
            "query": text,
            "fields": ["title^2", "content"],
            "minimum_should_match": "2<75%",
        }
    }


def hybrid(text: str, min_similarity: float) -> dict[str, Any]:
    assert await found(opensearch, lexical(QUERY)) == []
    assert await found(opensearch, hybrid(QUERY, MIN_SIMILARITY)) == [bill["id"]]
    assert await found(opensearch, hybrid(QUERY, ABOVE_THE_BILL)) == []
    assert sorted(await found(opensearch, hybrid(QUERY, BELOW_THE_GARDEN_NOTES))) == sorted(
        [bill["id"], garden["id"]]
    )
(exit 0)

$ grep -n "0.5787 / 0.4772" meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
38:| utility bill → electricity / gas bill | 0.5787 / 0.4772 × 3 | same |
(exit 0)

$ grep -n "utility bill -> 0017: 0.4772" meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md
1626:utility bill -> 0017: 0.4772 (#2)
1652:utility bill -> 0017: 0.4772 (#2)
1678:utility bill -> 0017: 0.4772 (#2)
1704:utility bill -> 0017: 0.4772 (#2)
1730:utility bill -> 0017: 0.4772 (#2)
1756:utility bill -> 0017: 0.4772 (#2)
(exit 0)

$ grep -n "content chunk scores 0.58" meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md
2298:| `q=utility bill` | Mary, then the bill | Mary, then the bill (the bill's content chunk scores 0.58) | `smoke056/12` |
(exit 0)

````

### `o05-claims-after.txt`

````
$ grep -nE "Keywords don.t|keywords alone don.t|returned only when|counts only if" README.md meta/research/2026-12-01-search-api-architecture.md meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
(exit 1)

$ grep -n "Keywords:" README.md
400:  returned. Keywords: the title or the content holds the query's words: all
(exit 0)

$ grep -nE "keywords or by meaning|threshold applies only here|0.3 keywords and 0.7 meaning|content chunk scores 0.58|keywords miss it|no keyword match" README.md meta/research/2026-12-01-search-api-architecture.md meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
README.md:399:  found by keywords or by meaning, and a document found either way is
README.md:405:  threshold applies only here. The two scores are normalised and combined,
README.md:406:  0.3 keywords and 0.7 meaning. 0.56 comes from 0050's evaluation of one
README.md:685:    "utility", so the keywords miss it, and its best chunk scores 0.477
meta/research/2026-12-01-search-api-architecture.md:923:  reaches the gas bill (0.477; it has no "utility", so no keyword match
meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md:114:  so the keywords miss it, and its best chunk scores 0.4772 (corrected
meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md:116:  has no keyword match): at 0.564 the app's document query
(exit 0)

$ git status --short; git diff --stat
 M README.md
 M meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
 M meta/research/2026-12-01-search-api-architecture.md
 README.md                                          | 29 +++++++++++++---------
 .../2026-12-08-0050-per-phrase-uses-chunks.md      |  7 +++---
 .../research/2026-12-01-search-api-architecture.md |  4 +--
 3 files changed, 23 insertions(+), 17 deletions(-)
(exit 0)

````

### `o06-make-check.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 129 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1330 items / 81 deselected / 1249 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 21%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py ...................                  [ 53%]
tests/unit/test_documents_repository.py .......................          [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1560      0    270      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1249 passed, 81 deselected in 70.54s (0:01:10) ================
(exit 0)

````
