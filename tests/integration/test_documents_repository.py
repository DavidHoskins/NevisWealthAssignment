from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from opensearchpy import AsyncOpenSearch, TransportError

from app.repositories.documents import OpenSearchDocuments
from app.schemas.documents import Document
from app.services.errors import DependencyUnavailable
from tests.integration.helpers import RunSteps

DEFAULT_MAX_CHUNK_LIMIT = 100
USES = "Proof of payment, record of energy charges, proof of address."
PHRASES = ["Proof of payment", "record of energy charges", "proof of address"]


def cjk(length: int) -> str:
    return "".join(chr(0x4E00 + index % 2000) for index in range(length))


def one_letter_words(length: int) -> str:
    return " ".join("abcdefghij"[index % 10] for index in range((length + 1) // 2))


def document(title: str = "Quarterly energy statement", content: str | None = None) -> Document:
    return Document(
        id=str(uuid4()),
        client_id=str(uuid4()),
        title=title,
        content=content or "The electricity supply rate rose this month, so the debit changed.",
        created_at=datetime.now(UTC),
        summary="Energy statement",
    )


@pytest.fixture
async def documents(opensearch: AsyncOpenSearch, run_steps: RunSteps) -> OpenSearchDocuments:
    await run_steps()
    return OpenSearchDocuments(opensearch)


async def source_of(opensearch: AsyncOpenSearch, saved: Document) -> dict[str, Any]:
    stored = await opensearch.get(index="documents", id=saved.id)
    assert stored["_index"] == "documents-v2"
    source: dict[str, Any] = stored["_source"]
    return source


def assert_embedded(source: dict[str, Any]) -> list[str]:
    chunks: list[str] = source["embedding_chunks"]
    vectors = source["embedding_chunks_vector"]
    assert chunks
    assert len(vectors) == len(chunks)
    assert all(list(vector) == ["knn"] and len(vector["knn"]) == 384 for vector in vectors)
    return chunks


def assert_cause(error: DependencyUnavailable, status: int, error_type: str) -> None:
    cause = error.__cause__
    assert isinstance(cause, TransportError)
    assert (cause.status_code, cause.error) == (status, error_type)


@pytest.mark.usefixtures("documents")
async def test_the_documents_index_takes_the_token_limit_from_the_mapping(
    opensearch: AsyncOpenSearch,
) -> None:
    settings = await opensearch.indices.get_settings(index="documents")

    assert settings["documents-v2"]["settings"]["index"]["analyze"] == {"max_token_count": "25000"}


async def test_a_saved_document_has_chunks_and_vectors_and_is_found_at_once(
    opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
) -> None:
    saved = document()

    await documents.save(saved, USES)

    found = await opensearch.search(
        index="documents", body={"query": {"term": {"client_id": saved.client_id}}}
    )
    assert [hit["_id"] for hit in found["hits"]["hits"]] == [saved.id]
    source = await source_of(opensearch, saved)
    chunks = assert_embedded(source)
    assert chunks == [f"{saved.title}\n\n{saved.content}", *PHRASES]
    sent = saved.model_dump(mode="json")
    assert {name: source[name] for name in sent} == sent
    assert source["uses"] == PHRASES
    assert set(source) == set(sent) | {"uses", "embedding_chunks", "embedding_chunks_vector"}


async def test_a_document_saved_without_a_uses_line_has_no_uses_chunk(
    opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
) -> None:
    saved = document()

    await documents.save(saved, None)

    source = await source_of(opensearch, saved)
    assert assert_embedded(source) == [f"{saved.title}\n\n{saved.content}"]
    assert "uses" not in source


async def test_title_and_content_at_their_maximums_in_one_letter_words_are_stored(
    opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
) -> None:
    saved = document(one_letter_words(200), one_letter_words(20000))
    assert (len(saved.title), len(saved.content)) == (199, 19999)

    await documents.save(saved, USES)

    chunks = assert_embedded(await source_of(opensearch, saved))
    assert len(chunks) == 84 + len(PHRASES)
    assert max(len(chunk.split()) for chunk in chunks) <= 150


async def test_title_and_content_at_their_maximums_in_cjk_are_stored_with_the_tail_folded(
    opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
) -> None:
    saved = document(cjk(200), cjk(20000))

    await documents.save(saved, USES)

    chunks = assert_embedded(await source_of(opensearch, saved))
    assert chunks[-len(PHRASES) :] == PHRASES
    del chunks[-len(PHRASES) :]
    assert len(chunks) == DEFAULT_MAX_CHUNK_LIMIT, (
        "text_chunking's max_chunk_limit (default 100) folds the tail into the last chunk "
        "(known limitation, design 2.4); a different count means OpenSearch changed"
    )
    assert len(chunks[-1]) > 1000


async def test_a_failed_ingest_pipeline_is_dependency_unavailable_and_stores_nothing(
    opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
) -> None:
    saved = document(content=cjk(26000))

    with pytest.raises(DependencyUnavailable) as raised:
        await documents.save(saved, USES)

    assert type(raised.value) is DependencyUnavailable
    assert raised.value.dependency == "opensearch"
    assert_cause(raised.value, 500, "illegal_state_exception")
    assert not await opensearch.exists(index="documents", id=saved.id)


async def test_a_second_save_with_the_same_id_is_dependency_unavailable(
    opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
) -> None:
    saved = document()
    await documents.save(saved, USES)

    with pytest.raises(DependencyUnavailable) as raised:
        await documents.save(saved.model_copy(update={"title": "Another title"}), USES)

    assert type(raised.value) is DependencyUnavailable
    assert_cause(raised.value, 409, "version_conflict_engine_exception")
    assert (await source_of(opensearch, saved))["title"] == saved.title
