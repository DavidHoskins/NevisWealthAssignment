import re
from collections.abc import Callable
from typing import Any
from uuid import uuid4

import pytest
from opensearchpy import AsyncOpenSearch

from tests.integration.test_indices import alias_targets, run_steps

EMAIL_TRIGRAMS = [
    "joh",
    "ohn",
    "doe",
    "nev",
    "evi",
    "vis",
    "isw",
    "swe",
    "wea",
    "eal",
    "alt",
    "lth",
    "com",
]


async def clients_alias(opensearch: AsyncOpenSearch) -> None:
    await run_steps(opensearch)
    assert await alias_targets(opensearch, "clients") == ["clients-v1"]


async def analyze(opensearch: AsyncOpenSearch, analyzer: str, text: str) -> list[str]:
    found = await opensearch.indices.analyze(
        index="clients", body={"analyzer": analyzer, "text": text}
    )
    return [token["token"] for token in found["tokens"]]


async def save_client(opensearch: AsyncOpenSearch) -> dict[str, Any]:
    body = {
        "id": str(uuid4()),
        "first_name": "John",
        "last_name": "Doe",
        "email": f"john.doe.{uuid4().hex}@NevisWealth.com",
        "description": "Plans retirement and invests for the long term.",
        "social_links": ["https://www.linkedin.com/in/johndoe"],
    }
    await opensearch.create(
        index="clients", id=body["id"], body=body, params={"refresh": "wait_for"}
    )
    return body


async def hit_ids(opensearch: AsyncOpenSearch, query: dict[str, Any], client_id: str) -> list[str]:
    found = await opensearch.search(
        index="clients",
        body={"query": {"bool": {"must": [query], "filter": [{"ids": {"values": [client_id]}}]}}},
    )
    return [hit["_id"] for hit in found["hits"]["hits"]]


@pytest.mark.parametrize(
    ("analyzer", "text", "tokens"),
    [
        ("email_parts", "john.doe@neviswealth.com", ["john", "doe", "neviswealth", "com"]),
        (
            "email_prefix",
            "john.doe@neviswealth.com",
            [
                "jo",
                "joh",
                "john",
                "do",
                "doe",
                "ne",
                "nev",
                "nevi",
                "nevis",
                "nevisw",
                "neviswe",
                "neviswea",
                "nevisweal",
                "neviswealt",
                "neviswealth",
                "co",
                "com",
            ],
        ),
        ("url_parts", "linkedin.com/in/johndoe", ["linkedin", "com", "in", "johndoe"]),
        ("name_text", "José", ["jose"]),
        ("name_prefix", "José", ["jo", "jos", "jose"]),
        ("trigram", "neviswealth", ["nev", "evi", "vis", "isw", "swe", "wea", "eal", "alt", "lth"]),
        ("trigram", "john.doe@neviswealth.com", EMAIL_TRIGRAMS),
    ],
    ids=[
        "email_parts",
        "email_prefix",
        "url_parts",
        "name_text",
        "name_prefix",
        "trigram",
        "trigram-whole-email",
    ],
)
async def test_each_analyzer_gives_the_design_example(
    opensearch: AsyncOpenSearch, analyzer: str, text: str, tokens: list[str]
) -> None:
    await clients_alias(opensearch)

    assert await analyze(opensearch, analyzer, text) == tokens


async def test_trigram_fragments_stay_inside_words(opensearch: AsyncOpenSearch) -> None:
    await clients_alias(opensearch)

    email = await analyze(opensearch, "trigram", "john.doe@neviswealth.com")
    name = await analyze(opensearch, "trigram", "Mary-Jane O'Brien")

    assert email == EMAIL_TRIGRAMS
    assert name
    assert all(re.fullmatch(r"[a-z0-9]{3}", token) for token in email + name)


@pytest.mark.parametrize(
    "query",
    [
        lambda email: {"match": {"full_name": {"query": "John Doe", "operator": "and"}}},
        lambda email: {"term": {"email": email.upper()}},
        lambda email: {"match": {"email.parts": "NevisWealth"}},
        lambda email: {"match": {"email.prefix": "nevisw"}},
        lambda email: {"match": {"email.trigram": {"query": "wealth", "operator": "and"}}},
        lambda email: {"match": {"full_name.prefix": "jo"}},
        lambda email: {"match": {"full_name.trigram": {"query": "ohn", "operator": "and"}}},
        lambda email: {"match": {"description": "retirement planning"}},
        lambda email: {"match": {"social_links": "johndoe"}},
    ],
    ids=[
        "full_name",
        "email-term-upper-case",
        "email.parts",
        "email.prefix",
        "email.trigram",
        "full_name.prefix",
        "full_name.trigram",
        "description",
        "social_links",
    ],
)
async def test_a_saved_client_is_found_through_each_field(
    opensearch: AsyncOpenSearch, query: Callable[[str], dict[str, Any]]
) -> None:
    await clients_alias(opensearch)
    body = await save_client(opensearch)

    assert await hit_ids(opensearch, query(body["email"]), body["id"]) == [body["id"]]


@pytest.mark.parametrize(
    ("field", "text"),
    [("email.prefix", "nevisxyz"), ("full_name.prefix", "joxyz")],
)
async def test_a_prefix_field_is_searched_with_the_plain_analyzer(
    opensearch: AsyncOpenSearch, field: str, text: str
) -> None:
    await clients_alias(opensearch)
    body = await save_client(opensearch)

    assert await hit_ids(opensearch, {"match": {field: text}}, body["id"]) == []
