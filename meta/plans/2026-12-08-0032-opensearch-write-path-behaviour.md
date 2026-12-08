---
date: "2026-12-08T00:59:53+00:00"
type: plan
skill: create-plan
ticket: "0032"
status: complete
---

# 0032: OpenSearch Write Path Behaviour Implementation Plan

## Overview

Answer the ticket's six research questions by hand on the dev stack, with
curl and opensearch-py 3.2, before any write-flow code depends on the
answers:

1. A `_create` with `refresh=wait_for` through an alias, and a `term`
   search straight after it.
2. A duplicate `_create`: status, error type and body.
3. Email addresses as document IDs: does each land as exactly that `_id`,
   and does none reach another path?
4. A document `_create` whose ingest pipeline fails: with the embedding
   model undeployed, and in the window just after an OpenSearch restart
   (8.7).
5. A `_create` of a document at the content cap: chunks and time, three
   runs.
6. opensearch-py with `max_retries=0` and a short `timeout`: the exception
   for a timeout, a refused connection and a `5xx`, and the retry defaults.

Everything runs on scratch resources (`spike-` names) built from the real
mapping and pipeline files. The findings, with every command, its output
and its exit code, go in `meta/notes/`. The dev stack's before and after
state goes in `meta/validations/`. The notes end with the status each
answer maps to (3.1, 3.2, 5.1) and a default for
`OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (0035). Where an answer contradicts the
design (3.1, 3.2, 4.1, 8.7), the design records it. Everything the spike
creates is deleted, the model is deployed again, and the real indices are
untouched.

This is a spike: no app code and no tests. Under CLAUDE.md rule 3, **no
phase is tested first**; every phase is checked by commands, recorded as
they ran. 0039 and 0042 turn the answers into integration tests.

## Current State Analysis

Checked in WSL Ubuntu on 2026-12-08, while planning (`make up`, then
curl):

- The dev stack (`nevis`) is up after `make up`: `opensearch` 3.10.1,
  `ollama` and `api` healthy.
- Cluster settings (persistent): `action.auto_create_index:
  "-client-emails*,-clients*,-documents*,+*"` and
  `plugins.ml_commons.only_run_on_ml_node: "false"`. So `spike-` names can
  be auto-created, and a write to a missing real alias fails.
- Real indices `client-emails-v1`, `clients-v1`, `documents-v1`, each behind
  its alias, each with 0 documents. Also the plugin's `top_queries-*`
  indices, which grow by themselves and are left out of every comparison.
- Pipelines: only `documents-ingest` and `documents-hybrid`.
- MiniLM is model `s1MdTKIBsNrceW0Dntz3`. **It read `DEPLOYING` both times
  it was read straight after `make up`** (the WSL VM had shut down while
  idle, so OpenSearch had restarted). 8.7 says it reads `DEPLOYED` early in
  that window; question 4 records what it really reads.
- **The WSL VM shuts down after about 60 s idle**, which restarts
  OpenSearch at the next `make up`. Every script therefore starts with
  `make up` and waits for the model to read `DEPLOYED` before its first
  recorded command, except Phase 6's restart, which is the point.
- **opensearch-py 3.2.0** (the lock, and `opensearchpy.__version__` in both
  images):
  - `AsyncTransport` defaults: `max_retries=3`,
    `retry_on_status=(502, 503, 504)`, `retry_on_timeout=False`.
  - The app's client is `AsyncOpenSearch(hosts=[settings.opensearch_url])`
    (`app/main.py:38`), so today it has those defaults: a `502`/`503`/`504`
    is retried up to three times, without a log line.
  - `HTTP_EXCEPTIONS` maps only 400 (`RequestError`), 401, 403, 404
    (`NotFoundError`) and 409 (`ConflictError`); any other status is a plain
    `TransportError`. `ConnectionTimeout` is a `ConnectionError`, which is a
    `TransportError`.
  - `_make_path` quotes each path part with `quote(_escape(p), b",*")`, so
    `/`, `?`, `#`, `%`, `&`, `=`, `+` and non-ASCII are percent-encoded, and
    only `,` and `*` stay raw.
- **`EmailStr`** (pydantic in the `tools` image) accepts `a/b@x.com`,
  `a?b@x.com`, `a#b@x.com`, `a%2Fb@x.com`, `a+b@x.com`, `a*b@x.com`,
  `a&b=c@x.com` and `zoë@bücher.de`, and rejects `a,b@x.com` and
  `a..b@x.com`. So `*` is the one character it accepts that the client
  leaves unencoded.
- **The `tools` service isn't on the `search` network** in the dev compose
  file (only the test override adds it), so the opensearch-py probes run
  the `nevis-search-api:dev` image with `docker run --network
  nevis_search`. `http://opensearch:9200` resolves from there.
- `text_chunking`'s `fixed_token_length` uses the `standard` tokenizer by
  default and has `max_chunk_limit` 100 by default. At 150 tokens with 0.2
  overlap (a step of 120), a 20,000-character content of one-letter words
  (about 10,000 tokens) gives about 84 chunks, under the limit. Phase 4
  checks it.

### Key Discoveries:

- **The real files are the source** (ticket): `body.py` reads
  `app/bootstrap/resources/{mappings,pipelines}/*.v1.json`, fills
  `<MODEL_ID>` as `Pipeline.definition` does (`app/bootstrap/pipelines.py:48`),
  adds the alias as `IndexMapping.definition` does
  (`app/bootstrap/indices.py:22`), and renames only the names: the alias and
  index get `spike-`, and `documents`' two default pipelines point at the
  `spike-` copies.
- **Question 4 uses a scratch copy of the ingest pipeline**
  (`spike-documents-ingest`, from the real file, with the real model). Its
  failure is the real pipeline's failure: the model is shared, and it is
  the model that's undeployed. The real `documents-ingest` isn't touched.
- **0018 checked only a duplicate on `client-emails`** (409
  `version_conflict_engine_exception`, `ConflictError`), on a throwaway
  project. The spike repeats it through the scratch alias and adds
  `clients` and `documents`, whose duplicate goes through the ingest
  pipeline.
- **A timed-out write may still be applied.** 3.1 compensates when the
  client save "fails", and 3.2 says nothing is stored on failure. With a
  client timeout, OpenSearch may finish the write after the client gave up.
  The ticket doesn't ask this, but it decides whether a timeout can be
  mapped like the other failures, so question 6 checks it with a `_create`
  under a 0.1 s timeout.
- **Hidden retries.** With the app's current defaults, a `503` is retried
  three times. Question 6 counts the requests a fake server sees, with the
  defaults and with `max_retries=0`, so 0035's change rests on a measured
  difference.
- **The 0012, 0013 and 0022 recording lessons apply:** every command
  recorded as it ran by a `run` helper, under `pipefail`, with `(exit N)`;
  every body a real JSON file or printed by a script shown in full; every
  filter and probe shown in full in the notes; `spike-` names only;
  everything deleted at the end.
- Precedent: `meta/plans/2026-12-06-0022-brief-address-proof-example.md`,
  `meta/plans/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
  and their notes and validations.

## Desired End State

- `meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md` answers
  the six questions, each with its commands and output, and ends with:
  - a table: each outcome, the exception opensearch-py raises, and the
    status it maps to (3.1, 3.2, 5.1);
  - a recommended default for `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`, with
    the rule that produced it;
  - every body generator, filter and probe, in full.
- `meta/validations/2026-12-08-0032-opensearch-write-path-behaviour.md`
  shows the dev stack before and after. They match: the same real indices
  (same UUIDs, 0 documents), aliases, pipelines and cluster settings; no
  `spike-*` resource; MiniLM `DEPLOYED` under the same ID; `make ps`
  healthy.
- Where an answer contradicts 3.1, 3.2, 4.1 or 8.7, the design states the
  observed behaviour with the notes path (Phase 8).

## What We're NOT Doing

- No app code, no resource files, no tests, no settings. 0035 sets the
  timeout and retries; 0037 the domain errors; 0039, 0040, 0042 and 0043
  the repositories and endpoints, with integration tests.
- No change to the real indices, aliases, pipelines or cluster settings.
  The model is undeployed and deployed again, and OpenSearch is restarted
  once; both leave it as it was.
- No load or concurrency testing: three timed runs per document shape.
- No check of Ollama (0033), the bulk API, `_update` or `_delete` (no
  endpoint uses them; the compensating delete is a plain `DELETE` and needs
  no check here).
- No test of the security plugin or TLS (step 6).
- No simplify run, review or ticket closing: the orchestrator does those.

## Implementation Approach

Every command runs in WSL Ubuntu through script files
(`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`). Scripts, body files,
filters and probes live in a `s32` folder in the session scratchpad
(`$S` below), not in the repo. Every script starts with:

```bash
set -o pipefail
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/<session>/scratchpad/s32
REPO="/mnt/f/Nevis - Backend Home Assignment"
OS=http://127.0.0.1:9200
PY="docker run --rm --network nevis_search -v $S:/s:ro -w /s nevis-search-api:dev python"
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$REPO" && make up >/dev/null 2>&1 || { echo "make up failed"; exit 1; }
cd "$S"
MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d @models-query.json | python3 model_id.py huggingface/sentence-transformers/all-MiniLM-L6-v2)
```

then, except in the restart script, a recorded wait:

```bash
run 'for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s'
```

`make up` (CLAUDE.md rule 5) and the `MODEL` lookup are set-up, not
evidence; the `MODEL` lookup is recorded in Phase 1 and Phase 7. The
script's output is pasted into the notes or validation as it is. Curl and
the JSON filters run in WSL, as in 0012, 0013 and 0022; opensearch-py runs
only in the `dev` image, whose lock pins 3.2.0.

### Body generators

**`models-query.json`**:
`{"size": 100, "query": {"bool": {"must_not": {"exists": {"field": "chunk_number"}}}}, "_source": ["name", "model_state"]}`

**`body.py KIND NAME [MODEL]`** prints a scratch resource body from a real
file:

```python
import json, sys
from pathlib import Path

RESOURCES = Path("/mnt/f/Nevis - Backend Home Assignment/app/bootstrap/resources")
kind, name = sys.argv[1], sys.argv[2]
if kind == "pipeline":
    text = (RESOURCES / "pipelines" / f"{name}.v1.json").read_text(encoding="utf-8")
    print(json.dumps(json.loads(text.replace("<MODEL_ID>", sys.argv[3]))))
else:
    body = json.loads((RESOURCES / "mappings" / f"{name}.v1.json").read_text(encoding="utf-8"))
    index = body["settings"]["index"]
    if "default_pipeline" in index:
        index["default_pipeline"] = "spike-" + index["default_pipeline"]
        index["search"]["default_pipeline"] = "spike-" + index["search"]["default_pipeline"]
    body["aliases"] = {f"spike-{name}": {}}
    print(json.dumps(body))
```

**`doc.py KIND`** prints a document body (the fields of
`documents.v1.json`; the `id` in the body is fixed, the path ID varies):

```python
import json, sys

PARAGRAPH = (
    "The client transferred 12,500.00 GBP from account GB29 NWBK 6016 1331 9268 19 "
    "to the joint savings account on 3 March, as agreed at the annual review. "
    "The advisor noted that the remaining balance covers the planned house purchase, "
    "and that the pension contributions stay unchanged until the next tax year. "
)
kind = sys.argv[1]
if kind == "short":
    title, content = "Spike short document", "A one-line note saved to time the ingest pipeline."
elif kind == "prose":
    title, content = ("Annual review notes " * 10)[:200], (PARAGRAPH * 80)[:20000]
else:
    title, content = ("t " * 100)[:200], ("a " * 10000)[:20000]
print(json.dumps({
    "id": "00000000-0000-4000-8000-000000000200",
    "client_id": "00000000-0000-4000-8000-000000000101",
    "title": title,
    "content": content,
    "summary": "A fixed summary sentence for the spike.",
    "created_at": "2026-12-08T00:00:00Z",
}))
```

`prose` is realistic text at the cap (200 + 20,000 characters, about 3,400
words); `words` is the worst case for chunk count at the cap (one-letter
words, about 10,100 tokens). The ticket's "20,000-character document
(title plus content)" is read as the worst the API accepts: `content` at
`DOCUMENT_CONTENT_MAX_CHARS` plus a 200-character `title` (5.2).

**`client-1.json`**: `{"id": "00000000-0000-4000-8000-000000000101", "first_name": "John", "last_name": "Doe", "email": "John.Doe@NevisWealth.com", "description": null, "social_links": []}`

**`client-2.json`**: `{"id": "00000000-0000-4000-8000-000000000102", "first_name": "Maria", "last_name": "Garcia", "email": "maria.garcia@harbourlane.co.uk", "description": null, "social_links": []}`

### Filters

`model_id.py NAME [STATE]`: 0022's, unchanged.

`state.py` (a model's state, or `-` if OpenSearch didn't answer):

```python
import json, sys
try:
    print(json.load(sys.stdin).get("model_state"))
except ValueError:
    print("-")
```

`resp.py` (one line per write, read or error response):

```python
import json, sys
raw = sys.stdin.read()
try:
    d = json.loads(raw)
except ValueError:
    print("NO-JSON", repr(raw[:200]))
    sys.exit(0)
if "error" in d:
    e = d["error"]
    if isinstance(e, dict):
        causes = [(c.get("type"), c.get("reason")) for c in e.get("root_cause", [])]
        print("ERROR", d.get("status"), e.get("type"), json.dumps(causes))
    else:
        print("ERROR", d.get("status"), e)
else:
    keys = ("_index", "_id", "_version", "result", "found", "forced_refresh", "_seq_no")
    print(json.dumps({k: d[k] for k in keys if k in d}))
```

`errtype.py` (for the restart loop: `ok`, the error type, or `-`):

```python
import json, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    print("-")
    sys.exit(0)
e = d.get("error")
print("ok" if e is None else (e.get("type") if isinstance(e, dict) else str(e)))
```

`chunks.py` (a stored document's chunks):

```python
import json, sys
d = json.load(sys.stdin)
if not d.get("found"):
    print("found", d.get("found"))
    sys.exit(0)
s = d["_source"]
chunks, vectors = s.get("embedding_chunks", []), s.get("embedding_chunks_vector", [])
print("chunks", len(chunks), "vectors", len(vectors),
      "dims", sorted({len(v["knn"]) for v in vectors}),
      "max_words", max((len(c.split()) for c in chunks), default=0))
```

`hits.py` (search results):

```python
import json, sys
d = json.load(sys.stdin)
if "error" in d:
    print("ERROR", d.get("status"), d["error"].get("type"))
    sys.exit(0)
print("total", d["hits"]["total"]["value"])
for h in d["hits"]["hits"]:
    print(repr(h["_id"]), h["_index"])
```

**Plan commit** (on `ticket/0032-opensearch-write-path-behaviour`, before
any work): this plan only. The orchestrator commits the rest.

## Phase 1: Before State

### Overview

Record the dev stack's state before the spike touches it.

### Commands

```bash
run 'echo $MODEL'
run 'curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"'
run 'curl -s "$OS/_cluster/settings?flat_settings=true"'
run 'curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d @models-query.json | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"'
run 'curl -s "$OS/_cat/indices/client-emails-v1,clients-v1,documents-v1?v&h=index,uuid,health,docs.count,docs.deleted&s=index"'
run 'curl -s "$OS/_cat/aliases/client-emails,clients,documents?v&s=alias"'
run 'curl -s $OS/_ingest/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"text_embedding\"][\"model_id\"] for p in v[\"processors\"] if \"text_embedding\" in p]) for k, v in json.load(sys.stdin).items()]"'
run 'curl -s $OS/_search/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"neural_query_enricher\"][\"default_model_id\"] for p in v[\"request_processors\"] if \"neural_query_enricher\" in p]) for k, v in json.load(sys.stdin).items()]"'
run 'curl -s "$OS/_cat/indices/spike-*?v"'
run 'curl -s "$OS/_cat/aliases/spike-*?v"'
run 'cd "$REPO" && make ps; cd "$S"'
run '$PY -c "import opensearchpy; print(opensearchpy.__version__)"'
```

**File**: `meta/validations/2026-12-08-0032-opensearch-write-path-behaviour.md`
(new). Front matter (`date`, `type: validation`, `ticket: "0032"`,
`plan`), the title "0032: OpenSearch Write Path Behaviour — Validation", a
header giving the script preamble, `model_id.py` and `state.py`, then a
"Before" section with the output.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] `MODEL` is found; version `3.10.1`; MiniLM is the only model,
      `DEPLOYED`.
- [x] The three real indices and aliases are listed with their UUIDs and
      counts; both pipeline lists hold only the real pipeline, at version 1
      with `MODEL`.
- [x] No `spike-*` index or alias; opensearch-py prints `(3, 2, 0)`.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 2: Scratch Resources, Questions 1 and 2

### Overview

Create the scratch resources from the real files, then answer question 1
(create through an alias with `refresh=wait_for`, then search) and
question 2 (the duplicate create), with curl for the bodies and
opensearch-py for the exceptions.

### Commands (set-up)

```bash
run 'python3 body.py pipeline documents-ingest $MODEL > ingest.json && python3 body.py pipeline documents-hybrid $MODEL > search.json && for n in client-emails clients documents; do python3 body.py mapping $n > $n.json; done; python3 -m json.tool ingest.json; python3 -m json.tool documents.json'
run 'for k in short prose words; do python3 doc.py $k > $k.json; done; python3 -c "import json; [print(k, len(d[\"title\"]), len(d[\"content\"]), len((d[\"title\"] + \" \" + d[\"content\"]).split())) for k in (\"short\", \"prose\", \"words\") for d in [json.load(open(k + \".json\"))]]"'
run 'curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H "Content-Type: application/json" -d @ingest.json'
run 'curl -s -XPUT $OS/_search/pipeline/spike-documents-hybrid -H "Content-Type: application/json" -d @search.json'
run 'for n in client-emails clients documents; do curl -s -XPUT $OS/spike-$n-v1 -H "Content-Type: application/json" -d @$n.json; echo; done'
run 'curl -s "$OS/_cat/aliases/spike-*?v&s=alias"'
```

### Commands (question 1)

```bash
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/john.doe@neviswealth.com" -H "Content-Type: application/json" -d "{\"client_id\": \"00000000-0000-4000-8000-000000000101\"}"'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000101?refresh=wait_for" -H "Content-Type: application/json" -d @client-1.json; curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d "{\"query\": {\"term\": {\"email\": \"JOHN.DOE@NEVISWEALTH.COM\"}}}" | python3 hits.py'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000102" -H "Content-Type: application/json" -d @client-2.json; curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d "{\"query\": {\"term\": {\"email\": \"maria.garcia@harbourlane.co.uk\"}}}" | python3 hits.py'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000201?refresh=wait_for" -H "Content-Type: application/json" -d @short.json; curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d "{\"_source\": false, \"query\": {\"term\": {\"client_id\": \"00000000-0000-4000-8000-000000000101\"}}}" | python3 hits.py'
run 'curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000201 | python3 chunks.py'
```

The third command is the control: the same create and search without
`refresh=wait_for`, straight after. If it also finds Maria, a refresh
happened in between, and the notes say so; it doesn't weaken the
`wait_for` result.

### Commands (question 2)

```bash
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/john.doe@neviswealth.com" -H "Content-Type: application/json" -d "{\"client_id\": \"00000000-0000-4000-8000-000000000103\"}"'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000101?refresh=wait_for" -H "Content-Type: application/json" -d @client-2.json'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000201?refresh=wait_for" -H "Content-Type: application/json" -d @prose.json'
run 'curl -s $OS/spike-client-emails/_doc/john.doe@neviswealth.com | python3 resp.py; curl -s $OS/spike-client-emails/_doc/john.doe@neviswealth.com | python3 -c "import json,sys; print(json.load(sys.stdin)[\"_source\"])"'
run 'curl -s $OS/spike-clients/_doc/00000000-0000-4000-8000-000000000101 | python3 resp.py; curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000201 | python3 resp.py; curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000201 | python3 chunks.py'
run '$PY probe_errors.py conflict'
```

**`probe_errors.py MODE [ID]`** (also used in Phase 6):

```python
import asyncio, json, sys
from opensearchpy import AsyncOpenSearch, TransportError


def describe(error):
    chain = ">".join(c.__name__ for c in type(error).__mro__[:4])
    info = error.info
    root = info.get("error", {}).get("root_cause") if isinstance(info, dict) else repr(info)
    return f"{chain} status_code={error.status_code!r} error={error.error!r} root_cause={json.dumps(root)}"


async def attempt(client, label, **kwargs):
    try:
        result = await client.create(**kwargs)
        print(label, "created", result["_index"], result["_id"], result["result"])
    except TransportError as error:
        print(label, describe(error))


async def main(mode):
    short = json.load(open("short.json", encoding="utf-8"))
    client2 = json.load(open("client-2.json", encoding="utf-8"))
    async with AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0) as client:
        if mode == "conflict":
            await attempt(client, "client-emails", index="spike-client-emails",
                          id="john.doe@neviswealth.com",
                          body={"client_id": "00000000-0000-4000-8000-000000000103"})
            await attempt(client, "clients", index="spike-clients",
                          id="00000000-0000-4000-8000-000000000101", body=client2,
                          refresh="wait_for")
            await attempt(client, "documents", index="spike-documents",
                          id="00000000-0000-4000-8000-000000000201", body=short,
                          refresh="wait_for")
        else:
            await attempt(client, "documents", index="spike-documents", id=sys.argv[2],
                          body=short, refresh="wait_for")
            await attempt(client, "client-emails", index="spike-client-emails",
                          id="ingest-check@x.com",
                          body={"client_id": "00000000-0000-4000-8000-000000000104"})


asyncio.run(main(sys.argv[1]))
```

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Both pipelines and the three indices are acknowledged; each
      `spike-` alias points at its `-v1` index; the `documents` body names
      `spike-documents-ingest` and `spike-documents-hybrid`.
- [x] `prose` and `words` print 200 and 20,000 characters.
- [x] Question 1: each `_create` with `refresh=wait_for` answers with its
      status, `_index` (the concrete index or the alias) and
      `forced_refresh`, and the `term` search straight after finds it.
      The document has chunks and 384-dimension vectors.
- [x] Question 2: each duplicate has a recorded status, error type and
      body; the read-backs show the originals unchanged (`_version` 1, the
      first `client_id`, the short document's chunk count); the probe
      prints the exception class for each.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If a create is rejected in set-up** (for example the real `documents`
mapping refuses something on a scratch index), the agent records the
error, makes the smallest change that works, and says so in the notes.

---

## Phase 3: Question 3, Email Addresses as IDs

### Overview

Write each email from the ticket, plus three the planning found, as a
`spike-client-emails` ID through opensearch-py, and check what reached the
cluster and what was stored. Raw curl calls with the same IDs unencoded are
the controls: they show what the encoding prevents.

### IDs

| ID | Why |
|---|---|
| `plain@x.com` | baseline |
| `a/b@x.com` | path separator (ticket) |
| `a?b@x.com` | query string (ticket) |
| `a#b@x.com` | fragment (ticket) |
| `a%2Fb@x.com` | an encoded slash: decoded twice it would become `/` (ticket) |
| `zoë@bücher.de` | non-ASCII local part and domain (ticket) |
| `a+b@x.com` | `+` can be read as a space in query strings |
| `a*b@x.com` | the one character `_make_path` leaves raw |
| `a&b=c@x.com` | query-string separators |

All nine pass `EmailStr` (checked while planning).

### Commands

```bash
run '$PY probe_ids.py'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a/b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-slash\"}"'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a?b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-query\"}"'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-client-emails/_create/a#b@x.com" -H "Content-Type: application/json" -d "{\"client_id\": \"raw-fragment\"}"'
run 'curl -s -XPOST $OS/spike-client-emails/_refresh; echo; curl -s -XPOST $OS/spike-client-emails/_search -H "Content-Type: application/json" -d "{\"size\": 100, \"query\": {\"match_all\": {}}}" | python3 hits.py'
run 'curl -s "$OS/_cat/indices/spike-*,client-emails*?v&h=index,docs.count&s=index"'
```

The controls are written without `refresh`, so the search refreshes first.

**`probe_ids.py`**:

```python
import asyncio, logging
from opensearchpy import AsyncOpenSearch

logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
IDS = ["plain@x.com", "a/b@x.com", "a?b@x.com", "a#b@x.com", "a%2Fb@x.com",
       "zoë@bücher.de", "a+b@x.com", "a*b@x.com", "a&b=c@x.com"]


async def main():
    async with AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0) as client:
        for n, email in enumerate(IDS, 1):
            created = await client.create(
                index="spike-client-emails", id=email,
                body={"client_id": f"00000000-0000-4000-8000-{300 + n:012d}"},
                refresh="wait_for",
            )
            got = await client.get(index="spike-client-emails", id=email)
            print(repr(email), created["result"], repr(created["_id"]),
                  "get", got["found"], got["_id"] == email, got["_source"]["client_id"])
        found = await client.search(
            index="spike-client-emails", body={"size": 100, "query": {"match_all": {}}}
        )
        stored = {h["_id"] for h in found["hits"]["hits"]}
        print("all stored as sent:", set(IDS) <= stored)
        print("others:", sorted(stored - set(IDS)))


asyncio.run(main())
```

The `opensearch` logger prints each request's method and full URL, so the
output shows the encoded path that reached the cluster.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] For each ID, the logged URL, the create result, the returned `_id`,
      and whether a `GET` with the same string finds it with the same
      `_id` and `client_id`.
- [x] `all stored as sent: True`, and "others" lists only
      `john.doe@neviswealth.com` from Phase 2 (before the controls).
- [x] Each raw control has a recorded status, and the final search shows
      what it stored, if anything (for example `_id` `a` from the
      fragment). No index other than the planned `spike-` ones appears;
      `client-emails-v1` still has 0 documents.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If an ID doesn't land as sent**, the notes say which, what reached the
cluster, and what 0039 would need (for example a different key encoding);
Phase 8 records it in 4.1.

---

## Phase 4: Question 5, a Document at the Cap

### Overview

Time a `_create` with `refresh=wait_for` for three document shapes, three
runs each, and count the chunks. This runs before Phase 6, so the model is
warm and deployed.

### Commands

```bash
run 'for k in short prose words; do for n in 1 2 3; do case $k in short) b=31;; prose) b=32;; words) b=33;; esac; id=00000000-0000-4000-8000-000000000$b$n; curl -s -o w.json -w "$k run $n HTTP %{http_code} %{time_total} s\n" -XPUT "$OS/spike-documents/_create/$id?refresh=wait_for" -H "Content-Type: application/json" -d @$k.json; python3 resp.py < w.json; curl -s $OS/spike-documents/_doc/$id | python3 chunks.py; done; done'
```

(IDs `...000000000311` to `...000000000333`.)

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Nine `201`s, each with its `time_total`. (Six: `words` was `500`
      on the real mapping, and was timed on a scratch copy with
      `index.analyze.max_token_count` raised; see the notes.)
- [x] Each document's chunk count, vector count (equal), dimensions
      (`[384]`) and longest chunk in words (at most 150). `words` stays
      under `max_chunk_limit` (100). If a chunk is over 150 words or the
      count reaches 100, the notes flag it as a silent cut (ADR-0008) and
      Phase 8 records it in 2.4.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**The timeout recommendation** comes from these runs, by a rule fixed
now: the slowest `words` run × 3, rounded up to a whole multiple of 5 s,
at least 10 s (opensearch-py's own default). The factor covers a busier
machine and the first upload after a restart; the notes give the number
and the margin to `SUMMARY_TIMEOUT_SECONDS` (60), since an upload waits for
both.

---

## Phase 5: Question 6, opensearch-py Exceptions and Retries

### Overview

Run opensearch-py against a fake server it can't tell from a cluster, to
get each failure on demand and count the requests that reach the server;
then check whether a `_create` that times out on the client is applied
anyway.

### Commands

```bash
run '$PY probe_client.py'
run '$PY probe_timeout.py'
```

**`probe_client.py`**:

```python
import asyncio, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from opensearchpy import AsyncOpenSearch, TransportError

seen = {}


class Fake(BaseHTTPRequestHandler):
    def do_GET(self):
        seen[self.path] = seen.get(self.path, 0) + 1
        if self.path == "/slow":
            time.sleep(3)
            status = 200
        else:
            status = int(self.path.rsplit("/", 1)[1])
        body = json.dumps({"error": {"type": "fake_error", "reason": f"fake {status}"},
                           "status": status}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


def describe(error):
    chain = ">".join(c.__name__ for c in type(error).__mro__[:4])
    return f"{chain} status_code={error.status_code!r} error={error.error!r}"


def settings(client):
    transport = client.transport
    connection = transport.connection_pool.connections[0]
    return (f"max_retries={transport.max_retries} retry_on_timeout={transport.retry_on_timeout} "
            f"retry_on_status={transport.retry_on_status} timeout={getattr(connection, 'timeout', None)}")


async def call(label, client, path):
    seen.clear()
    started = time.monotonic()
    try:
        await client.transport.perform_request("GET", path)
        outcome = "ok"
    except TransportError as error:
        outcome = describe(error)
    print(f"{label} GET {path}: {outcome}; requests seen {seen.get(path, 0)}; "
          f"{time.monotonic() - started:.2f} s")


async def main():
    server = QuietServer(("127.0.0.1", 9299), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    fake = "http://127.0.0.1:9299"
    clients = {
        "app-default": AsyncOpenSearch(hosts=[fake]),
        "strict": AsyncOpenSearch(hosts=[fake], max_retries=0, timeout=1),
        "default-retries-timeout-1": AsyncOpenSearch(hosts=[fake], timeout=1),
        "retry-on-timeout": AsyncOpenSearch(hosts=[fake], timeout=1, retry_on_timeout=True),
        "strict-refused": AsyncOpenSearch(hosts=["http://127.0.0.1:9298"], max_retries=0, timeout=1),
    }
    for label, client in clients.items():
        print(label, settings(client))
    for path in ["/slow", "/status/500", "/status/502", "/status/503", "/status/504", "/status/429"]:
        for label in ("strict", "app-default"):
            await call(label, clients[label], path)
    for label in ("default-retries-timeout-1", "retry-on-timeout"):
        await call(label, clients[label], "/slow")
    await call("strict-refused", clients["strict-refused"], "/")
    for client in clients.values():
        await client.close()


asyncio.run(main())
```

**`probe_timeout.py`**:

```python
import asyncio, json, time
from opensearchpy import AsyncOpenSearch, TransportError

DOC_ID = "00000000-0000-4000-8000-000000000601"


async def main():
    body = json.load(open("prose.json", encoding="utf-8"))
    async with (
        AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0, timeout=0.1) as hasty,
        AsyncOpenSearch(hosts=["http://opensearch:9200"], max_retries=0) as reader,
    ):
        started = time.monotonic()
        try:
            await hasty.create(index="spike-documents", id=DOC_ID, body=body, refresh="wait_for")
            print(f"create returned after {time.monotonic() - started:.2f} s: no timeout")
        except TransportError as error:
            print(f"create raised {type(error).__name__} status_code={error.status_code!r} "
                  f"after {time.monotonic() - started:.2f} s")
        for pause in (0, 2, 10):
            await asyncio.sleep(pause)
            got = await reader.get(index="spike-documents", id=DOC_ID, ignore=404)
            print(f"{time.monotonic() - started:.1f} s: found {got.get('found')}")


asyncio.run(main())
```

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Each client's `max_retries`, `retry_on_timeout`, `retry_on_status`
      and `timeout`.
- [x] For `strict` and `app-default`: the exception class chain,
      `status_code` and `error` for the timeout and each status, and the
      requests the server saw (with `max_retries=0`, always 1).
- [x] `retry_on_timeout` off by default: `default-retries-timeout-1` sees 1
      request on `/slow`, `retry-on-timeout` sees more.
- [x] The refused connection's exception.
- [x] `probe_timeout.py` either times out or says it didn't, and shows
      whether the document is stored at 0, 2 and 12 s.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If the 0.1 s create doesn't time out**, the agent reruns it with
`timeout=0.02` and a new ID (`...000000000602`), and notes it.

---

## Phase 6: Question 4, a Failing Ingest Pipeline

### Overview

Make the ingest pipeline fail in two ways: with the model undeployed, and
in the window straight after an OpenSearch restart. Each part is one script
(part A undeploys and deploys again in the same script, so an idle VM
shutdown can't leave the model undeployed).

### Part A: the model undeployed

```bash
run 'curl -s "$OS/spike-documents/_count"'
run 'curl -s -XPOST $OS/_plugins/_ml/models/$MODEL/_undeploy'
run 'for i in $(seq 60); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = UNDEPLOYED ] && break; sleep 1; done; echo $s'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000401?refresh=wait_for" -H "Content-Type: application/json" -d @short.json'
run '$PY probe_errors.py ingest 00000000-0000-4000-8000-000000000402'
run 'for id in 00000000-0000-4000-8000-000000000401 00000000-0000-4000-8000-000000000402; do curl -s -w " HTTP %{http_code}\n" $OS/spike-documents/_doc/$id; done; curl -s "$OS/spike-documents/_count"'
run 'T=$(curl -s -XPOST $OS/_plugins/_ml/models/$MODEL/_deploy | python3 -c "import json,sys; print(json.load(sys.stdin)[\"task_id\"])"); for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/tasks/$T | python3 -c "import json,sys; print(json.load(sys.stdin).get(\"state\"))"); case $s in COMPLETED|FAILED) break;; esac; sleep 2; done; echo task $T $s'
run 'for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $s'
run 'curl -s -w "\nHTTP %{http_code}\n" -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000403?refresh=wait_for" -H "Content-Type: application/json" -d @short.json'
```

`probe_errors.py ingest` also creates a reservation in
`spike-client-emails`, to show that writes without a pipeline still work
while the model is down.

### Part B: just after a restart

This script skips the preamble's model wait. It records the count, then
restarts OpenSearch and tries a fresh short document every 0.25 s,
printing a line only when the outcome changes, until five creates in a row
succeed or 300 s pass:

```bash
run 'curl -s "$OS/spike-documents/_count"'
run 'cd "$REPO" && docker compose restart opensearch; cd "$S"'
run 'start=$(date +%s.%N); prev=""; ok=0; n=0; : > failed.txt; while [ $ok -lt 5 ]; do n=$((n+1)); id=$(printf "00000000-0000-4000-8000-%012d" $((500000+n))); code=$(curl -s -m 10 -o w.json -w "%{http_code}" -XPUT "$OS/spike-documents/_create/$id?refresh=wait_for" -H "Content-Type: application/json" -d @short.json); err=$(python3 errtype.py < w.json); state=$(curl -s -m 5 $OS/_plugins/_ml/models/$MODEL | python3 state.py); now=$(python3 -c "import time; print(f\"{time.time() - $start:.1f}\")"); cur="$code $err $state"; [ "$cur" != "$prev" ] && echo "$now s attempt $n $id: HTTP $cur"; prev=$cur; if [ "$code" = 201 ]; then ok=$((ok+1)); else ok=0; echo $id >> failed.txt; fi; [ "${now%.*}" -ge 300 ] && break; sleep 0.25; done; echo attempts $n failed $(wc -l < failed.txt)'
run 'python3 -c "import json; print(json.dumps({\"ids\": [l.strip() for l in open(\"failed.txt\")]}))" > mget.json; curl -s -XPOST $OS/spike-documents/_mget -H "Content-Type: application/json" -d @mget.json | python3 -c "import json,sys; d=json.load(sys.stdin)[\"docs\"]; print(len(d), \"failed ids\", sum(x.get(\"found\", False) for x in d), \"found\")"'
run 'curl -s "$OS/spike-documents/_count"'
run 'cd "$REPO" && make ps; cd "$S"'
```

`HTTP 000` with `-` is "OpenSearch not answering yet". The window 8.7
describes is a failing `_create` (not `000`) while the model reads
`DEPLOYED` or `DEPLOYING`.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Part A: the model reads `UNDEPLOYED`; the create's status, error
      type and body (curl) and its exception class (probe); neither ID is
      stored, and `_count` is unchanged; the reservation without a pipeline
      is created; after `_deploy`, the model reads `DEPLOYED` and a create
      succeeds again.
- [x] Part B: the outcome transitions with times; whether the window was
      hit (a non-`000` failure), and if so its status, error type and model
      state; every failed ID absent (`0 found`); the final count equals the
      starting count plus the successes.
- [x] `make ps` shows all three services healthy.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If the window isn't hit** (the first answered create succeeds), the notes
say so, with the transitions, and that 8.7 stays as it is. **If a failed
create is stored anyway**, or the `_count` doesn't add up, that contradicts
3.2: Phase 8 handles it.

---

## Phase 7: The Notes, Clean Up and After State

### Overview

Write the notes, delete what the spike created, and record the state,
which should match Phase 1.

### Notes file

**File**: `meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md`
(new). Front matter (`date`, `type: note`, `ticket: "0032"`, `plan`).

- **Summary:** one answer per question, then the mapping table:

  | Outcome | Seen as (HTTP, error type) | opensearch-py raises | Maps to | Design |
  |---|---|---|---|---|
  | duplicate reservation | … | … | `409` | 3.1, 5.6 |
  | duplicate client or document ID | … | … | … | 3.1, 3.2 |
  | ingest pipeline fails (undeployed, restart window) | … | … | `503` (3.2) unless the evidence says otherwise | 3.2, 8.7 |
  | timeout | — | … | … | 1.3 |
  | refused connection | — | … | `503` | 1.3 |
  | `5xx` (500, 502, 503, 504) and `429` | … | … | `503` | 1.3 |

  The "Maps to" column follows 1.3 and 5.1 (OpenSearch failures are `503`;
  `504` and `502` are Ollama's), and each cell says why. A timed-out write
  that was applied anyway gets its own row and its consequence for 3.1's
  compensating delete and 3.2's "nothing is stored".
- **The timeout default:** the measured times, the rule from Phase 4 and
  the number, for 0035.
- **1–6:** each question's commands and output, as run.
- **What 0035, 0037, 0039, 0040, 0042 and 0043 take from this:** one line
  each (for example "0039: `ConflictError` on the reservation is the
  duplicate; anything else is a dependency failure").
- **Bodies, filters and probes:** every file from the Implementation
  Approach, in full, as run.

### Clean-up commands

```bash
run 'for n in client-emails clients documents; do curl -s -XDELETE $OS/spike-$n-v1; echo; done'
run 'curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid; echo; curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest'
```

then the Phase 1 commands, under "After" in the validation file. The
indices go before the pipelines they name.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] The three index deletes and two pipeline deletes return
      `acknowledged: true`.
- [x] The After output matches the Before: the same `MODEL`, `DEPLOYED`;
      the same real indices with the same UUIDs and 0 documents; the same
      aliases, pipelines and cluster settings; no `spike-*` index or alias;
      `make ps` healthy.
- [x] The notes answer all six questions and hold the table and the
      timeout default.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 8: The Design

### Overview

Record the answers where they confirm or contradict the design.

### Changes Required:

**File**: `meta/research/2026-12-01-search-api-architecture.md`

**In every case:**

- **2.3:** add that a duplicate `_create` is `409`
  `version_conflict_engine_exception` (`ConflictError`) through the alias
  (or what was seen), with the notes path.
- **4.1, "Email as a record ID":** add the result of question 3 (each
  `EmailStr` address tried lands as exactly that `_id`; opensearch-py
  percent-encodes all but `,` and `*`), with the notes path.

**Only where an answer contradicts the design** (a clear factual error,
fixed and listed in the end summary, CLAUDE.md rule 7 under
`/orchestrate`):

- **3.2 step 4:** the status or outcome of a failing pipeline, if not
  "rejected, nothing stored".
- **8.7, the restart window:** the model state and status really seen, or
  that the window wasn't hit with a create.
- **2.4:** a silent cut, if Phase 4 found one.
- **4.1:** an ID that didn't land as sent.

**If a timed-out `_create` was applied anyway**, the design's guarantees in
3.1 step 5 and 3.2 step 4 don't hold for a timeout, and fixing them is a
design choice, not a factual fix. The agent stops after Phase 7 and
returns `QUESTIONS:` with these options:

1. **(Recommended) Treat a timeout as "outcome unknown".** For the client
   save, keep the reservation (no compensating delete), return `503` and
   log at ERROR as 3.4 does: the worst case is a stray reservation, which
   3.4 already accepts, never a duplicate email. For the document save,
   return `503` and record in 8.7 that a retried upload after a timeout
   can store the document twice.
2. **Read back before compensating.** After a timeout, `GET` the client
   and delete the reservation only if it's absent. The write may still be
   in flight when the `GET` runs, so it narrows the race without closing
   it.
3. **Accept and document.** Keep 3.1 as it is and list "a timeout during
   the client save can leave a client whose email isn't reserved" in 8.7.

The chosen option goes into 3.1, 3.2 and 8.7, and into 0040's and 0043's
tickets as a note.

### Success Criteria:

#### Automated Verification:

- [x] `grep -n '0032' meta/research/2026-12-01-search-api-architecture.md`
      finds 2.3, 4.1 and each section changed for a contradiction.
- [x] `make check` passes (only `meta/` changed).
- [x] `git status --porcelain` shows only the plan, the notes, the
      validation and the design (and 0040 and 0043 if the user chose an
      option above).

#### Manual Verification:

- [x] The user reads the notes and the design change in the PR
      walkthrough. (Unattended run: the orchestrator read them; the user
      reviews them through `meta/notes/unattended-run-log.md`.)

---

## Testing Strategy

No tests: a spike with no code (rule 3 applies to code). The proof is the
recorded output, checked against controls:

- **Visibility:** the `wait_for` create is found by a search straight
  after it; the same create without it is the control.
- **IDs:** the logged URL shows what reached the cluster; the raw,
  unencoded curl calls show what encoding prevents.
- **Nothing stored on failure:** each failed ID is looked up, and the
  count is compared before and after.
- **Retries:** a fake server counts the requests, so a hidden retry shows
  up as a number, not a guess.
- **The state is restored:** the After output matches the Before.

0039 and 0042 turn the answers into integration tests; 0035 tests the
client's settings.

## Performance Considerations

About fifty documents, mostly short, and three runs each of two documents
at the cap. The restart and the undeploy each take OpenSearch's embedding
away for up to a minute or two, on a local stack nothing else uses. The
time-box is half a day (ticket).

## Migration Notes

None. Phase 7 deletes everything and the model is deployed again; `make
clean` would remove it all anyway.

## References

- Ticket: `meta/tickets/0032-opensearch-write-path-behaviour.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2,
  1.3, 2.3, 2.4, 3.1, 3.2, 3.4, 4.1, 5.1, 5.2, 6.7, 8.7)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Code: `app/main.py:38`, `app/bootstrap/pipelines.py`,
  `app/bootstrap/indices.py`, `app/bootstrap/resources/`
- Precedent: `meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/plans/2026-12-06-0013-expensive-queries-setting-open-question-3.md`,
  `meta/plans/2026-12-06-0022-brief-address-proof-example.md` and their
  notes; 0018's duplicate check in
  `meta/plans/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md`
- Follow-ups: 0033, 0035, 0037, 0039, 0040, 0042, 0043
