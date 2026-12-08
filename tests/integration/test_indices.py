import logging
from typing import Any
from uuid import uuid4

import pytest
from opensearchpy import AsyncOpenSearch, ConflictError, NotFoundError, RequestError

from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.cluster import AUTO_CREATE_SETTING
from tests.integration.helpers import RunSteps, alias_targets, client
from tests.logs import BOOTSTRAP, messages

INDICES = {
    "client-emails": "client-emails-v1",
    "clients": "clients-v1",
    "documents": "documents-v2",
}
VERSIONS = {"client-emails": 1, "clients": 1, "documents": 2}
EXPECTED_AUTO_CREATE = "-client-emails*,-clients*,-documents*,+*"


async def index_uuids(opensearch: AsyncOpenSearch) -> dict[str, str]:
    found = await opensearch.indices.get(index=",".join(INDICES.values()))
    return {index: body["settings"]["index"]["uuid"] for index, body in found.items()}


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
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    await run_steps()

    for alias, index in INDICES.items():
        assert await alias_targets(opensearch, alias) == [index]
    found = await opensearch.indices.get(index=",".join(INDICES.values()))
    for alias, index in INDICES.items():
        assert found[index]["mappings"]["dynamic"] == "strict"
        assert found[index]["mappings"]["_meta"] == {"schema_version": VERSIONS[alias]}
    documents = found["documents-v2"]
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
        assert (
            f"Created index {index} with alias {alias} at schema version {VERSIONS[alias]}"
            in logged
        )


async def test_a_second_run_creates_nothing_and_keeps_the_index_uuids(
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    await run_steps()
    before = await index_uuids(opensearch)
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    caplog.clear()

    await run_steps()

    assert await index_uuids(opensearch) == before
    logged = messages(caplog)
    for alias, index in INDICES.items():
        assert (
            f"Found index {index} behind alias {alias} at schema version {VERSIONS[alias]}"
            in logged
        )
    assert not any(message.startswith("Created index") for message in logged)


async def test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    await run_steps()
    assert await alias_targets(opensearch, "documents") == ["documents-v2"]
    body = document()

    await opensearch.create(
        index="documents", id=body["id"], body=body, params={"refresh": "wait_for"}
    )
    stored = await opensearch.get(index="documents", id=body["id"])

    assert stored["_index"] == "documents-v2"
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
    opensearch: AsyncOpenSearch, run_steps: RunSteps, alias: str, body: dict[str, Any]
) -> None:
    await run_steps()
    assert await alias_targets(opensearch, alias) == [INDICES[alias]]

    with pytest.raises(RequestError) as raised:
        await opensearch.create(index=alias, id=str(uuid4()), body=body | {"unexpected": "x"})

    assert raised.value.status_code == 400
    assert raised.value.error == "strict_dynamic_mapping_exception"


async def test_a_second_create_with_the_same_client_email_id_conflicts(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    await run_steps()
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
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    await run_steps()

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][AUTO_CREATE_SETTING] == EXPECTED_AUTO_CREATE
    assert f"Set cluster setting {AUTO_CREATE_SETTING} to {EXPECTED_AUTO_CREATE}" in messages(
        caplog
    )

    with pytest.raises(NotFoundError) as raised:
        await opensearch.index(index="documents-v999", body={"client_id": "x"})

    assert raised.value.status_code == 404
    assert AUTO_CREATE_SETTING in str(raised.value)
    assert not await opensearch.indices.exists(index="documents-v999")


@pytest.mark.usefixtures("without_the_auto_create_setting")
async def test_an_older_app_list_on_the_cluster_is_rewritten_and_logged(
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    older = "-client-emails*,-documents*,+*"
    await opensearch.cluster.put_settings(body={"persistent": {AUTO_CREATE_SETTING: older}})
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    await run_steps()

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][AUTO_CREATE_SETTING] == EXPECTED_AUTO_CREATE
    assert AUTO_CREATE_SETTING not in settings["transient"]
    assert (
        f"Rewrote cluster setting {AUTO_CREATE_SETTING} (persistent) from {older} to "
        f"{EXPECTED_AUTO_CREATE}" in messages(caplog)
    )


@pytest.mark.usefixtures("without_the_auto_create_setting")
async def test_an_app_list_with_an_unknown_entry_stops_startup_on_the_cluster(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    newer = EXPECTED_AUTO_CREATE.replace("+*", "-notes*,+*")
    await opensearch.cluster.put_settings(body={"persistent": {AUTO_CREATE_SETTING: newer}})

    with pytest.raises(StartupCheckError, match=r"-notes\*"):
        await run_steps()

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][AUTO_CREATE_SETTING] == newer
