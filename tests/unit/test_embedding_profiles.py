from typing import Any

import pytest
from pydantic import ValidationError

from app.bootstrap.embedding import BGE_M3, MINILM, PROFILES, EmbeddingModel, EmbeddingProfile
from app.bootstrap.indices import MAPPINGS, IndexMapping, mappings_for
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE
from app.config import Settings
from app.services.search import search
from tests.fakes import FakeClients, FakeDocuments

pytestmark = pytest.mark.usefixtures("environment")


def knn_dimensions(body: dict[str, Any]) -> list[int]:
    found: list[int] = []

    def walk(properties: dict[str, Any]) -> None:
        for field in properties.values():
            if field.get("type") == "knn_vector":
                found.append(field["dimension"])
            walk(field.get("properties", {}))

    walk(body["mappings"]["properties"])
    return found


def documents_mapping(profile: EmbeddingProfile) -> IndexMapping:
    [mapping] = [mapping for mapping in mappings_for(profile) if mapping.alias == "documents"]
    return mapping


def test_each_model_has_a_profile() -> None:
    assert PROFILES == {"minilm": MINILM, "bge-m3": BGE_M3}
    assert (MINILM.dimension, MINILM.suffix, MINILM.remote) == (384, "", False)
    assert (BGE_M3.dimension, BGE_M3.suffix, BGE_M3.remote) == (1024, "-bge-m3", True)


def test_the_embedding_model_defaults_to_minilm() -> None:
    settings = Settings()

    assert settings.embedding_model == "minilm"
    assert settings.embedding_profile is MINILM
    assert settings.document_min_similarity == 0.35


@pytest.mark.parametrize("value", ["bge-m3", " BGE-M3 ", "Bge-M3"])
def test_bge_m3_is_chosen_by_the_setting(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL", value)

    settings = Settings()

    assert settings.embedding_model == "bge-m3"
    assert settings.embedding_profile is BGE_M3
    assert settings.document_min_similarity == 0.375


@pytest.mark.parametrize("value", ["", "mpnet", "bge_m3", "minilm,bge-m3"])
def test_rejects_another_embedding_model(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL", value)

    with pytest.raises(ValidationError) as caught:
        Settings()

    assert [error["loc"] for error in caught.value.errors()] == [("embedding_model",)]


def test_the_new_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBEDDING_OLLAMA_MODEL", " bge-m3:567m ")
    monkeypatch.setenv("EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS", "60.5")
    monkeypatch.setenv("SEARCH_DOCUMENT_MIN_SIMILARITY", "0.2")
    monkeypatch.setenv("SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3", "0.41")

    settings = Settings()

    assert settings.embedding_ollama_model == "bge-m3:567m"
    assert settings.embedding_model_pull_timeout_seconds == 60.5
    assert settings.document_min_similarity == 0.2
    assert Settings(embedding_model="bge-m3").document_min_similarity == 0.41


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("EMBEDDING_OLLAMA_MODEL", " "),
        ("EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS", "0"),
        ("EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS", "inf"),
        ("SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3", "1.5"),
        ("SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3", "nan"),
    ],
)
def test_rejects_an_invalid_new_setting(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError) as caught:
        Settings()

    assert [error["loc"] for error in caught.value.errors()] == [(variable.lower(),)]


def test_minilm_leaves_every_mapping_as_it_is() -> None:
    profiled = mappings_for(MINILM)

    assert [mapping.index for mapping in profiled] == [mapping.index for mapping in MAPPINGS]
    assert [mapping.definition() for mapping in profiled] == [
        mapping.definition() for mapping in MAPPINGS
    ]
    assert documents_mapping(MINILM).index == "documents-v2"


def test_bge_m3_changes_only_the_documents_index_name_dimension_and_pipelines() -> None:
    plain = {mapping.alias: mapping for mapping in MAPPINGS}
    documents = documents_mapping(BGE_M3)
    body = documents.definition()
    expected = plain["documents"].definition()
    expected["settings"]["index"]["default_pipeline"] = "documents-ingest-bge-m3"
    expected["settings"]["index"]["search"]["default_pipeline"] = "documents-hybrid-bge-m3"
    expected["mappings"]["properties"]["embedding_chunks_vector"]["properties"]["knn"][
        "dimension"
    ] = 1024

    assert documents.index == f"documents-bge-m3-v{plain['documents'].version}"
    assert documents.alias == "documents"
    assert body == expected
    assert knn_dimensions(body) == [1024]
    for mapping in mappings_for(BGE_M3):
        if mapping.alias != "documents":
            assert mapping == plain[mapping.alias]


def test_the_definition_can_leave_the_alias_out() -> None:
    documents = documents_mapping(BGE_M3)

    assert documents.definition(with_alias=False) == {
        key: value for key, value in documents.definition().items() if key != "aliases"
    }


@pytest.mark.parametrize(
    ("profile", "ingest", "search_pipeline"),
    [
        (MINILM, "documents-ingest", "documents-hybrid"),
        (BGE_M3, "documents-ingest-bge-m3", "documents-hybrid-bge-m3"),
    ],
    ids=["minilm", "bge-m3"],
)
def test_each_profile_names_its_pipelines(
    profile: EmbeddingProfile, ingest: str, search_pipeline: str
) -> None:
    ingest_pipeline = INGEST_PIPELINE.for_profile(profile)
    hybrid = SEARCH_PIPELINE.for_profile(profile)

    assert (ingest_pipeline.id, hybrid.id) == (ingest, search_pipeline)
    assert ingest_pipeline.label == f"ingest pipeline {ingest}"
    assert ingest_pipeline.path == f"_ingest/pipeline/{ingest}"
    assert hybrid.path == f"_search/pipeline/{search_pipeline}"
    assert ingest_pipeline.file == INGEST_PIPELINE.file
    assert ingest_pipeline.definition("m") == INGEST_PIPELINE.definition("m")
    assert hybrid.definition("m") == SEARCH_PIPELINE.definition("m")


def test_the_plain_pipelines_keep_their_ids() -> None:
    assert INGEST_PIPELINE.id == INGEST_PIPELINE.name == "documents-ingest"
    assert SEARCH_PIPELINE.id == SEARCH_PIPELINE.name == "documents-hybrid"


@pytest.mark.parametrize(("model", "threshold"), [("minilm", 0.3), ("bge-m3", 0.45)])
async def test_the_search_uses_the_active_models_threshold(
    model: EmbeddingModel, threshold: float
) -> None:
    settings = Settings(
        embedding_model=model,
        search_document_min_similarity=0.3,
        search_document_min_similarity_bge_m3=0.45,
    )
    documents = FakeDocuments()

    await search("utility bill", FakeClients(), documents, settings)

    assert documents.searches == [("utility bill", 10, threshold)]
