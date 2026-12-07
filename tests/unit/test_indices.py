from pathlib import Path

import pytest

from app.bootstrap.indices import (
    APP_AUTO_CREATE_FORM,
    MAPPINGS,
    IndexMapping,
    auto_create_index_value,
    find_mappings,
)
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE

EACH_MAPPING = pytest.mark.parametrize(
    "mapping", MAPPINGS, ids=[mapping.alias for mapping in MAPPINGS]
)


def test_the_documents_mapping_follows_the_design() -> None:
    assert IndexMapping("documents", 1).template() == {
        "settings": {
            "index": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "knn": True,
                "default_pipeline": "documents-ingest",
                "search": {"default_pipeline": "documents-hybrid"},
            }
        },
        "mappings": {
            "dynamic": "strict",
            "_meta": {"schema_version": 1},
            "properties": {
                "id": {"type": "keyword"},
                "client_id": {"type": "keyword"},
                "title": {"type": "text", "analyzer": "english"},
                "content": {"type": "text", "analyzer": "english"},
                "summary": {"type": "text", "index": False},
                "created_at": {"type": "date"},
                "embedding_chunks": {"type": "text", "index": False},
                "embedding_chunks_vector": {
                    "type": "nested",
                    "properties": {
                        "knn": {
                            "type": "knn_vector",
                            "dimension": 384,
                            "method": {
                                "name": "hnsw",
                                "engine": "lucene",
                                "space_type": "cosinesimil",
                            },
                        }
                    },
                },
            },
        },
    }


def test_the_client_emails_mapping_follows_the_design() -> None:
    assert IndexMapping("client-emails", 1).template() == {
        "settings": {"index": {"number_of_shards": 1, "number_of_replicas": 0}},
        "mappings": {
            "dynamic": "strict",
            "_meta": {"schema_version": 1},
            "properties": {"client_id": {"type": "keyword"}},
        },
    }


def test_the_mappings_are_found_from_their_files() -> None:
    assert (IndexMapping("client-emails", 1), IndexMapping("documents", 1)) == MAPPINGS


def test_find_mappings_reads_name_and_version_from_each_file_name(tmp_path: Path) -> None:
    for name in ("b.v1.json", "a-b.v12.json", "notes.txt"):
        (tmp_path / name).write_text("{}", encoding="utf-8")

    assert find_mappings(tmp_path) == (IndexMapping("a-b", 12), IndexMapping("b", 1))


def test_each_alias_has_one_mapping_file() -> None:
    aliases = [mapping.alias for mapping in MAPPINGS]

    assert len(aliases) == len(set(aliases))


@EACH_MAPPING
def test_each_mapping_has_the_common_settings_and_its_version(mapping: IndexMapping) -> None:
    template = mapping.template()

    assert template["settings"]["index"]["number_of_shards"] == 1
    assert template["settings"]["index"]["number_of_replicas"] == 0
    assert template["mappings"]["dynamic"] == "strict"
    assert template["mappings"]["_meta"]["schema_version"] == mapping.version
    assert mapping.file.name == f"{mapping.alias}.v{mapping.version}.json"


def test_the_index_is_named_after_its_alias_and_version() -> None:
    mapping = IndexMapping("documents", 1)

    assert mapping.index == "documents-v1"
    assert mapping.alias == "documents"


@EACH_MAPPING
def test_the_definition_is_the_template_with_its_alias(mapping: IndexMapping) -> None:
    assert mapping.definition() == mapping.template() | {"aliases": {mapping.alias: {}}}


def test_the_documents_mapping_uses_the_pipelines_and_maps_their_fields() -> None:
    template = IndexMapping("documents", 1).template()
    index_settings = template["settings"]["index"]
    properties = template["mappings"]["properties"]
    processors = INGEST_PIPELINE.template()["processors"]
    targets = [
        target
        for entry in processors
        for settings in entry.values()
        for target in settings.get("field_map", {}).values()
    ]
    [removed] = [entry["remove"]["field"] for entry in processors if "remove" in entry]

    assert index_settings["default_pipeline"] == INGEST_PIPELINE.name
    assert index_settings["search"]["default_pipeline"] == SEARCH_PIPELINE.name
    assert targets == ["embedding_chunks", "embedding_chunks_vector"]
    assert all(target in properties for target in targets)
    assert removed not in properties


def test_the_auto_create_value_denies_each_alias_then_allows_the_rest() -> None:
    assert auto_create_index_value(MAPPINGS) == "-client-emails*,-documents*,+*"
    assert (
        auto_create_index_value(
            (
                IndexMapping("client-emails", 1),
                IndexMapping("clients", 1),
                IndexMapping("documents", 1),
            )
        )
        == "-client-emails*,-clients*,-documents*,+*"
    )


@pytest.mark.parametrize(
    "value", ["+*", "-documents*,+*", "-client-emails*,-clients*,-documents*,+*"]
)
def test_the_app_form_matches_only_deny_entries_then_allow_all(value: str) -> None:
    assert APP_AUTO_CREATE_FORM.fullmatch(value)


@pytest.mark.parametrize(
    "value",
    [
        "true",
        "false",
        "-documents*",
        "+*,-documents*",
        "-documents*,+logs-*",
        "-documents,+*",
        "-Documents*,+*",
    ],
)
def test_the_app_form_rejects_any_other_value(value: str) -> None:
    assert APP_AUTO_CREATE_FORM.fullmatch(value) is None
