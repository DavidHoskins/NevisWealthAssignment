from typing import Any
from uuid import uuid4

import pytest
from opensearchpy import AsyncOpenSearch

from app.config import Settings
from app.search.queries import document_query
from tests.integration.helpers import RunSteps, alias_targets

QUERY = "utility bill"
SIZE = 10
DEFAULT_MIN_SIMILARITY: float = Settings.model_fields["search_document_min_similarity"].default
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


def document(title: str, content: str) -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "client_id": str(uuid4()),
        "title": title,
        "content": content,
        "summary": "A fixed summary sentence for the test.",
        "created_at": "2026-12-07T00:00:00Z",
    }


def hybrid(min_similarity: float) -> dict[str, Any]:
    query: dict[str, Any] = document_query(QUERY, SIZE, min_similarity)["query"]
    return query


def keywords_only() -> dict[str, Any]:
    keywords: dict[str, Any] = hybrid(0.0)["hybrid"]["queries"][0]
    return keywords


async def found(opensearch: AsyncOpenSearch, query: dict[str, Any]) -> list[str]:
    response = await opensearch.search(index="documents", body={"query": query})
    return [hit["_id"] for hit in response["hits"]["hits"]]


@pytest.mark.usefixtures("without_the_indices")
async def test_the_document_query_returns_only_documents_above_the_default_threshold(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    await run_steps()
    assert await alias_targets(opensearch, "documents") == ["documents-v2"]
    bill = document(BILL_TITLE, BILL_CONTENT)
    garden = document(GARDEN_TITLE, " ".join([GARDEN_PASSAGE] * 10))
    for body in (bill, garden):
        await opensearch.create(
            index="documents", id=body["id"], body=body, params={"refresh": "wait_for"}
        )

    assert await found(opensearch, keywords_only()) == []
    assert await found(opensearch, hybrid(DEFAULT_MIN_SIMILARITY)) == [bill["id"]]
    assert await found(opensearch, hybrid(ABOVE_THE_BILL)) == []
    assert sorted(await found(opensearch, hybrid(BELOW_THE_GARDEN_NOTES))) == sorted(
        [bill["id"], garden["id"]]
    )
