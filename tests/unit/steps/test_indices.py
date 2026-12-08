import logging
from typing import Any

import pytest
from opensearchpy import RequestError, TransportError

from app.bootstrap.indices import MAPPINGS, IndexMapping
from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.indices import ensure_index, ensure_indices
from tests.fakes import ContextFactory, FakeClusterFactory
from tests.logs import messages

INDEX_CASES = pytest.mark.parametrize(
    "mapping", MAPPINGS, ids=[mapping.alias for mapping in MAPPINGS]
)
DOCUMENTS = IndexMapping("documents", 2)


def index_body(
    mapping: IndexMapping, schema_version: int | None = None, *, with_alias: bool = True
) -> dict[str, Any]:
    body = mapping.definition()
    if not with_alias:
        body["aliases"] = {}
    if schema_version == 0:
        del body["mappings"]["_meta"]
    elif schema_version is not None:
        body["mappings"]["_meta"]["schema_version"] = schema_version
    return body


async def test_missing_indices_are_created_with_their_aliases(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")

    await ensure_indices(make_context(cluster))

    assert cluster.indices.created == [
        (mapping.index, mapping.definition()) for mapping in MAPPINGS
    ]
    info = messages(logs, logging.INFO)
    for mapping in MAPPINGS:
        assert (
            f"Created index {mapping.index} with alias {mapping.alias} "
            f"at schema version {mapping.version}" in info
        )


async def test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    for mapping in MAPPINGS:
        cluster.indices.add(mapping.index, mapping.definition())

    await ensure_indices(make_context(cluster))

    assert cluster.indices.created == []
    assert cluster.indices.reads == ["client-emails", "clients", "documents"]
    info = messages(logs, logging.INFO)
    for mapping in MAPPINGS:
        assert (
            f"Found index {mapping.index} behind alias {mapping.alias} "
            f"at schema version {mapping.version}" in info
        )


@INDEX_CASES
@pytest.mark.parametrize("state", ["other-version", "two-indices", "plain-index"])
async def test_an_alias_that_resolves_elsewhere_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    mapping: IndexMapping,
    state: str,
) -> None:
    cluster = fake_cluster("green")
    alias = mapping.alias
    if state == "plain-index":
        found = [alias]
        cluster.indices.add(alias, index_body(mapping, with_alias=False))
    else:
        other = f"{alias}-v{mapping.version + 1}"
        found = [other] if state == "other-version" else [mapping.index, other]
        for name in found:
            cluster.indices.add(name, index_body(mapping))

    with pytest.raises(StartupCheckError) as raised:
        await ensure_index(make_context(cluster), mapping)

    message = str(raised.value)
    assert alias in message
    assert all(name in message for name in found)
    assert mapping.index in message
    assert "make clean" in message
    assert cluster.indices.created == []


@INDEX_CASES
@pytest.mark.parametrize("newer", [True, False], ids=["next-version", "no-version"])
async def test_an_index_at_another_schema_version_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    mapping: IndexMapping,
    newer: bool,
) -> None:
    cluster = fake_cluster("green")
    schema_version = mapping.version + 1 if newer else 0
    cluster.indices.add(mapping.index, index_body(mapping, schema_version))

    with pytest.raises(StartupCheckError) as raised:
        await ensure_index(make_context(cluster), mapping)

    message = str(raised.value)
    assert mapping.index in message
    assert (f"schema version {schema_version}" if newer else "no schema version") in message
    assert f"expected {mapping.version}" in message
    assert "make clean" in message
    assert cluster.indices.created == []


async def test_an_index_created_by_a_racing_start_is_read_again_and_checked(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.created_elsewhere[DOCUMENTS.index] = DOCUMENTS.definition()

    await ensure_index(make_context(cluster), DOCUMENTS)

    assert cluster.indices.created == []
    assert cluster.indices.reads == ["documents", "documents"]
    info = messages(logs, logging.INFO)
    again = next(
        position
        for position, message in enumerate(info)
        if "already exists" in message and "reading it again" in message
    )
    assert info.index("Found index documents-v2 behind alias documents at schema version 2") > again


async def test_an_index_created_by_a_racing_start_at_another_version_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.created_elsewhere[DOCUMENTS.index] = index_body(DOCUMENTS, 3)

    with pytest.raises(StartupCheckError, match=r"documents-v2.*schema version 3.*expected 2"):
        await ensure_index(make_context(cluster), DOCUMENTS)

    assert cluster.indices.created == []


async def test_an_index_that_exists_without_its_alias_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.add(DOCUMENTS.index, index_body(DOCUMENTS, with_alias=False))

    with pytest.raises(StartupCheckError) as raised:
        await ensure_index(make_context(cluster), DOCUMENTS)

    message = str(raised.value)
    assert "documents-v2" in message
    assert "alias documents" in message
    assert "_aliases" in message
    assert len(cluster.indices.reads) == 2
    assert cluster.indices.created == []


async def test_an_opensearch_error_while_reading_an_alias_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    error = TransportError(500, "internal_server_error", {})
    cluster.errors["indices.get"] = error

    with pytest.raises(StartupCheckError, match=r"read the alias client-emails.*500") as raised:
        await ensure_indices(make_context(cluster))

    assert raised.value.__cause__ is error


async def test_an_opensearch_error_while_creating_an_index_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    error = RequestError(400, "mapper_parsing_exception", {})
    cluster.errors["indices.create"] = error

    with pytest.raises(StartupCheckError, match=r"create index client-emails-v1.*400") as raised:
        await ensure_indices(make_context(cluster))

    assert raised.value.__cause__ is error
