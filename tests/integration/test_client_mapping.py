import re
from typing import Any

import httpx
import pytest
from opensearchpy import AsyncOpenSearch

from tests.integration.test_indices import alias_targets, client, run_steps


async def clients_alias(opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient) -> None:
    await run_steps(opensearch, ollama)
    assert await alias_targets(opensearch, "clients") == ["clients-v1"]


async def analyze(opensearch: AsyncOpenSearch, analyzer: str, text: str) -> list[str]:
    found = await opensearch.indices.analyze(
        index="clients", body={"analyzer": analyzer, "text": text}
    )
    return [token["token"] for token in found["tokens"]]


async def save_client(opensearch: AsyncOpenSearch) -> dict[str, Any]:
    body = client() | {"description": "Plans retirement and invests for the long term."}
    await opensearch.create(index="clients", id=body["id"], body=body, params={"refresh": "true"})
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
        (
            "trigram",
            "john.doe@neviswealth.com",
            [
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
            ],
        ),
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
    opensearch: AsyncOpenSearch,
    ollama: httpx.AsyncClient,
    analyzer: str,
    text: str,
    tokens: list[str],
) -> None:
    await clients_alias(opensearch, ollama)

    assert await analyze(opensearch, analyzer, text) == tokens


async def test_trigram_fragments_stay_inside_words(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient
) -> None:
    await clients_alias(opensearch, ollama)

    tokens = await analyze(opensearch, "trigram", "Mary-Jane O'Brien")

    assert tokens
    assert all(re.fullmatch(r"[a-z0-9]{3}", token) for token in tokens)


@pytest.mark.parametrize(
    "query",
    [
        {"match": {"full_name": {"query": "John Doe", "operator": "and"}}},
        {"term": {"email": "JOHN.DOE@NEVISWEALTH.COM"}},
        {"match": {"email.parts": "NevisWealth"}},
        {"match": {"email.prefix": "nevisw"}},
        {"match": {"email.trigram": {"query": "wealth", "operator": "and"}}},
        {"match": {"full_name.prefix": "jo"}},
        {"match": {"full_name.trigram": {"query": "ohn", "operator": "and"}}},
        {"match": {"description": "retirement planning"}},
        {"match": {"social_links": "johndoe"}},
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
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, query: dict[str, Any]
) -> None:
    await clients_alias(opensearch, ollama)
    body = await save_client(opensearch)

    assert await hit_ids(opensearch, query, body["id"]) == [body["id"]]


@pytest.mark.parametrize(
    ("field", "text"),
    [("email.prefix", "nevisxyz"), ("full_name.prefix", "joxyz")],
)
async def test_a_prefix_field_is_searched_with_the_plain_analyzer(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, field: str, text: str
) -> None:
    await clients_alias(opensearch, ollama)
    body = await save_client(opensearch)

    assert await hit_ids(opensearch, {"match": {field: text}}, body["id"]) == []
