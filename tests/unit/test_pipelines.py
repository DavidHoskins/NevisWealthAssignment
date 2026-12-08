from typing import Any

import pytest

from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE, Pipeline

PIPELINES = pytest.mark.parametrize(
    "pipeline", [INGEST_PIPELINE, SEARCH_PIPELINE], ids=["ingest", "search"]
)


def test_the_ingest_pipeline_file_follows_the_design() -> None:
    assert INGEST_PIPELINE.template() == {
        "description": "documents-ingest v3",
        "version": 3,
        "processors": [
            {"script": {"source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}},
            {
                "text_chunking": {
                    "algorithm": {"fixed_token_length": {"token_limit": 150, "overlap_rate": 0.2}},
                    "field_map": {"embedding_source": "embedding_chunks"},
                }
            },
            {
                "script": {
                    "source": "if (ctx.uses != null) { ctx.embedding_chunks.addAll(ctx.uses) }"
                }
            },
            {
                "text_embedding": {
                    "model_id": "<MODEL_ID>",
                    "field_map": {"embedding_chunks": "embedding_chunks_vector"},
                }
            },
            {"remove": {"field": "embedding_source"}},
        ],
    }


def test_the_search_pipeline_file_follows_the_design() -> None:
    assert SEARCH_PIPELINE.template() == {
        "description": "documents-hybrid v1",
        "version": 1,
        "request_processors": [{"neural_query_enricher": {"default_model_id": "<MODEL_ID>"}}],
        "phase_results_processors": [
            {
                "normalization-processor": {
                    "normalization": {"technique": "min_max"},
                    "combination": {
                        "technique": "arithmetic_mean",
                        "parameters": {"weights": [0.3, 0.7]},
                    },
                }
            }
        ],
    }


@pytest.mark.parametrize(
    ("pipeline", "version"), [(INGEST_PIPELINE, 3), (SEARCH_PIPELINE, 1)], ids=["ingest", "search"]
)
def test_each_pipeline_file_is_named_after_its_version(pipeline: Pipeline, version: int) -> None:
    assert pipeline.file.name == f"{pipeline.name}.v{version}.json"
    assert pipeline.template()["version"] == pipeline.version == version


def without_model_ids(pipeline: Pipeline, body: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            name: {key: value for key, value in settings.items() if key != pipeline.field}
            for name, settings in entry.items()
        }
        for entry in body[pipeline.processors]
    ]


@PIPELINES
def test_the_definition_fills_in_the_model_id(pipeline: Pipeline) -> None:
    template = pipeline.template()
    first = pipeline.definition("model-a")
    second = pipeline.definition("model-b")

    assert pipeline.model_ids(first) == ["model-a"]
    assert pipeline.model_ids(second) == ["model-b"]
    assert pipeline.model_ids(template) == ["<MODEL_ID>"]
    assert without_model_ids(pipeline, first) == without_model_ids(pipeline, template)
    assert {key: value for key, value in first.items() if key != pipeline.processors} == {
        key: value for key, value in template.items() if key != pipeline.processors
    }


@PIPELINES
def test_model_ids_of_a_body_without_the_processor_is_empty(pipeline: Pipeline) -> None:
    assert pipeline.model_ids({"version": 1}) == []


def test_the_label_and_path_name_the_pipeline() -> None:
    assert INGEST_PIPELINE.label == "ingest pipeline documents-ingest"
    assert INGEST_PIPELINE.path == "_ingest/pipeline/documents-ingest"
    assert SEARCH_PIPELINE.label == "search pipeline documents-hybrid"
    assert SEARCH_PIPELINE.path == "_search/pipeline/documents-hybrid"
