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
    assert IndexMapping("documents", 2).template() == {
        "settings": {
            "index": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "knn": True,
                "default_pipeline": "documents-ingest",
                "search": {"default_pipeline": "documents-hybrid"},
                "analyze": {"max_token_count": 25000},
            }
        },
        "mappings": {
            "dynamic": "strict",
            "_meta": {"schema_version": 2},
            "properties": {
                "id": {"type": "keyword"},
                "client_id": {"type": "keyword"},
                "title": {"type": "text", "analyzer": "english"},
                "content": {"type": "text", "analyzer": "english"},
                "summary": {"type": "text", "index": False},
                "uses": {"type": "text", "index": False},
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


def test_the_clients_mapping_follows_the_design() -> None:
    plain = ["lowercase", "asciifolding"]
    prefix_subfield = {"type": "text", "analyzer": "name_prefix", "search_analyzer": "name_text"}
    name_field = {
        "type": "text",
        "analyzer": "name_text",
        "copy_to": "full_name",
        "fields": {"prefix": prefix_subfield},
    }

    assert IndexMapping("clients", 1).template() == {
        "settings": {
            "index": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "tokenizer": {
                        "non_alphanumeric": {"type": "pattern", "pattern": r"[^\p{L}\p{N}]+"},
                        "trigram": {
                            "type": "ngram",
                            "min_gram": 3,
                            "max_gram": 3,
                            "token_chars": ["letter", "digit"],
                        },
                    },
                    "filter": {"prefix": {"type": "edge_ngram", "min_gram": 2, "max_gram": 20}},
                    "analyzer": {
                        "email_parts": {
                            "type": "custom",
                            "tokenizer": "non_alphanumeric",
                            "filter": plain,
                        },
                        "email_prefix": {
                            "type": "custom",
                            "tokenizer": "non_alphanumeric",
                            "filter": [*plain, "prefix"],
                        },
                        "url_parts": {
                            "type": "custom",
                            "tokenizer": "non_alphanumeric",
                            "filter": plain,
                        },
                        "name_text": {"type": "custom", "tokenizer": "standard", "filter": plain},
                        "name_prefix": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": [*plain, "prefix"],
                        },
                        "trigram": {"type": "custom", "tokenizer": "trigram", "filter": plain},
                    },
                },
            }
        },
        "mappings": {
            "dynamic": "strict",
            "_meta": {"schema_version": 1},
            "properties": {
                "id": {"type": "keyword"},
                "first_name": name_field,
                "last_name": name_field,
                "full_name": {
                    "type": "text",
                    "analyzer": "name_text",
                    "fields": {
                        "prefix": prefix_subfield,
                        "trigram": {"type": "text", "analyzer": "trigram"},
                    },
                },
                "email": {
                    "type": "keyword",
                    "normalizer": "lowercase",
                    "fields": {
                        "parts": {"type": "text", "analyzer": "email_parts"},
                        "prefix": {
                            "type": "text",
                            "analyzer": "email_prefix",
                            "search_analyzer": "email_parts",
                        },
                        "trigram": {"type": "text", "analyzer": "trigram"},
                    },
                },
                "description": {"type": "text", "analyzer": "english"},
                "social_links": {"type": "text", "analyzer": "url_parts"},
            },
        },
    }


def test_the_mappings_are_found_from_their_files() -> None:
    assert (
        IndexMapping("client-emails", 1),
        IndexMapping("clients", 1),
        IndexMapping("documents", 2),
    ) == MAPPINGS


def test_find_mappings_reads_name_and_version_from_each_file_name(tmp_path: Path) -> None:
    for name in (
        "b.v1.json",
        "a-b.v12.json",
        "notes.txt",
        "Documents.v1.json",
        "documents.v0.json",
        "documents.v01.json",
        "documents.json",
        "documents.v1.json.bak",
        "documents_v1.json",
        "documents.v1.yaml",
    ):
        (tmp_path / name).write_text("{}", encoding="utf-8")

    assert find_mappings(tmp_path) == (IndexMapping("a-b", 12), IndexMapping("b", 1))


def test_find_mappings_fails_on_two_files_for_one_alias(tmp_path: Path) -> None:
    for name in ("documents.v1.json", "documents.v2.json", "clients.v1.json"):
        (tmp_path / name).write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError, match="alias documents") as raised:
        find_mappings(tmp_path)

    message = str(raised.value)
    assert "documents.v1.json" in message
    assert "documents.v2.json" in message
    assert "clients.v1.json" not in message
    assert "make clean" in message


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
    template = IndexMapping("documents", 2).template()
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
    assert auto_create_index_value(MAPPINGS) == "-client-emails*,-clients*,-documents*,+*"
    assert (
        auto_create_index_value((IndexMapping("client-emails", 1), IndexMapping("documents", 1)))
        == "-client-emails*,-documents*,+*"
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
