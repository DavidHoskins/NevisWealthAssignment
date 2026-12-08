---
date: "2026-12-08"
type: validation
ticket: "0056"
plan: meta/plans/2026-12-08-0056-reviewer-first-readme-and-docs.md
---

# 0056: Reviewer-First README and `docs/`: validation

Documentation only, checked by commands. Every command ran in WSL Ubuntu
through a script file, from `/mnt/f/Nevis - Backend Home Assignment`.

## Phase 1: baseline (before any edit)

Script `01-baseline.sh`:

```
$ git branch --show-current
ticket/0056-reviewer-first-readme-and-docs
(exit 0)
$ git status --short
(exit 0)
$ git log --oneline -3 master
36bdc6f Complete ticket 0055
48237ee Add review and PR doc for ticket 0055 and close it
475a699 Correct the document-search explanation (ticket 0055)
(exit 0)
$ ls docs
ls: cannot access 'docs': No such file or directory
(exit 2)
$ wc -l README.md
721 README.md
(exit 0)
$ grep -nE '^#{1,6} ' README.md
1:# Nevis Search API
13:## Quick start
26:## Developer workflow
65:### Evaluation
79:## Running the stack
111:## Configuration
226:## Authentication
260:## Clients
287:## Documents
329:## Errors
387:## Search
419:### Example queries
486:## Health
531:## Startup check
632:## Known limitations
696:## Future work
712:## Agent workflow
(exit 0)
$ grep -noE '\b00[0-9]{2}\b' README.md
72:0047
73:0047
77:0047
406:0050
429:0050
596:0045
599:0050
602:0050
654:0045
655:0050
657:0049
660:0045
660:0047
661:0050
661:0050
677:0050
680:0047
686:0050
700:0047
702:0023
704:0022
708:0047
(exit 0)
$ grep -noE 'meta/[A-Za-z0-9_./-]+' README.md
72:meta/evaluation/0047/minilm-uses-
77:meta/notes/2026-12-08-0047-evaluation.md
429:meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md
686:meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
719:meta/tickets
719:meta/plans
719:meta/validations
720:meta/reviews/prs
720:meta/prs
(exit 0)
```

## Phases 2 and 3: edits

`docs/configuration.md`, `docs/operations.md`, `docs/evaluation.md`,
`docs/development.md` and `docs/examples.md` were written, then
`README.md`. The check script (`02-checks.sh`) was run after each round of
README trimming; the README's line count went 356, 281, 261, 255, 248. The
final run is below.

## Phase 4: checks (after the edits)

Script `02-checks.sh` (final run, `06`). The ticket-number grep is run
literally, then with ADR names (`ADR-00NN`, which the README must link)
filtered out.

```
$ wc -l README.md docs/*.md
  248 README.md
  155 docs/configuration.md
   20 docs/development.md
   36 docs/evaluation.md
   67 docs/examples.md
  252 docs/operations.md
  778 total
(exit 0)
$ grep -nE '\b00[0-9]{2}\b|meta/(notes|validations|tickets|plans)' README.md
52:| Python and FastAPI ([ADR-0001](meta/decisions/ADR-0001-python-fastapi-stack.md)) | OpenAPI and validation from the models | Python held at 3.12 by opensearch-py |
53:| OpenSearch as the only store ([ADR-0007](meta/decisions/ADR-0007-opensearch-single-store.md); replaces Postgres, [ADR-0002](meta/decisions/ADR-0002-postgres-pgvector-storage.md)) | The engine does relevance, chunking, embedding and hybrid ranking | No unique constraint: email uniqueness needs a reservation index; single node, no backups |
54:| Keywords for clients, hybrid for documents, RRF merge ([ADR-0003](meta/decisions/ADR-0003-hybrid-search-strategy.md)) | Names and emails need exact and fuzzy words; documents need meaning | RRF interleaves by position, not by absolute strength |
55:| Embedding model inside OpenSearch ML Commons ([ADR-0004](meta/decisions/ADR-0004-local-embedding-model.md)) | No vectors or ML libraries in the api | MiniLM is small and general: it doesn't know what documents are used for. bge-m3 lost the evaluation ([ADR-0010](meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md), withdrawn) |
56:| One ranked list with `type`; summary instead of content ([ADR-0005](meta/decisions/ADR-0005-unified-search-response.md)) | Follows the brief; small results | No score; no way to read `content` back |
57:| LLM summary during the upload, no fallback ([ADR-0006](meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md)) | Every stored document has a real summary; data stays local | Uploads take seconds (two model calls) and depend on Ollama |
58:| Fail fast and loudly ([ADR-0008](meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md)) | No partial results, no silent cuts, mismatches stop the start | A version mismatch needs `make clean` in development |
59:| API keys everywhere ([ADR-0009](meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md)) | Simple, rotatable, tested in every suite | OpenSearch security is off locally (localhost only) |
(exit 0)
$ grep -noE '(ADR-)?\b00[0-9]{2}\b|meta/(notes|validations|tickets|plans)' README.md | grep -v ':ADR-'   # ticket numbers other than ADR names
(exit 1)
$ grep -nE '\b00[0-9]{2}\b|meta/(notes|validations|tickets|plans)' docs/*.md
docs/evaluation.md:10:`meta/evaluation/0047/minilm-uses-<true|false>-run<RUN>/` (set
docs/evaluation.md:17:[the evaluation note](../meta/notes/2026-12-08-0047-evaluation.md).
docs/evaluation.md:36:[the per-phrase uses chunks note](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md).
(exit 0)
$ link check over README.md and docs/*.md (relative files and #anchors)
ok: README.md -> #clients
ok: README.md -> #documents
ok: README.md -> #search
ok: README.md -> meta/research/2026-12-01-search-api-architecture.md
ok: README.md -> meta/decisions/
ok: README.md -> meta/decisions/ADR-0001-python-fastapi-stack.md
ok: README.md -> meta/decisions/ADR-0007-opensearch-single-store.md
ok: README.md -> meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: README.md -> meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: README.md -> meta/decisions/ADR-0004-local-embedding-model.md
ok: README.md -> meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: README.md -> meta/decisions/ADR-0005-unified-search-response.md
ok: README.md -> meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: README.md -> meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: README.md -> meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: README.md -> docs/configuration.md#authentication
ok: README.md -> docs/operations.md#logs
ok: README.md -> #errors
ok: README.md -> docs/configuration.md#document-limits
ok: README.md -> docs/evaluation.md#the-similarity-threshold
ok: README.md -> docs/examples.md
ok: README.md -> docs/operations.md#errors-in-detail
ok: README.md -> #authentication
ok: README.md -> docs/operations.md#health
ok: README.md -> docs/evaluation.md#the-similarity-threshold
ok: README.md -> docs/configuration.md
ok: README.md -> docs/operations.md
ok: README.md -> docs/evaluation.md
ok: README.md -> docs/development.md
ok: README.md -> docs/examples.md
ok: docs/configuration.md -> operations.md#logs
ok: docs/configuration.md -> ../README.md#documents
ok: docs/configuration.md -> operations.md#errors-in-detail
ok: docs/configuration.md -> #redaction
ok: docs/development.md -> ../CLAUDE.md
ok: docs/development.md -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md -> ../meta/decisions/
ok: docs/development.md -> ../.claude/skills/orchestrate/SKILL.md
ok: docs/evaluation.md -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/examples.md -> ../README.md#search
ok: docs/examples.md -> ../README.md#known-limitations
ok: docs/operations.md -> #health
ok: docs/operations.md -> #startup-check
ok: docs/operations.md -> evaluation.md
ok: docs/operations.md -> #logs
ok: docs/operations.md -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md -> configuration.md#logging
links checked: 48, broken: 0
(exit 0)
$ old README headings (master) found as headings in README.md or docs/*.md
found: Nevis Search API -> README.md 
found: Quick start -> README.md 
found: Developer workflow -> docs/operations.md 
found: Evaluation -> docs/evaluation.md 
found: Running the stack -> docs/operations.md 
found: Configuration -> docs/configuration.md 
found: Authentication -> README.md docs/configuration.md 
found: Clients -> README.md 
found: Documents -> README.md 
found: Errors -> README.md 
found: Search -> README.md 
found: Example queries -> README.md docs/examples.md 
found: Health -> README.md docs/operations.md 
found: Startup check -> docs/operations.md 
found: Known limitations -> README.md 
found: Future work -> README.md 
found: Agent workflow -> docs/development.md 
(exit 0)
$ new headings
README.md:1:# Nevis Search API
README.md:13:## How it works
README.md:46:## Trade-offs
README.md:61:## Where to look in the code
README.md:71:## Deliberate extras beyond the brief
README.md:79:## Quick start
README.md:92:## Authentication
README.md:99:## Clients
README.md:121:## Documents
README.md:149:## Search
README.md:176:### Example queries
README.md:183:## Errors
README.md:201:## Health
README.md:209:## Known limitations
README.md:233:## Future work
README.md:243:## More documentation
docs/configuration.md:1:# Configuration
docs/configuration.md:9:## Logging
docs/configuration.md:25:## Request IDs
docs/configuration.md:37:## Redaction
docs/configuration.md:97:## Summaries
docs/configuration.md:112:## Document limits
docs/configuration.md:122:## The uses line
docs/configuration.md:130:## Authentication
docs/development.md:1:# Development
docs/development.md:3:## Project rules
docs/development.md:12:## Agent workflow
docs/evaluation.md:1:# Evaluation
docs/evaluation.md:3:## Running an evaluation
docs/evaluation.md:19:## The similarity threshold
docs/examples.md:1:# Example queries
docs/operations.md:1:# Operations
docs/operations.md:3:## Developer workflow
docs/operations.md:43:## Running the stack
docs/operations.md:75:## Health
docs/operations.md:100:## Startup check
docs/operations.md:198:## Logs
docs/operations.md:233:## Errors in detail
(exit 0)
$ README diagram line widths
 73|caller (curl, Swagger UI at /docs): HTTP 127.0.0.1:8000, header X-API-Key
  7|      v
 68|+------------------------------------------------------------------+
 68|| api (FastAPI): routes -> services -> repositories / summariser   |
 68|+-------------+---------------------------------+------------------+
 63|              | network "search"                | network "llm"
 49|              v                                 v
 68|+-----------------------------------+   +--------------------------+
 68|| opensearch                        |   | ollama                   |
 68||  aliases: clients, documents,     |   |  qwen2.5:1.5b            |
 68||   client-emails                   |   |  summary and uses line   |
 68||  ML Commons: MiniLM embeddings    |   +--------------------------+
 37||  ingest pipeline: chunk, embed    |
 37||  search pipeline: hybrid scores   |
 37|+-----------------------------------+
(exit 0)
```

Results:

- `wc -l README.md` is 248, inside 200–250.
- The literal grep finds only the ADR links in the README; with ADR names
  filtered out it finds nothing (exit 1). In `docs/` it finds the two
  evaluation note links and the default `EVAL_RESULTS` path
  (`meta/evaluation/0047/`), which is the `Makefile`'s real default and
  kept as a fact.
- 48 links checked, none broken.
- All 17 old headings are headings in the new files; none removed.

Script `07-make-check.sh`:

```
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
================ 1249 passed, 81 deselected in 67.73s (0:01:07) ================
(exit 0)
$ git status --short
 M README.md
?? docs/
(exit 0)
$ git diff --stat master -- README.md
 README.md | 777 ++++++++++++--------------------------------------------------
 1 file changed, 152 insertions(+), 625 deletions(-)
(exit 0)
```

## Review fix round 1 (after the edits above)

The review's one major finding (no example search response in the README)
put one search back, with facts moved to `docs/` to stay within 250 lines
(see the review). The same checks, re-run:

```
$ wc -l README.md docs/*.md
  250 README.md
  155 docs/configuration.md
   26 docs/development.md
   36 docs/evaluation.md
   67 docs/examples.md
  258 docs/operations.md
  792 total
(exit 0)
$ grep -noE '(ADR-)?\b00[0-9]{2}\b|meta/(notes|validations|tickets|plans)' README.md | grep -v ':ADR-'
(exit 1)
$ grep -nE '\b00[0-9]{2}\b|meta/(notes|validations|tickets|plans)' docs/*.md
docs/evaluation.md:10:`meta/evaluation/0047/minilm-uses-<true|false>-run<RUN>/` (set
docs/evaluation.md:17:[the evaluation note](../meta/notes/2026-12-08-0047-evaluation.md).
docs/evaluation.md:36:[the per-phrase uses chunks note](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md).
(exit 0)
$ link check over README.md and docs/*.md
links checked: 48, broken: 0
(exit 0)
$ old README headings (36bdc6f) found as headings in README.md or docs/*.md
found: all 17 (as above)
$ make check
================ 1249 passed, 81 deselected in 71.11s (0:01:11) ================
Required test coverage of 90.0% reached. Total coverage: 100.00%
(exit 0)
```

## Where each old section went

| Old section | Now |
|---|---|
| Nevis Search API, Quick start | README, unchanged |
| Developer workflow (`make` table, test stack, volumes) | `docs/operations.md#developer-workflow` (adds a `make eval` row linking to Evaluation) |
| Evaluation | `docs/evaluation.md#running-an-evaluation` |
| Running the stack | `docs/operations.md#running-the-stack` |
| Configuration: intro, logging, request IDs, redaction, summaries, document limits, `DOCUMENT_USES_EXPANSION` | `docs/configuration.md` (one section each) |
| Authentication | README (short); rotation, ordering, OpenAPI test, `.env.example` placeholder in `docs/configuration.md#authentication` |
| Clients | README; the reservation-left-behind `ERROR` line in `docs/operations.md#logs` |
| Documents | README (trimmed); the log fields and `Document not saved` in `docs/operations.md#logs` |
| Errors | README (table); the `413` status line, ordering, no-echo rule, `/docs` coverage in `docs/operations.md#errors-in-detail`; the logging paragraphs in `docs/operations.md#logs` |
| Search | README, with the 0055 review's wording points; the DEBUG log lines in `docs/operations.md#logs` |
| Example queries | `docs/examples.md`, unchanged except: the validation link and ticket number removed, "content chunk" now "title-and-content chunk", links back to the README; README keeps the `utility bill` request and response and a one-line summary of the others |
| Health | README (short, the 200/503 bodies); the up rules, the restart caveat, timeouts and the compose check in `docs/operations.md#health`; `Dependency down` in `docs/operations.md#logs` |
| Startup check | `docs/operations.md#startup-check` |
| Known limitations | README, shortened; the aiohttp `_retry_connection` note in `docs/development.md#dependency-upgrades` |
| Future work | README, shortened |
| Agent workflow | `docs/development.md#agent-workflow` |

## Removed

- Ticket numbers throughout, and "0050's evaluation" wording.
- The link to `meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`
  in Example queries, and the `meta/tickets|plans|validations|reviews/prs|prs`
  paths in Agent workflow (now "under `meta/`").
- The upgrade notes for stacks started before 0045 or 0050, and the `.env`
  0.45 note (startup step 6).
- "design 8.3" (the sentence already said it), "design 8.7" (replaced by the
  sentence it pointed at: the double registration), "design 2.1" (now a
  link to the design's `clients` index heading).
- From Known limitations: the 0049 smoke-test figure (0.396 for the whole
  line as one chunk), the council tax bill's "proof of employment", the
  cost of the second model call (now "two model calls" in Trade-offs), and
  the "<document> markers are escaped" sentence.
- From Future work: "if search latency allows it" and the synonym examples.
- From Health: the separate up/down JSON blocks (now one line each).
