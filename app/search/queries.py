from typing import Any

SUMMARY_FIELDS = ["id", "client_id", "title", "summary", "created_at"]
AT_LEAST_MOST_WORDS = "2<75%"


def _all_words(name: str, q: str, fields: list[str], boost: int, **options: Any) -> dict[str, Any]:
    return {
        "multi_match": {
            "query": q,
            "fields": fields,
            "operator": "and",
            **options,
            "boost": boost,
            "_name": name,
        }
    }


def client_query(q: str, size: int) -> dict[str, Any]:
    return {
        "size": size,
        "query": {
            "bool": {
                "should": [
                    {"term": {"email": {"value": q, "boost": 10, "_name": "exact_email"}}},
                    _all_words(
                        "token", q, ["email.parts", "full_name", "first_name", "last_name"], 5
                    ),
                    _all_words("prefix", q, ["email.prefix", "full_name.prefix"], 3),
                    _all_words(
                        "fuzzy",
                        q,
                        ["email.parts", "full_name"],
                        2,
                        fuzziness="AUTO",
                        prefix_length=1,
                        max_expansions=20,
                    ),
                    _all_words("infix", q, ["email.trigram", "full_name.trigram"], 1),
                    {
                        "match": {
                            "description": {
                                "query": q,
                                "minimum_should_match": AT_LEAST_MOST_WORDS,
                                "boost": 1,
                                "_name": "description",
                            }
                        }
                    },
                ],
                "minimum_should_match": 1,
            }
        },
        "sort": [{"_score": "desc"}, {"id": "asc"}],
        "track_scores": True,
    }


def lucene_score(similarity: float) -> float:
    return (1 + similarity) / 2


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
