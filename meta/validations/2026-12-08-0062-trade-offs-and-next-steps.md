---
date: "2026-12-08"
type: validation
ticket: "0062"
plan: meta/plans/2026-12-08-0062-trade-offs-and-next-steps.md
---

# 0062: Trade-offs and Next Steps Document: validation

Documentation only. Every command ran in WSL Ubuntu from
`/mnt/f/Nevis - Backend Home Assignment` through script files in the
session scratchpad (`l62/`). The check scripts are lane A's latest copies
in `t60/checks/` (hashes below), mounted read-only into the `tools`
container. `l62/pending.txt` lists lane A's link contract (epic 0060):

```text
QUICKSTART.md
QUICKSTART.md#where-to-look-in-the-code
README.md#how-it-works
docs/api.md
docs/api.md#authentication
docs/api.md#clients
docs/api.md#documents
docs/api.md#search
docs/api.md#errors
docs/api.md#health
```

The dev stack was not used.

## 1. Source map

Where each source item went in `docs/trade-offs-and-next-steps.md`
(TO = Trade-offs, EE = Evaluation evidence, KL = Known limitations,
NS n = Next steps row n).

### README Trade-offs rows (`README.md:50-59`)

| README row | Target |
|---|---|
| Python and FastAPI (ADR-0001) | TO "Python and FastAPI" |
| OpenSearch as the only store (ADR-0007, ADR-0002) | TO "OpenSearch as the only store"; reservation index in TO "Email uniqueness"; single node in KL |
| Keywords for clients, hybrid for documents, RRF (ADR-0003) | TO "Keyword search for clients, hybrid search for documents" |
| Embedding model inside ML Commons; bge-m3 lost (ADR-0004, ADR-0010) | TO "The embedding model inside OpenSearch"; EE rows 3-4 |
| One ranked list with `type`; summary instead of content (ADR-0005) | TO "One ranked list" |
| LLM summary during the upload, no fallback (ADR-0006) | TO "The summary during the upload" (with the review's "summary gates the upload") |
| Fail fast (ADR-0008) | TO "Fail fast, and a startup check" |
| API keys everywhere (ADR-0009) | TO "API keys, and OpenSearch security off in the stack" |
| Deliberate extras (`README.md:71-77`) | TO "The scope" (all nine extras listed) |

### README Known limitations (`README.md:218-234`)

| README bullet | Target |
|---|---|
| "address proof" not met reliably (0.093, 0.226, 0.95, 0.35, 4 in 10, 6 of 6, 2 of 3) | KL first bullet; figures in TO "The uses line" and EE |
| A wrongly generated use matches in full; prompt injection | KL "A wrong uses phrase matches in full" |
| 0.56 rests on a small set; gas bill lost | KL "The 0.56 threshold rests on a small set" |
| Dense content: 8192 tokens, 40%, 100 chunks | KL "Dense content" and "Near the cap" |
| A save that timed out may still be stored | KL "A save that timed out can still complete" |

### README Future work (`README.md:236-244`)

| README item | Target |
|---|---|
| Stronger embedding model | NS 3 |
| Query-time expansion with the LLM | NS 2 |
| Cross-encoder re-rank on a larger model | NS 5 |
| Curated synonym list | NS 4 |
| Larger labelled set; synthetic seed dataset; pass/fail evaluation | NS 1 |
| Deployment security (OpenSearch security, TLS, smoke tests) | NS 15, 16 |
| Search highlights and pagination | NS 8 |

### Design 8.7 Known limitations (design lines 2069-2156)

| Design item | Target |
|---|---|
| Email uniqueness is global | KL; NS 23 |
| Single node, no backups | KL; NS 20 |
| No update, delete, pagination, `GET` | KL; NS 7, 8 |
| Slow uploads; 20k cap | KL "Uploads are slow", "Dense content" |
| English only | KL; NS 25 |
| RRF interleaves by position | TO "Keyword search ..." Cost |
| Prompt injection (6 of 6) | KL "A wrong uses phrase" |
| Dense content past 8192 tokens | KL "Dense content" |
| 40% of dense content in the last chunk | KL "Near the cap" |
| Memory circuit breaker | KL "A burst of large uploads" |
| Small general-purpose embedding model | TO "The embedding model"; KL first bullet |
| Restart of OpenSearch under a running API | KL "A restart of OpenSearch alone" |
| Save timeout may still store | KL |
| ~10 s hang after OpenSearch stops | KL "A request can wait about 10 s" |
| Duplicate registration on an interrupted first start | KL "An interrupted first start" |
| Restart mid-register leaves the model `REGISTERING` | Left out: rare (an OpenSearch restart inside the first start's register call); design 8.7 and 1.2 keep it. `docs/operations.md` does not mention it: a candidate for 0064 |
| Stray email reservation needs a manual fix | KL; NS 22 |
| Python 3.12 | TO "Python and FastAPI" Cost; NS 25 |

### Design Future Work (design lines 2160-2183)

| Design row | Target |
|---|---|
| Versioned migration scripts | NS 21 |
| Stronger embedding model | NS 3 |
| Threshold on a larger set | NS 1 |
| Query-time expansion | NS 2 |
| Cross-encoder re-rank | NS 5 |
| Curated synonym list | NS 4 |
| Asynchronous summaries | NS 11 |
| Summarise long documents in sections | NS 13 |
| Paragraph-then-fixed chunking | NS 14 |
| `lucene` to `faiss` | NS 25 |
| Search `social_links` | NS 10 |
| Automatic cleanup of stray reservations | NS 22 |
| `cross_fields` client matching | NS 6 |
| `GET` by ID and `Location` headers | NS 7 |
| Email uniqueness per tenant, rate limits on creates | NS 23 |
| Newer Python | NS 25 |
| Multilingual search | NS 25 |
| OpenSearch security in every environment | NS 15 |
| Deployment, Terraform, option A | NS 16; `#deployment` text |
| Managed AWS setup | NS 18 |
| Prometheus, rate limits, OAuth2/OIDC, per-key tenant | NS 23, 24 |
| Postgres as system of record | NS 19 |

Added from other sources: NS 9 (score, ADR-0005), NS 12 (upload
concurrency and idempotency, full-codebase review line 103), NS 17
(secrets store, design 8.6 line 2063-2064), NS 6 for documents too
(review line 107), NS 7 `Location` (review line 123).

### Build order steps 4-6 (design lines 2198-2200)

| Step | Target |
|---|---|
| 4 Query expansion | NS 2 |
| 5 Larger dataset, `make test-eval`, calibration report | NS 1 |
| 6 Deployment security | NS 15 |

### Review items (`meta/reviews/full-codebase-review-2026-12-08.md`)

| Line | Item | Target |
|---|---|---|
| 133 | State that the optional summary gates the required upload | TO "The summary during the upload" Cost |
| 107 | `cross_fields` | NS 6 |
| 123 | No `Location` on `201` | TO "The scope" Cost; NS 7 |
| 103 | Upload concurrency, no idempotency | NS 12; KL "Uploads are slow" |

## 2. Fact table

Each figure in the document, with its source line.

| Figure in the document | Section | Source |
|---|---|---|
| Python 3.12 (opensearch-py limit; tests 3.10-3.12) | TO Python; NS 25 | design 1373, 1375 |
| `400` malformed JSON, `415` `Content-Type` | TO Python | ADR-0001 64-65 |
| 10 to 14 hours | TO Python | `Nevis - Assignment.txt` 138; ADR-0001 22 |
| 384 dimensions, `all-MiniLM-L6-v2` | TO embedding model | ADR-0004 53-54 |
| Chunks of 150 tokens | TO embedding model | `app/bootstrap/resources/pipelines/documents-ingest.v3.json` 14 |
| 0.3 keyword, 0.7 semantic | TO keyword/hybrid | ADR-0003 83 |
| Five Ollama models, only bge-m3 separates, margin 0.011 | TO embedding model | `meta/notes/2026-12-08-0045-embedding-model-probe.md` 24-28, 55-56; ADR-0010 33-35 |
| bge-m3 lost on every measure on 25 documents | TO embedding model | ADR-0010 17-19 |
| Upload median 6.0 s | TO summary; EE | `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md` 42 |
| About 50 s for content that fills the context | TO summary | `meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md` 43-44 (50.9 s cold, 48.4-49.2 s warm) |
| `502`, `503`, `504` on dependency failure | TO fail fast | ADR-0008 46-47 |
| About 6 GB of Docker memory | TO fail fast | ADR-0008 68 |
| Port 9200 on `127.0.0.1` | TO API keys | ADR-0009 56-57 |
| Threshold 0.56 | TO radial, uses line; KL | `.env.example` 26; 0050 note 107 |
| Min-max gives the best result 1.0 | TO radial | design 875-877 |
| Up to five uses phrases | TO uses line | `app/repositories/documents.py` 11; `app/summarizer/ollama.py` 35 |
| 0.948 "address proof" to bill, named use | TO uses line; EE | 0050 note 23, 36 (0.9476) |
| 0.093 MiniLM alone; 10th | TO uses line; EE | `meta/notes/2026-12-08-0047-evaluation.md` 66, 202 (0.0928, #10) |
| 4 of 10 (probe), 6 of 6, 2 of 3 | TO uses line; EE | `meta/notes/2026-12-08-0045-uses-expansion-probe.md` 17; 0047 note 70-71; design 2107-2108 and 0050 note 36 |
| Gym membership 1.0 for "proof of address" | TO uses line; KL | 0050 note 25 |
| Gas bill 0.477 for "utility bill" | TO uses line | 0050 note 38, 114 (0.4772); design 2117 |
| About 2 s more per upload | TO uses line | 0047 note 264-265 |
| `409` on a reserved email | TO email | design 539 |
| 25 documents, 22 queries, 526 judged pairs | EE | 0050 note 13-14 |
| 0.226 "NevisWealth" to the bill | EE | 0047 note 202 (0.2259) |
| MiniLM 35-63 at 0.35; bge-m3 250-407 at 0.375 | EE | ADR-0010 19-20 |
| MiniLM 28-35, bge-m3 38-46 at the best threshold | EE | ADR-0010 20-21 |
| Off: 35 errors at 0.35 (34 missed, 1 false) | EE | 0047 note 179 |
| Whole line 33-34 errors at 0.45 | EE | 0050 note 31; 0047 note 79 |
| Per phrase 60-66 errors at 0.45 | EE | 0050 note 31 |
| Tuned 0.564-0.569, 33-36 errors, margin 0.005 or less | EE; NS 1 | 0050 note 34, 74-75 |
| Negatives: no document, highest under 0.25 | EE | 0050 note 39-40, 68-69 |
| Upload median 4.0 s off, 6.0 s on | EE | 0047 note 32-33 |
| Warm search MiniLM 24.5-25.2 ms; bge-m3 48.5-53.8 ms | EE | 0050 note 42; 0047 note 35 |
| OpenSearch 3,197-3,249 MiB; Ollama about 1,670 MiB | EE | 0050 note 43; 0047 note 33 |
| Default 0.35 (MiniLM), 0.375 (bge-m3) at the time | EE | ADR-0010 19-20 |
| 50 relevant pairs; one error 2% | EE caveats | 0047 note 91-92 |
| One labeller, UK KYC | EE caveats | 0047 note 102-103 |
| About 0.95 when named, under 0.35 when not | KL | 0050 note 48-49 |
| Prompt injection 6 of 6 | KL | design 2080-2082 |
| 8192 tokens | KL | `.env.example` 14; design 2083-2084 |
| 20,000-character cap | KL; NS 13 | `.env.example` 18; ADR-0006 82 |
| At most 100 chunks; about 40% | KL | design 2090-2094 |
| 85% of the 2 GiB heap; over a minute | KL | design 2097-2100; `docker-compose.yml` 42 |
| 15 to 20 s redeploy | KL | design 2122-2124 |
| About 10 s after OpenSearch stops | KL | design 2142-2145 |
| First 2 s after the register call | KL | design 2147-2148 |
| About 1 s per model call (query expansion) | NS 2 | 0047 note 260 (`uses_seconds` median 1.11-1.20); 0045 uses note 48 (0.3-0.9 s warm) |
| About 25 ms per search | NS 2 | 0050 note 42 |
| EC2, Terraform, Caddy, port 443 | NS 16 | design 2041, 2049 |
| 25 next steps | NS | count of the five tables |

## 3. Checks

### Hashes of the check scripts used

```text
$ sha256sum /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks/ste_check.py /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks/link_check.py
307d50a461fbfead01e47d5153b1e709764440371974406150669b3a8d18b169  /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks/ste_check.py
eaaf51b050e5b920b2be9563d5ec1e1395146bad1cf6019f3e4bdd5ebe0d203b  /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks/link_check.py
(exit 0)
```

### First run (`l62/s01-checks.sh`), on the first draft

The mount paths are shortened to `...` here; they are the same as in the
final run.

```text
$ docker compose run --rm -T -v .../t60/checks:/checks:ro -v .../l62:/l62:ro tools python /checks/ste_check.py docs/trade-offs-and-next-steps.md
docs/trade-offs-and-next-steps.md: LENGTH [descriptive 29>25] Decision: at upload, the summary model also writes a uses line: up to five short phrases that say what the document can serve as, for example "proof of address"
docs/trade-offs-and-next-steps.md: LENGTH [descriptive 28>25] It named the use for the bill in 4 of 10 uploads in a first probe, then in 6 of 6 and 2 of 3 in two evaluations.
docs/trade-offs-and-next-steps.md: LENGTH [descriptive 31>25] Each extra closes a risk that a reviewer can meet on a first run: an API key in a log, a half-built index, a very large body or an unclear error.
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: LENGTH [descriptive 27>25] For CJK or emoji content near the cap, about 40% of it goes into the last chunk, and the embedding of that chunk sees only its start.
docs/trade-offs-and-next-steps.md: ING [running] A restart of OpenSearch under a running API gives CODE for a time.
docs/trade-offs-and-next-steps.md: PHRASAL [log at] The scores go to the log at CODE
docs/trade-offs-and-next-steps.md: ING [timing] It needs careful tests for the timing edge cases
docs/trade-offs-and-next-steps.md: ING 3, LENGTH 4, PHRASAL 1
blocking findings (LENGTH, CONTRACTION): 4
(exit 1)
```

The link check gave `links checked: 57, broken: 0, pending: 2` (exit 0),
`wc -l` 378, both ticket-number greps no match (exit 1), and the terms
grep one match (exit 0):

```text
329:| 2 | Query expansion with the summary model at search time | It covers queries that the uses line misses, for example a use that the model did not name at upload | It adds a model call of about 1 s to each search. A search now takes about 25 ms |
```

Fixes: the four long sentences split; "under a running API" became
"alone"; "timing edge cases" became "edge cases in time"; "go to the log
at" became "writes ... only to the `DEBUG` log"; "the model" became "the
summary model". Then "stricter client validation" was added to the extras
(README fact), split into two sentences.

### Final run (`l62/s02-final.sh`)

```text
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l62:/l62:ro tools python /checks/ste_check.py docs/trade-offs-and-next-steps.md
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: ING 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l62:/l62:ro tools python /checks/link_check.py --pending=/l62/pending.txt docs/trade-offs-and-next-steps.md
ok: docs/trade-offs-and-next-steps.md:5 -> #trade-offs
ok: docs/trade-offs-and-next-steps.md:5 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:6 -> #known-limitations
ok: docs/trade-offs-and-next-steps.md:6 -> #next-steps
pending (link contract): docs/trade-offs-and-next-steps.md:7 -> ../QUICKSTART.md
ok: docs/trade-offs-and-next-steps.md:8 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/trade-offs-and-next-steps.md:9 -> ../meta/decisions/
ok: docs/trade-offs-and-next-steps.md:28 -> ../meta/decisions/ADR-0001-python-fastapi-stack.md
ok: docs/trade-offs-and-next-steps.md:44 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:45 -> ../meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: docs/trade-offs-and-next-steps.md:65 -> ../meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: docs/trade-offs-and-next-steps.md:81 -> ../meta/decisions/ADR-0004-local-embedding-model.md
ok: docs/trade-offs-and-next-steps.md:83 -> ../meta/notes/2026-12-06-0022-brief-address-proof-example.md
ok: docs/trade-offs-and-next-steps.md:86 -> ../meta/notes/2026-12-08-0045-embedding-model-probe.md
ok: docs/trade-offs-and-next-steps.md:88 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:89 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:101 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:116 -> ../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: docs/trade-offs-and-next-steps.md:117 -> ../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md
ok: docs/trade-offs-and-next-steps.md:118 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:134 -> ../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: docs/trade-offs-and-next-steps.md:135 -> operations.md#startup-check
ok: docs/trade-offs-and-next-steps.md:148 -> ../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: docs/trade-offs-and-next-steps.md:149 -> configuration.md#authentication
ok: docs/trade-offs-and-next-steps.md:165 -> ../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check
ok: docs/trade-offs-and-next-steps.md:166 -> ../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
ok: docs/trade-offs-and-next-steps.md:186 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:187 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:188 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:189 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:190 -> configuration.md#the-uses-line
ok: docs/trade-offs-and-next-steps.md:204 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:207 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:225 -> ../meta/decisions/ADR-0005-unified-search-response.md
pending (link contract): docs/trade-offs-and-next-steps.md:226 -> api.md
ok: docs/trade-offs-and-next-steps.md:236 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:237 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:238 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:239 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:240 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:241 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:242 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:243 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:262 -> evaluation.md
ok: docs/trade-offs-and-next-steps.md:277 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:281 -> configuration.md#document-limits
ok: docs/trade-offs-and-next-steps.md:291 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:305 -> operations.md#health
ok: docs/trade-offs-and-next-steps.md:312 -> operations.md#startup-check
links checked: 57, broken: 0, pending: 2
(exit 0)

$ wc -l docs/trade-offs-and-next-steps.md
380 docs/trade-offs-and-next-steps.md
(exit 0)

$ grep -nP '(?<!ADR-)\b00[0-9]{2}\b' docs/trade-offs-and-next-steps.md | grep -v 'meta/notes/'
(exit 1)

$ grep -nE 'meta/(tickets|plans|validations)' docs/trade-offs-and-next-steps.md
(exit 1)

$ grep -niE '\bthe app\b|\bthe service\b|\bregister(ed|s)? (a|the) client|\bingest(ed|s)? (a|the) document|\blexical\b|full-text|by meaning|vector search|closeness|cut-off|minimum score|\bthe LLM\b|uses expansion|\benvironment\b|\blaunch|bring up|spin up|shut down|\bwipe|\bbootstrap|\btoken\b|\bthe model\b' docs/trade-offs-and-next-steps.md
(exit 1)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1358 items / 82 deselected / 1276 selected

tests/component/test_app.py ........                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ............                              [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ...........................     [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 22%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 47%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 51%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ........................                       [ 61%]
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
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 86%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py .........                                        [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1276 passed, 82 deselected in 48.03s =====================
(exit 0)
```

## 4. STE exceptions

| Finding or term | Reason |
|---|---|
| `ING [mining]` | Part of a quoted query, "cryptocurrency mining rig" |
| "ingest pipeline" | The OpenSearch name of the resource |
| "tokens" (8192 tokens, 150 tokens) | Model context and chunk sizes, not the API key |
| "register" the embedding model | The ML Commons call name; "load" is used for deploy, so "deploy" keeps its epic meaning |
| "deployment" in the Next steps | The epic meaning: run on a server, not built |
| Table cells with fragments ("Backups and high availability") | Table cells that are not sentences |

## 5. Result

- The five sections and the contract anchors (`#trade-offs`,
  `#evaluation-evidence`, `#known-limitations`, `#next-steps`,
  `#deployment`) exist.
- STE check: 0 blocking findings; one non-blocking `ING` (exception
  above).
- Link check: 57 links, 0 broken, 2 pending (lane A's `QUICKSTART.md` and
  `docs/api.md`).
- No ticket numbers outside note links; no `meta/(tickets|plans|validations)`
  paths; no "Do not use" terms.
- `make check` passes.
- Length: 380 lines, over the plan's 250-350 target. The table rows and
  the 16 limitations take the space; nothing was cut, so no fact is lost.
