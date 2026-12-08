---
date: "2026-12-08"
type: validation
ticket: "0042"
plan: meta/plans/2026-12-08-0042-document-schemas-and-repository.md
---

# 0042: Document Schemas and Repository — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis-lanes/laneB` (lane B's
worktree), with `pipefail`, stderr merged into stdout. `$ cmd` is the
command, then its output, then `(exit N)` (the exit of the whole pipeline).
`make` exits 2 when its recipe fails; `grep` exits 1 on no match. `$S` is
the lane's scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneB`).
Git doesn't work inside WSL in this worktree, so `git status` ran on the
host as read-only `git -C F:/Nevis-lanes/laneB ...`, its output written to
the same kind of file. No command reads or prints `.env`; the worktree has
none.

**Recording.** Each command was run by a helper that writes `$ cmd`, the
merged output and `(exit N)` to its own new file, `$S/out42/NN-<name>.txt`,
and refuses to overwrite one that exists (`$S/lib42.sh`). Every block below
is pasted from the file named above it, unchanged unless marked *trimmed*,
with the trim stated. A rerun has a new number. The planning probes are in
`$S/p42/`.

## Before (Phase 1, item 1)

Run before any file changed.

`$S/out42/01-git-status-before.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain; git -C F:/Nevis-lanes/laneB branch --show-current
ticket/0042-document-schemas-and-repository
(exit 0)
```

The status is empty (the plan is committed) and the branch is
`ticket/0042-document-schemas-and-repository`.

The counts, recorded in full in the raw files (one line per test). Here
*trimmed*: the per-test lines are left out, the command and the last two
lines kept.

`$S/out42/02-count-unit.txt` (*trimmed*)

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q
...
751/909 tests collected (158 deselected) in 7.96s
(exit 0)
```

`$S/out42/03-count-component.txt` (*trimmed*)

```
$ docker compose run --rm -T tools pytest -m component --collect-only -q
...
113/909 tests collected (796 deselected) in 6.98s
(exit 0)
```

`$S/out42/04-count-integration.txt` (*trimmed*)

```
$ docker compose run --rm -T tools pytest -m integration --collect-only -q
...
45/909 tests collected (864 deselected) in 5.22s
(exit 0)
```

`$S/out42/05-make-check-before.txt` (*trimmed*: the pytest header and the
per-file progress lines are left out)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
89 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 89 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL    1094      0    218      0   100%

35 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 864 passed, 45 deselected in 38.60s ======================
(exit 0)
```

`$S/out42/06-grep-settings-before.txt`

```
$ grep -rn "DOCUMENT_CONTENT_MAX_CHARS\|max_token_count" app .env.example
(exit 1)
```

## Planning probes

Run during planning on the dev stack (OpenSearch 3.10.1), with scratch
`spike42-*` resources only, deleted at the end of each run. Pasted
unchanged.

Scripts in `$S/p42/`:

- `probe.sh`: probe 1 with curl (tokens per character, creates at the cap
  on scratch indices with `max_token_count` 25000).
- `gen.py`: builds the pipeline, index and document bodies, and the
  `_analyze` bodies, for the `cjk`, `emoji` and `words` shapes.
- `stats.py`: summarises `_analyze`, create and get answers (token counts,
  chunks, vectors, chunk lengths).
- `probe3.py` and `probe3_lib.py`: probe 3, in Python inside the
  `nevis-search-api:dev` image on `nevis_search` (`max_chunk_limit` inside
  `fixed_token_length`; a token limit of 20000).
- `probe4.py`: probe 4, one create at a time with the JVM heap before and
  after.
- `heap.py`: polls the heap and reads ML Commons' memory thresholds.
- `nfc.py`: offline; the most escaped JSON bytes per character after NFC.

Files not pasted:

- `out-02.txt` to `out-07.txt`: the published port gave empty replies after
  the WSL VM restarted; these record the stack being down and the
  debugging of the port, with no probe result.
- `out-10.txt`: the stack down again (the WSL VM's idle shutdown).
- `out-11.txt`: `docker compose ps` showing the stack down before the
  restart in file 12.

`$S/p42/out-01.txt`

```
$ curl -s -m 5 "$OS/_cluster/health?filter_path=status"; echo
{"status":"green"}
(exit 0)

$ echo model $MODEL; for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 stats.py model); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $s
model s1MdTKIBsNrceW0Dntz3
DEPLOYED
(exit 0)

### tokens per character, standard analyzer
$ python3 gen.py analyze cjk 1000 > a-cjk.json && curl -s -XPOST http://127.0.0.1:9200/_analyze -H 'Content-Type: application/json' -d @a-cjk.json | python3 stats.py tokens
tokens 1000 types ['<IDEOGRAPHIC>']
(exit 0)

$ python3 gen.py analyze emoji 1000 > a-emoji.json && curl -s -XPOST http://127.0.0.1:9200/_analyze -H 'Content-Type: application/json' -d @a-emoji.json | python3 stats.py tokens
tokens 1000 types ['<EMOJI>']
(exit 0)

$ python3 gen.py analyze words 1000 > a-words.json && curl -s -XPOST http://127.0.0.1:9200/_analyze -H 'Content-Type: application/json' -d @a-words.json | python3 stats.py tokens
tokens 500 types ['<ALPHANUM>']
(exit 0)

### set-up
$ python3 gen.py pipeline s1MdTKIBsNrceW0Dntz3 default > p-default.json && python3 gen.py pipeline s1MdTKIBsNrceW0Dntz3 -1 > p-nolimit.json && python3 -c "import json; print(json.load(open('p-nolimit.json'))['processors'][1])"
{'text_chunking': {'algorithm': {'fixed_token_length': {'token_limit': 150, 'overlap_rate': 0.2}}, 'field_map': {'embedding_source': 'embedding_chunks'}, 'max_chunk_limit': -1}}
(exit 0)

$ curl -s -XPUT http://127.0.0.1:9200/_ingest/pipeline/spike42-ingest -H 'Content-Type: application/json' -d @p-default.json; echo
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT http://127.0.0.1:9200/_ingest/pipeline/spike42-ingest-nolimit -H 'Content-Type: application/json' -d @p-nolimit.json; echo
{"error":{"root_cause":[{"type":"parse_exception","reason":"processor [text_chunking] doesn't support one or more provided configuration parameters [max_chunk_limit]","processor_type":"text_chunking"}],"type":"parse_exception","reason":"processor [text_chunking] doesn't support one or more provided configuration parameters [max_chunk_limit]","processor_type":"text_chunking"},"status":400}
(exit 0)

$ python3 gen.py index spike42-ingest 25000 > i-default.json && python3 gen.py index spike42-ingest-nolimit 25000 > i-nolimit.json && python3 -c "import json; print(json.load(open('i-nolimit.json'))['settings'])"
{'index': {'number_of_shards': 1, 'number_of_replicas': 0, 'knn': True, 'default_pipeline': 'spike42-ingest-nolimit', 'analyze': {'max_token_count': 25000}}}
(exit 0)

$ curl -s -XPUT http://127.0.0.1:9200/spike42-default-v1 -H 'Content-Type: application/json' -d @i-default.json; echo
{"acknowledged":true,"shards_acknowledged":true,"index":"spike42-default-v1"}
(exit 0)

$ curl -s -XPUT http://127.0.0.1:9200/spike42-nolimit-v1 -H 'Content-Type: application/json' -d @i-nolimit.json; echo
{"acknowledged":true,"shards_acknowledged":true,"index":"spike42-nolimit-v1"}
(exit 0)

$ python3 gen.py doc cjk > d-cjk.json && python3 -c "import json; d=json.load(open('d-cjk.json')); print('cjk', len(d['title']), len(d['content']))"
cjk 200 20000
(exit 0)

$ python3 gen.py doc emoji > d-emoji.json && python3 -c "import json; d=json.load(open('d-emoji.json')); print('emoji', len(d['title']), len(d['content']))"
emoji 200 20000
(exit 0)

$ python3 gen.py doc words > d-words.json && python3 -c "import json; d=json.load(open('d-words.json')); print('words', len(d['title']), len(d['content']))"
words 199 19999
(exit 0)

### create at the cap, default max_chunk_limit (100) and none (-1)
$ curl -s -o w.json -w 'spike42-default-v1 words run 1 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004201?refresh=wait_for' -H 'Content-Type: application/json' -d @d-words.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004201 | python3 stats.py doc
spike42-default-v1 words run 1 HTTP 201 3.990653 s
result created index spike42-default-v1
found True chunks 84 vectors 84 max_chunk_chars 301 last_chunk_chars 279 max_chunk_words 150
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 words run 2 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004202?refresh=wait_for' -H 'Content-Type: application/json' -d @d-words.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004202 | python3 stats.py doc
spike42-default-v1 words run 2 HTTP 201 2.800465 s
result created index spike42-default-v1
found True chunks 84 vectors 84 max_chunk_chars 301 last_chunk_chars 279 max_chunk_words 150
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 words run 3 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004203?refresh=wait_for' -H 'Content-Type: application/json' -d @d-words.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004203 | python3 stats.py doc
spike42-default-v1 words run 3 HTTP 201 3.845876 s
result created index spike42-default-v1
found True chunks 84 vectors 84 max_chunk_chars 301 last_chunk_chars 279 max_chunk_words 150
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 cjk run 1 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004204?refresh=wait_for' -H 'Content-Type: application/json' -d @d-cjk.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004204 | python3 stats.py doc
spike42-default-v1 cjk run 1 HTTP 201 3.676372 s
result created index spike42-default-v1
found True chunks 100 vectors 100 max_chunk_chars 8320 last_chunk_chars 8320 max_chunk_words 2
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 cjk run 2 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004205?refresh=wait_for' -H 'Content-Type: application/json' -d @d-cjk.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004205 | python3 stats.py doc
spike42-default-v1 cjk run 2 HTTP 201 3.747149 s
result created index spike42-default-v1
found True chunks 100 vectors 100 max_chunk_chars 8320 last_chunk_chars 8320 max_chunk_words 2
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 cjk run 3 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004206?refresh=wait_for' -H 'Content-Type: application/json' -d @d-cjk.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004206 | python3 stats.py doc
spike42-default-v1 cjk run 3 HTTP 201 3.904910 s
result created index spike42-default-v1
found True chunks 100 vectors 100 max_chunk_chars 8320 last_chunk_chars 8320 max_chunk_words 2
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 emoji run 1 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004207?refresh=wait_for' -H 'Content-Type: application/json' -d @d-emoji.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004207 | python3 stats.py doc
spike42-default-v1 emoji run 1 HTTP 201 0.787007 s
result created index spike42-default-v1
found True chunks 100 vectors 100 max_chunk_chars 8320 last_chunk_chars 8320 max_chunk_words 2
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 emoji run 2 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004208?refresh=wait_for' -H 'Content-Type: application/json' -d @d-emoji.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004208 | python3 stats.py doc
spike42-default-v1 emoji run 2 HTTP 201 1.581916 s
result created index spike42-default-v1
found True chunks 100 vectors 100 max_chunk_chars 8320 last_chunk_chars 8320 max_chunk_words 2
(exit 0)

$ curl -s -o w.json -w 'spike42-default-v1 emoji run 3 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-default-v1/_create/00000000-0000-4000-8000-000000004209?refresh=wait_for' -H 'Content-Type: application/json' -d @d-emoji.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-default-v1/_doc/00000000-0000-4000-8000-000000004209 | python3 stats.py doc
spike42-default-v1 emoji run 3 HTTP 201 1.637049 s
result created index spike42-default-v1
found True chunks 100 vectors 100 max_chunk_chars 8320 last_chunk_chars 8320 max_chunk_words 2
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 words run 1 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004210?refresh=wait_for' -H 'Content-Type: application/json' -d @d-words.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004210 | python3 stats.py doc
spike42-nolimit-v1 words run 1 HTTP 400 0.009885 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 words run 2 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004211?refresh=wait_for' -H 'Content-Type: application/json' -d @d-words.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004211 | python3 stats.py doc
spike42-nolimit-v1 words run 2 HTTP 400 0.006495 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 words run 3 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004212?refresh=wait_for' -H 'Content-Type: application/json' -d @d-words.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004212 | python3 stats.py doc
spike42-nolimit-v1 words run 3 HTTP 400 0.009524 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 cjk run 1 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004213?refresh=wait_for' -H 'Content-Type: application/json' -d @d-cjk.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004213 | python3 stats.py doc
spike42-nolimit-v1 cjk run 1 HTTP 400 0.006770 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 cjk run 2 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004214?refresh=wait_for' -H 'Content-Type: application/json' -d @d-cjk.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004214 | python3 stats.py doc
spike42-nolimit-v1 cjk run 2 HTTP 400 0.014050 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 cjk run 3 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004215?refresh=wait_for' -H 'Content-Type: application/json' -d @d-cjk.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004215 | python3 stats.py doc
spike42-nolimit-v1 cjk run 3 HTTP 400 0.012063 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 emoji run 1 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004216?refresh=wait_for' -H 'Content-Type: application/json' -d @d-emoji.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004216 | python3 stats.py doc
spike42-nolimit-v1 emoji run 1 HTTP 400 0.009992 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 emoji run 2 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004217?refresh=wait_for' -H 'Content-Type: application/json' -d @d-emoji.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004217 | python3 stats.py doc
spike42-nolimit-v1 emoji run 2 HTTP 400 0.006820 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

$ curl -s -o w.json -w 'spike42-nolimit-v1 emoji run 3 HTTP %{http_code} %{time_total} s\n' -XPUT 'http://127.0.0.1:9200/spike42-nolimit-v1/_create/00000000-0000-4000-8000-000000004218?refresh=wait_for' -H 'Content-Type: application/json' -d @d-emoji.json; python3 stats.py create < w.json; curl -s http://127.0.0.1:9200/spike42-nolimit-v1/_doc/00000000-0000-4000-8000-000000004218 | python3 stats.py doc
spike42-nolimit-v1 emoji run 3 HTTP 400 0.015852 s
ERROR 400 illegal_argument_exception "pipeline with id [spike42-ingest-nolimit] does not exist"
found False
(exit 0)

### clean-up
$ curl -s -XDELETE http://127.0.0.1:9200/spike42-default-v1,spike42-nolimit-v1; echo
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE http://127.0.0.1:9200/_ingest/pipeline/spike42-ingest; echo; curl -s -XDELETE http://127.0.0.1:9200/_ingest/pipeline/spike42-ingest-nolimit; echo
{"acknowledged":true}
{"error":{"root_cause":[{"type":"resource_not_found_exception","reason":"pipeline [spike42-ingest-nolimit] is missing"}],"type":"resource_not_found_exception","reason":"pipeline [spike42-ingest-nolimit] is missing"},"status":404}
(exit 0)

$ curl -s "$OS/_cat/indices/spike*?v"; curl -s -o /dev/null -w "pipelines left: %{http_code}\n" "$OS/_ingest/pipeline/spike42-*"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size
pipelines left: 404
(exit 0)

```

`$S/p42/out-08.txt`

```
$ docker run --rm --network nevis_search -v $S:/s -w /s nevis-search-api:dev python probe3.py
$ GET _cluster/health
HTTP 200 {"status": "green"}

model s1MdTKIBsNrceW0Dntz3 DEPLOYED

### set-up: max_chunk_limit inside fixed_token_length
spike42-ingest-nolimit {"text_chunking": {"algorithm": {"fixed_token_length": {"token_limit": 150, "overlap_rate": 0.2, "max_chunk_limit": -1}}, "field_map": {"embedding_source": "embedding_chunks"}}}
$ PUT _ingest/pipeline/spike42-ingest-nolimit
HTTP 200 {"acknowledged": true}

spike42-ingest-200 {"text_chunking": {"algorithm": {"fixed_token_length": {"token_limit": 150, "overlap_rate": 0.2, "max_chunk_limit": 200}}, "field_map": {"embedding_source": "embedding_chunks"}}}
$ PUT _ingest/pipeline/spike42-ingest-200
HTTP 200 {"acknowledged": true}

spike42-nolimit-v1 {"index": {"number_of_shards": 1, "number_of_replicas": 0, "knn": true, "default_pipeline": "spike42-ingest-nolimit", "analyze": {"max_token_count": 25000}}}
$ PUT spike42-nolimit-v1
HTTP 200 {"acknowledged": true, "shards_acknowledged": true, "index": "spike42-nolimit-v1"}

spike42-200-t20000-v1 {"index": {"number_of_shards": 1, "number_of_replicas": 0, "knn": true, "default_pipeline": "spike42-ingest-200", "analyze": {"max_token_count": 20000}}}
$ PUT spike42-200-t20000-v1
HTTP 200 {"acknowledged": true, "shards_acknowledged": true, "index": "spike42-200-t20000-v1"}

spike42-200-v1 {"index": {"number_of_shards": 1, "number_of_replicas": 0, "knn": true, "default_pipeline": "spike42-ingest-200", "analyze": {"max_token_count": 25000}}}
$ PUT spike42-200-v1
HTTP 200 {"acknowledged": true, "shards_acknowledged": true, "index": "spike42-200-v1"}

cjk 200 20000
emoji 200 20000
words 199 19999

### create at the cap
spike42-nolimit-v1 cjk run 1 HTTP 201 6.95 s result created
  found True chunks 169 vectors 169 max_chunk_chars 152 last_chunk_chars 40
spike42-nolimit-v1 cjk run 2 HTTP 429 0.05 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-nolimit-v1 cjk run 3 HTTP 429 0.05 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-nolimit-v1 emoji run 1 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-nolimit-v1 emoji run 2 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-nolimit-v1 emoji run 3 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-t20000-v1 cjk run 1 HTTP 500 0.02 s ERROR illegal_state_exception "analyzer standard throws exception: The number of tokens produced by calling _analyze has exceeded the allowed maximum of [20000]. This limit can be set by changing the [index.analyze.max_token_count] index level setting."
  found False
spike42-200-t20000-v1 cjk run 2 HTTP 500 0.02 s ERROR illegal_state_exception "analyzer standard throws exception: The number of tokens produced by calling _analyze has exceeded the allowed maximum of [20000]. This limit can be set by changing the [index.analyze.max_token_count] index level setting."
  found False
spike42-200-t20000-v1 cjk run 3 HTTP 500 0.02 s ERROR illegal_state_exception "analyzer standard throws exception: The number of tokens produced by calling _analyze has exceeded the allowed maximum of [20000]. This limit can be set by changing the [index.analyze.max_token_count] index level setting."
  found False
spike42-200-v1 cjk run 1 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 cjk run 2 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 cjk run 3 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 emoji run 1 HTTP 429 0.03 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 emoji run 2 HTTP 429 0.03 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 emoji run 3 HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 words run 1 HTTP 429 0.01 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 words run 2 HTTP 429 0.01 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False
spike42-200-v1 words run 3 HTTP 429 0.01 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  found False

### clean-up
$ DELETE spike42 indices
HTTP 200 {"acknowledged": true}

$ DELETE _ingest/pipeline/spike42-ingest-nolimit
HTTP 200 {"acknowledged": true}

$ DELETE _ingest/pipeline/spike42-ingest-200
HTTP 200 {"acknowledged": true}

$ GET _cat/indices/spike*
HTTP 200 []

$ GET _ingest/pipeline/spike42-*
HTTP 404 {}

(exit 0)
```

`$S/p42/out-09.txt`

```
$ docker run --rm --network nevis_search -v $S:/s -w /s nevis-search-api:dev python heap.py
t+0s heap_used_percent 25 heap_used 513 MiB of 2048 MiB
t+20s heap_used_percent 26 heap_used 542 MiB of 2048 MiB
t+40s heap_used_percent 27 heap_used 571 MiB of 2048 MiB
t+60s heap_used_percent 29 heap_used 599 MiB of 2048 MiB
t+80s heap_used_percent 30 heap_used 628 MiB of 2048 MiB
t+100s heap_used_percent 32 heap_used 660 MiB of 2048 MiB
t+120s heap_used_percent 33 heap_used 688 MiB of 2048 MiB
{"defaults": {"plugins": {"ml_commons": {"jvm_heap_memory_threshold": "85", "native_memory_threshold": "90"}}, "search_backpressure": {"node_duress": {"native_memory_threshold": "0.85"}}}}
(exit 0)
```

`$S/p42/out-12.txt`

```
$ make up
(exit 0) (full output in out-12-makeup.txt)
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          42 seconds ago   Up 8 seconds (healthy)    127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       15 hours ago     Up 41 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   15 hours ago     Up 41 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
$ docker run --rm --network nevis_search -v $S:/s -w /s nevis-search-api:dev python probe4.py
model s1MdTKIBsNrceW0Dntz3 DEPLOYING
heap 42% os_mem 32% 

$ PUT _ingest/pipeline/spike42-ingest-nolimit
HTTP 200 {"acknowledged": true}

$ PUT _ingest/pipeline/spike42-ingest-200
HTTP 200 {"acknowledged": true}

$ PUT spike42-nolimit-v1 (max_token_count 25000)
HTTP 200 {"acknowledged": true, "shards_acknowledged": true, "index": "spike42-nolimit-v1"}

$ PUT spike42-200-v1 (max_token_count 25000)
HTTP 200 {"acknowledged": true, "shards_acknowledged": true, "index": "spike42-200-v1"}

### create at the cap, one at a time, 15 s apart
spike42-nolimit-v1 cjk HTTP 400 0.33 s ERROR illegal_argument_exception "Model not ready yet. Please deploy the model first."
  before heap 44% os_mem 33%; after heap 44% os_mem 33%; found False
spike42-nolimit-v1 cjk HTTP 201 6.95 s result created
  before heap 49% os_mem 34%; after heap 84% os_mem 35%; found True chunks 169 vectors 169 max_chunk_chars 152 last_chunk_chars 40
spike42-nolimit-v1 emoji HTTP 429 0.04 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  before heap 86% os_mem 35%; after heap 86% os_mem 35%; found False
spike42-nolimit-v1 emoji HTTP 429 0.03 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  before heap 87% os_mem 35%; after heap 87% os_mem 35%; found False
spike42-200-v1 cjk HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  before heap 89% os_mem 35%; after heap 89% os_mem 35%; found False
spike42-200-v1 words HTTP 429 0.02 s ERROR circuit_breaking_exception "Memory Circuit Breaker is open, please check your resources!"
  before heap 90% os_mem 35%; after heap 90% os_mem 35%; found False

### clean-up
$ DELETE spike42 indices
HTTP 200 {"acknowledged": true}

$ DELETE _ingest/pipeline/spike42-ingest-nolimit
HTTP 200 {"acknowledged": true}

$ DELETE _ingest/pipeline/spike42-ingest-200
HTTP 200 {"acknowledged": true}

$ GET _cat/indices/spike*
HTTP 200 []

$ GET _ingest/pipeline/spike42-*
HTTP 404 {}

heap 25% os_mem 35%
(exit 0)
```

`$S/p42/out-13.txt`

```
$ docker run --rm --network none -v $S:/s -w /s nevis-search-api:dev python nfc.py
most escaped bytes per NFC character (input fully decomposed):
  (24, 4, 'U+1FAF', 'GREEK CAPITAL LETTER OMEGA WITH DASIA AND PERISPOMENI AND PROSGEGRAMMENI')
  (24, 4, 'U+1FAE', 'GREEK CAPITAL LETTER OMEGA WITH PSILI AND PERISPOMENI AND PROSGEGRAMMENI')
  (24, 4, 'U+1FAD', 'GREEK CAPITAL LETTER OMEGA WITH DASIA AND OXIA AND PROSGEGRAMMENI')
  (24, 4, 'U+1FAC', 'GREEK CAPITAL LETTER OMEGA WITH PSILI AND OXIA AND PROSGEGRAMMENI')
  (24, 4, 'U+1FAB', 'GREEK CAPITAL LETTER OMEGA WITH DASIA AND VARIA AND PROSGEGRAMMENI')
  (24, 4, 'U+1FAA', 'GREEK CAPITAL LETTER OMEGA WITH PSILI AND VARIA AND PROSGEGRAMMENI')
bytes per char, plain emoji: 12
input code points 12 accepted with max_length 3 after NFC: True
(exit 0)
```

## Phase 1: the tests, run red

Tests written before any file under `app/` or `.env.example` changed:

- `tests/unit/test_config.py`: `DEFAULTS` gains
  `document_content_max_chars`; the environment test sets the cap to 5000
  and its `REQUEST_BODY_MAX_BYTES` goes from 1024 to 100000 (1024 can no
  longer hold the 200-character title, 2,425 bytes at worst); new tests
  for an invalid cap, the body check (21643 accepted, 21644 refused; 1024
  with the default cap refused), the token check (24800 accepted, 24801
  refused) and `documents_token_limit()`.
- `tests/unit/test_document_schemas.py` (new, 35 tests).
- `tests/unit/test_documents_repository.py` (new, 15 tests).
- `tests/integration/test_documents_repository.py` (new, 6 tests; run in
  Phase 2).
- `tests/component/test_body_limit.py`: not in the plan. Its fixture set
  `REQUEST_BODY_MAX_BYTES=1024`, which the new check refuses with any cap,
  so its `LIMIT` becomes 4096 with `DOCUMENT_CONTENT_MAX_CHARS=100`
  (largest body 3,625 bytes). The tests are otherwise unchanged and derive
  every size from `LIMIT`.

`$S/out42/07-red-test-unit.txt` (*trimmed*: the three tracebacks are left
out; all three are the `ImportError`s shown in file 08)

```
$ make test-unit
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 918 items / 3 errors / 158 deselected / 760 selected

==================================== ERRORS ====================================
...
=========================== short test summary info ============================
ERROR tests/integration/test_documents_repository.py
ERROR tests/unit/test_document_schemas.py
ERROR tests/unit/test_documents_repository.py
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 158 deselected, 3 errors in 9.25s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

The rest, with collection errors allowed:
`$S/out42/08-red-unit-continue.txt` (*trimmed*: the progress lines, the
tracebacks and the failure details are left out; the summary is whole)

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors -q -p no:randomly
...
E   ModuleNotFoundError: No module named 'app.repositories'
...
E   ImportError: cannot import name 'documents' from 'app.schemas' (/app/app/schemas/__init__.py)
...
E   ModuleNotFoundError: No module named 'app.repositories'
...
=========================== short test summary info ============================
ERROR tests/integration/test_documents_repository.py
ERROR tests/unit/test_document_schemas.py
ERROR tests/unit/test_documents_repository.py
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_values_come_from_the_environment - Att...
FAILED tests/unit/test_config.py::test_rejects_a_content_cap_that_is_not_a_positive_integer[0]
FAILED tests/unit/test_config.py::test_rejects_a_content_cap_that_is_not_a_positive_integer[-1]
FAILED tests/unit/test_config.py::test_rejects_a_content_cap_that_is_not_a_positive_integer[1.5]
FAILED tests/unit/test_config.py::test_rejects_a_content_cap_that_is_not_a_positive_integer[abc]
FAILED tests/unit/test_config.py::test_rejects_a_content_cap_that_is_not_a_positive_integer[]
FAILED tests/unit/test_config.py::test_the_content_cap_must_fit_the_body_limit
FAILED tests/unit/test_config.py::test_a_small_body_limit_refuses_the_default_cap
FAILED tests/unit/test_config.py::test_the_content_cap_must_fit_the_token_limit
FAILED tests/unit/test_config.py::test_the_token_limit_is_read_from_the_documents_mapping
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
12 failed, 748 passed, 158 deselected, 3 errors in 25.13s

(exit 1)
```

Only the new and changed tests fail: the three new files can't be
imported, and the 12 failures are the 10 new config tests and the two
changed ones (`DEFAULTS` and the environment test). `test_config.py`
reaches `documents_token_limit` through `config.documents_token_limit()`,
so the missing function fails one test rather than the module's
collection.

`make test-component` collects every test module, so it stops on the same
three import errors (`$S/out42/09-red-test-component.txt`, *trimmed*: the
header and the tracebacks are left out):

```
$ make test-component
...
=========================== short test summary info ============================
ERROR tests/integration/test_documents_repository.py
ERROR tests/unit/test_document_schemas.py
ERROR tests/unit/test_documents_repository.py
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 805 deselected, 3 errors in 8.69s =======================

make: *** [Makefile:71: test-component] Error 2
(exit 2)
```

With collection errors allowed, every component test passes, including the
changed `test_body_limit.py` (`tests/fakes.py` was not yet changed):
`$S/out42/13-red-component-continue.txt` (*trimmed*: the tracebacks are
left out)

```
$ docker compose run --rm -T tools pytest -m component --continue-on-collection-errors -q
...
=========================== short test summary info ============================
ERROR tests/integration/test_documents_repository.py
ERROR tests/unit/test_document_schemas.py
ERROR tests/unit/test_documents_repository.py
113 passed, 805 deselected, 3 errors in 12.16s

(exit 1)
```

`$S/out42/10-red-lint.txt` (*trimmed*: each finding's code frame and fix
are left out). Only red-state import findings: ruff can't find
`app.repositories` or `app.schemas.documents`, so it sorts them as
third-party.

```
$ make lint
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
  --> tests/integration/test_documents_repository.py:1:1
...
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_document_schemas.py:1:1
...
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_documents_repository.py:1:1
...
Found 3 errors.
[*] 3 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

The first typecheck (`$S/out42/11-red-typecheck.txt`) also found five
errors in the new schema test itself (a `dict[str, str]` passed where
`dict[str, object]` was declared). The helper now takes a `Mapping`; the
rerun shows only the red-state errors:

`$S/out42/12-red-typecheck-after-fix.txt`

```
$ make typecheck
docker compose run --rm tools mypy
tests/unit/test_documents_repository.py:16: error: Cannot find implementation or library stub for module named "app.repositories.documents"  [import-not-found]
tests/unit/test_documents_repository.py:17: error: Cannot find implementation or library stub for module named "app.schemas.documents"  [import-not-found]
tests/unit/test_documents_repository.py:19: error: Module "tests.fakes" has no attribute "FakeDocuments"  [attr-defined]
tests/unit/test_config.py:89: error: "Settings" has no attribute "document_content_max_chars"  [attr-defined]
tests/unit/test_config.py:179: error: "Settings" has no attribute "document_content_max_chars"  [attr-defined]
tests/unit/test_config.py:191: error: "Settings" has no attribute "document_content_max_chars"  [attr-defined]
tests/unit/test_config.py:200: error: Module has no attribute "documents_token_limit"  [attr-defined]
tests/integration/test_documents_repository.py:8: error: Cannot find implementation or library stub for module named "app.repositories.documents"  [import-not-found]
tests/integration/test_documents_repository.py:8: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/integration/test_documents_repository.py:9: error: Cannot find implementation or library stub for module named "app.schemas.documents"  [import-not-found]
tests/unit/test_document_schemas.py:9: error: Cannot find implementation or library stub for module named "app.schemas.documents"  [import-not-found]
tests/unit/test_document_schemas.py:9: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 10 errors in 4 files (checked 92 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

End of the phase: nothing under `app/` or `.env.example` changed.

`$S/out42/14-git-status-phase1.txt`

```
$ git -C F:/Nevis-lanes/laneB status --porcelain app/ .env.example
(exit 0)
$ git -C F:/Nevis-lanes/laneB status --porcelain
 M tests/component/test_body_limit.py
 M tests/unit/test_config.py
?? tests/integration/test_documents_repository.py
?? tests/unit/test_document_schemas.py
?? tests/unit/test_documents_repository.py
(exit 0)
```

## Phase 2: the code

**The mapping test, red first.** `tests/unit/test_indices.py`'s
`test_the_documents_mapping_follows_the_design` pins the whole `documents`
mapping, so it needs the new setting too; the plan missed it. It was
found after the mapping file was edited, so the edit was undone, the test
changed and run red, and the edit made again:

`$S/out42/15-red-mapping-test.txt` (*trimmed*: the expected-dictionary
listing is left out)

```
$ docker compose run --rm -T tools pytest -q tests/unit/test_indices.py::test_the_documents_mapping_follows_the_design
F                                                                        [100%]
=================================== FAILURES ===================================
________________ test_the_documents_mapping_follows_the_design _________________
...
E       AssertionError: assert {'settings': ...lish'}, ...}}} == {'settings': ...lish'}, ...}}}
E         
E         Omitting 1 identical items, use -vv to show
E         Differing items:
E         {'settings': {'index': {'number_of_shards': 1, 'number_of_replicas': 0, 'knn': True, 'default_pipeline': 'documents-ingest', ...}}} != {'settings': {'index': {'number_of_shards': 1, 'number_of_replicas': 0, 'knn': True, 'default_pipeline': 'documents-ingest', ...}}}
E         Use -v to get more diff

tests/unit/test_indices.py:20: AssertionError
=========================== short test summary info ============================
FAILED tests/unit/test_indices.py::test_the_documents_mapping_follows_the_design
1 failed in 1.35s

(exit 1)
```

**Green.** After `app/schemas/text.py`, `app/schemas/documents.py`,
`app/config.py`, `.env.example`, the mapping, `app/repositories/` and
`FakeDocuments`:

`$S/out42/16-make-check-first.txt` (*trimmed*: the pytest header and the
per-file progress lines are left out)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
96 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 96 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL    1168      0    224      0   100%

39 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 923 passed, 51 deselected in 45.04s ======================
(exit 0)
```

The 0038 client schema tests (`tests/unit/test_client_schemas.py`) are
unchanged and pass, with `clients.py` now importing the moved helpers.

**Counts.** `$S/out42/17-count-unit-after.txt`,
`18-count-component-after.txt`, `19-count-integration-after.txt`
(*trimmed* as before: the per-test lines are left out)

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q
...
810/974 tests collected (164 deselected) in 6.53s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q
...
113/974 tests collected (861 deselected) in 5.48s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q
...
51/974 tests collected (923 deselected) in 6.14s
(exit 0)
```

How they add up: unit 751 + 59 = 810 (`test_document_schemas.py` 35,
`test_documents_repository.py` 15, `test_config.py` 9: 5 invalid caps, the
body check, the small body limit, the token check and the mapping's
limit); component 113, unchanged; integration 45 + 6 = 51. The new tests,
listed (`$S/out42/20-count-new-and-changed.txt`, *trimmed*: the 65 test
ids are left out; the full list is in the file):

```
$ docker compose run --rm -T tools pytest --collect-only -q tests/unit/test_document_schemas.py tests/unit/test_documents_repository.py tests/integration/test_documents_repository.py tests/unit/test_config.py -k 'not test_config or content_cap or token_limit or small_body_limit'
...
65/194 tests collected (129 deselected) in 1.23s
(exit 0)
```

**`make test-integration` (STACK).** Run once, in one WSL call, after the
other lane released the stack. Recorded in full. All 6 new tests pass,
including the `term` search through the `documents` alias (with the
`documents-hybrid` default search pipeline), and both saves at the cap. No
`429`, so there was no rerun.

`$S/out42/27-make-test-integration.txt`

```
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 974 items / 923 deselected / 51 selected

tests/integration/test_client_mapping.py ...................             [ 37%]
tests/integration/test_documents_repository.py ......                    [ 49%]
tests/integration/test_embedding_model.py ..                             [ 52%]
tests/integration/test_health.py .                                       [ 54%]
tests/integration/test_indices.py ..........                             [ 74%]
tests/integration/test_pipelines.py ...                                  [ 80%]
tests/integration/test_radial_search.py .                                [ 82%]
tests/integration/test_stack.py ..                                       [ 86%]
tests/integration/test_startup_check.py ..                               [ 90%]
tests/integration/test_summarizer.py ..                                  [ 94%]
tests/integration/test_summary_model.py ...                              [100%]

================ 51 passed, 923 deselected in 110.52s (0:01:50) ================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```

## Phase 3: the documentation

`$S/out42/21-grep-token-limit-docs.txt`

```
$ grep -n "max_token_count" meta/research/2026-12-01-search-api-architecture.md README.md app/bootstrap/resources/mappings/documents.v1.json
meta/research/2026-12-01-search-api-architecture.md:366:- `index.analyze.max_token_count: 25000`: every accepted document can be
meta/research/2026-12-01-search-api-architecture.md:448:with the index's `index.analyze.max_token_count`, 10,000 by default. A
meta/research/2026-12-01-search-api-architecture.md:452:With `index.analyze.max_token_count: 20000` on a scratch copy of the index,
meta/research/2026-12-01-search-api-architecture.md:462:`index.analyze.max_token_count: 25000`, and the settings refuse at startup
meta/research/2026-12-01-search-api-architecture.md:1459:| `DOCUMENT_CONTENT_MAX_CHARS` | `20000` | Maximum `content` length. Fits `SUMMARY_NUM_CTX` for English; denser text can exceed it, and the summary call then fails with `502` (3.3, 0033). Checked at startup: the largest compact body (`12 × (200 + cap) + 25` bytes) must fit `REQUEST_BODY_MAX_BYTES`, and `200 + cap` must fit the `documents` mapping's `index.analyze.max_token_count` (25000) |
README.md:184:token limit (`index.analyze.max_token_count`, 25000).
README.md:397:   `curl -XPUT localhost:9200/documents-v1/_settings -H 'Content-Type: application/json' -d '{"index.analyze.max_token_count": 25000}'`.
app/bootstrap/resources/mappings/documents.v1.json:12:        "max_token_count": 25000
(exit 0)
```

25000 is in 2.2 (line 366), 2.4 (line 462), 6.7 (line 1459), the README
and the mapping. Lines 448 and 452 are 0032's finding, kept as history.

`$S/out42/22-grep-not-fixed-yet.txt`

```
$ grep -n "Not fixed yet" meta/research/2026-12-01-search-api-architecture.md
(exit 1)
```

`$S/out42/23-grep-setting-docs.txt`

```
$ grep -n "DOCUMENT_CONTENT_MAX_CHARS" README.md .env.example
README.md:179:`content` at most `DOCUMENT_CONTENT_MAX_CHARS` (20000), counted on the text
.env.example:18:DOCUMENT_CONTENT_MAX_CHARS=20000
(exit 0)
```

`$S/out42/24-grep-chunk-limit-docs.txt`

```
$ grep -n "max_chunk_limit" meta/research/2026-12-01-search-api-architecture.md
454:`max_chunk_limit` of 100). Notes in
468:- `text_chunking`'s `max_chunk_limit` (default 100, set inside
474:- `max_chunk_limit: -1` stores it in 169 chunks, but one such document
1906:  `max_chunk_limit` (default 100) folds everything past about 12,030
(exit 0)
```

Lines 468 and 474 are the new 2.4 paragraph; 1906 is the 8.7 bullet.

The README has no known-limitations list, so the fold and the memory
breaker are only in design 8.7.

`$S/out42/25-make-check-final.txt` (*trimmed*: the pytest header and the
per-file progress lines are left out)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
96 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 96 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL    1168      0    224      0   100%

39 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 923 passed, 51 deselected in 52.95s ======================
(exit 0)
```

`$S/out42/26-git-status-phase3.txt` (before this file and the plan's
ticks were written; both show as changed after)

```
$ git -C F:/Nevis-lanes/laneB status --porcelain
 M .env.example
 M README.md
 M app/bootstrap/resources/mappings/documents.v1.json
 M app/config.py
 M app/schemas/clients.py
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0031-step-3-write-flows.md
 M tests/component/test_body_limit.py
 M tests/fakes.py
 M tests/unit/test_config.py
 M tests/unit/test_indices.py
?? app/repositories/
?? app/schemas/documents.py
?? app/schemas/text.py
?? tests/integration/test_documents_repository.py
?? tests/unit/test_document_schemas.py
?? tests/unit/test_documents_repository.py
(exit 0)
```

Beyond the plan's list: `tests/component/test_body_limit.py` and
`tests/unit/test_indices.py`, both explained above.

## Review fixes

Review 1's blocker: the `Dependency error` handler logged an opensearch-py
`TransportError` cause through `str()`, which quotes OpenSearch's root-cause
reason. New component tests in `tests/component/test_domain_errors.py`
(`test_an_opensearch_cause_is_logged_without_its_reason_text`, three cases,
and `test_any_other_cause_is_logged_with_its_text`). Outputs in `$F`
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/f42`,
not under `$S`); each file ends with `exit: N`. File 01, a first red run, used an `info`
with no `root_cause`, which opensearch-py's `__str__` doesn't print, so
only one case leaked; the fixture now matches OpenSearch's error shape.

`$F/03-red.out` (*trimmed*: the header, progress lines and tracebacks
are left out)

```
$ make test-component
...
FAILED tests/component/test_domain_errors.py::test_an_opensearch_cause_is_logged_without_its_reason_text[text]
FAILED tests/component/test_domain_errors.py::test_an_opensearch_cause_is_logged_without_its_reason_text[long]
FAILED tests/component/test_domain_errors.py::test_an_opensearch_cause_is_logged_without_its_reason_text[object]
================ 3 failed, 113 passed, 861 deselected in 11.94s ================

make: *** [Makefile:71: test-component] Error 1
exit: 2
```

Each failure is `assert not [line for line in lines if "SECRET" in str(line)]`.

After the fix in `app/api/errors.py` (file 04 passed at 99.86%, with the
non-OpenSearch branch uncovered; the `OSError` test was added for it):

`$F/05-check.out` (*trimmed*: the pytest header and the per-file
progress lines are left out)

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
96 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 96 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL    1174      0    226      0   100%

39 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 927 passed, 51 deselected in 52.52s ======================
exit: 0
```
