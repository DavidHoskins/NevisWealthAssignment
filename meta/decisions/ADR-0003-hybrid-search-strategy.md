---
adr_id: ADR-0003
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [search, semantic-search, lexical-search, opensearch]
---

# ADR-0003: Lexical Search for Clients, Hybrid Search for Documents

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

The assignment names two different search behaviours:

- **Clients:** "NevisWealth" must match `john.doe@neviswealth.com`. This is
  case-insensitive matching on *part of a word* inside the email, plus name
  and description matching. Emails and names carry little meaning, so
  embeddings handle them badly.
- **Documents:** "address proof" must match documents that say "utility
  bill". The two share no words, so this needs semantic similarity.

Storage and search are in OpenSearch (ADR-0007). OpenSearch provides the
`hybrid` query and score normalisation natively.

**Gotcha:** the `standard` tokenizer splits `john.doe@neviswealth.com` into
`john.doe` and `neviswealth.com`, so a query for `neviswealth` would **not**
match. Email needs its own analyzer.

## Decision Drivers

- Both example queries from the brief must work
- Users expect exact keyword matches to rank highly
- Use the engine's own features rather than reimplementing them
- Simple and easy to explain

## Considered Options

1. **Vector search for everything** — one mechanism, but unreliable for email and name fragments
2. **Lexical search for everything plus synonym files** — predictable, but needs hand-written synonyms and won't generalise
3. **Per entity: lexical for clients, hybrid (BM25 + neural, combined in the engine) for documents**

## Decision

We will use option 3.

**Clients (`clients` index):** a lexical `bool.should` of named clauses
(exact email, whole words, word beginnings, typos, fragments inside words,
description), across:

- `email`: a `keyword` with a lowercase normaliser, for exact match, plus
  subfields:
  - `email.parts`: a `pattern` tokenizer that splits on non-alphanumeric
    characters, lowercased; "neviswealth" matches `neviswealth`
  - `email.prefix`: edge n-grams (word beginnings), so "neviswe" also matches
  - `email.trigram`: 3-character fragments, for matching in the middle of
    words
- `first_name`, `last_name`, `full_name`: `name_text` (`standard`
  tokenizer, lowercase, asciifolding) plus an edge-n-gram subfield;
  fuzziness `AUTO` for typos; `full_name.trigram` for fragments
- `description`: the `english` analyzer (stemming), weighted lower

Fragment clauses (`.trigram`, min and max 3, `operator: and`) match in the
middle of words ("wealth" → `neviswealth`) and are ranked lowest.

Clauses are named, so it's clear *how* each client matched (architecture
design, section 4.2).

**Documents (`documents` index):** OpenSearch's `hybrid` query with two
sub-queries:

- **Lexical:** BM25 `multi_match` on `title^2` and `content` (`english`
  analyzer)
- **Semantic:** a nested `neural` query on `embedding_chunks_vector`. OpenSearch
  embeds the query text with the deployed model (ADR-0004), and a document
  scores by its best chunk.

The two scores are combined by a **search pipeline** with a
`normalization-processor`: min-max normalisation, then a weighted
arithmetic mean (0.3 lexical / 0.7 semantic).

**Absolute relevance check:** min-max normalisation is relative (the best
result always scores 1.0), so the neural sub-query uses **radial search**
(`min_score`, from a configurable cosine threshold) to keep irrelevant
documents out. 0012 confirmed this works inside `hybrid` in OpenSearch
3.10.1 (approach A), so the fallback, a raw-score filter in the API using a
neural-only query, isn't needed. A cross-encoder re-rank was tried in 0022 and didn't pass
the brief's example (architecture design 4.4, D). LLM query expansion
(0023) wasn't built; 0045 embeds a generated uses line instead (ADR-0004),
which meets the example only some of the time.

**Merging:** `/search` runs the client and document queries in parallel and
merges the two lists with **reciprocal rank fusion** (`1/(60 + rank)`, ties
to clients). RRF uses positions, not scores, so BM25 scores and normalised
hybrid scores never need to be compared directly. The merge is fair because
both lists are already filtered for relevance.

## Consequences

### Positive

- Each kind of data is searched in the way that suits it. "NevisWealth" is handled by design; "address proof" isn't: MiniLM doesn't link it to a utility bill, and none of the fixes tried in 0022 did, and 0045's uses line does only when the summary model names the use: for the bill it did about 4 times in 10 in the 0045 probe, 6 of 6 in 0047's evaluation and 2 of 3 in 0050's (and not in 0050's smoke test). Since 0050 each phrase of the line is its own chunk, so a named use scores about 0.95 (open question 2)
- Relevance, typo handling, embedding and hybrid ranking all come from the engine
- No hand-maintained synonym lists

### Negative

- The relevance threshold needs calibrating against test data
- RRF interleaves the two types by position, so the very top of the list says nothing about absolute strength across types
- Analyzer choices (n-gram sizes, fuzziness) and hybrid weights need tuning; n-grams and trigrams make the index bigger

### Neutral

- The search pipeline is created at startup alongside the mappings (ADR-0004 bootstrap)
- Long documents are split into chunks by the ingest pipeline (ADR-0004)

## References

- `meta/decisions/ADR-0007-opensearch-single-store.md` — Store and indices
- `meta/decisions/ADR-0004-local-embedding-model.md` — Embeddings and pipelines
- `meta/decisions/ADR-0005-unified-search-response.md` — Merged response shape
