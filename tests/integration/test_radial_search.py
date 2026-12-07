from typing import Any
from uuid import uuid4

import httpx
import pytest
from opensearchpy import AsyncOpenSearch

from app.bootstrap.checks import STEPS, StartupContext, run_startup_check
from app.config import Settings

QUERY = "utility bill"
MIN_SIMILARITY = 0.35
ABOVE_THE_BILL = 0.60
BELOW_THE_GARDEN_NOTES = -0.5
BILL_TITLE = "Electricity bill, March 2026"
BILL_CONTENT = (
    "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. "
    "Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. "
    "Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."
)
GARDEN_TITLE = "Garden maintenance notes"
GARDEN_PASSAGE = (
    "Trim the beech hedge back to shape in late summer and clear the clippings from the "
    "borders. Sow tomato and pepper seedlings indoors in early spring and harden them off "
    "before planting out."
)


async def run_steps(opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient) -> None:
    await run_startup_check(StartupContext(Settings(), opensearch, ollama=ollama), STEPS)


def document(title: str, content: str) -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "client_id": str(uuid4()),
        "title": title,
        "content": content,
        "summary": "A fixed summary sentence for the test.",
        "created_at": "2026-12-07T00:00:00Z",
    }


def lucene_score(similarity: float) -> float:
    return (1 + similarity) / 2


def lexical(text: str) -> dict[str, Any]:
    return {
        "multi_match": {
            "query": text,
            "fields": ["title^2", "content"],
            "minimum_should_match": "2<75%",
        }
    }


def hybrid(text: str, min_similarity: float) -> dict[str, Any]:
    return {
        "hybrid": {
            "queries": [
                lexical(text),
                {
                    "nested": {
                        "path": "embedding_chunks_vector",
                        "score_mode": "max",
                        "query": {
                            "neural": {
                                "embedding_chunks_vector.knn": {
                                    "query_text": text,
                                    "min_score": lucene_score(min_similarity),
                                }
                            }
                        },
                    }
                },
            ]
        }
    }


async def found(opensearch: AsyncOpenSearch, query: dict[str, Any]) -> list[str]:
    response = await opensearch.search(index="documents", body={"query": query})
    return [hit["_id"] for hit in response["hits"]["hits"]]


@pytest.mark.usefixtures("without_the_indices")
async def test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient
) -> None:
    await run_steps(opensearch, ollama)
    assert sorted(await opensearch.indices.get_alias(name="documents")) == ["documents-v1"]
    bill = document(BILL_TITLE, BILL_CONTENT)
    garden = document(GARDEN_TITLE, " ".join([GARDEN_PASSAGE] * 10))
    for body in (bill, garden):
        await opensearch.create(
            index="documents", id=body["id"], body=body, params={"refresh": "wait_for"}
        )

    assert await found(opensearch, lexical(QUERY)) == []
    assert await found(opensearch, hybrid(QUERY, MIN_SIMILARITY)) == [bill["id"]]
    assert await found(opensearch, hybrid(QUERY, ABOVE_THE_BILL)) == []
    assert sorted(await found(opensearch, hybrid(QUERY, BELOW_THE_GARDEN_NOTES))) == sorted(
        [bill["id"], garden["id"]]
    )
