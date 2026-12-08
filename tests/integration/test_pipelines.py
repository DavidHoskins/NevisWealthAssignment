import logging
from typing import Any

import pytest
from opensearchpy import AsyncOpenSearch

from tests.integration.helpers import RunSteps
from tests.logs import BOOTSTRAP, messages

INGEST = "documents-ingest"
SEARCH = "documents-hybrid"
TITLE = "Quarterly energy statement"
WORDS = ["energy", "account", "supply", "electricity", "rate", "charge", "debit", "month"]


async def deployed_model_id(run_steps: RunSteps) -> str:
    context = await run_steps()
    assert context.embedding_model_id is not None
    return context.embedding_model_id


async def stored(opensearch: AsyncOpenSearch) -> tuple[dict[str, Any], dict[str, Any]]:
    ingest = await opensearch.ingest.get_pipeline(id=INGEST)
    search = await opensearch.search_pipeline.get(id=SEARCH)
    return ingest[INGEST], search[SEARCH]


def settings_of(processors: list[dict[str, Any]], processor: str) -> list[dict[str, Any]]:
    return [entry[processor] for entry in processors if processor in entry]


@pytest.mark.usefixtures("without_the_pipelines")
async def test_an_empty_cluster_gets_both_pipelines_at_their_versions_with_the_deployed_model(
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    model_id = await deployed_model_id(run_steps)

    ingest, search = await stored(opensearch)
    assert ingest["version"] == 3
    [embedding] = settings_of(ingest["processors"], "text_embedding")
    assert embedding["model_id"] == model_id
    assert search["version"] == 1
    [enricher] = settings_of(search["request_processors"], "neural_query_enricher")
    assert enricher["default_model_id"] == model_id
    [normalization] = settings_of(search["phase_results_processors"], "normalization-processor")
    assert normalization["combination"]["parameters"]["weights"] == [0.3, 0.7]
    logged = messages(caplog)
    assert f"Created ingest pipeline {INGEST} version 3 with model {model_id}" in logged
    assert f"Created search pipeline {SEARCH} version 1 with model {model_id}" in logged


async def test_a_second_run_leaves_both_pipelines_untouched(
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    await run_steps()
    before = await stored(opensearch)
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    caplog.clear()

    model_id = await deployed_model_id(run_steps)

    assert await stored(opensearch) == before
    logged = messages(caplog)
    assert f"Found ingest pipeline {INGEST} at version 3 with model {model_id}" in logged
    assert f"Found search pipeline {SEARCH} at version 1 with model {model_id}" in logged
    assert not any(message.startswith("Created") for message in logged)


async def test_simulating_the_ingest_pipeline_on_a_400_word_document_gives_chunks_and_vectors(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    await run_steps()
    content = " ".join(WORDS[i % len(WORDS)] for i in range(400))

    result = await opensearch.ingest.simulate(
        id=INGEST, body={"docs": [{"_source": {"title": TITLE, "content": content}}]}
    )

    source = result["docs"][0]["doc"]["_source"]
    chunks = [chunk.split() for chunk in source["embedding_chunks"]]
    assert all(len(chunk) <= 150 for chunk in chunks)
    assert [len(chunk) for chunk in chunks] == [150, 150, 150, 43]
    assert chunks[1][:30] == chunks[0][-30:]
    assert source["embedding_chunks"][0].startswith(f"{TITLE}\n\n")
    vectors = source["embedding_chunks_vector"]
    assert len(vectors) == len(chunks)
    assert all(list(vector) == ["knn"] and len(vector["knn"]) == 384 for vector in vectors)
    assert "embedding_source" not in source


async def test_the_ingest_pipeline_embeds_each_uses_phrase_as_one_more_chunk(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    await run_steps()
    content = " ".join(WORDS[i % len(WORDS)] for i in range(400))
    uses = ["Proof of payment", "proof of address", "billing information"]

    result = await opensearch.ingest.simulate(
        id=INGEST, body={"docs": [{"_source": {"title": TITLE, "content": content, "uses": uses}}]}
    )

    source = result["docs"][0]["doc"]["_source"]
    chunks = source["embedding_chunks"]
    assert [len(chunk.split()) for chunk in chunks[:-3]] == [150, 150, 150, 43]
    assert chunks[-3:] == uses
    vectors = source["embedding_chunks_vector"]
    assert len(vectors) == 7
    assert all(len(vector["knn"]) == 384 for vector in vectors)
    assert source["uses"] == uses
