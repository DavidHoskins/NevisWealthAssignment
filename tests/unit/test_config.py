from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Settings

ENV_EXAMPLE = Path(__file__).parents[2] / ".env.example"
CONTENT_HASH = "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"

DEFAULTS = {
    "opensearch_url": "http://opensearch:9200",
    "opensearch_startup_timeout_seconds": 120,
    "embedding_model_name": "huggingface/sentence-transformers/all-MiniLM-L6-v2",
    "embedding_model_version": "1.0.2",
    "embedding_model_content_hash": CONTENT_HASH,
    "embedding_model_deploy_timeout_seconds": 300,
    "ollama_url": "http://ollama:11434",
    "summary_model": "qwen2.5:1.5b",
    "summary_model_pull_timeout_seconds": 900,
    "log_level": "INFO",
}

pytestmark = pytest.mark.usefixtures("empty_environment")


def assert_rejected(variable: str) -> None:
    with pytest.raises(ValidationError) as caught:
        Settings()
    assert [error["loc"] for error in caught.value.errors()] == [(variable.lower(),)]


def test_defaults_follow_the_design() -> None:
    assert Settings().model_dump() == DEFAULTS


def test_values_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENSEARCH_URL", "https://search.example:9200")
    monkeypatch.setenv("OPENSEARCH_STARTUP_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("SUMMARY_MODEL", "llama3.2:1b")

    settings = Settings()

    assert settings.opensearch_url == "https://search.example:9200"
    assert settings.opensearch_startup_timeout_seconds == 2.5
    assert settings.summary_model == "llama3.2:1b"


def test_whitespace_around_a_name_is_removed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUMMARY_MODEL", " qwen2.5:1.5b ")

    assert Settings().summary_model == "qwen2.5:1.5b"


@pytest.mark.parametrize("variable", ["OPENSEARCH_URL", "OLLAMA_URL"])
@pytest.mark.parametrize(
    "value",
    [
        "ftp://opensearch:9200",
        "opensearch:9200",
        "http://",
        "",
        "http://opensearch:abc",
        "http://opensearch:99999",
        "http://opensearch:9200?pretty",
        "http://opensearch:9200#top",
    ],
)
def test_rejects_an_invalid_url(monkeypatch: pytest.MonkeyPatch, variable: str, value: str) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize("variable", ["OPENSEARCH_URL", "OLLAMA_URL"])
def test_whitespace_and_trailing_slashes_are_removed_from_a_url(
    monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    monkeypatch.setenv(variable, " http://opensearch:9200/ ")

    assert getattr(Settings(), variable.lower()) == "http://opensearch:9200"


@pytest.mark.parametrize(
    "variable",
    [
        "OPENSEARCH_STARTUP_TIMEOUT_SECONDS",
        "EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS",
        "SUMMARY_MODEL_PULL_TIMEOUT_SECONDS",
    ],
)
@pytest.mark.parametrize("value", ["0", "-1", "inf", "nan"])
def test_rejects_a_timeout_that_is_not_positive_and_finite(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize(
    "variable", ["EMBEDDING_MODEL_NAME", "EMBEDDING_MODEL_VERSION", "SUMMARY_MODEL"]
)
@pytest.mark.parametrize("value", ["", "   "])
def test_rejects_a_blank_name(monkeypatch: pytest.MonkeyPatch, variable: str, value: str) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize(
    "value", ["", "abc", "a" * 63, "g" * 64], ids=["empty", "short", "63-hex", "not-hex"]
)
def test_rejects_a_content_hash_that_is_not_sha256(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL_CONTENT_HASH", value)

    assert_rejected("EMBEDDING_MODEL_CONTENT_HASH")


def test_a_content_hash_is_stripped_and_lower_cased(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL_CONTENT_HASH", f" {CONTENT_HASH.upper()} ")

    assert Settings().embedding_model_content_hash == CONTENT_HASH


@pytest.mark.parametrize("value", ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
def test_log_level_accepts_each_standard_name(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("LOG_LEVEL", value)

    assert Settings().log_level == value


def test_log_level_is_trimmed_and_upper_cased(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", " debug ")

    assert Settings().log_level == "DEBUG"


@pytest.mark.parametrize("value", ["VERBOSE", "", "NOTSET", "WARN", "10"])
def test_rejects_an_invalid_log_level(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("LOG_LEVEL", value)

    assert_rejected("LOG_LEVEL")


def test_env_example_lists_every_setting_with_its_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lines = ENV_EXAMPLE.read_text().splitlines()
    variables = {name: value for name, _, value in (line.partition("=") for line in lines)}
    del variables["API_KEYS"]

    assert {name.lower() for name in variables} == set(Settings.model_fields)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    assert Settings().model_dump() == DEFAULTS
