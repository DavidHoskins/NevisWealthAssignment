---
date: "2026-12-08"
type: note
ticket: "0045"
---

# 0045: Embedding Model Probe (fix (b) for the brief's "address proof" example)

A throw-away probe. Can a stronger embedding model, served by Ollama, let
"address proof" reach the electricity bill while "NevisWealth",
"cryptocurrency mining rig" and "holiday in Portugal" reach no document?
The set-up is 0022's: the same five documents, chunked as 0022's ingest
pipeline does (150 tokens, 20% overlap: the garden notes in 3 chunks, the
rest in 1), the same ten queries, and the same judged and held-out labels
(`meta/notes/2026-12-06-0022-brief-address-proof-example.md`, "Bodies and
filters"). The three extra queries in the brief are already among the ten.
Cosines are taken directly from Ollama's `/api/embed`, using the max over
chunks. They depend only on the model, not on where it is hosted.

## Summary

| Model (Ollama tag) | Dim | Size (Ollama blob) | Memory with model loaded (Ollama container Δ; `/api/ps` size) | Warm query (median of 10) | "address proof" → bill (rank) | Best competing irrelevant cosine | Threshold that separates? | Held-out wrong |
|---|---|---|---|---|---|---|---|---|
| `all-minilm` (calibration: the current MiniLM) | 384 | 46 MB | +107 MiB (49 MB) | 5.7 ms | 0.1050 (2nd, after the passport) | 0.2265 NevisWealth → bill | no, gap −0.1215 | 7 of 34 at 0022's midpoint; best possible 6 of 44 overall |
| `nomic-embed-text` v1.5, `search_query: `/`search_document: ` | 768 | 274 MB | +551 MiB (389 MB) | 14.7 ms | 0.4344 (4th) | 0.5107 crypto rig → portfolio | no, gap −0.0763 | 12 of 34 at the midpoint |
| `mxbai-embed-large`, retrieval instruction on queries | 1024 | 670 MB | +1,303 MiB (690 MB) | 36.1 ms | 0.4509 (2nd, after the passport) | 0.5401 NevisWealth → portfolio | no, gap −0.0892 | 6 of 34 at the midpoint |
| **`bge-m3`** (no prefixes) | 1024 | 1,158 MB | +2,348 MiB (1,244 MB) | 29.9 ms | 0.3863 (2nd, after the passport at 0.4375) | 0.3638 holiday in Portugal → passport | **yes, 0.3638 < T ≤ 0.3863 (midpoint 0.375, half-gap 0.011, under 0022's 0.05 margin)** | 6 of 34 at 0.375 (judged 0 of 10) |
| `snowflake-arctic-embed2`, `query: ` on queries | 1024 | 1,160 MB | +1,853 MiB (1,244 MB) | 33.6 ms | 0.1475 (2nd, after the passport) | 0.2234 NevisWealth → portfolio | no, gap −0.0759 | 8 of 34 at the midpoint (judged gap +0.0157, judged 0 of 10) |

How to read it:

- **"Best competing irrelevant"** is the highest cosine any of NevisWealth,
  cryptocurrency mining rig or holiday in Portugal gives any document.
  A threshold separates the pairs when the bill's "address proof" cosine is
  above it.
- **Memory** is the ollama container's `memory.current − inactive_file`
  (0033's cgroup method) after the embeddings, minus the same figure just
  before. The "before" figure creeps up from model to model (323 → 2,493 MiB)
  because the model files read earlier stay as active page cache. That part
  is reclaimable: after cleanup it is 355 MiB.
- **Calibration:** Ollama's `all-minilm` reproduces 0022's OpenSearch MiniLM
  to within about 0.01: bill 0.1050 against 0.0928, NevisWealth → bill
  0.2265 against 0.2259, and the same verdict. The differences come from
  the F16 GGUF and my chunk text, which ends at the last token as I chunked
  it, without the final full stop. So the harness is comparable with 0022.
- **Prefixes:** each prefixed model was also run without its prefixes, and
  every one got worse: nomic −0.0686, mxbai −0.1339 and arctic2 −0.1435.
  Gaps are of the same kind as in the table. The documented prefixes were
  used for the table.
- **0022's evaluation** (`judge.py`, its midpoint of the judged pairs and
  the 0.05 margin) puts every model "BELOW MARGIN". bge-m3 and arctic2 are
  the only ones with a positive judged gap: +0.028 (margins 0.014) and
  +0.0157 (0.0078).

**Verdict: no model is a robust fix.** Only bge-m3 has a threshold at all,
in a window 0.0225 wide. That is under half the margin 0022 asked for, and
on five documents and ten queries it is within noise. Even inside that
window the brief's example is not met cleanly:

- "address proof" also returns the passport (0.4375), ranked above the bill.
- "proof of address" returns the passport (0.4775) as well.
- "proof of residence" misses both bills (0.3472 and 0.3302) while
  returning the passport (0.547).
- "electricity bill" and "utility bill" also return the council tax bill
  (0.556 and 0.544). Those pairs are unlabelled.

The other three models fail outright. nomic ranks the bill 4th for "address
proof". mxbai and arctic2 put "NevisWealth" closer to the portfolio review
(0.54 and 0.22) than "address proof" is to the bill.

The pattern 0022 found holds for stronger models too. "Address proof →
utility bill" is knowledge about what a document is used for, and a
bi-encoder places the passport (a proof of identity) nearer to it than the
bill. More capacity raises the absolute cosines, and bge-m3 compresses
them into a 0.23–0.67 band, but it doesn't open a gap.

## Recommendation

Don't adopt a new embedding model for this. bge-m3 is the only candidate
that technically separates the brief's pairs, but its margin (0.011) is a
fifth of 0022's rule. It also returns the passport for "address proof" and
gets 6 of 34 held-out pairs wrong (MiniLM: 5 at 0.35). Its total over all
44 labelled pairs is 6, the same as MiniLM's best possible threshold. For that it
costs about 2.3 GiB more memory, 1,024-dimension vectors (2.7× MiniLM's)
and a full reindex. If fix (a), uses expansion, gets the bill above the
irrelevant queries by a real margin, prefer it. If both are wanted, bge-m3
through Ollama is the cheaper of the two ways to host it (see below), and
its threshold should come from the evaluation set (7.4), not this probe.

## Adoption effort: bge-m3 as an Ollama remote model, or as ONNX in OpenSearch

Evidence is in sections 3 and 4 below. OpenSearch is 3.10.1, with
`opensearch-ml`, `opensearch-neural-search` and `opensearch-flow-framework`
3.10.1.0.

**Remote model through Ollama (moderate effort, low risk):**

- **Network.** OpenSearch and Ollama are on separate Docker networks today
  (`nevis_search` and `nevis_llm`). From the OpenSearch container,
  `http://ollama:11434` gives no answer. `docker-compose.yml` would have to
  attach OpenSearch (or Ollama) to the other network. That loosens the
  current split.
- **Settings.** The default `trusted_connector_endpoints_regex` holds only
  https cloud endpoints, so a pattern for `^http://ollama:11434/.*$` must be
  added. The setting replaces the whole list, so the existing patterns must
  be kept. `plugins.ml_commons.connector.private_ip_enabled` is `false` by
  default and must be `true`, because OpenSearch's docs name exactly "a model
  served by Ollama on the same host or on an internal server" for it.
  `remote_inference.enabled` is already `true` and `model_auto_deploy` is on.
- **Connector and model.** The connector is an http POST to `/api/embed`
  with `{"model": "bge-m3", "input": ...}`. Ollama returns `embeddings`, so
  a custom Painless `post_process_function` is needed (the docs' example
  maps a `vectors` field the same way), and a pre-process function that
  passes the text array. Then register the model with
  `function_name: remote` and deploy it. Ollama's OpenAI-compatible
  `/v1/embeddings` could use ML Commons' built-in OpenAI
  pre-/post-processing functions, but I did not verify that here.
- **App.**
  - `app/bootstrap/steps/embedding_model.py` changes from "register the
    pretrained TORCH_SCRIPT model and check its content hash" to "ensure the
    connector and the remote model".
  - The app pulls bge-m3 into the Ollama volume, as it does qwen: 1.16 GB.
  - The mapping goes to `dimension: 1024`, with a new index version and a
    full reindex.
  - The threshold is re-tuned: MiniLM's 0.35 means nothing on bge-m3's
    scale.
  - bge-m3 needs no query prefix, so the `neural` query stays as it is.
  - Tests follow each of these changes.
- **Running cost.**
  - Memory is about +2.3 GiB in the ollama container, on top of qwen's
    1.5–3.5 GiB during ingest.
  - Embedding goes over HTTP for every chunk at ingest and for every query.
    That is 30 ms warm, against MiniLM's in-process 26 ms total search
    latency in 0022.
  - Ingest and summaries share one Ollama.
- **Size of the job.** Roughly one ticket: compose, bootstrap step,
  mapping v-next, and tests.

**ONNX uploaded to OpenSearch (high effort, real risk it doesn't work):**

- **Not pretrained.** bge-m3 is not in OpenSearch's pretrained list. That
  list holds sentence-transformers MiniLM, mpnet, distilroberta and similar
  models, the cross-encoders, and Amazon's neural-sparse and
  `opensearch-neural-embed-v1`. None of nomic, mxbai, bge or arctic is in
  it. So it would be a custom local model.
- **Settings.** `allow_registering_model_via_url` and
  `allow_registering_model_via_local_file` are both `false` by default.
- **Packaging.** A custom model is a zip with the ONNX model and a
  `tokenizer.json` ("For all the models, you must provide a tokenizer JSON
  file within the model zip file"). It also needs a SHA-256 hash and a
  `model_config` (`model_type`, `embedding_dimension`, `framework_type`).
  The zip must be served from a URL OpenSearch can reach, or uploaded in
  chunks.
- **Model file.** bge-m3's ONNX export on Hugging Face is a 725 KB
  `model.onnx` plus a 2.27 GB external-data file `model.onnx_data`. Whether
  ML Commons' DJL ONNX loader accepts external data inside the zip is
  unverified. A single-file fp32 export over 2 GB hits protobuf's 2 GB
  limit. An fp16 or int8 re-export would change the cosines this probe
  measured.
- **Pooling.** The docs page lists no `pooling_mode` option. bge-m3 uses CLS
  pooling with normalisation. Wrong pooling silently changes the vectors.
- **Memory.** The model would sit in OpenSearch's native memory, next to a
  2 GB heap: about +2.3 GiB plus ONNX runtime overhead, against
  `native_memory_threshold` 90.
- **Size of the job.** Likely a spike before the ticket. nomic's ONNX
  (547 MB single file, but custom `nomic_bert` architecture and prefixes)
  and mxbai's (1.34 GB single file) avoid the external-data problem, but
  they failed the probe.

## Notes on the run

- **`make up` exits non-zero (exit 2) in this checkout, and the api
  container exits (3).** In `out-06` its startup check reports "The ingest
  pipeline documents-ingest is at version 1, expected 2". The working tree
  holds the 0045 uses-expansion agent's uncommitted `documents-ingest.v2`,
  and the dev cluster still has v1. That is not caused by this probe, and I
  left the cluster's pipeline alone. The probe needs only Ollama and
  OpenSearch, so `pre.sh` was changed to go on when both are healthy. Both
  are healthy at the end (`make ps` below); the api is not running.
- **The first attempt (`out-04`)** stopped at `make up` before any Ollama or
  OpenSearch call. `out-05` and `out-06` diagnose it.
- **Memory pressure:** none. The models ran one at a time, each stopped
  (`ollama stop`) before the next. The ollama container peaked at 4.2 GiB
  (`docker stats`) with arctic2 loaded, most of it page cache.
- **Cleanup:**
  - All five pulled models were removed with `ollama rm`.
  - `/api/tags` is identical before and after: `qwen2.5:1.5b 65ec06548149`.
  - Nothing is loaded at the end.
  - The nevis-test stack was not touched.
- **Scratch directory:**
  `C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\embprobe\`
  (WSL: `/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe`).
  `docs.json`, `queries.txt` and `labels.json` are 0022's documents,
  queries and labels, and `judge.py` is 0022's, verbatim.

Every block below is an output file, pasted as written, with terminal
control codes from `ollama stop`/`ollama rm` stripped. Each WSL call was
`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script> > out-NN-<script>.txt`.

## 1. Preparation, without the stack

`out-00-p0.txt`:

```
$ python3 --version
Python 3.12.3

(exit 0)

$ python3 chunk.py docs.json chunks.json
0001 tokens 48 chunks 1 starts ['Electricity bill, March 2026\n\n']
0002 tokens 333 chunks 3 starts ['Garden maintenance notes\n\nTrim', 'tomato and pepper seedlings in', 'shape in late summer and clear']
0003 tokens 53 chunks 1 starts ['Council tax bill 2026/27\n\nLeed']
0004 tokens 46 chunks 1 starts ['Passport scan\n\nUnited Kingdom ']
0005 tokens 48 chunks 1 starts ['Portfolio review, first quarte']

(exit 0)

$ sed -n '200,249p' "$REPO/meta/notes/2026-12-06-0022-brief-address-proof-example.md" > m-base.tsv && wc -l m-base.tsv
50 m-base.tsv

(exit 0)

$ python3 judge.py m-base.tsv labels.json cos auto 0.05 | head -3
judged: lowest relevant 0.0928 highest irrelevant 0.2259 gap -0.1331
threshold 0.1593 margins -0.0665 -0.0665 BELOW MARGIN
judged	address proof	0001	1	0.0928	WRONG

(exit 0)

$ python3 decide.py m-base.tsv labels.json
address proof -> bill 0.0928 rank 2 of 5 order 0004:0.1882 0001:0.0928 0003:0.0442 0005:0.02 0002:-0.0028
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.2259 NevisWealth 0001
  max NevisWealth 0.2259 0001
  max cryptocurrency mining rig 0.2151 0005
  max holiday in Portugal 0.1274 0003
NO THRESHOLD SEPARATES: gap -0.1331
min-error threshold over all 44 labelled pairs: 0.2425 wrong 6 | judged 2 heldout 4

(exit 0)

$ curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 helpers.py pretrained
Traceback (most recent call last):
  File "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe/helpers.py", line 17, in <module>
    for name, v in sorted(d.items()):
                          ^^^^^^^
AttributeError: 'list' object has no attribute 'items'

(exit 1)

$ curl -s https://huggingface.co/api/models/nomic-ai/nomic-embed-text-v1.5/tree/main/onnx | python3 helpers.py hf
onnx/model.onnx 547310275
onnx/model_bnb4.onnx 158035801
onnx/model_fp16.onnx 273859028
onnx/model_int8.onnx 137296292
onnx/model_q4.onnx 165113221
onnx/model_q4f16.onnx 111076526
onnx/model_quantized.onnx 137296292
onnx/model_uint8.onnx 137296322

(exit 0)

$ curl -s https://huggingface.co/api/models/mixedbread-ai/mxbai-embed-large-v1/tree/main/onnx | python3 helpers.py hf
onnx/model.onnx 1336854282
onnx/model_fp16.onnx 668828772
onnx/model_quantized.onnx 336983163

(exit 0)

$ curl -s https://huggingface.co/api/models/BAAI/bge-m3/tree/main/onnx | python3 helpers.py hf
onnx/Constant_7_attr__value 65552
onnx/config.json 698
onnx/model.onnx 724923
onnx/model.onnx_data 2266820608
onnx/sentencepiece.bpe.model 5069051
onnx/special_tokens_map.json 964
onnx/tokenizer.json 17082821
onnx/tokenizer_config.json 1173

(exit 0)

$ curl -s https://huggingface.co/api/models/Snowflake/snowflake-arctic-embed-l-v2.0/tree/main/onnx | python3 helpers.py hf
onnx/model.onnx 702280
onnx/model.onnx_data 2266886160
onnx/model_O4.onnx 452256
onnx/model_bnb4.onnx 1229495907
onnx/model_fp16.onnx 1134153607
onnx/model_int8.onnx 569721975
onnx/model_q4.onnx 1248369099
onnx/model_q4f16.onnx 700064306
onnx/model_quantized.onnx 569721975
onnx/model_uint8.onnx 569721975

(exit 0)

```

`out-01-p0b.txt`:

```
$ curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | head -c 400; echo
[{
        "name": "huggingface/sentence-transformers/all-distilroberta-v1",
        "version": ["1.0.1", "1.0.2"],
        "format": ["torch_script", "onnx"],
        "description": "This is a sentence-transformers model: It maps sentences & paragraphs to a 768 dimensional dense vector space and can be used for tasks like clustering or semantic search."
    },
    {
        "name": "huggingface/s

(exit 0)

$ curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 helpers.py pretrained
huggingface/sentence-transformers/all-distilroberta-v1 {}
huggingface/sentence-transformers/all-MiniLM-L12-v2 {}
huggingface/sentence-transformers/all-MiniLM-L6-v2 {}
huggingface/sentence-transformers/all-mpnet-base-v2 {}
huggingface/sentence-transformers/msmarco-distilbert-base-tas-b {}
huggingface/sentence-transformers/msmarco-distilbert-base-tas-b {}
huggingface/sentence-transformers/multi-qa-MiniLM-L6-cos-v1 {}
huggingface/sentence-transformers/multi-qa-mpnet-base-dot-v1 {}
huggingface/sentence-transformers/paraphrase-MiniLM-L3-v2 {}
huggingface/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 {}
huggingface/sentence-transformers/distiluse-base-multilingual-cased-v1 {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v1 {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-v1 {}
amazon/neural-sparse/opensearch-neural-sparse-tokenizer-v1 {}
huggingface/sentence-transformers/paraphrase-mpnet-base-v2 {}
huggingface/cross-encoders/ms-marco-MiniLM-L-6-v2 {}
huggingface/cross-encoders/ms-marco-MiniLM-L-12-v2 {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v2-distill {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v2-mini {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-v2-distill {}
amazon/sentence-highlighting/opensearch-semantic-highlighter-v1 {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v3-distill {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-multilingual-v1 {}
amazon/neural-sparse/opensearch-neural-sparse-tokenizer-multilingual-v1 {}
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v3-gte {}
amazon/neural-embed/opensearch-neural-embed-v1 {}

(exit 0)

```

`out-02-p0c.txt`:

```
$ curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 helpers.py pretrained
huggingface/sentence-transformers/all-distilroberta-v1 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/all-MiniLM-L12-v2 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/all-MiniLM-L6-v2 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/all-mpnet-base-v2 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/msmarco-distilbert-base-tas-b ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/msmarco-distilbert-base-tas-b ['1.0.3'] ['torch_script', 'onnx']
huggingface/sentence-transformers/multi-qa-MiniLM-L6-cos-v1 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/multi-qa-mpnet-base-dot-v1 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/paraphrase-MiniLM-L3-v2 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 ['1.0.1', '1.0.2'] ['torch_script', 'onnx']
huggingface/sentence-transformers/distiluse-base-multilingual-cased-v1 ['1.0.1', '1.0.2'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v1 ['1.0.1'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-v1 ['1.0.1'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-tokenizer-v1 ['1.0.1'] ['torch_script']
huggingface/sentence-transformers/paraphrase-mpnet-base-v2 ['1.0.0', '1.0.1'] ['torch_script', 'onnx']
huggingface/cross-encoders/ms-marco-MiniLM-L-6-v2 ['1.0.2'] ['torch_script', 'onnx']
huggingface/cross-encoders/ms-marco-MiniLM-L-12-v2 ['1.0.2'] ['torch_script', 'onnx']
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v2-distill ['1.0.0'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v2-mini ['1.0.0'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-v2-distill ['1.0.0'] ['torch_script']
amazon/sentence-highlighting/opensearch-semantic-highlighter-v1 ['1.0.0'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v3-distill ['1.0.0'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-multilingual-v1 ['1.0.0'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-tokenizer-multilingual-v1 ['1.0.0'] ['torch_script']
amazon/neural-sparse/opensearch-neural-sparse-encoding-doc-v3-gte ['1.0.0'] ['torch_script']
amazon/neural-embed/opensearch-neural-embed-v1 ['1.0.0'] ['torch_script', 'onnx']

(exit 0)

```

`out-03-p0d.txt`:

```
$ python3 -m py_compile embed.py decide.py helpers.py chunk.py judge.py && echo compiled
compiled

(exit 0)

$ bash -n pre.sh && bash -n p1.sh && echo syntax-ok
syntax-ok

(exit 0)

$ python3 -c "import json; c=json.load(open(\"chunks.json\")); [print(d[\"id\"], i, len(x.split()), repr(x[:40]), repr(x[-40:])) for d in c for i, x in enumerate(d[\"chunks\"])]"
0001 0 48 'Electricity bill, March 2026\n\nNorthgrid ' 'llected by direct debit on 15 April 2026'
0002 0 150 'Garden maintenance notes\n\nTrim the beech' 'late summer and clear the clippings from'
0002 1 150 'tomato and pepper seedlings indoors in e' ' off before planting out. Trim the beech'
0002 2 93 'shape in late summer and clear the clipp' ' and harden them off before planting out'
0003 0 53 'Council tax bill 2026/27\n\nLeeds City Cou' ' 2026. No single person discount applied'
0004 0 46 'Passport scan\n\nUnited Kingdom of Great B' 'ry: 3 June 2031. Issuing authority: HMPO'
0005 0 48 'Portfolio review, first quarter 2026\n\nHo' 'd add to gilts. Next review in July 2026'

(exit 0)

```


## 2. First attempt and diagnosis

`out-04-p1.txt`:

```
make up failed
```

`out-05-p2.txt`:

```
$ make up 2>&1 | tail -40

#13 [build 1/1] RUN uv sync --locked --no-dev
#13 CACHED

#14 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#14 CACHED

#15 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:74d825d03d3f66fca13a065df1bb216caaa329a376d44ab982c3ac7c76e693bb done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Recreate
 Container nevis-api-1  Recreated
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
container nevis-api-1 exited (3)
make: *** [Makefile:39: up] Error 1

(exit 0)

$ docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED        STATUS                    PORTS
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       22 hours ago   Up 56 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   22 hours ago   Up 56 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

```

`out-06-p3.txt`:

```
$ docker logs --tail 25 nevis-api-1
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Started server process [1]", "timestamp": "2026-12-08T15:23:12.247533+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Waiting for application startup.", "timestamp": "2026-12-08T15:23:12.247823+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Waiting up to 120.0 s for OpenSearch to report yellow or green", "timestamp": "2026-12-08T15:23:12.269197+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "OpenSearch cluster is green", "timestamp": "2026-12-08T15:23:12.277408+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Cluster setting plugins.ml_commons.only_run_on_ml_node is already false", "timestamp": "2026-12-08T15:23:12.280552+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*", "timestamp": "2026-12-08T15:23:12.282910+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model s1MdTKIBsNrceW0Dntz3 is deployed", "timestamp": "2026-12-08T15:23:12.301362+00:00"}
{"request_id": null, "level": "ERROR", "logger": "uvicorn.error", "event": "Traceback (most recent call last):\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/routing.py\", line 661, in lifespan\n    async with self.lifespan_context(app) as maybe_state:\n               ^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"/usr/local/lib/python3.12/contextlib.py\", line 210, in __aenter__\n    return await anext(self.gen)\n           ^^^^^^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 257, in merged_lifespan\n    async with original_context(app) as maybe_original_state:\n               ^^^^^^^^^^^^^^^^^^^^^\n  File \"/usr/local/lib/python3.12/contextlib.py\", line 210, in __aenter__\n    return await anext(self.gen)\n           ^^^^^^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 257, in merged_lifespan\n    async with original_context(app) as maybe_original_state:\n               ^^^^^^^^^^^^^^^^^^^^^\n  File \"/usr/local/lib/python3.12/contextlib.py\", line 210, in __aenter__\n    return await anext(self.gen)\n           ^^^^^^^^^^^^^^^^^^^^^\n  File \"/app/app/main.py\", line 56, in lifespan\n    await run_startup_check(context, steps)\n  File \"/app/app/bootstrap/runner.py\", line 94, in run_startup_check\n    await step(context)\n  File \"/app/app/bootstrap/steps/pipelines.py\", line 51, in ensure_ingest_pipeline\n    await ensure_pipeline(context, INGEST_PIPELINE, ingest.get_pipeline, ingest.put_pipeline)\n  File \"/app/app/bootstrap/steps/pipelines.py\", line 34, in ensure_pipeline\n    raise StartupCheckError(\napp.bootstrap.runner.StartupCheckError: The ingest pipeline documents-ingest is at version 1, expected 2. Delete it with DELETE _ingest/pipeline/documents-ingest and restart to create version 2.\n", "timestamp": "2026-12-08T15:23:12.328590+00:00"}
{"request_id": null, "level": "ERROR", "logger": "uvicorn.error", "event": "Application startup failed. Exiting.", "timestamp": "2026-12-08T15:23:12.330059+00:00"}

(exit 0)

$ git status --short app
 M app/bootstrap/indices.py
 M app/bootstrap/pipelines.py
 D app/bootstrap/resources/mappings/documents.v1.json
 D app/bootstrap/resources/pipelines/documents-ingest.v1.json
 M app/repositories/documents.py
 M app/services/documents.py
 M app/summarizer/ollama.py
 M app/summarizer/protocol.py
?? app/bootstrap/resources/mappings/documents.v2.json
?? app/bootstrap/resources/pipelines/documents-ingest.v2.json

(exit 0)

```


## 3. The probe (p1.sh), all models, OpenSearch checks and cleanup

`out-07-p1.txt`:

```
make up exit 2
nevis-ollama-1 healthy
nevis-opensearch-1 healthy
$ curl -s $OL/api/version; echo
{"version":"0.40.19"}

(exit 0)

$ tags | tee tags-before.txt
qwen2.5:1.5b 65ec06548149 986061892

(exit 0)

$ memnow
ollama 323.3 MiB; loaded: none

(exit 0)

$ docker exec nevis-ollama-1 df -h /root/.ollama
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G   18G  939G   2% /root/.ollama

(exit 0)

$ docker stats --no-stream --format "{{.Name}} {{.MemUsage}}"
nevis-tools-run-3f050541c61d 83.51MiB / 15.46GiB
nevis-ollama-1 323.4MiB / 15.46GiB
nevis-opensearch-1 2.993GiB / 15.46GiB

(exit 0)

$ pull all-minilm minilm
HTTP 200 6.519785 s
{"status":"success"}

(exit 0)

===== all-minilm =====
$ show all-minilm
details {"parent_model": "", "format": "gguf", "family": "bert", "families": ["bert"], "parameter_size": "23M", "quantization_level": "F16"} | bert.context_length=512 bert.embedding_length=384 bert.pooling_type=1 general.architecture=bert general.parameter_count=22565376

(exit 0)

$ tags | grep '^all-minilm'
all-minilm:latest 1b226e2802db 45960996

(exit 0)

$ memnow
ollama 327.6 MiB; loaded: none

(exit 0)

$ python3 embed.py all-minilm '' '' m-minilm.tsv
documents: chunks 7 dimension [384] prompt_eval_count 791 wall 0.401 s load_duration 0.271 s total_duration 0.366 s
queries: 10 dimension [384] wall 0.039 s
first query input 'address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [5.4, 5.5, 5.7, 5.7, 5.7, 5.7, 5.8, 5.8, 6.1, 6.1] median 5.7 | total_duration ms median 4.6

(exit 0)

$ memnow; docker stats --no-stream --format "{{.Name}} {{.MemUsage}}" nevis-ollama-1
ollama 434.2 MiB; loaded: all-minilm:latest size=49387928 vram=0 ctx=256
nevis-ollama-1 432.5MiB / 15.46GiB

(exit 0)

$ stopm all-minilm
ollama 372.2 MiB; loaded: none

(exit 0)

$ cat m-minilm.tsv
address proof	0004	Passport scan	0.595672	0.1913
address proof	0001	Electricity bill, March 2026	0.55248	0.105
address proof	0003	Council tax bill 2026/27	0.522948	0.0459
address proof	0005	Portfolio review, first quarter 2026	0.512805	0.0256
address proof	0002	Garden maintenance notes	0.49693	-0.0061
NevisWealth	0001	Electricity bill, March 2026	0.613249	0.2265
NevisWealth	0004	Passport scan	0.548525	0.0971
NevisWealth	0005	Portfolio review, first quarter 2026	0.530446	0.0609
NevisWealth	0003	Council tax bill 2026/27	0.528463	0.0569
NevisWealth	0002	Garden maintenance notes	0.484067	-0.0319
utility bill	0001	Electricity bill, March 2026	0.789902	0.5798
utility bill	0003	Council tax bill 2026/27	0.665363	0.3307
utility bill	0005	Portfolio review, first quarter 2026	0.546468	0.0929
utility bill	0002	Garden maintenance notes	0.508892	0.0178
utility bill	0004	Passport scan	0.499166	-0.0017
electricity bill	0001	Electricity bill, March 2026	0.813577	0.6272
electricity bill	0003	Council tax bill 2026/27	0.623311	0.2466
electricity bill	0005	Portfolio review, first quarter 2026	0.534052	0.0681
electricity bill	0004	Passport scan	0.510946	0.0219
electricity bill	0002	Garden maintenance notes	0.500623	0.0012
proof of address	0004	Passport scan	0.613627	0.2273
proof of address	0001	Electricity bill, March 2026	0.566439	0.1329
proof of address	0003	Council tax bill 2026/27	0.530226	0.0605
proof of address	0005	Portfolio review, first quarter 2026	0.511997	0.024
proof of address	0002	Garden maintenance notes	0.502565	0.0051
proof of residence	0004	Passport scan	0.578419	0.1568
proof of residence	0003	Council tax bill 2026/27	0.564458	0.1289
proof of residence	0001	Electricity bill, March 2026	0.544613	0.0892
proof of residence	0002	Garden maintenance notes	0.524637	0.0493
proof of residence	0005	Portfolio review, first quarter 2026	0.505646	0.0113
identity document	0004	Passport scan	0.671862	0.3437
identity document	0001	Electricity bill, March 2026	0.548178	0.0964
identity document	0003	Council tax bill 2026/27	0.534148	0.0683
identity document	0005	Portfolio review, first quarter 2026	0.504087	0.0082
identity document	0002	Garden maintenance notes	0.487567	-0.0249
investment performance	0005	Portfolio review, first quarter 2026	0.727998	0.456
investment performance	0002	Garden maintenance notes	0.547199	0.0944
investment performance	0003	Council tax bill 2026/27	0.529906	0.0598
investment performance	0001	Electricity bill, March 2026	0.516379	0.0328
investment performance	0004	Passport scan	0.47686	-0.0463
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.610802	0.2216
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.564904	0.1298
cryptocurrency mining rig	0004	Passport scan	0.52148	0.043
cryptocurrency mining rig	0002	Garden maintenance notes	0.498889	-0.0022
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.490032	-0.0199
holiday in Portugal	0003	Council tax bill 2026/27	0.562425	0.1248
holiday in Portugal	0004	Passport scan	0.556499	0.113
holiday in Portugal	0001	Electricity bill, March 2026	0.541976	0.084
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.489414	-0.0212
holiday in Portugal	0002	Garden maintenance notes	0.478845	-0.0423

(exit 0)

$ python3 judge.py m-minilm.tsv labels.json cos auto 0.05
judged: lowest relevant 0.105 highest irrelevant 0.2265 gap -0.1215
threshold 0.1658 margins -0.0608 -0.0607 BELOW MARGIN
judged	address proof	0001	1	0.105	WRONG
judged	address proof	0002	0	-0.0061	ok
judged	NevisWealth	0001	0	0.2265	WRONG
judged	NevisWealth	0002	0	-0.0319	ok
judged	utility bill	0001	1	0.5798	ok
judged	utility bill	0002	0	0.0178	ok
judged	electricity bill	0001	1	0.6272	ok
judged	electricity bill	0002	0	0.0012	ok
judged	proof of address	0001	1	0.1329	WRONG
judged	proof of address	0002	0	0.0051	ok
judged wrong 3 of 10
heldout	address proof	0003	1	0.0459	WRONG
heldout	address proof	0004	0	0.1913	WRONG
heldout	address proof	0005	0	0.0256	ok
heldout	NevisWealth	0003	0	0.0569	ok
heldout	NevisWealth	0004	0	0.0971	ok
heldout	NevisWealth	0005	0	0.0609	ok
heldout	proof of address	0003	1	0.0605	WRONG
heldout	proof of address	0004	0	0.2273	WRONG
heldout	proof of address	0005	0	0.024	ok
heldout	proof of residence	0001	1	0.0892	WRONG
heldout	proof of residence	0002	0	0.0493	ok
heldout	proof of residence	0003	1	0.1289	WRONG
heldout	proof of residence	0004	0	0.1568	ok
heldout	proof of residence	0005	0	0.0113	ok
heldout	identity document	0001	0	0.0964	ok
heldout	identity document	0002	0	-0.0249	ok
heldout	identity document	0003	0	0.0683	ok
heldout	identity document	0004	1	0.3437	ok
heldout	identity document	0005	0	0.0082	ok
heldout	investment performance	0001	0	0.0328	ok
heldout	investment performance	0002	0	0.0944	ok
heldout	investment performance	0003	0	0.0598	ok
heldout	investment performance	0004	0	-0.0463	ok
heldout	investment performance	0005	1	0.456	ok
heldout	cryptocurrency mining rig	0001	0	0.1298	ok
heldout	cryptocurrency mining rig	0002	0	-0.0022	ok
heldout	cryptocurrency mining rig	0003	0	-0.0199	ok
heldout	cryptocurrency mining rig	0004	0	0.043	ok
heldout	cryptocurrency mining rig	0005	0	0.2216	WRONG
heldout	holiday in Portugal	0001	0	0.084	ok
heldout	holiday in Portugal	0002	0	-0.0423	ok
heldout	holiday in Portugal	0003	0	0.1248	ok
heldout	holiday in Portugal	0004	0	0.113	ok
heldout	holiday in Portugal	0005	0	-0.0212	ok
heldout wrong 7 of 34

(exit 0)

$ python3 decide.py m-minilm.tsv labels.json
address proof -> bill 0.105 rank 2 of 5 order 0004:0.1913 0001:0.105 0003:0.0459 0005:0.0256 0002:-0.0061
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.2265 NevisWealth 0001
  max NevisWealth 0.2265 0001
  max cryptocurrency mining rig 0.2216 0005
  max holiday in Portugal 0.1248 0003
NO THRESHOLD SEPARATES: gap -0.1215
min-error threshold over all 44 labelled pairs: 0.2466 wrong 6 | judged 2 heldout 4

(exit 0)

$ pull nomic-embed-text nomic
HTTP 200 27.790358 s
{"status":"success"}

(exit 0)

===== nomic-embed-text =====
$ show nomic-embed-text
details {"parent_model": "", "format": "gguf", "family": "nomic-bert", "families": ["nomic-bert"], "parameter_size": "137M", "quantization_level": "F16"} | general.architecture=nomic-bert general.parameter_count=136727040 nomic-bert.context_length=2048 nomic-bert.embedding_length=768 nomic-bert.pooling_type=1

(exit 0)

$ tags | grep '^nomic-embed-text'
nomic-embed-text:latest 0a109f422b47 274302450

(exit 0)

$ memnow
ollama 380.7 MiB; loaded: none

(exit 0)

$ python3 embed.py nomic-embed-text 'search_query: ' 'search_document: ' m-nomic.tsv
documents: chunks 7 dimension [768] prompt_eval_count 819 wall 0.994 s load_duration 0.521 s total_duration 0.937 s
queries: 10 dimension [768] wall 0.14 s
first query input 'search_query: address proof' first chunk input starts 'search_document: Electricity bill, March 2026\n\nNor'
warm single query, 10 runs: wall ms [14.5, 14.5, 14.6, 14.7, 14.7, 14.7, 14.8, 15.0, 15.2, 15.8] median 14.7 | total_duration ms median 13.3

(exit 0)

$ memnow; docker stats --no-stream --format "{{.Name}} {{.MemUsage}}" nevis-ollama-1
ollama 932.1 MiB; loaded: nomic-embed-text:latest size=389053152 vram=0 ctx=2048
nevis-ollama-1 930.5MiB / 15.46GiB

(exit 0)

$ stopm nomic-embed-text
ollama 646.1 MiB; loaded: none

(exit 0)

$ python3 embed.py nomic-embed-text '' '' m-nomic-noprefix.tsv
documents: chunks 7 dimension [768] prompt_eval_count 791 wall 0.671 s load_duration 0.267 s total_duration 0.623 s
queries: 10 dimension [768] wall 0.129 s
first query input 'address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [14.3, 14.5, 14.7, 14.8, 15.2, 16.0, 18.5, 19.8, 22.0, 24.3] median 15.6 | total_duration ms median 13.9

(exit 0)

$ stopm nomic-embed-text
ollama 647.2 MiB; loaded: none

(exit 0)

$ cat m-nomic.tsv
address proof	0003	Council tax bill 2026/27	0.75573	0.5115
address proof	0004	Passport scan	0.755064	0.5101
address proof	0005	Portfolio review, first quarter 2026	0.740501	0.481
address proof	0001	Electricity bill, March 2026	0.717208	0.4344
address proof	0002	Garden maintenance notes	0.711299	0.4226
NevisWealth	0004	Passport scan	0.714693	0.4294
NevisWealth	0001	Electricity bill, March 2026	0.713717	0.4274
NevisWealth	0003	Council tax bill 2026/27	0.69807	0.3961
NevisWealth	0005	Portfolio review, first quarter 2026	0.697477	0.395
NevisWealth	0002	Garden maintenance notes	0.684238	0.3685
utility bill	0001	Electricity bill, March 2026	0.820623	0.6412
utility bill	0003	Council tax bill 2026/27	0.76309	0.5262
utility bill	0002	Garden maintenance notes	0.731949	0.4639
utility bill	0005	Portfolio review, first quarter 2026	0.729615	0.4592
utility bill	0004	Passport scan	0.686981	0.374
electricity bill	0001	Electricity bill, March 2026	0.867821	0.7356
electricity bill	0003	Council tax bill 2026/27	0.786918	0.5738
electricity bill	0005	Portfolio review, first quarter 2026	0.728981	0.458
electricity bill	0002	Garden maintenance notes	0.714804	0.4296
electricity bill	0004	Passport scan	0.69698	0.394
proof of address	0004	Passport scan	0.769567	0.5391
proof of address	0003	Council tax bill 2026/27	0.766705	0.5334
proof of address	0005	Portfolio review, first quarter 2026	0.750424	0.5008
proof of address	0001	Electricity bill, March 2026	0.725291	0.4506
proof of address	0002	Garden maintenance notes	0.720676	0.4414
proof of residence	0004	Passport scan	0.771097	0.5422
proof of residence	0003	Council tax bill 2026/27	0.754133	0.5083
proof of residence	0005	Portfolio review, first quarter 2026	0.749015	0.498
proof of residence	0002	Garden maintenance notes	0.729024	0.458
proof of residence	0001	Electricity bill, March 2026	0.724735	0.4495
identity document	0004	Passport scan	0.782707	0.5654
identity document	0003	Council tax bill 2026/27	0.734801	0.4696
identity document	0001	Electricity bill, March 2026	0.723424	0.4468
identity document	0005	Portfolio review, first quarter 2026	0.718486	0.437
identity document	0002	Garden maintenance notes	0.690859	0.3817
investment performance	0005	Portfolio review, first quarter 2026	0.812908	0.6258
investment performance	0003	Council tax bill 2026/27	0.702582	0.4052
investment performance	0002	Garden maintenance notes	0.683305	0.3666
investment performance	0001	Electricity bill, March 2026	0.679086	0.3582
investment performance	0004	Passport scan	0.664941	0.3299
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.755332	0.5107
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.732651	0.4653
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.714078	0.4282
cryptocurrency mining rig	0002	Garden maintenance notes	0.710985	0.422
cryptocurrency mining rig	0004	Passport scan	0.676229	0.3525
holiday in Portugal	0002	Garden maintenance notes	0.738254	0.4765
holiday in Portugal	0003	Council tax bill 2026/27	0.726774	0.4535
holiday in Portugal	0004	Passport scan	0.723034	0.4461
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.712497	0.425
holiday in Portugal	0001	Electricity bill, March 2026	0.690659	0.3813

(exit 0)

$ python3 judge.py m-nomic.tsv labels.json cos auto 0.05
judged: lowest relevant 0.4344 highest irrelevant 0.4639 gap -0.0295
threshold 0.4491 margins -0.0147 -0.0147 BELOW MARGIN
judged	address proof	0001	1	0.4344	WRONG
judged	address proof	0002	0	0.4226	ok
judged	NevisWealth	0001	0	0.4274	ok
judged	NevisWealth	0002	0	0.3685	ok
judged	utility bill	0001	1	0.6412	ok
judged	utility bill	0002	0	0.4639	WRONG
judged	electricity bill	0001	1	0.7356	ok
judged	electricity bill	0002	0	0.4296	ok
judged	proof of address	0001	1	0.4506	ok
judged	proof of address	0002	0	0.4414	ok
judged wrong 2 of 10
heldout	address proof	0003	1	0.5115	ok
heldout	address proof	0004	0	0.5101	WRONG
heldout	address proof	0005	0	0.481	WRONG
heldout	NevisWealth	0003	0	0.3961	ok
heldout	NevisWealth	0004	0	0.4294	ok
heldout	NevisWealth	0005	0	0.395	ok
heldout	proof of address	0003	1	0.5334	ok
heldout	proof of address	0004	0	0.5391	WRONG
heldout	proof of address	0005	0	0.5008	WRONG
heldout	proof of residence	0001	1	0.4495	ok
heldout	proof of residence	0002	0	0.458	WRONG
heldout	proof of residence	0003	1	0.5083	ok
heldout	proof of residence	0004	0	0.5422	WRONG
heldout	proof of residence	0005	0	0.498	WRONG
heldout	identity document	0001	0	0.4468	ok
heldout	identity document	0002	0	0.3817	ok
heldout	identity document	0003	0	0.4696	WRONG
heldout	identity document	0004	1	0.5654	ok
heldout	identity document	0005	0	0.437	ok
heldout	investment performance	0001	0	0.3582	ok
heldout	investment performance	0002	0	0.3666	ok
heldout	investment performance	0003	0	0.4052	ok
heldout	investment performance	0004	0	0.3299	ok
heldout	investment performance	0005	1	0.6258	ok
heldout	cryptocurrency mining rig	0001	0	0.4653	WRONG
heldout	cryptocurrency mining rig	0002	0	0.422	ok
heldout	cryptocurrency mining rig	0003	0	0.4282	ok
heldout	cryptocurrency mining rig	0004	0	0.3525	ok
heldout	cryptocurrency mining rig	0005	0	0.5107	WRONG
heldout	holiday in Portugal	0001	0	0.3813	ok
heldout	holiday in Portugal	0002	0	0.4765	WRONG
heldout	holiday in Portugal	0003	0	0.4535	WRONG
heldout	holiday in Portugal	0004	0	0.4461	ok
heldout	holiday in Portugal	0005	0	0.425	ok
heldout wrong 12 of 34

(exit 0)

$ python3 decide.py m-nomic.tsv labels.json
address proof -> bill 0.4344 rank 4 of 5 order 0003:0.5115 0004:0.5101 0005:0.481 0001:0.4344 0002:0.4226
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.5107 cryptocurrency mining rig 0005
  max NevisWealth 0.4294 0004
  max cryptocurrency mining rig 0.5107 0005
  max holiday in Portugal 0.4765 0002
NO THRESHOLD SEPARATES: gap -0.0763
min-error threshold over all 44 labelled pairs: 0.5115 wrong 6 | judged 2 heldout 4

(exit 0)

$ cat m-nomic-noprefix.tsv
address proof	0004	Passport scan	0.73156	0.4631
address proof	0003	Council tax bill 2026/27	0.724641	0.4493
address proof	0001	Electricity bill, March 2026	0.696436	0.3929
address proof	0002	Garden maintenance notes	0.68699	0.374
address proof	0005	Portfolio review, first quarter 2026	0.674855	0.3497
NevisWealth	0001	Electricity bill, March 2026	0.70918	0.4184
NevisWealth	0004	Passport scan	0.699136	0.3983
NevisWealth	0005	Portfolio review, first quarter 2026	0.677786	0.3556
NevisWealth	0003	Council tax bill 2026/27	0.676026	0.3521
NevisWealth	0002	Garden maintenance notes	0.669864	0.3397
utility bill	0001	Electricity bill, March 2026	0.811714	0.6234
utility bill	0003	Council tax bill 2026/27	0.730612	0.4612
utility bill	0002	Garden maintenance notes	0.696975	0.3939
utility bill	0005	Portfolio review, first quarter 2026	0.674995	0.35
utility bill	0004	Passport scan	0.656368	0.3127
electricity bill	0001	Electricity bill, March 2026	0.85748	0.715
electricity bill	0003	Council tax bill 2026/27	0.749428	0.4989
electricity bill	0002	Garden maintenance notes	0.683063	0.3661
electricity bill	0005	Portfolio review, first quarter 2026	0.681968	0.3639
electricity bill	0004	Passport scan	0.660722	0.3214
proof of address	0004	Passport scan	0.747404	0.4948
proof of address	0003	Council tax bill 2026/27	0.734093	0.4682
proof of address	0001	Electricity bill, March 2026	0.704124	0.4082
proof of address	0002	Garden maintenance notes	0.69222	0.3844
proof of address	0005	Portfolio review, first quarter 2026	0.676321	0.3526
proof of residence	0004	Passport scan	0.757712	0.5154
proof of residence	0003	Council tax bill 2026/27	0.726047	0.4521
proof of residence	0002	Garden maintenance notes	0.708785	0.4176
proof of residence	0001	Electricity bill, March 2026	0.702944	0.4059
proof of residence	0005	Portfolio review, first quarter 2026	0.684956	0.3699
identity document	0004	Passport scan	0.749563	0.4991
identity document	0003	Council tax bill 2026/27	0.694202	0.3884
identity document	0001	Electricity bill, March 2026	0.68929	0.3786
identity document	0002	Garden maintenance notes	0.656198	0.3124
identity document	0005	Portfolio review, first quarter 2026	0.642848	0.2857
investment performance	0005	Portfolio review, first quarter 2026	0.780503	0.561
investment performance	0003	Council tax bill 2026/27	0.667689	0.3354
investment performance	0001	Electricity bill, March 2026	0.658992	0.318
investment performance	0002	Garden maintenance notes	0.658744	0.3175
investment performance	0004	Passport scan	0.636915	0.2738
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.724175	0.4483
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.704235	0.4085
cryptocurrency mining rig	0002	Garden maintenance notes	0.689314	0.3786
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.678393	0.3568
cryptocurrency mining rig	0004	Passport scan	0.654195	0.3084
holiday in Portugal	0002	Garden maintenance notes	0.730734	0.4615
holiday in Portugal	0004	Passport scan	0.727201	0.4544
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.709318	0.4186
holiday in Portugal	0003	Council tax bill 2026/27	0.707726	0.4155
holiday in Portugal	0001	Electricity bill, March 2026	0.69644	0.3929

(exit 0)

$ python3 decide.py m-nomic-noprefix.tsv labels.json
address proof -> bill 0.3929 rank 3 of 5 order 0004:0.4631 0003:0.4493 0001:0.3929 0002:0.374 0005:0.3497
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.4615 holiday in Portugal 0002
  max NevisWealth 0.4184 0001
  max cryptocurrency mining rig 0.4483 0005
  max holiday in Portugal 0.4615 0002
NO THRESHOLD SEPARATES: gap -0.0686
min-error threshold over all 44 labelled pairs: 0.4682 wrong 7 | judged 2 heldout 5

(exit 0)

$ pull mxbai-embed-large mxbai
HTTP 200 74.108511 s
{"status":"success"}

(exit 0)

===== mxbai-embed-large =====
$ show mxbai-embed-large
details {"parent_model": "", "format": "gguf", "family": "bert", "families": ["bert"], "parameter_size": "334M", "quantization_level": "F16"} | bert.context_length=512 bert.embedding_length=1024 bert.pooling_type=2 general.architecture=bert general.parameter_count=334092288

(exit 0)

$ tags | grep '^mxbai-embed-large'
mxbai-embed-large:latest 468836162de7 669615493

(exit 0)

$ memnow
ollama 674.9 MiB; loaded: none

(exit 0)

$ python3 embed.py mxbai-embed-large 'Represent this sentence for searching relevant passages: ' '' m-mxbai.tsv
documents: chunks 7 dimension [1024] prompt_eval_count 791 wall 2.208 s load_duration 1.022 s total_duration 2.154 s
queries: 10 dimension [1024] wall 0.36 s
first query input 'Represent this sentence for searching relevant passages: address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [33.1, 33.2, 35.1, 35.6, 35.8, 36.3, 36.8, 37.7, 39.0, 39.3] median 36.1 | total_duration ms median 34.0

(exit 0)

$ memnow; docker stats --no-stream --format "{{.Name}} {{.MemUsage}}" nevis-ollama-1
ollama 1977.5 MiB; loaded: mxbai-embed-large:latest size=690466323 vram=0 ctx=512
nevis-ollama-1 1.93GiB / 15.46GiB

(exit 0)

$ stopm mxbai-embed-large
ollama 1313.0 MiB; loaded: none

(exit 0)

$ python3 embed.py mxbai-embed-large '' '' m-mxbai-noprefix.tsv
documents: chunks 7 dimension [1024] prompt_eval_count 791 wall 1.944 s load_duration 0.776 s total_duration 1.888 s
queries: 10 dimension [1024] wall 0.29 s
first query input 'address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [29.3, 29.4, 30.3, 30.4, 31.0, 31.0, 32.2, 32.6, 33.5, 33.6] median 31.0 | total_duration ms median 29.3

(exit 0)

$ stopm mxbai-embed-large
ollama 1407.2 MiB; loaded: none

(exit 0)

$ cat m-mxbai.tsv
address proof	0004	Passport scan	0.75764	0.5153
address proof	0001	Electricity bill, March 2026	0.725459	0.4509
address proof	0003	Council tax bill 2026/27	0.723134	0.4463
address proof	0005	Portfolio review, first quarter 2026	0.690177	0.3804
address proof	0002	Garden maintenance notes	0.66716	0.3343
NevisWealth	0005	Portfolio review, first quarter 2026	0.770072	0.5401
NevisWealth	0001	Electricity bill, March 2026	0.742207	0.4844
NevisWealth	0003	Council tax bill 2026/27	0.707667	0.4153
NevisWealth	0004	Passport scan	0.698632	0.3973
NevisWealth	0002	Garden maintenance notes	0.647538	0.2951
utility bill	0001	Electricity bill, March 2026	0.837739	0.6755
utility bill	0003	Council tax bill 2026/27	0.777286	0.5546
utility bill	0005	Portfolio review, first quarter 2026	0.701935	0.4039
utility bill	0004	Passport scan	0.687503	0.375
utility bill	0002	Garden maintenance notes	0.672073	0.3441
electricity bill	0001	Electricity bill, March 2026	0.880063	0.7601
electricity bill	0003	Council tax bill 2026/27	0.790185	0.5804
electricity bill	0005	Portfolio review, first quarter 2026	0.71381	0.4276
electricity bill	0004	Passport scan	0.704933	0.4099
electricity bill	0002	Garden maintenance notes	0.682546	0.3651
proof of address	0004	Passport scan	0.78138	0.5628
proof of address	0003	Council tax bill 2026/27	0.736779	0.4736
proof of address	0001	Electricity bill, March 2026	0.727625	0.4553
proof of address	0005	Portfolio review, first quarter 2026	0.697916	0.3958
proof of address	0002	Garden maintenance notes	0.668251	0.3365
proof of residence	0004	Passport scan	0.788026	0.5761
proof of residence	0003	Council tax bill 2026/27	0.742249	0.4845
proof of residence	0001	Electricity bill, March 2026	0.706515	0.413
proof of residence	0005	Portfolio review, first quarter 2026	0.701369	0.4027
proof of residence	0002	Garden maintenance notes	0.695038	0.3901
identity document	0004	Passport scan	0.813267	0.6265
identity document	0003	Council tax bill 2026/27	0.714215	0.4284
identity document	0005	Portfolio review, first quarter 2026	0.697408	0.3948
identity document	0001	Electricity bill, March 2026	0.689078	0.3782
identity document	0002	Garden maintenance notes	0.660649	0.3213
investment performance	0005	Portfolio review, first quarter 2026	0.824292	0.6486
investment performance	0001	Electricity bill, March 2026	0.69209	0.3842
investment performance	0003	Council tax bill 2026/27	0.688768	0.3775
investment performance	0002	Garden maintenance notes	0.66365	0.3273
investment performance	0004	Passport scan	0.644896	0.2898
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.728311	0.4566
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.714423	0.4288
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.670373	0.3407
cryptocurrency mining rig	0002	Garden maintenance notes	0.665001	0.33
cryptocurrency mining rig	0004	Passport scan	0.657378	0.3148
holiday in Portugal	0004	Passport scan	0.7081	0.4162
holiday in Portugal	0002	Garden maintenance notes	0.693714	0.3874
holiday in Portugal	0003	Council tax bill 2026/27	0.692296	0.3846
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.68536	0.3707
holiday in Portugal	0001	Electricity bill, March 2026	0.654795	0.3096

(exit 0)

$ python3 judge.py m-mxbai.tsv labels.json cos auto 0.05
judged: lowest relevant 0.4509 highest irrelevant 0.4844 gap -0.0335
threshold 0.4677 margins -0.0167 -0.0167 BELOW MARGIN
judged	address proof	0001	1	0.4509	WRONG
judged	address proof	0002	0	0.3343	ok
judged	NevisWealth	0001	0	0.4844	WRONG
judged	NevisWealth	0002	0	0.2951	ok
judged	utility bill	0001	1	0.6755	ok
judged	utility bill	0002	0	0.3441	ok
judged	electricity bill	0001	1	0.7601	ok
judged	electricity bill	0002	0	0.3651	ok
judged	proof of address	0001	1	0.4553	WRONG
judged	proof of address	0002	0	0.3365	ok
judged wrong 3 of 10
heldout	address proof	0003	1	0.4463	WRONG
heldout	address proof	0004	0	0.5153	WRONG
heldout	address proof	0005	0	0.3804	ok
heldout	NevisWealth	0003	0	0.4153	ok
heldout	NevisWealth	0004	0	0.3973	ok
heldout	NevisWealth	0005	0	0.5401	WRONG
heldout	proof of address	0003	1	0.4736	ok
heldout	proof of address	0004	0	0.5628	WRONG
heldout	proof of address	0005	0	0.3958	ok
heldout	proof of residence	0001	1	0.413	WRONG
heldout	proof of residence	0002	0	0.3901	ok
heldout	proof of residence	0003	1	0.4845	ok
heldout	proof of residence	0004	0	0.5761	WRONG
heldout	proof of residence	0005	0	0.4027	ok
heldout	identity document	0001	0	0.3782	ok
heldout	identity document	0002	0	0.3213	ok
heldout	identity document	0003	0	0.4284	ok
heldout	identity document	0004	1	0.6265	ok
heldout	identity document	0005	0	0.3948	ok
heldout	investment performance	0001	0	0.3842	ok
heldout	investment performance	0002	0	0.3273	ok
heldout	investment performance	0003	0	0.3775	ok
heldout	investment performance	0004	0	0.2898	ok
heldout	investment performance	0005	1	0.6486	ok
heldout	cryptocurrency mining rig	0001	0	0.4288	ok
heldout	cryptocurrency mining rig	0002	0	0.33	ok
heldout	cryptocurrency mining rig	0003	0	0.3407	ok
heldout	cryptocurrency mining rig	0004	0	0.3148	ok
heldout	cryptocurrency mining rig	0005	0	0.4566	ok
heldout	holiday in Portugal	0001	0	0.3096	ok
heldout	holiday in Portugal	0002	0	0.3874	ok
heldout	holiday in Portugal	0003	0	0.3846	ok
heldout	holiday in Portugal	0004	0	0.4162	ok
heldout	holiday in Portugal	0005	0	0.3707	ok
heldout wrong 6 of 34

(exit 0)

$ python3 decide.py m-mxbai.tsv labels.json
address proof -> bill 0.4509 rank 2 of 5 order 0004:0.5153 0001:0.4509 0003:0.4463 0005:0.3804 0002:0.3343
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.5401 NevisWealth 0005
  max NevisWealth 0.5401 0005
  max cryptocurrency mining rig 0.4566 0005
  max holiday in Portugal 0.4162 0004
NO THRESHOLD SEPARATES: gap -0.0892
min-error threshold over all 44 labelled pairs: 0.5804 wrong 6 | judged 2 heldout 4

(exit 0)

$ cat m-mxbai-noprefix.tsv
address proof	0004	Passport scan	0.749072	0.4981
address proof	0001	Electricity bill, March 2026	0.714164	0.4283
address proof	0003	Council tax bill 2026/27	0.709645	0.4193
address proof	0002	Garden maintenance notes	0.682405	0.3648
address proof	0005	Portfolio review, first quarter 2026	0.678734	0.3575
NevisWealth	0005	Portfolio review, first quarter 2026	0.781097	0.5622
NevisWealth	0001	Electricity bill, March 2026	0.747083	0.4942
NevisWealth	0003	Council tax bill 2026/27	0.713901	0.4278
NevisWealth	0004	Passport scan	0.700628	0.4013
NevisWealth	0002	Garden maintenance notes	0.667072	0.3341
utility bill	0001	Electricity bill, March 2026	0.835249	0.6705
utility bill	0003	Council tax bill 2026/27	0.767665	0.5353
utility bill	0005	Portfolio review, first quarter 2026	0.690493	0.381
utility bill	0002	Garden maintenance notes	0.687163	0.3743
utility bill	0004	Passport scan	0.68615	0.3723
electricity bill	0001	Electricity bill, March 2026	0.863291	0.7266
electricity bill	0003	Council tax bill 2026/27	0.769286	0.5386
electricity bill	0005	Portfolio review, first quarter 2026	0.700628	0.4013
electricity bill	0004	Passport scan	0.692266	0.3845
electricity bill	0002	Garden maintenance notes	0.687466	0.3749
proof of address	0004	Passport scan	0.762779	0.5256
proof of address	0003	Council tax bill 2026/27	0.721018	0.442
proof of address	0001	Electricity bill, March 2026	0.715405	0.4308
proof of address	0002	Garden maintenance notes	0.683407	0.3668
proof of address	0005	Portfolio review, first quarter 2026	0.681247	0.3625
proof of residence	0004	Passport scan	0.771476	0.543
proof of residence	0003	Council tax bill 2026/27	0.732088	0.4642
proof of residence	0002	Garden maintenance notes	0.70638	0.4128
proof of residence	0001	Electricity bill, March 2026	0.698441	0.3969
proof of residence	0005	Portfolio review, first quarter 2026	0.684305	0.3686
identity document	0004	Passport scan	0.803389	0.6068
identity document	0003	Council tax bill 2026/27	0.704847	0.4097
identity document	0001	Electricity bill, March 2026	0.684835	0.3697
identity document	0005	Portfolio review, first quarter 2026	0.678871	0.3577
identity document	0002	Garden maintenance notes	0.667942	0.3359
investment performance	0005	Portfolio review, first quarter 2026	0.823698	0.6474
investment performance	0001	Electricity bill, March 2026	0.687697	0.3754
investment performance	0003	Council tax bill 2026/27	0.686916	0.3738
investment performance	0002	Garden maintenance notes	0.686883	0.3738
investment performance	0004	Passport scan	0.638467	0.2769
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.723802	0.4476
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.706544	0.4131
cryptocurrency mining rig	0002	Garden maintenance notes	0.683177	0.3664
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.668524	0.337
cryptocurrency mining rig	0004	Passport scan	0.654608	0.3092
holiday in Portugal	0002	Garden maintenance notes	0.699423	0.3988
holiday in Portugal	0004	Passport scan	0.699048	0.3981
holiday in Portugal	0003	Council tax bill 2026/27	0.685618	0.3712
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.681162	0.3623
holiday in Portugal	0001	Electricity bill, March 2026	0.653667	0.3073

(exit 0)

$ python3 decide.py m-mxbai-noprefix.tsv labels.json
address proof -> bill 0.4283 rank 2 of 5 order 0004:0.4981 0001:0.4283 0003:0.4193 0002:0.3648 0005:0.3575
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.5622 NevisWealth 0005
  max NevisWealth 0.5622 0005
  max cryptocurrency mining rig 0.4476 0005
  max holiday in Portugal 0.3988 0002
NO THRESHOLD SEPARATES: gap -0.1339
min-error threshold over all 44 labelled pairs: 0.6068 wrong 6 | judged 2 heldout 4

(exit 0)

$ pull bge-m3 bgem3
HTTP 200 116.869272 s
{"status":"success"}

(exit 0)

===== bge-m3 =====
$ show bge-m3
details {"parent_model": "", "format": "gguf", "family": "bert", "families": ["bert"], "parameter_size": "566.70M", "quantization_level": "F16"} | bert.context_length=8192 bert.embedding_length=1024 bert.pooling_type=2 general.architecture=bert general.parameter_count=566703104

(exit 0)

$ tags | grep '^bge-m3'
bge-m3:latest 790764642607 1157672605

(exit 0)

$ memnow
ollama 1352.8 MiB; loaded: none

(exit 0)

$ python3 embed.py bge-m3 '' '' m-bgem3.tsv
documents: chunks 7 dimension [1024] prompt_eval_count 909 wall 4.109 s load_duration 2.824 s total_duration 4.049 s
queries: 10 dimension [1024] wall 0.283 s
first query input 'address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [28.8, 29.4, 29.6, 29.7, 29.8, 29.9, 30.2, 30.3, 30.4, 30.6] median 29.9 | total_duration ms median 28.3

(exit 0)

$ memnow; docker stats --no-stream --format "{{.Name}} {{.MemUsage}}" nevis-ollama-1
ollama 3700.6 MiB; loaded: bge-m3:latest size=1244166879 vram=0 ctx=4096
nevis-ollama-1 3.613GiB / 15.46GiB

(exit 0)

$ stopm bge-m3
ollama 2454.1 MiB; loaded: none

(exit 0)

$ cat m-bgem3.tsv
address proof	0004	Passport scan	0.718752	0.4375
address proof	0001	Electricity bill, March 2026	0.693136	0.3863
address proof	0003	Council tax bill 2026/27	0.676052	0.3521
address proof	0005	Portfolio review, first quarter 2026	0.65804	0.3161
address proof	0002	Garden maintenance notes	0.650003	0.3
NevisWealth	0001	Electricity bill, March 2026	0.673286	0.3466
NevisWealth	0005	Portfolio review, first quarter 2026	0.670742	0.3415
NevisWealth	0003	Council tax bill 2026/27	0.667552	0.3351
NevisWealth	0004	Passport scan	0.658438	0.3169
NevisWealth	0002	Garden maintenance notes	0.616582	0.2332
utility bill	0001	Electricity bill, March 2026	0.808824	0.6176
utility bill	0003	Council tax bill 2026/27	0.771884	0.5438
utility bill	0005	Portfolio review, first quarter 2026	0.691239	0.3825
utility bill	0004	Passport scan	0.685691	0.3714
utility bill	0002	Garden maintenance notes	0.679162	0.3583
electricity bill	0001	Electricity bill, March 2026	0.832614	0.6652
electricity bill	0003	Council tax bill 2026/27	0.777917	0.5558
electricity bill	0004	Passport scan	0.683815	0.3676
electricity bill	0005	Portfolio review, first quarter 2026	0.673566	0.3471
electricity bill	0002	Garden maintenance notes	0.673341	0.3467
proof of address	0004	Passport scan	0.738751	0.4775
proof of address	0001	Electricity bill, March 2026	0.706409	0.4128
proof of address	0003	Council tax bill 2026/27	0.689145	0.3783
proof of address	0005	Portfolio review, first quarter 2026	0.662021	0.324
proof of address	0002	Garden maintenance notes	0.650744	0.3015
proof of residence	0004	Passport scan	0.773499	0.547
proof of residence	0001	Electricity bill, March 2026	0.673622	0.3472
proof of residence	0003	Council tax bill 2026/27	0.665095	0.3302
proof of residence	0005	Portfolio review, first quarter 2026	0.651135	0.3023
proof of residence	0002	Garden maintenance notes	0.647859	0.2957
identity document	0004	Passport scan	0.779238	0.5585
identity document	0003	Council tax bill 2026/27	0.669174	0.3383
identity document	0001	Electricity bill, March 2026	0.663179	0.3264
identity document	0005	Portfolio review, first quarter 2026	0.655878	0.3118
identity document	0002	Garden maintenance notes	0.649366	0.2987
investment performance	0005	Portfolio review, first quarter 2026	0.756962	0.5139
investment performance	0001	Electricity bill, March 2026	0.663109	0.3262
investment performance	0003	Council tax bill 2026/27	0.658405	0.3168
investment performance	0004	Passport scan	0.648177	0.2964
investment performance	0002	Garden maintenance notes	0.637627	0.2753
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.666564	0.3331
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.662751	0.3255
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.654134	0.3083
cryptocurrency mining rig	0004	Passport scan	0.650048	0.3001
cryptocurrency mining rig	0002	Garden maintenance notes	0.645498	0.291
holiday in Portugal	0004	Passport scan	0.681882	0.3638
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.660371	0.3207
holiday in Portugal	0001	Electricity bill, March 2026	0.650887	0.3018
holiday in Portugal	0003	Council tax bill 2026/27	0.641247	0.2825
holiday in Portugal	0002	Garden maintenance notes	0.63474	0.2695

(exit 0)

$ python3 judge.py m-bgem3.tsv labels.json cos auto 0.05
judged: lowest relevant 0.3863 highest irrelevant 0.3583 gap 0.028
threshold 0.3723 margins 0.014 0.014 BELOW MARGIN
judged	address proof	0001	1	0.3863	ok
judged	address proof	0002	0	0.3	ok
judged	NevisWealth	0001	0	0.3466	ok
judged	NevisWealth	0002	0	0.2332	ok
judged	utility bill	0001	1	0.6176	ok
judged	utility bill	0002	0	0.3583	ok
judged	electricity bill	0001	1	0.6652	ok
judged	electricity bill	0002	0	0.3467	ok
judged	proof of address	0001	1	0.4128	ok
judged	proof of address	0002	0	0.3015	ok
judged wrong 0 of 10
heldout	address proof	0003	1	0.3521	WRONG
heldout	address proof	0004	0	0.4375	WRONG
heldout	address proof	0005	0	0.3161	ok
heldout	NevisWealth	0003	0	0.3351	ok
heldout	NevisWealth	0004	0	0.3169	ok
heldout	NevisWealth	0005	0	0.3415	ok
heldout	proof of address	0003	1	0.3783	ok
heldout	proof of address	0004	0	0.4775	WRONG
heldout	proof of address	0005	0	0.324	ok
heldout	proof of residence	0001	1	0.3472	WRONG
heldout	proof of residence	0002	0	0.2957	ok
heldout	proof of residence	0003	1	0.3302	WRONG
heldout	proof of residence	0004	0	0.547	WRONG
heldout	proof of residence	0005	0	0.3023	ok
heldout	identity document	0001	0	0.3264	ok
heldout	identity document	0002	0	0.2987	ok
heldout	identity document	0003	0	0.3383	ok
heldout	identity document	0004	1	0.5585	ok
heldout	identity document	0005	0	0.3118	ok
heldout	investment performance	0001	0	0.3262	ok
heldout	investment performance	0002	0	0.2753	ok
heldout	investment performance	0003	0	0.3168	ok
heldout	investment performance	0004	0	0.2964	ok
heldout	investment performance	0005	1	0.5139	ok
heldout	cryptocurrency mining rig	0001	0	0.3331	ok
heldout	cryptocurrency mining rig	0002	0	0.291	ok
heldout	cryptocurrency mining rig	0003	0	0.3083	ok
heldout	cryptocurrency mining rig	0004	0	0.3001	ok
heldout	cryptocurrency mining rig	0005	0	0.3255	ok
heldout	holiday in Portugal	0001	0	0.3018	ok
heldout	holiday in Portugal	0002	0	0.2695	ok
heldout	holiday in Portugal	0003	0	0.2825	ok
heldout	holiday in Portugal	0004	0	0.3638	ok
heldout	holiday in Portugal	0005	0	0.3207	ok
heldout wrong 6 of 34

(exit 0)

$ python3 decide.py m-bgem3.tsv labels.json
address proof -> bill 0.3863 rank 2 of 5 order 0004:0.4375 0001:0.3863 0003:0.3521 0005:0.3161 0002:0.3
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.3638 holiday in Portugal 0004
  max NevisWealth 0.3466 0001
  max cryptocurrency mining rig 0.3331 0001
  max holiday in Portugal 0.3638 0004
SEPARATES: thresholds in ( 0.3638 , 0.3863 ]; midpoint 0.375 half-gap 0.0112 (0022 margin 0.05: not met )
at 0.375: judged wrong 0 of 10 []
at 0.375: heldout wrong 6 of 34 [('address proof', '0003', 1, 0.3521), ('address proof', '0004', 0, 0.4375), ('proof of address', '0004', 0, 0.4775), ('proof of residence', '0001', 1, 0.3472), ('proof of residence', '0003', 1, 0.3302), ('proof of residence', '0004', 0, 0.547)]
min-error threshold over all 44 labelled pairs: 0.3471 wrong 6 | judged 1 heldout 5

(exit 0)

$ pull snowflake-arctic-embed2 arctic2
HTTP 200 113.619587 s
{"status":"success"}

(exit 0)

===== snowflake-arctic-embed2 =====
$ show snowflake-arctic-embed2
details {"parent_model": "/Users/administrator/.ollama/models/blobs/sha256-8c625c9569c3c799f5f9595b5a141f91d224233055608189d66746347c14e613", "format": "gguf", "family": "bert", "families": ["bert"], "parameter_size": "566.70M", "quantization_level": "F16"} | bert.context_length=8192 bert.embedding_length=1024 bert.pooling_type=2 general.architecture=bert general.parameter_count=566703104

(exit 0)

$ tags | grep '^snowflake-arctic-embed2'
snowflake-arctic-embed2:latest 5de93a84837d 1160296718

(exit 0)

$ memnow
ollama 2493.3 MiB; loaded: none

(exit 0)

$ python3 embed.py snowflake-arctic-embed2 'query: ' '' m-arctic2.tsv
documents: chunks 7 dimension [1024] prompt_eval_count 909 wall 4.261 s load_duration 2.947 s total_duration 4.197 s
queries: 10 dimension [1024] wall 0.307 s
first query input 'query: address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [30.8, 31.2, 32.4, 32.7, 33.6, 33.6, 33.7, 34.3, 34.6, 35.8] median 33.6 | total_duration ms median 31.3

(exit 0)

$ memnow; docker stats --no-stream --format "{{.Name}} {{.MemUsage}}" nevis-ollama-1
ollama 4346.6 MiB; loaded: snowflake-arctic-embed2:latest size=1244166879 vram=0 ctx=4096
nevis-ollama-1 4.213GiB / 15.46GiB

(exit 0)

$ stopm snowflake-arctic-embed2
ollama 2938.3 MiB; loaded: none

(exit 0)

$ python3 embed.py snowflake-arctic-embed2 '' '' m-arctic2-noprefix.tsv
documents: chunks 7 dimension [1024] prompt_eval_count 909 wall 4.042 s load_duration 2.411 s total_duration 3.974 s
queries: 10 dimension [1024] wall 0.421 s
first query input 'address proof' first chunk input starts 'Electricity bill, March 2026\n\nNorthgrid Energy. Ac'
warm single query, 10 runs: wall ms [32.2, 34.6, 34.9, 36.7, 36.9, 37.1, 37.6, 37.9, 39.0, 39.2] median 37.0 | total_duration ms median 33.6

(exit 0)

$ stopm snowflake-arctic-embed2
ollama 2888.3 MiB; loaded: none

(exit 0)

$ cat m-arctic2.tsv
address proof	0004	Passport scan	0.599381	0.1988
address proof	0001	Electricity bill, March 2026	0.573729	0.1475
address proof	0003	Council tax bill 2026/27	0.553412	0.1068
address proof	0005	Portfolio review, first quarter 2026	0.504145	0.0083
address proof	0002	Garden maintenance notes	0.492665	-0.0147
NevisWealth	0005	Portfolio review, first quarter 2026	0.611692	0.2234
NevisWealth	0001	Electricity bill, March 2026	0.556582	0.1132
NevisWealth	0004	Passport scan	0.545957	0.0919
NevisWealth	0003	Council tax bill 2026/27	0.541534	0.0831
NevisWealth	0002	Garden maintenance notes	0.491576	-0.0168
utility bill	0001	Electricity bill, March 2026	0.680109	0.3602
utility bill	0003	Council tax bill 2026/27	0.611973	0.2239
utility bill	0005	Portfolio review, first quarter 2026	0.529694	0.0594
utility bill	0004	Passport scan	0.528954	0.0579
utility bill	0002	Garden maintenance notes	0.472096	-0.0558
electricity bill	0001	Electricity bill, March 2026	0.723082	0.4462
electricity bill	0003	Council tax bill 2026/27	0.62284	0.2457
electricity bill	0004	Passport scan	0.530745	0.0615
electricity bill	0005	Portfolio review, first quarter 2026	0.508511	0.017
electricity bill	0002	Garden maintenance notes	0.474441	-0.0511
proof of address	0004	Passport scan	0.602574	0.2051
proof of address	0001	Electricity bill, March 2026	0.564443	0.1289
proof of address	0003	Council tax bill 2026/27	0.540859	0.0817
proof of address	0005	Portfolio review, first quarter 2026	0.488003	-0.024
proof of address	0002	Garden maintenance notes	0.481795	-0.0364
proof of residence	0004	Passport scan	0.60348	0.207
proof of residence	0001	Electricity bill, March 2026	0.550241	0.1005
proof of residence	0003	Council tax bill 2026/27	0.530403	0.0608
proof of residence	0002	Garden maintenance notes	0.494466	-0.0111
proof of residence	0005	Portfolio review, first quarter 2026	0.482879	-0.0342
identity document	0004	Passport scan	0.640544	0.2811
identity document	0003	Council tax bill 2026/27	0.516795	0.0336
identity document	0001	Electricity bill, March 2026	0.513563	0.0271
identity document	0005	Portfolio review, first quarter 2026	0.500508	0.001
identity document	0002	Garden maintenance notes	0.492884	-0.0142
investment performance	0005	Portfolio review, first quarter 2026	0.646173	0.2923
investment performance	0004	Passport scan	0.524622	0.0492
investment performance	0003	Council tax bill 2026/27	0.522288	0.0446
investment performance	0002	Garden maintenance notes	0.511182	0.0224
investment performance	0001	Electricity bill, March 2026	0.504959	0.0099
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.544623	0.0892
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.521052	0.0421
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.519006	0.038
cryptocurrency mining rig	0004	Passport scan	0.509793	0.0196
cryptocurrency mining rig	0002	Garden maintenance notes	0.503976	0.008
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.559516	0.119
holiday in Portugal	0004	Passport scan	0.5529	0.1058
holiday in Portugal	0001	Electricity bill, March 2026	0.541708	0.0834
holiday in Portugal	0003	Council tax bill 2026/27	0.533081	0.0662
holiday in Portugal	0002	Garden maintenance notes	0.470245	-0.0595

(exit 0)

$ python3 judge.py m-arctic2.tsv labels.json cos auto 0.05
judged: lowest relevant 0.1289 highest irrelevant 0.1132 gap 0.0157
threshold 0.121 margins 0.0078 0.0078 BELOW MARGIN
judged	address proof	0001	1	0.1475	ok
judged	address proof	0002	0	-0.0147	ok
judged	NevisWealth	0001	0	0.1132	ok
judged	NevisWealth	0002	0	-0.0168	ok
judged	utility bill	0001	1	0.3602	ok
judged	utility bill	0002	0	-0.0558	ok
judged	electricity bill	0001	1	0.4462	ok
judged	electricity bill	0002	0	-0.0511	ok
judged	proof of address	0001	1	0.1289	ok
judged	proof of address	0002	0	-0.0364	ok
judged wrong 0 of 10
heldout	address proof	0003	1	0.1068	WRONG
heldout	address proof	0004	0	0.1988	WRONG
heldout	address proof	0005	0	0.0083	ok
heldout	NevisWealth	0003	0	0.0831	ok
heldout	NevisWealth	0004	0	0.0919	ok
heldout	NevisWealth	0005	0	0.2234	WRONG
heldout	proof of address	0003	1	0.0817	WRONG
heldout	proof of address	0004	0	0.2051	WRONG
heldout	proof of address	0005	0	-0.024	ok
heldout	proof of residence	0001	1	0.1005	WRONG
heldout	proof of residence	0002	0	-0.0111	ok
heldout	proof of residence	0003	1	0.0608	WRONG
heldout	proof of residence	0004	0	0.207	WRONG
heldout	proof of residence	0005	0	-0.0342	ok
heldout	identity document	0001	0	0.0271	ok
heldout	identity document	0002	0	-0.0142	ok
heldout	identity document	0003	0	0.0336	ok
heldout	identity document	0004	1	0.2811	ok
heldout	identity document	0005	0	0.001	ok
heldout	investment performance	0001	0	0.0099	ok
heldout	investment performance	0002	0	0.0224	ok
heldout	investment performance	0003	0	0.0446	ok
heldout	investment performance	0004	0	0.0492	ok
heldout	investment performance	0005	1	0.2923	ok
heldout	cryptocurrency mining rig	0001	0	0.038	ok
heldout	cryptocurrency mining rig	0002	0	0.008	ok
heldout	cryptocurrency mining rig	0003	0	0.0421	ok
heldout	cryptocurrency mining rig	0004	0	0.0196	ok
heldout	cryptocurrency mining rig	0005	0	0.0892	ok
heldout	holiday in Portugal	0001	0	0.0834	ok
heldout	holiday in Portugal	0002	0	-0.0595	ok
heldout	holiday in Portugal	0003	0	0.0662	ok
heldout	holiday in Portugal	0004	0	0.1058	ok
heldout	holiday in Portugal	0005	0	0.119	ok
heldout wrong 8 of 34

(exit 0)

$ python3 decide.py m-arctic2.tsv labels.json
address proof -> bill 0.1475 rank 2 of 5 order 0004:0.1988 0001:0.1475 0003:0.1068 0005:0.0083 0002:-0.0147
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.2234 NevisWealth 0005
  max NevisWealth 0.2234 0005
  max cryptocurrency mining rig 0.0892 0005
  max holiday in Portugal 0.119 0005
NO THRESHOLD SEPARATES: gap -0.0759
min-error threshold over all 44 labelled pairs: 0.2239 wrong 6 | judged 2 heldout 4

(exit 0)

$ cat m-arctic2-noprefix.tsv
address proof	0004	Passport scan	0.60848	0.217
address proof	0003	Council tax bill 2026/27	0.568569	0.1371
address proof	0001	Electricity bill, March 2026	0.565286	0.1306
address proof	0002	Garden maintenance notes	0.520244	0.0405
address proof	0005	Portfolio review, first quarter 2026	0.510618	0.0212
NevisWealth	0005	Portfolio review, first quarter 2026	0.63705	0.2741
NevisWealth	0001	Electricity bill, March 2026	0.567178	0.1344
NevisWealth	0003	Council tax bill 2026/27	0.560513	0.121
NevisWealth	0004	Passport scan	0.552868	0.1057
NevisWealth	0002	Garden maintenance notes	0.519057	0.0381
utility bill	0001	Electricity bill, March 2026	0.670912	0.3418
utility bill	0003	Council tax bill 2026/27	0.616957	0.2339
utility bill	0005	Portfolio review, first quarter 2026	0.543351	0.0867
utility bill	0004	Passport scan	0.520748	0.0415
utility bill	0002	Garden maintenance notes	0.505127	0.0103
electricity bill	0001	Electricity bill, March 2026	0.739305	0.4786
electricity bill	0003	Council tax bill 2026/27	0.649939	0.2999
electricity bill	0005	Portfolio review, first quarter 2026	0.539861	0.0797
electricity bill	0004	Passport scan	0.525744	0.0515
electricity bill	0002	Garden maintenance notes	0.508068	0.0161
proof of address	0004	Passport scan	0.606347	0.2127
proof of address	0001	Electricity bill, March 2026	0.555052	0.1101
proof of address	0003	Council tax bill 2026/27	0.554302	0.1086
proof of address	0002	Garden maintenance notes	0.509778	0.0196
proof of address	0005	Portfolio review, first quarter 2026	0.497268	-0.0055
proof of residence	0004	Passport scan	0.598438	0.1969
proof of residence	0001	Electricity bill, March 2026	0.536856	0.0737
proof of residence	0003	Council tax bill 2026/27	0.535887	0.0718
proof of residence	0002	Garden maintenance notes	0.515091	0.0302
proof of residence	0005	Portfolio review, first quarter 2026	0.488573	-0.0229
identity document	0004	Passport scan	0.631603	0.2632
identity document	0003	Council tax bill 2026/27	0.525584	0.0512
identity document	0001	Electricity bill, March 2026	0.517329	0.0347
identity document	0002	Garden maintenance notes	0.506188	0.0124
identity document	0005	Portfolio review, first quarter 2026	0.491403	-0.0172
investment performance	0005	Portfolio review, first quarter 2026	0.677888	0.3558
investment performance	0003	Council tax bill 2026/27	0.530398	0.0608
investment performance	0002	Garden maintenance notes	0.52761	0.0552
investment performance	0004	Passport scan	0.52018	0.0404
investment performance	0001	Electricity bill, March 2026	0.512381	0.0248
cryptocurrency mining rig	0005	Portfolio review, first quarter 2026	0.551542	0.1031
cryptocurrency mining rig	0003	Council tax bill 2026/27	0.538995	0.078
cryptocurrency mining rig	0002	Garden maintenance notes	0.53434	0.0687
cryptocurrency mining rig	0001	Electricity bill, March 2026	0.521492	0.043
cryptocurrency mining rig	0004	Passport scan	0.504594	0.0092
holiday in Portugal	0004	Passport scan	0.556458	0.1129
holiday in Portugal	0005	Portfolio review, first quarter 2026	0.556022	0.112
holiday in Portugal	0003	Council tax bill 2026/27	0.555005	0.11
holiday in Portugal	0001	Electricity bill, March 2026	0.547856	0.0957
holiday in Portugal	0002	Garden maintenance notes	0.524178	0.0484

(exit 0)

$ python3 decide.py m-arctic2-noprefix.tsv labels.json
address proof -> bill 0.1306 rank 3 of 5 order 0004:0.217 0003:0.1371 0001:0.1306 0002:0.0405 0005:0.0212
best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal): 0.2741 NevisWealth 0005
  max NevisWealth 0.2741 0005
  max cryptocurrency mining rig 0.1031 0005
  max holiday in Portugal 0.1129 0004
NO THRESHOLD SEPARATES: gap -0.1435
min-error threshold over all 44 labelled pairs: 0.2339 wrong 7 | judged 2 heldout 5

(exit 0)

===== OpenSearch =====
$ curl -s $OS | python3 -c "import json,sys; v=json.load(sys.stdin)[\"version\"]; print(v[\"distribution\"], v[\"number\"])"
opensearch 3.10.1

(exit 0)

$ curl -s "$OS/_cat/plugins?h=component,version" | grep -iE "ml|neural|flow"
opensearch-flow-framework            3.10.1.0
opensearch-ml                        3.10.1.0
opensearch-neural-search             3.10.1.0

(exit 0)

$ curl -s "$OS/_cluster/settings?include_defaults=true" | python3 helpers.py mlsettings
defaults.admission_control.cluster_admin.native_memory_usage.limit = 95
defaults.admission_control.indexing.native_memory_pool_usage.limit = 90
defaults.admission_control.indexing.native_memory_usage.limit = 95
defaults.admission_control.search.native_memory_usage.limit = 95
defaults.admission_control.transport.native_memory_usage.mode_override = disabled
defaults.monitor.native_memory.refresh_interval = 1s
defaults.node.native_memory.buffer_percent = 0
defaults.node.native_memory.limit = 11563830476b
defaults.node.resource.tracker.global_native_memory_usage.window_duration = 30s
defaults.plugins.anomaly_detection.jvm_heap_usage_threshold = 95
defaults.plugins.anomaly_detection.max_model_size_per_node = 100
defaults.plugins.forecast.max_model_size_per_node = 100
defaults.plugins.ml_commons.allow_custom_deployment_plan = false
defaults.plugins.ml_commons.allow_registering_model_via_local_file = false
defaults.plugins.ml_commons.allow_registering_model_via_url = false
defaults.plugins.ml_commons.connector.mutual_tls_enabled = false
defaults.plugins.ml_commons.connector.private_ip_enabled = false
defaults.plugins.ml_commons.connector.restricted_ip_patterns = []
defaults.plugins.ml_commons.connector.vertexai_enabled = false
defaults.plugins.ml_commons.connector_access_control_enabled = false
defaults.plugins.ml_commons.jvm_heap_memory_threshold = 85
defaults.plugins.ml_commons.max_model_on_node = 10
defaults.plugins.ml_commons.mcp_connector_enabled = false
defaults.plugins.ml_commons.model_access_control_enabled = false
defaults.plugins.ml_commons.model_auto_deploy.enable = true
defaults.plugins.ml_commons.model_auto_redeploy.enable = true
defaults.plugins.ml_commons.model_auto_redeploy.lifetime_retry_times = 3
defaults.plugins.ml_commons.model_auto_redeploy_success_ratio = 0.8
defaults.plugins.ml_commons.native_memory_threshold = 90
defaults.plugins.ml_commons.remote_inference.enabled = true
defaults.plugins.ml_commons.trusted_connector_endpoints_regex = ['^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$', '^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$', '^https://api\\.openai\\.com/.*$', '^https://api\\.cohere\\.ai/.*$', '^https://api\\.deepseek\\.com/.*$', '^https://generativelanguage\\.googleapis\\.com/.*$', '^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$', '^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$', '^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$', '^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$', '^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$', '^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$', '^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$']
defaults.plugins.ml_commons.trusted_connector_private_endpoints_regex = []
defaults.search_backpressure.node_duress.native_memory_limit = 0b
defaults.search_backpressure.node_duress.native_memory_threshold = 0.85
defaults.search_backpressure.search_shard_task.native_memory_percent_threshold = 0.05
defaults.search_backpressure.search_task.native_memory_percent_threshold = 0.05
persistent.plugins.ml_commons.only_run_on_ml_node = false

(exit 0)

$ docker inspect -f "{{range \$k, \$v := .NetworkSettings.Networks}}{{\$k}} {{end}}" nevis-opensearch-1 nevis-ollama-1
nevis_search 
nevis_llm 

(exit 0)

$ docker exec nevis-opensearch-1 curl -s -m 5 http://ollama:11434/api/version; echo


(exit 0)

===== cleanup =====
$ docker exec nevis-ollama-1 ollama rm all-minilm
deleted 'all-minilm'

(exit 0)

$ docker exec nevis-ollama-1 ollama rm nomic-embed-text
deleted 'nomic-embed-text'

(exit 0)

$ docker exec nevis-ollama-1 ollama rm mxbai-embed-large
deleted 'mxbai-embed-large'

(exit 0)

$ docker exec nevis-ollama-1 ollama rm bge-m3
deleted 'bge-m3'

(exit 0)

$ docker exec nevis-ollama-1 ollama rm snowflake-arctic-embed2
deleted 'snowflake-arctic-embed2'

(exit 0)

$ tags | tee tags-after.txt
qwen2.5:1.5b 65ec06548149 986061892

(exit 0)

$ diff tags-before.txt tags-after.txt && echo identical
identical

(exit 0)

$ memnow
ollama 354.6 MiB; loaded: none

(exit 0)

$ docker exec nevis-ollama-1 df -h /root/.ollama
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G   19G  938G   2% /root/.ollama

(exit 0)

$ cd "$REPO" && make ps; cd "$S"
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED        STATUS                   PORTS
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       22 hours ago   Up 7 minutes (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   22 hours ago   Up 7 minutes (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

```


## 4. Scripts

`pre.sh`:

```bash
exec 2>&1
set -o pipefail
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe
REPO="/mnt/f/Nevis - Backend Home Assignment"
OL=http://127.0.0.1:11434
OS=http://127.0.0.1:9200
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$REPO" && { make up >/dev/null 2>&1; echo "make up exit $?"; }
for c in nevis-ollama-1 nevis-opensearch-1; do h=$(docker inspect -f '{{.State.Health.Status}}' $c); echo "$c $h"; [ "$h" = healthy ] || exit 1; done
cd "$S"
CG=/sys/fs/cgroup/system.slice/docker-$(docker inspect -f '{{.Id}}' nevis-ollama-1).scope
mem() { local c i; c=$(cat $CG/memory.current); i=$(awk '$1=="inactive_file" {print $2}' $CG/memory.stat); echo $((c - i)); }
mib() { awk -v b="$1" 'BEGIN {printf "%.1f MiB", b / 1048576}'; }
loaded() { curl -s $OL/api/ps | python3 helpers.py ps; }
memnow() { echo "ollama $(mib $(mem)); loaded: $(loaded)"; }
tags() { curl -s $OL/api/tags | python3 helpers.py tags; }
pull() { curl -s -m 1800 -o pull-$2.json -w "HTTP %{http_code} %{time_total} s\n" -XPOST $OL/api/pull -H "Content-Type: application/json" -d "{\"model\": \"$1\", \"stream\": false}"; cat pull-$2.json; echo; }
show() { curl -s -XPOST $OL/api/show -H "Content-Type: application/json" -d "{\"model\": \"$1\"}" | python3 helpers.py show; }
stopm() { docker exec nevis-ollama-1 ollama stop $1; for i in $(seq 30); do [ "$(loaded)" = none ] && break; sleep 1; done; memnow; }
```

`p0.sh`:

```bash
exec 2>&1
set -o pipefail
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe
REPO="/mnt/f/Nevis - Backend Home Assignment"
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$S"
run 'python3 --version'
run 'python3 chunk.py docs.json chunks.json'
run "sed -n '200,249p' \"\$REPO/meta/notes/2026-12-06-0022-brief-address-proof-example.md\" > m-base.tsv && wc -l m-base.tsv"
run 'python3 judge.py m-base.tsv labels.json cos auto 0.05 | head -3'
run 'python3 decide.py m-base.tsv labels.json'
run 'curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 helpers.py pretrained'
for id in nomic-ai/nomic-embed-text-v1.5 mixedbread-ai/mxbai-embed-large-v1 BAAI/bge-m3 Snowflake/snowflake-arctic-embed-l-v2.0; do
  run "curl -s https://huggingface.co/api/models/$id/tree/main/onnx | python3 helpers.py hf"
done
```

`p0b.sh`:

```bash
exec 2>&1
set -o pipefail
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$S"
run 'curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | head -c 400; echo'
run 'curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 helpers.py pretrained'
```

`p0c.sh`:

```bash
exec 2>&1
set -o pipefail
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$S"
run 'curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 helpers.py pretrained'
```

`p0d.sh`:

```bash
exec 2>&1
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$S"
run 'python3 -m py_compile embed.py decide.py helpers.py chunk.py judge.py && echo compiled'
run 'bash -n pre.sh && bash -n p1.sh && echo syntax-ok'
run 'python3 -c "import json; c=json.load(open(\"chunks.json\")); [print(d[\"id\"], i, len(x.split()), repr(x[:40]), repr(x[-40:])) for d in c for i, x in enumerate(d[\"chunks\"])]"'
```

`p1.sh`:

```bash
. /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/embprobe/pre.sh
run 'curl -s $OL/api/version; echo'
run 'tags | tee tags-before.txt'
run 'memnow'
run 'docker exec nevis-ollama-1 df -h /root/.ollama'
run 'docker stats --no-stream --format "{{.Name}} {{.MemUsage}}"'

probe() {
  local M=$1 T=$2 QP=$3 DP=$4
  echo "===== $M ====="
  run "show $M"
  run "tags | grep '^$M'"
  run 'memnow'
  run "python3 embed.py $M '$QP' '$DP' m-$T.tsv"
  run 'memnow; docker stats --no-stream --format "{{.Name}} {{.MemUsage}}" nevis-ollama-1'
  run "stopm $M"
  if [ -n "$QP$DP" ]; then
    run "python3 embed.py $M '' '' m-$T-noprefix.tsv"
    run "stopm $M"
  fi
  run "cat m-$T.tsv"
  run "python3 judge.py m-$T.tsv labels.json cos auto 0.05"
  run "python3 decide.py m-$T.tsv labels.json"
  if [ -n "$QP$DP" ]; then
    run "cat m-$T-noprefix.tsv"
    run "python3 decide.py m-$T-noprefix.tsv labels.json"
  fi
}

run 'pull all-minilm minilm'
probe all-minilm minilm "" ""
run 'pull nomic-embed-text nomic'
probe nomic-embed-text nomic "search_query: " "search_document: "
run 'pull mxbai-embed-large mxbai'
probe mxbai-embed-large mxbai "Represent this sentence for searching relevant passages: " ""
run 'pull bge-m3 bgem3'
probe bge-m3 bgem3 "" ""
run 'pull snowflake-arctic-embed2 arctic2'
if grep -q '"status":"success"' pull-arctic2.json; then
  probe snowflake-arctic-embed2 arctic2 "query: " ""
  ARCTIC=snowflake-arctic-embed2
else
  run 'pull snowflake-arctic-embed arctic'
  probe snowflake-arctic-embed arctic "Represent this sentence for searching relevant passages: " ""
  ARCTIC=snowflake-arctic-embed
fi

echo "===== OpenSearch ====="
run 'curl -s $OS | python3 -c "import json,sys; v=json.load(sys.stdin)[\"version\"]; print(v[\"distribution\"], v[\"number\"])"'
run 'curl -s "$OS/_cat/plugins?h=component,version" | grep -iE "ml|neural|flow"'
run 'curl -s "$OS/_cluster/settings?include_defaults=true" | python3 helpers.py mlsettings'
run 'docker inspect -f "{{range \$k, \$v := .NetworkSettings.Networks}}{{\$k}} {{end}}" nevis-opensearch-1 nevis-ollama-1'
run 'docker exec nevis-opensearch-1 curl -s -m 5 http://ollama:11434/api/version; echo'

echo "===== cleanup ====="
for m in all-minilm nomic-embed-text mxbai-embed-large bge-m3 $ARCTIC; do
  if grep -q "^$m:" tags-before.txt; then echo "keeping $m (present before)"; else run "docker exec nevis-ollama-1 ollama rm $m"; fi
done
run 'tags | tee tags-after.txt'
run 'diff tags-before.txt tags-after.txt && echo identical'
run 'memnow'
run 'docker exec nevis-ollama-1 df -h /root/.ollama'
run 'cd "$REPO" && make ps; cd "$S"'
```

`p2.sh`:

```bash
exec 2>&1
REPO="/mnt/f/Nevis - Backend Home Assignment"
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$REPO"
run 'make up 2>&1 | tail -40'
run 'docker compose ps'
```

`p3.sh`:

```bash
exec 2>&1
REPO="/mnt/f/Nevis - Backend Home Assignment"
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$REPO"
run 'docker logs --tail 25 nevis-api-1'
run 'git status --short app'
```

`chunk.py`:

```python
import json, re, sys
LIMIT, STEP = 150, 120
docs = json.load(open(sys.argv[1]))
out = []
for d in docs:
    text = d["title"] + "\n\n" + d["content"]
    toks = [m.span() for m in re.finditer(r"[A-Za-z0-9£]+(?:[.,'/][A-Za-z0-9]+)*", text)]
    chunks, start = [], 0
    while True:
        end = min(start + LIMIT, len(toks))
        chunks.append(text[toks[start][0]:toks[end - 1][1]])
        if end == len(toks):
            break
        start += STEP
    out.append({"id": d["id"], "title": d["title"], "chunks": chunks})
    print(d["id"], "tokens", len(toks), "chunks", len(chunks), "starts", [c[:30] for c in chunks])
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False)
```

`embed.py`:

```python
import json, math, statistics, sys, time, urllib.request
OL = "http://127.0.0.1:11434"
model, qp, dp, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
docs = json.load(open("chunks.json"))
queries = [q for q in open("queries.txt").read().splitlines() if q]


def embed(texts):
    body = json.dumps({"model": model, "input": texts, "truncate": False}).encode()
    req = urllib.request.Request(OL + "/api/embed", body, {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as r:
        res = json.load(r)
    return res, time.perf_counter() - t0


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


flat = [(d["id"], dp + c) for d in docs for c in d["chunks"]]
res, wall = embed([t for _, t in flat])
dvec = res["embeddings"]
print("documents: chunks", len(flat), "dimension", sorted({len(v) for v in dvec}), "prompt_eval_count", res.get("prompt_eval_count"),
      "wall", round(wall, 3), "s load_duration", round(res.get("load_duration", 0) / 1e9, 3), "s total_duration", round(res["total_duration"] / 1e9, 3), "s")
res, wall = embed([qp + q for q in queries])
qvec = res["embeddings"]
print("queries:", len(qvec), "dimension", sorted({len(v) for v in qvec}), "wall", round(wall, 3), "s")
print("first query input", repr(qp + queries[0]), "first chunk input starts", repr(flat[0][1][:50]))
titles = {d["id"]: d["title"] for d in docs}
rows = []
for q, qv in zip(queries, qvec):
    best = {}
    for (did, _), dv in zip(flat, dvec):
        best[did] = max(best.get(did, -2), cos(qv, dv))
    for did, c in sorted(best.items(), key=lambda kv: -kv[1]):
        rows.append(f"{q}\t{did}\t{titles[did]}\t{round((1 + c) / 2, 6)}\t{round(c, 4)}")
open(out, "w").write("\n".join(rows) + "\n")
embed([qp + "address proof"])
walls, totals = [], []
for _ in range(10):
    res, wall = embed([qp + "address proof"])
    walls.append(wall * 1000)
    totals.append(res["total_duration"] / 1e6)
print("warm single query, 10 runs: wall ms", [round(w, 1) for w in sorted(walls)], "median", round(statistics.median(walls), 1),
      "| total_duration ms median", round(statistics.median(totals), 1))
```

`decide.py`:

```python
import json, sys
rows, labels = sys.argv[1], sys.argv[2]
got = {}
for line in open(rows):
    f = line.rstrip("\n").split("\t")
    if len(f) == 5:
        got[(f[0], f[1])] = float(f[4])
lab = json.load(open(labels))
ap = sorted(((c, d) for (q, d), c in got.items() if q == "address proof"), reverse=True)
bill = got[("address proof", "0001")]
print("address proof -> bill", bill, "rank", [d for _, d in ap].index("0001") + 1, "of", len(ap), "order", " ".join(f"{d}:{c}" for c, d in ap))
must_miss = sorted(((c, q, d) for (q, d), c in got.items() if q in ("NevisWealth", "cryptocurrency mining rig", "holiday in Portugal")), reverse=True)
top, tq, td = must_miss[0]
print("best competing irrelevant (NevisWealth, cryptocurrency mining rig, holiday in Portugal):", top, tq, td)
for q in ("NevisWealth", "cryptocurrency mining rig", "holiday in Portugal"):
    c, d = max((c, d) for (qq, d), c in got.items() if qq == q)
    print("  max", q, c, d)


def wrong(t, name):
    return [(q, d, r, got[(q, d)]) for q, d, r in lab[name] if (got[(q, d)] >= t) != (r == 1)]


gap = bill - top
if gap > 0:
    t = round((bill + top) / 2, 4)
    print("SEPARATES: thresholds in (", top, ",", bill, "]; midpoint", t, "half-gap", round(gap / 2, 4), "(0022 margin 0.05:", "met" if gap / 2 >= 0.05 else "not met", ")")
else:
    t = None
    print("NO THRESHOLD SEPARATES: gap", round(gap, 4))
if t is not None:
    for name in ("judged", "heldout"):
        w = wrong(t, name)
        print(f"at {t}: {name} wrong {len(w)} of {len(lab[name])}", w)
allp = lab["judged"] + lab["heldout"]
best = None
for t2 in sorted({c for c in got.values()} | {1.0}):
    n = sum((got[(q, d)] >= t2) != (r == 1) for q, d, r in allp)
    if best is None or n < best[0]:
        best = (n, t2)
print("min-error threshold over all 44 labelled pairs:", best[1], "wrong", best[0], "| judged", len(wrong(best[1], "judged")), "heldout", len(wrong(best[1], "heldout")))
```

`helpers.py`:

```python
import json, sys
d = json.load(sys.stdin)
kind = sys.argv[1]
if kind == "tags":
    for m in sorted(d["models"], key=lambda m: m["name"]):
        print(m["name"], m["digest"][:12], m["size"])
elif kind == "ps":
    ms = d.get("models", [])
    print("none" if not ms else " ".join(f"{m['name']} size={m['size']} vram={m.get('size_vram')} ctx={m.get('context_length')}" for m in ms))
elif kind == "show":
    mi = d.get("model_info", {})
    keys = [k for k in mi if k.endswith((".embedding_length", ".context_length", "general.architecture", "general.parameter_count", ".pooling_type"))]
    print("details", json.dumps(d.get("details", {})), "|", " ".join(f"{k}={mi[k]}" for k in sorted(keys)))
elif kind == "pull":
    print(d)
elif kind == "pretrained":
    for e in d:
        print(e.get("name"), e.get("version"), e.get("format"))
elif kind == "hf":
    for f in d:
        if f.get("type") == "file":
            print(f["path"], f.get("size"))
elif kind == "mlsettings":
    flat = {}
    def walk(o, p=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, p + "." + k if p else k)
        else:
            flat[p] = o
    walk(d)
    for k in sorted(flat):
        if any(s in k for s in ("trusted_connector", "connector", "model_access", "allow_registering_model_via", "max_model", "remote_inference", "model_auto", "native_memory", "jvm_heap", "only_run_on_ml_node", "allow_custom_deployment")):
            print(k, "=", flat[k])
```

`judge.py`, `docs.json`, `queries.txt` and `labels.json` are copies of 0022's (its "Bodies and filters"; `docs.json` keeps only `id` as the 4-digit suffix, `title` and `content`).
