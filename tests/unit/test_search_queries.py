from collections.abc import Iterator
from typing import Any

import pytest

from app.search.queries import client_query, document_query

Q = "marker-7f3a John"
ALLOWED = {"term", "match", "multi_match", "nested", "neural", "hybrid"}
QUERY_KEYS = ALLOWED | {"bool"}


def clauses(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    named: dict[str, dict[str, Any]] = {}
    for clause in body["query"]["bool"]["should"]:
        [(kind, spec)] = clause.items()
        inner = spec if kind == "multi_match" else next(iter(spec.values()))
        named[inner["_name"]] = {"kind": kind, **spec}
    return named


def query_types(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key in QUERY_KEYS:
                yield key
            yield from query_types(value)
    elif isinstance(node, list):
        for item in node:
            yield from query_types(item)


def places_of(
    node: object, text: str, path: tuple[object, ...] = ()
) -> Iterator[tuple[object, ...]]:
    if isinstance(node, dict):
        for key, value in node.items():
            assert key != text
            yield from places_of(value, text, (*path, key))
    elif isinstance(node, list):
        for index, item in enumerate(node):
            yield from places_of(item, text, (*path, index))
    elif isinstance(node, str) and text in node:
        assert node == text
        yield path


def test_the_client_query_has_the_six_named_clauses() -> None:
    body = client_query(Q, 7)

    assert body["size"] == 7
    assert body["query"]["bool"]["minimum_should_match"] == 1
    named = clauses(body)
    assert list(named) == ["exact_email", "token", "prefix", "fuzzy", "infix", "description"]
    assert named["exact_email"] == {
        "kind": "term",
        "email": {"value": Q, "boost": 10, "_name": "exact_email"},
    }
    assert named["token"] == {
        "kind": "multi_match",
        "query": Q,
        "fields": ["email.parts", "full_name", "first_name", "last_name"],
        "operator": "and",
        "boost": 5,
        "_name": "token",
    }
    assert named["prefix"] == {
        "kind": "multi_match",
        "query": Q,
        "fields": ["email.prefix", "full_name.prefix"],
        "operator": "and",
        "boost": 3,
        "_name": "prefix",
    }
    assert named["fuzzy"] == {
        "kind": "multi_match",
        "query": Q,
        "fields": ["email.parts", "full_name"],
        "operator": "and",
        "fuzziness": "AUTO",
        "prefix_length": 1,
        "max_expansions": 20,
        "boost": 2,
        "_name": "fuzzy",
    }
    assert named["infix"] == {
        "kind": "multi_match",
        "query": Q,
        "fields": ["email.trigram", "full_name.trigram"],
        "operator": "and",
        "boost": 1,
        "_name": "infix",
    }
    assert named["description"] == {
        "kind": "match",
        "description": {
            "query": Q,
            "minimum_should_match": "2<75%",
            "boost": 1,
            "_name": "description",
        },
    }


def test_clients_are_sorted_by_score_then_id_with_scores_kept() -> None:
    body = client_query(Q, 10)

    assert body["sort"] == [{"_score": "desc"}, {"id": "asc"}]
    assert body["track_scores"] is True


def test_fuzziness_is_only_on_the_fuzzy_clause() -> None:
    named = clauses(client_query(Q, 10))

    assert [name for name, spec in named.items() if "fuzziness" in str(spec)] == ["fuzzy"]


def test_the_document_query_is_a_top_level_hybrid() -> None:
    body = document_query(Q, 5, 0.35)

    assert body["size"] == 5
    assert body["_source"] == ["id", "client_id", "title", "summary", "created_at"]
    assert body["query"] == {
        "hybrid": {
            "queries": [
                {
                    "multi_match": {
                        "query": Q,
                        "fields": ["title^2", "content"],
                        "minimum_should_match": "2<75%",
                    }
                },
                {
                    "nested": {
                        "path": "embedding_chunks_vector",
                        "score_mode": "max",
                        "query": {
                            "neural": {
                                "embedding_chunks_vector.knn": {
                                    "query_text": Q,
                                    "min_score": 0.675,
                                }
                            }
                        },
                    }
                },
            ]
        }
    }


@pytest.mark.parametrize(("cosine", "score"), [(0.35, 0.675), (-1, 0), (1, 1), (0, 0.5)])
def test_the_similarity_becomes_a_lucene_score(cosine: float, score: float) -> None:
    body = document_query(Q, 5, cosine)

    knn = body["query"]["hybrid"]["queries"][1]["nested"]["query"]["neural"]
    assert knn["embedding_chunks_vector.knn"]["min_score"] == pytest.approx(score)


@pytest.mark.parametrize(
    "body", [client_query(Q, 10), document_query(Q, 10, 0.35)], ids=["clients", "documents"]
)
def test_only_the_allowed_query_types_are_used(body: dict[str, Any]) -> None:
    assert set(query_types(body["query"])) <= ALLOWED | {"bool"}
    assert "bool" not in set(query_types(document_query(Q, 10, 0.35)["query"]))


@pytest.mark.parametrize(
    "body", [client_query(Q, 10), document_query(Q, 10, 0.35)], ids=["clients", "documents"]
)
def test_q_is_only_ever_a_whole_string_value(body: dict[str, Any]) -> None:
    places = list(places_of(body, Q))

    assert places
    assert all(path[-1] in {"query", "value", "query_text"} for path in places)


def test_q_with_query_syntax_stays_a_value() -> None:
    hostile = '"} , "script": {"source": "x"} *?~ OR _all:'

    for body in (client_query(hostile, 10), document_query(hostile, 10, 0.35)):
        assert all(
            path[-1] in {"query", "value", "query_text"} for path in places_of(body, hostile)
        )
        assert "script" not in body["query"]
