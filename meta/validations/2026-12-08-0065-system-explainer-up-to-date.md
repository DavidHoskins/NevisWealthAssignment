---
date: "2026-12-08"
type: validation
ticket: "0065"
plan: meta/plans/2026-12-08-0065-system-explainer-up-to-date.md
---

# 0065: System Explainer Up to Date: validation

Documentation only. No stack. All commands ran in WSL Ubuntu through
script files, from `/mnt/f/Nevis - Backend Home Assignment`, on
`ticket/0065-system-explainer-up-to-date` at `1b93cd0` with the changes
uncommitted. `L65` below is the session scratchpad folder
`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l65`
(the scripts), and `CHECKS` is `.../scratchpad/t60/checks` (lane A's tuned
`ste_check.py`, mounted read-only into `tools` as `/checks`).

## Summary

| Check | Before | After |
|---|---|---|
| Stale-text grep, line by line | `63a7846` (2), `11434` as published (1), `meta/evaluation/0047` as the default (1), `.env` from before 0050 (1) | only the diagram's internal `HTTP :11434`, the 0047 folder named as a recorded folder, and `63a7846` in section 12's history |
| Stale-text grep, lines joined (`40 minutes`, `32 minutes`, `port 11434`, the 0047 default) | `40\nminutes` at lines 150-151 (missed by the line grep) | none (grep exit 1) |
| `refs.py` (every `path:a-b` and its `, c-d` follow-ups) | 292 references, 6 out of range | 308 references, 0 missing or out of range |
| `ste_check.py`, the 18 changed sections | n/a | 0 blocking; listed: PASSIVE 1, ING 2 (kept, section 5) |
| `git check-ignore` on a run under `meta/evaluation/local/` | n/a | ignored by `.gitignore:20` |
| `make check` | n/a | exit 0, 1276 passed, 100% coverage |

## 1. Baseline (phase 1)

Script `L65/baseline.sh`, run before any edit.

```
$ git rev-parse --short HEAD
1b93cd0
(exit 0)

$ git status --short
(exit 0)

$ git diff --stat 63a7846..master -- app tests Makefile docker-compose*.yml
 Makefile                                       |  16 ++-
 app/api/dependencies.py                        |   6 +
 app/api/errors.py                              |   2 +-
 app/api/routes/clients.py                      |   1 +
 app/api/routes/documents.py                    |  19 +--
 app/api/routes/search.py                       |   7 +-
 app/bootstrap/opensearch.py                    |  13 ++
 app/bootstrap/steps/embedding_model.py         |  20 +++
 app/main.py                                    |   9 ++
 app/repositories/documents.py                  |  30 +----
 app/services/documents.py                      |   5 +-
 app/services/health.py                         |   8 +-
 docker-compose.seed.yml                        |   8 ++
 docker-compose.yml                             |   4 +-
 tests/component/test_app.py                    |  36 ++++++
 tests/component/test_documents.py              |  31 +++--
 tests/component/test_domain_errors.py          |  15 ++-
 tests/component/test_health.py                 |  11 ++
 tests/conftest.py                              |   9 +-
 tests/fakes.py                                 |  20 ++-
 tests/integration/test_documents_repository.py |  20 +--
 tests/integration/test_embedding_model.py      |  11 ++
 tests/integration/test_radial_search.py        |  55 +++------
 tests/unit/steps/test_embedding_model.py       |  47 ++++++++
 tests/unit/test_document_dependencies.py       |   2 +-
 tests/unit/test_document_service.py            |  19 ++-
 tests/unit/test_documents_repository.py        | 124 +++++++++++--------
 tests/unit/test_health.py                      |  48 ++++++--
 tests/unit/test_seed.py                        | 161 +++++++++++++++++++++++++
 29 files changed, 578 insertions(+), 179 deletions(-)
(exit 0)

$ grep -nE '40\s*minutes|32 minutes|11434|63a7846|meta/evaluation/0047|before 0050' meta/research/2026-12-08-system-explainer.md
3:git_commit: 63a7846
15:the system works and why the design is so. The code on `master` at `63a7846`
131:`47-48`, `62-63`). Port 9200 (OpenSearch) and port 11434 (Ollama) are for
152:about 32 minutes (design 8.3). Failures in the start period do not count, so
180:                | AsyncOpenSearch, HTTP :9200       | httpx, HTTP :11434
1386:`EVAL_RESULTS` at `meta/evaluation/0047` by default (`Makefile:5-9`).
1683:> old `.env`. For example, a `.env` from before 0050 keeps
(exit 0)

$ docker compose run --rm -T -v L65:/l65:ro tools python /l65/refs.py meta/research/2026-12-08-system-explainer.md
OUT      line 117: docker-compose.yml:77-79 (docker-compose.yml has 77 lines)
OUT      line 228: app/api/routes/documents.py:25-54 (app/api/routes/documents.py has 45 lines)
OUT      line 954: app/repositories/documents.py:69-75 (app/repositories/documents.py has 66 lines)
OUT      line 1206: tests/integration/test_radial_search.py:81-99 (tests/integration/test_radial_search.py has 74 lines)
OUT      line 1701: tests/integration/test_radial_search.py:86 (tests/integration/test_radial_search.py has 74 lines)
OUT      line 1831: tests/integration/test_radial_search.py:95 (tests/integration/test_radial_search.py has 74 lines)
references: 292, missing or out of range: 6
(exit 1)
```

The line grep missed "40 minutes": the old text wraps it over lines 150
and 151 ("`start_period` of 40" / "minutes"). The checks in section 3 add a
grep over the file with its lines joined.

The range check finds only 6 problems, but many more references point to
the wrong lines in the files that changed (section 2).

## 2. Facts from the code (phase 2)

Read on `1b93cd0`. Each fact is the source of an edit.

| Fact | Where |
|---|---|
| `live_model_state` calls `ml.get_profile_models`; `DEPLOYED` if any node reports it, else the sorted node states or `not loaded on any node` | `app/bootstrap/opensearch.py:12-21`; `DEPLOYED` constant at `9` |
| `build_opensearch` and `SingleAttemptConnection` moved | `app/bootstrap/opensearch.py:30-37`, `24-27` |
| Step 3 calls `wait_until_loaded` on every path, then sets the model ID, then logs "is deployed" | `app/bootstrap/steps/embedding_model.py:65-67` |
| `wait_until_loaded` polls the live state within `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`; on timeout the error gets the redeploy steps | `app/bootstrap/steps/embedding_model.py:111-126` |
| Other step 3 line moves: search `21-35`, many models `37-47`, register `53-55` and `151-169`, `confirm_model` `82-92`, state rules `12-13` and `51-64`, `wait_for_task` `129-148`, `deploy_model` `172-184` | `app/bootstrap/steps/embedding_model.py` |
| `/health`: `check_opensearch` uses `live_model_state`; the down reason is logged | `app/services/health.py:16-24`, `44-49` |
| `start_period: 45m`; `ollama` has no `ports`; services end at `69`; networks `71-73`; volumes `75-77` | `docker-compose.yml:36`, `58-69` |
| Worst case 37 minutes, four waits (register task, deploy task, settle, loaded on a node) | design 8.3 (`meta/research/2026-12-01-search-api-architecture.md:1866-1878`) |
| `make seed` with `docker-compose.seed.yml` (`tools` on `search`, `SEED_API_URL`) | `Makefile:59-60`, `docker-compose.seed.yml:1-8`, `scripts/seed.py:16-23`, `44` |
| `EVAL_RESULTS ?= meta/evaluation/local`; `eval-report` stops when no `*/run.json` | `Makefile:9`, `111-115`; `.gitignore:20` |
| Other `Makefile` moves: `clean` `56-57`, `up` `48-51`, `test-integration` `87-91`, `check` `93-94`, `eval` `99-109`, `.PHONY` `14` | `Makefile` |
| One `get_documents`, and `get_summarizer` beside it | `app/api/dependencies.py:38-39`, `42-43` |
| Document save in `opensearch_errors(write=True)`, then `unexpected()` unless `result: created` | `app/repositories/documents.py:25-37` |
| The service logs `Document save outcome unknown; it may be stored` or `Document not saved` | `app/services/documents.py:58-63` |
| `describe()` gives only the type name for a cause that is not a `TransportError` | `app/api/errors.py:90-94` |
| `Api` gets a title, a version and `DESCRIPTION`; other `app/main.py` moves | `app/main.py:26-31`, `34-46`, `49-80`, `55-64`, `66-73` |
| The radial test uses `document_query` at the default (0.56), 0.60 and -0.5 | `tests/integration/test_radial_search.py:13-15`, `41-43`, `56-74` |
| Fakes and fixtures moved: `FakeSummarizer` `316-339`, `FakeDocuments` `342-364`, `FakeMLCommons`/`FakeCluster` `109-293`, `FakeOllama` `367-381`, `fake_cluster` `36-62`, component overrides `59-64` | `tests/fakes.py`, `tests/conftest.py`, `tests/component/test_documents.py` |
| Design 6.1, 6.2, 6.6, 6.7, 7, 7.3, 7.4, 1.1, 1.2, 5.4 and ADR-0007, ADR-0009 fixed by 0058 | `meta/prs/0058-design-and-adr-tidy.md`; spot checks: design lines 86, 805, 1300-1302, 1334, 1568, 1732 |

## 3. Checks after the edits (phase 4)

### 3.1 The reference script

`L65/refs.py`, run in `tools`. It finds each `` `path:a-b` `` and the
`` `c-d` `` references that follow it in the same list, resolves a bare file
name by a unique match in the repository (outside `meta/`), and checks that
each range is in the file.

```python
import re
import sys
from pathlib import Path

REF = re.compile(
    r"`([\w./-]+\.\w+):(\d+(?:-\d+)?)`((?:\s*(?:,|and)\s*`\d+(?:-\d+)?`)*)"
)
MORE = re.compile(r"`(\d+(?:-\d+)?)`")
SKIP = {".git", ".venv", "node_modules", "meta"}


def resolve(name: str) -> Path | None:
    path = Path(name)
    if path.is_file():
        return path
    found = [
        p for p in Path(".").rglob(path.name)
        if p.is_file() and not SKIP.intersection(p.parts)
    ]
    return found[0] if len(found) == 1 else None


def main() -> int:
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    bad = total = 0
    for match in REF.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        name = match.group(1)
        ranges = [match.group(2)] + MORE.findall(match.group(3))
        path = resolve(name)
        for span in ranges:
            total += 1
            parts = [int(n) for n in span.split("-")]
            if path is None:
                bad += 1
                print(f"MISSING  line {line}: {name}:{span}")
                continue
            count = len(path.read_text(encoding="utf-8").splitlines())
            ok = parts[0] >= 1 and parts[-1] <= count and parts[0] <= parts[-1]
            if not ok:
                bad += 1
                print(f"OUT      line {line}: {name}:{span} ({path} has {count} lines)")
    print(f"references: {total}, missing or out of range: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
```

In the files that changed since `63a7846` (section 1's diff), each
reference was also read against the code it names, and moved where needed.
References in files that did not change are checked for range only (plan
decision).

### 3.2 The checks script

`L65/checks.sh`. It cuts each changed section out of the explainer into
`L65/sections/` with `awk`, then runs the checks. The section list: the
intro, 1.3, 1.4, 2.1, 2.7, 3.5, 5.5, 6.5, 7.3, 7.4, 8.1, 8.2, 8.4, 9.2,
10.1, 10.2, 11 (glossary) and 12.

### 3.3 First run

The first run after the edits found 4 blocking `LENGTH` findings. The
other checks in that run:

```
$ grep -nE '40\s*minutes|32 minutes|11434|63a7846|meta/evaluation/0047|before 0050|three waits' meta/research/2026-12-08-system-explainer.md
198:                | AsyncOpenSearch, HTTP :9200       | httpx, HTTP :11434
1448:recorded runs are in `meta/evaluation/0047` and `meta/evaluation/0050`. The
1887:`63a7846`, found ten places where the documents and the code did not agree.
(exit 0)

$ tr '\n' ' ' < meta/research/2026-12-08-system-explainer.md | grep -oE '.{30}(40 +minutes|32 +minutes|port +11434|EVAL_RESULTS. at .meta/evaluation/0047|overwrites the recorded 0047).{10}'
(exit 1)

$ docker compose run --rm -T -v L65:/l65:ro tools python /l65/refs.py meta/research/2026-12-08-system-explainer.md
references: 308, missing or out of range: 0
(exit 0)

$ docker compose run --rm -T -v CHECKS:/checks:ro -v L65:/l65:ro tools python /checks/ste_check.py /l65/sections/intro.md /l65/sections/s1.3.md /l65/sections/s1.4.md /l65/sections/s2.1.md /l65/sections/s2.7.md /l65/sections/s3.5.md /l65/sections/s5.5.md /l65/sections/s6.5.md /l65/sections/s7.3.md /l65/sections/s7.4.md /l65/sections/s8.1.md /l65/sections/s8.2.md /l65/sections/s8.4.md /l65/sections/s9.2.md /l65/sections/s10.1.md /l65/sections/s10.2.md /l65/sections/s11.md /l65/sections/s12.md
/l65/sections/intro.md: clean
/l65/sections/s1.3.md: clean
/l65/sections/s1.4.md: LENGTH [descriptive 30>25] Four waits of 300 s for the embedding model (CODE): the register task, the deploy task, the settle of the stored state, and the load on a node (section 3.5).
/l65/sections/s1.4.md: LENGTH 1
/l65/sections/s2.1.md: clean
/l65/sections/s2.7.md: clean
/l65/sections/s3.5.md: clean
/l65/sections/s5.5.md: LENGTH [descriptive 27>25] OpenSearch can answer a pipeline fault in several ways: CODE "Model not ready yet", CODE after a restart, or CODE from the ML Commons memory circuit breaker.
/l65/sections/s5.5.md: LENGTH 1
/l65/sections/s6.5.md: PHRASAL [come back] At -0.5, the bill and the garden notes come back.
/l65/sections/s6.5.md: PHRASAL 1
/l65/sections/s7.3.md: clean
/l65/sections/s7.4.md: clean
/l65/sections/s8.1.md: clean
/l65/sections/s8.2.md: PASSIVE [is cancelled] 503; the other search is cancelled
/l65/sections/s8.2.md: ING [running] OpenSearch restarts under a running API.
/l65/sections/s8.2.md: ING 1, PASSIVE 1
/l65/sections/s8.4.md: LENGTH [descriptive 33>25] OpenSearch is up when the cluster is yellow or green and the live state of the model is CODE: a node reports it CODE in the ML Commons profile API (CODE, sectio
/l65/sections/s8.4.md: LENGTH [descriptive 31>25] In summary: startup faults stop the process with the fix in the error; request faults give CODE for OpenSearch and CODE, CODE or CODE for Ollama, and nothing is
/l65/sections/s8.4.md: LENGTH 2
/l65/sections/s9.2.md: clean
/l65/sections/s10.1.md: ING [running] Load the README's example clients and documents from CODE into the running stack, through the public API.
/l65/sections/s10.1.md: ING 1
/l65/sections/s10.2.md: clean
/l65/sections/s11.md: ING [learning] The OpenSearch plugin that hosts machine-learning models.
/l65/sections/s11.md: ING [masking] The removal or masking of sensitive values in log lines.
/l65/sections/s11.md: ING 2
/l65/sections/s12.md: ING [versioning] The versioning bullet did not mention
/l65/sections/s12.md: ING 1
blocking findings (LENGTH, CONTRACTION): 4
(exit 1)

$ git check-ignore -v meta/evaluation/local
(exit 1)
```

Fixes: the four long sentences were split (two of them into lists; the
5.5 and the 8.4 summary sentences were in the old text). "come back",
"running API", "running stack" and "versioning bullet" were reworded.
`git check-ignore` gave exit 1 because the rule is `/meta/evaluation/local/`
(a folder) and the folder does not exist; the final run checks a path in
the folder.

### 3.4 Final run

`L65/checks.sh` with `set -o pipefail`, output to `L65/checks.out`.

```
$ head -12 meta/research/2026-12-08-system-explainer.md
---
date: "2026-12-08"
git_commit: 1b93cd0
branch: master
last_updated: "2026-12-08"
last_updated_note: "Brought up to date with the code after tickets 0052-0064 (ticket 0065)"
repository: Nevis - Backend Home Assignment
topic: "System explainer: how every part of the Nevis search API works, and why"
tags: [research, explainer, opensearch, fastapi, ollama, search]
status: complete
language: ASD-STE100 Simplified Technical English
---
(exit 0)

$ wc -l L65/sections/*.md
    8 L65/sections/intro.md
   27 L65/sections/s1.3.md
   28 L65/sections/s1.4.md
   36 L65/sections/s10.1.md
   17 L65/sections/s10.2.md
   47 L65/sections/s11.md
   68 L65/sections/s12.md
   34 L65/sections/s2.1.md
   42 L65/sections/s2.7.md
   68 L65/sections/s3.5.md
   35 L65/sections/s5.5.md
   25 L65/sections/s6.5.md
   44 L65/sections/s7.3.md
   30 L65/sections/s7.4.md
   16 L65/sections/s8.1.md
   32 L65/sections/s8.2.md
   22 L65/sections/s8.4.md
   24 L65/sections/s9.2.md
  603 total
(exit 0)

$ grep -nE '40\s*minutes|32 minutes|11434|63a7846|meta/evaluation/0047|before 0050|three waits' meta/research/2026-12-08-system-explainer.md
198:                | AsyncOpenSearch, HTTP :9200       | httpx, HTTP :11434
1452:recorded runs are in `meta/evaluation/0047` and `meta/evaluation/0050`. The
1892:`63a7846`, found ten places where the documents and the code did not agree.
(exit 0)

$ tr '\n' ' ' < meta/research/2026-12-08-system-explainer.md | grep -oE '.{30}(40 +minutes|32 +minutes|port +11434|EVAL_RESULTS. at .meta/evaluation/0047|overwrites the recorded 0047).{10}'
(exit 1)

$ grep -nE '45|37 minutes|four waits|profile API|live state|opensearch_errors\(write=True\)|make seed|meta/evaluation/local|document_query' meta/research/2026-12-08-system-explainer.md | cut -c1-120
154:  live state of the embedding model (section 8.4).
157:(`docker-compose.yml:26-30`). The api health check has a `start_period` of 45
161:The worst case of the default startup timeouts is 37 minutes (design 8.3):
248:(`app/api/routes/documents.py:15-45`). Thus OpenAPI shows the real
375:(`app/api/errors.py:45-50`). The body follows RFC 9457: `type`, `title`,
564:6. It waits until a node has the model loaded (the live state, below)
575:| `DEPLOYED` | Do not deploy. Wait for the live state. |
576:| `REGISTERED` or `UNDEPLOYED` | Deploy it, wait for the deploy task, then wait until the model reads `DEPLOYED`. Th
587:**The live state.** The stored state is a record in the ML Commons model
590:search or an upload fails (0059). The ML Commons profile API,
606:default. A first start has four waits: the register task, the deploy task,
607:the settle and the live state (section 1.4).
616:  `processors[].text_embedding.model_id` (`app/bootstrap/pipelines.py:38-45`).
805:`create_client` does these steps (`app/services/clients.py:16-45`):
913:parallel calls do not help (PR 0045).
982:whitespace (`app/summarizer/ollama.py:31`). Thus "45.81p" is not a sentence
991:- The system prompt is `USES_PROMPT` (`app/summarizer/ollama.py:33-45`). It
1018:worked. The LLM knows what a bill is for, so 0045 asks it. **Why one chunk
1019:for each phrase.** In 0045 and 0047, the whole line was one chunk. The other
1039:`opensearch_errors(write=True)` (`app/repositories/documents.py:29-37`,
1229:`document_query` builds one `hybrid` query with two sub-queries
1267:builds its queries with the API's own `document_query`
1385:rate was about 4 in 10 in 0045, 6 of 6 in 0047 and 2 of 3 in 0050 (design
1404:| 0.45 | 0.725 | 0047 to 0050 |
1410:### 7.2 Why 0.35, then 0.45, then 0.56
1417:**0.45 (0047).** Ticket 0047 measured four combinations on a labelled set:
1419:line, 0.35 let in 41 to 49 irrelevant pairs. At 0.45, each of three runs had
1422:selected 0.45 (PR 0047).
1426:0.45 to 0.65. At 0.45, the errors rose to 60 to 66, most of them false hits.
1450:`EVAL_RESULTS` at `meta/evaluation/local` by default (`Makefile:6-10`). Git
1473:9. It runs the app's own `document_query` directly against OpenSearch at the
1511:| 0045 | Embedded the uses line as one chunk | The bill's "address proof" cosine rose from 0.093 to 0.61 when the l
1513:| 0047 | Measured MiniLM and bge-m3, uses on and off, on 25 documents and 22 queries | bge-m3 lost at every thresho
1514:| 0050 | Embedded each phrase as its own chunk | "address proof" against the bill: 0.948, from 0.396. Errors at 0.4
1529:| Errors at 0.45 (of 526) | 33 to 34 | 60 to 66 |
1540:score, it moved from 0.35 to 0.45 to 0.56 on evidence from a small labelled
1556:| A pipeline or index at another version | Stop, with `DELETE` or `make clean` | `app/bootstrap/steps/pipelines.py:
1585:  check waits for the live state (section 3.5). Thus the API serves only
1591:  live state, so it does not read up before searches work (design 8.7).
1610:can wait about 220 s (PR 0045).
1621:  OpenSearch is up when the cluster is yellow or green and the live state
1623:  must report the model `DEPLOYED` in the ML Commons profile API (section
1666:  steps and `/health` call, the profile API too (`tests/fakes.py:109-293`).
1740:| `make seed` | Create `.env` if absent. Load the README's example clients and documents from `data/seed.json` into
1748:| `make eval`, `make eval-report` | One evaluation run into `EVAL_RESULTS` (`meta/evaluation/local` by default); th
1754:`make seed` runs `scripts/seed.py` in `tools`, with the override
1766:name (`app/config.py:110-145`). `.env.example` lists every variable with its
1865:| live state | The state of the embedding model on the nodes, from the ML Commons profile API. After a restart, it 
1875:| problem+json | The error body format of RFC 9457, with media type `application/problem+json`. |
1900:   `make seed` and `make test`. The `Makefile` had none of them. **Fixed
1901:   in** 0053 and 0058. 0053 added `make seed` (`Makefile:59-60`). 0058
1906:   and no such rule (`app/config.py:110-145`). `build_opensearch` passes no
1931:   `document_query` at the default threshold
1947:   (`app/bootstrap/pipelines.py:38-45`). **Fixed in** 0058.
1951:    The save uses `opensearch_errors(write=True)`
(exit 0)

$ docker compose run --rm -T -v L65:/l65:ro tools python /l65/refs.py meta/research/2026-12-08-system-explainer.md
references: 308, missing or out of range: 0
(exit 0)

$ docker compose run --rm -T -v CHECKS:/checks:ro -v L65:/l65:ro tools python /checks/ste_check.py /l65/sections/intro.md /l65/sections/s1.3.md /l65/sections/s1.4.md /l65/sections/s2.1.md /l65/sections/s2.7.md /l65/sections/s3.5.md /l65/sections/s5.5.md /l65/sections/s6.5.md /l65/sections/s7.3.md /l65/sections/s7.4.md /l65/sections/s8.1.md /l65/sections/s8.2.md /l65/sections/s8.4.md /l65/sections/s9.2.md /l65/sections/s10.1.md /l65/sections/s10.2.md /l65/sections/s11.md /l65/sections/s12.md
/l65/sections/intro.md: clean
/l65/sections/s1.3.md: clean
/l65/sections/s1.4.md: clean
/l65/sections/s2.1.md: clean
/l65/sections/s2.7.md: clean
/l65/sections/s3.5.md: clean
/l65/sections/s5.5.md: clean
/l65/sections/s6.5.md: clean
/l65/sections/s7.3.md: clean
/l65/sections/s7.4.md: clean
/l65/sections/s8.1.md: clean
/l65/sections/s8.2.md: PASSIVE [is cancelled] 503; the other search is cancelled
/l65/sections/s8.2.md: PASSIVE 1
/l65/sections/s8.4.md: clean
/l65/sections/s9.2.md: clean
/l65/sections/s10.1.md: clean
/l65/sections/s10.2.md: clean
/l65/sections/s11.md: ING [learning] The OpenSearch plugin that hosts machine-learning models.
/l65/sections/s11.md: ING [masking] The removal or masking of sensitive values in log lines.
/l65/sections/s11.md: ING 2
/l65/sections/s12.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ git check-ignore -v meta/evaluation/local/minilm-uses-true-run1/run.json
.gitignore:20:/meta/evaluation/local/	meta/evaluation/local/minilm-uses-true-run1/run.json
(exit 0)

$ grep -c $'\r' meta/research/2026-12-08-system-explainer.md
0
(exit 1)

$ git status --short
 M meta/plans/2026-12-08-0065-system-explainer-up-to-date.md
 M meta/research/2026-12-08-system-explainer.md
 M meta/tickets/0065-system-explainer-up-to-date.md
(exit 0)

$ git diff --stat
 .../2026-12-08-0065-system-explainer-up-to-date.md |   7 +-
 meta/research/2026-12-08-system-explainer.md       | 401 +++++++++++++--------
 meta/tickets/0065-system-explainer-up-to-date.md   |  21 +-
 3 files changed, 273 insertions(+), 156 deletions(-)
(exit 0)

$ make check 2>&1 | tail -8

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1276 passed, 82 deselected in 70.69s (0:01:10) ================
(exit 0)
```

The `grep -c $'\r'` exit 1 means 0 carriage returns: the line endings did
not change. The `make check` output is cut to its last 8 lines with
`tail`; `pipefail` gives `make`'s exit code.

## 4. What the stale-text hits that stay mean

- Line 198: `httpx, HTTP :11434` in the 1.5 diagram. This is the port that
  Ollama listens on inside the `llm` network, not a published port.
- Line 1452: `meta/evaluation/0047` is named as a recorded folder, not as
  the default.
- Line 1892: `63a7846` in section 12's history.

## 5. STE findings that stay

| Section | Finding | Reason |
|---|---|---|
| 8.2 | PASSIVE "the other search is cancelled" | A table cell from the old text, not a sentence; the actor (the `finally` block) is in 6.2 |
| 11 | ING "machine-learning" | Technical name |
| 11 | ING "masking" | Old text; the glossary meaning of the term `mask` |
