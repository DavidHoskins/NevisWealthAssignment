import logging
from typing import Any
from uuid import uuid4

import httpx
import pytest
from opensearchpy import AsyncOpenSearch, ConflictError, NotFoundError, RequestError

from app.bootstrap.checks import STEPS, StartupCheckError, StartupContext, run_startup_check
from app.config import Settings

LOGGER = "app.bootstrap.checks"
INDICES = {
    "client-emails": "client-emails-v1",
    "clients": "clients-v1",
    "documents": "documents-v1",
}
AUTO_CREATE = "action.auto_create_index"
EXPECTED_AUTO_CREATE = "-client-emails*,-clients*,-documents*,+*"


async def run_steps(opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient) -> None:
    await run_startup_check(StartupContext(Settings(), opensearch, ollama=ollama), STEPS)


async def alias_targets(opensearch: AsyncOpenSearch, alias: str) -> list[str]:
    return sorted(await opensearch.indices.get_alias(name=alias))


async def index_uuids(opensearch: AsyncOpenSearch) -> dict[str, str]:
    found = await opensearch.indices.get(index=",".join(INDICES.values()))
    return {index: body["settings"]["index"]["uuid"] for index, body in found.items()}


def messages(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.name == LOGGER]


def client() -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@neviswealth.com",
        "description": "Retirement planning",
        "social_links": ["https://www.linkedin.com/in/johndoe"],
    }


def document() -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "client_id": str(uuid4()),
        "title": "Quarterly energy statement",
        "content": "The electricity supply rate rose this month, so the direct debit changed.",
        "summary": "Energy statement",
        "created_at": "2026-12-07T18:00:00Z",
    }


@pytest.mark.usefixtures("without_the_indices")
async def test_an_empty_cluster_gets_each_index_behind_its_alias_and_is_green(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)

    await run_steps(opensearch, ollama)

    for alias, index in INDICES.items():
        assert await alias_targets(opensearch, alias) == [index]
    found = await opensearch.indices.get(index=",".join(INDICES.values()))
    for index in INDICES.values():
        assert found[index]["mappings"]["dynamic"] == "strict"
        assert found[index]["mappings"]["_meta"] == {"schema_version": 1}
    documents = found["documents-v1"]
    settings = documents["settings"]["index"]
    assert settings["number_of_shards"] == "1"
    assert settings["number_of_replicas"] == "0"
    assert settings["knn"] == "true"
    assert settings["default_pipeline"] == "documents-ingest"
    assert settings["search"]["default_pipeline"] == "documents-hybrid"
    knn = documents["mappings"]["properties"]["embedding_chunks_vector"]["properties"]["knn"]
    assert knn["type"] == "knn_vector"
    assert knn["dimension"] == 384
    assert knn["method"]["name"] == "hnsw"
    assert knn["method"]["engine"] == "lucene"
    assert knn["method"]["space_type"] == "cosinesimil"
    assert found["client-emails-v1"]["mappings"]["properties"] == {"client_id": {"type": "keyword"}}
    assert (await opensearch.cluster.health())["status"] == "green"
    logged = messages(caplog)
    for alias, index in INDICES.items():
        assert f"Created index {index} with alias {alias} at schema version 1" in logged


async def test_a_second_run_creates_nothing_and_keeps_the_index_uuids(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await run_steps(opensearch, ollama)
    before = await index_uuids(opensearch)
    caplog.set_level(logging.INFO, logger=LOGGER)
    caplog.clear()

    await run_steps(opensearch, ollama)

    assert await index_uuids(opensearch) == before
    logged = messages(caplog)
    for alias, index in INDICES.items():
        assert f"Found index {index} behind alias {alias} at schema version 1" in logged
    assert not any(message.startswith("Created index") for message in logged)


async def test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors(
    opensearch: AsyncOpenSearch,
    ollama: httpx.AsyncClient,
) -> None:
    await run_steps(opensearch, ollama)
    assert await alias_targets(opensearch, "documents") == ["documents-v1"]
    body = document()

    await opensearch.create(
        index="documents", id=body["id"], body=body, params={"refresh": "wait_for"}
    )
    stored = await opensearch.get(index="documents", id=body["id"])

    assert stored["_index"] == "documents-v1"
    source = stored["_source"]
    chunks = source["embedding_chunks"]
    assert chunks
    vectors = source["embedding_chunks_vector"]
    assert len(vectors) == len(chunks)
    assert all(list(vector) == ["knn"] and len(vector["knn"]) == 384 for vector in vectors)
    assert "embedding_source" not in source


@pytest.mark.parametrize(
    ("alias", "body"),
    [
        ("documents", document()),
        ("client-emails", {"client_id": str(uuid4())}),
        ("clients", client()),
    ],
    ids=["documents", "client-emails", "clients"],
)
async def test_a_field_outside_the_mapping_is_rejected(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, alias: str, body: dict[str, Any]
) -> None:
    await run_steps(opensearch, ollama)
    assert await alias_targets(opensearch, alias) == [INDICES[alias]]

    with pytest.raises(RequestError) as raised:
        await opensearch.create(index=alias, id=str(uuid4()), body=body | {"unexpected": "x"})

    assert raised.value.status_code == 400
    assert raised.value.error == "strict_dynamic_mapping_exception"


async def test_a_second_create_with_the_same_client_email_id_conflicts(
    opensearch: AsyncOpenSearch,
    ollama: httpx.AsyncClient,
) -> None:
    await run_steps(opensearch, ollama)
    assert await alias_targets(opensearch, "client-emails") == ["client-emails-v1"]
    email = f"{uuid4().hex}@example.com"
    body = {"client_id": str(uuid4())}

    first = await opensearch.create(index="client-emails", id=email, body=body)
    assert first["result"] == "created"
    with pytest.raises(ConflictError) as raised:
        await opensearch.create(index="client-emails", id=email, body=body)

    assert raised.value.status_code == 409


@pytest.mark.usefixtures("without_the_auto_create_setting")
async def test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)

    await run_steps(opensearch, ollama)

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][AUTO_CREATE] == EXPECTED_AUTO_CREATE
    assert f"Set cluster setting {AUTO_CREATE} to {EXPECTED_AUTO_CREATE}" in messages(caplog)
    await opensearch.indices.delete(index="documents-v1")

    with pytest.raises(NotFoundError) as raised:
        await opensearch.index(index="documents", body={"client_id": "x"})

    assert raised.value.status_code == 404
    assert AUTO_CREATE in str(raised.value)
    assert not await opensearch.indices.exists(index="documents")


@pytest.mark.usefixtures("without_the_auto_create_setting")
async def test_an_older_app_list_on_the_cluster_is_rewritten_and_logged(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    older = "-client-emails*,-documents*,+*"
    await opensearch.cluster.put_settings(body={"persistent": {AUTO_CREATE: older}})
    caplog.set_level(logging.INFO, logger=LOGGER)

    await run_steps(opensearch, ollama)

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][AUTO_CREATE] == EXPECTED_AUTO_CREATE
    assert AUTO_CREATE not in settings["transient"]
    assert (
        f"Rewrote cluster setting {AUTO_CREATE} (persistent) from {older} to {EXPECTED_AUTO_CREATE}"
        in messages(caplog)
    )


@pytest.mark.usefixtures("without_the_auto_create_setting")
async def test_an_app_list_with_an_unknown_entry_stops_startup_on_the_cluster(
    opensearch: AsyncOpenSearch,
    ollama: httpx.AsyncClient,
) -> None:
    newer = EXPECTED_AUTO_CREATE.replace("+*", "-notes*,+*")
    await opensearch.cluster.put_settings(body={"persistent": {AUTO_CREATE: newer}})

    with pytest.raises(StartupCheckError, match=r"-notes\*"):
        await run_steps(opensearch, ollama)

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][AUTO_CREATE] == newer
