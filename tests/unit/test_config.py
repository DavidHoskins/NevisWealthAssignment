from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from app import config
from app.config import Settings
from tests.conftest import TEST_API_KEY

ENV_EXAMPLE = Path(__file__).parents[2] / ".env.example"
CONTENT_HASH = "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"

DEFAULTS = {
    "api_keys": (SecretStr(TEST_API_KEY),),
    "request_body_max_bytes": 262144,
    "opensearch_url": "http://opensearch:9200",
    "opensearch_startup_timeout_seconds": 120,
    "opensearch_request_timeout_seconds": 15,
    "embedding_model": "minilm",
    "embedding_model_name": "huggingface/sentence-transformers/all-MiniLM-L6-v2",
    "embedding_model_version": "1.0.2",
    "embedding_model_content_hash": CONTENT_HASH,
    "embedding_model_deploy_timeout_seconds": 300,
    "embedding_ollama_model": "bge-m3",
    "embedding_model_pull_timeout_seconds": 900,
    "health_check_timeout_seconds": 5,
    "ollama_url": "http://ollama:11434",
    "summary_model": "qwen2.5:1.5b",
    "summary_model_pull_timeout_seconds": 900,
    "summary_num_ctx": 8192,
    "summary_max_tokens": 150,
    "summary_temperature": 0.2,
    "summary_timeout_seconds": 110,
    "document_content_max_chars": 20000,
    "document_uses_expansion": True,
    "search_query_max_chars": 256,
    "search_query_max_terms": 10,
    "search_max_clients": 10,
    "search_max_documents": 10,
    "search_max_results": 20,
    "search_rrf_k": 60,
    "search_document_min_similarity": 0.35,
    "search_document_min_similarity_bge_m3": 0.375,
    "log_level": "INFO",
    "log_redact_fields": {
        "email": "mask",
        "first_name": "redact",
        "last_name": "redact",
        "full_name": "redact",
        "description": "redact",
        "social_links": "redact",
        "title": "redact",
        "content": "redact",
        "summary": "redact",
        "embedding_chunks": "redact",
        "q": "redact",
        "query": "redact",
        "query_text": "redact",
    },
    "log_redact_hmac_key": None,
}

pytestmark = pytest.mark.usefixtures("environment")


def assert_rejected(variable: str) -> None:
    with pytest.raises(ValidationError) as caught:
        Settings()
    assert [error["loc"] for error in caught.value.errors()] == [(variable.lower(),)]


def test_defaults_follow_the_design() -> None:
    assert Settings().model_dump() == DEFAULTS


def test_values_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENSEARCH_URL", "https://search.example:9200")
    monkeypatch.setenv("OPENSEARCH_STARTUP_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("OPENSEARCH_REQUEST_TIMEOUT_SECONDS", "7.5")
    monkeypatch.setenv("SUMMARY_MODEL", "llama3.2:1b")
    monkeypatch.setenv("HEALTH_CHECK_TIMEOUT_SECONDS", "0.5")
    monkeypatch.setenv("REQUEST_BODY_MAX_BYTES", "100000")
    monkeypatch.setenv("SUMMARY_NUM_CTX", "4096")
    monkeypatch.setenv("SUMMARY_MAX_TOKENS", "99")
    monkeypatch.setenv("SUMMARY_TEMPERATURE", "0.7")
    monkeypatch.setenv("SUMMARY_TIMEOUT_SECONDS", "30.5")
    monkeypatch.setenv("DOCUMENT_CONTENT_MAX_CHARS", "5000")
    monkeypatch.setenv("DOCUMENT_USES_EXPANSION", "false")

    settings = Settings()

    assert settings.document_uses_expansion is False
    assert settings.opensearch_url == "https://search.example:9200"
    assert settings.opensearch_startup_timeout_seconds == 2.5
    assert settings.opensearch_request_timeout_seconds == 7.5
    assert settings.summary_model == "llama3.2:1b"
    assert settings.health_check_timeout_seconds == 0.5
    assert settings.request_body_max_bytes == 100000
    assert settings.summary_num_ctx == 4096
    assert settings.summary_max_tokens == 99
    assert settings.summary_temperature == 0.7
    assert settings.summary_timeout_seconds == 30.5
    assert settings.document_content_max_chars == 5000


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
        "OPENSEARCH_REQUEST_TIMEOUT_SECONDS",
        "EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS",
        "HEALTH_CHECK_TIMEOUT_SECONDS",
        "SUMMARY_MODEL_PULL_TIMEOUT_SECONDS",
        "SUMMARY_TIMEOUT_SECONDS",
    ],
)
@pytest.mark.parametrize("value", ["0", "-1", "inf", "nan"])
def test_rejects_a_timeout_that_is_not_positive_and_finite(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize("value", ["0", "-1", "1.5", "abc", ""])
def test_rejects_a_body_limit_that_is_not_a_positive_integer(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("REQUEST_BODY_MAX_BYTES", value)

    assert_rejected("REQUEST_BODY_MAX_BYTES")


@pytest.mark.parametrize("value", ["0", "-1", "1.5", "abc", ""])
def test_rejects_a_content_cap_that_is_not_a_positive_integer(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("DOCUMENT_CONTENT_MAX_CHARS", value)

    assert_rejected("DOCUMENT_CONTENT_MAX_CHARS")


SEARCH_COUNTS = [
    "SEARCH_QUERY_MAX_CHARS",
    "SEARCH_QUERY_MAX_TERMS",
    "SEARCH_MAX_CLIENTS",
    "SEARCH_MAX_DOCUMENTS",
    "SEARCH_MAX_RESULTS",
    "SEARCH_RRF_K",
]


@pytest.mark.parametrize("variable", SEARCH_COUNTS)
@pytest.mark.parametrize("value", ["0", "-1", "1.5", "abc", ""])
def test_rejects_a_search_count_that_is_not_a_positive_integer(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize("value", ["-1.01", "1.01", "nan", "inf", "abc", ""])
def test_rejects_a_min_similarity_outside_minus_1_to_1(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("SEARCH_DOCUMENT_MIN_SIMILARITY", value)

    assert_rejected("SEARCH_DOCUMENT_MIN_SIMILARITY")


@pytest.mark.parametrize("value", ["-1", "1", "0"])
def test_a_min_similarity_from_minus_1_to_1_is_accepted(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("SEARCH_DOCUMENT_MIN_SIMILARITY", value)

    assert Settings().search_document_min_similarity == float(value)


def refused_cap(monkeypatch: pytest.MonkeyPatch, body_limit: str, cap: str | None) -> str:
    monkeypatch.setenv("REQUEST_BODY_MAX_BYTES", body_limit)
    if cap is not None:
        monkeypatch.setenv("DOCUMENT_CONTENT_MAX_CHARS", cap)
    with pytest.raises(ValidationError) as caught:
        Settings()
    [error] = caught.value.errors()
    assert error["loc"] == ("document_content_max_chars",)
    assert "document_content_max_chars" in str(caught.value)
    return str(caught.value)


def test_the_content_cap_must_fit_the_body_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCUMENT_CONTENT_MAX_CHARS", "21643")
    assert Settings().document_content_max_chars == 21643

    assert "REQUEST_BODY_MAX_BYTES" in refused_cap(monkeypatch, "262144", "21644")


def test_a_small_body_limit_refuses_the_default_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "REQUEST_BODY_MAX_BYTES" in refused_cap(monkeypatch, "1024", None)


def test_the_content_cap_must_fit_the_token_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REQUEST_BODY_MAX_BYTES", "1000000")
    monkeypatch.setenv("DOCUMENT_CONTENT_MAX_CHARS", "24800")
    assert Settings().document_content_max_chars == 24800

    message = refused_cap(monkeypatch, "1000000", "24801")

    assert "index.analyze.max_token_count" in message
    assert "REQUEST_BODY_MAX_BYTES" not in message


def test_the_token_limit_is_read_from_the_documents_mapping() -> None:
    assert config.documents_token_limit() == 25000


@pytest.mark.parametrize("variable", ["SUMMARY_NUM_CTX", "SUMMARY_MAX_TOKENS"])
@pytest.mark.parametrize("value", ["0", "-1", "1.5", "abc", ""])
def test_rejects_a_token_count_that_is_not_a_positive_integer(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    assert_rejected(variable)


@pytest.mark.parametrize("value", ["-0.1", "2.01", "nan", "inf", "abc", ""])
def test_rejects_a_temperature_outside_0_to_2(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("SUMMARY_TEMPERATURE", value)

    assert_rejected("SUMMARY_TEMPERATURE")


@pytest.mark.parametrize("value", ["0", "2"])
def test_a_temperature_of_0_or_2_is_accepted(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("SUMMARY_TEMPERATURE", value)

    assert Settings().summary_temperature == float(value)


@pytest.mark.parametrize("max_tokens", ["512", "600"])
def test_rejects_max_tokens_not_below_the_context(
    monkeypatch: pytest.MonkeyPatch, max_tokens: str
) -> None:
    monkeypatch.setenv("SUMMARY_NUM_CTX", "512")
    monkeypatch.setenv("SUMMARY_MAX_TOKENS", max_tokens)

    assert_rejected("SUMMARY_MAX_TOKENS")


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


def test_log_redact_fields_reads_names_and_strategies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_REDACT_FIELDS", " email:MASK, q ,Title:hash ")
    monkeypatch.setenv("LOG_REDACT_HMAC_KEY", "k")

    assert Settings().log_redact_fields == {"email": "mask", "q": "redact", "title": "hash"}


@pytest.mark.parametrize(
    "value", ["", " ", "email,,q", ":mask", "email:", "email:bogus", "email:mask:x", "email,EMAIL"]
)
def test_rejects_invalid_log_redact_fields(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("LOG_REDACT_FIELDS", value)

    assert_rejected("LOG_REDACT_FIELDS")


@pytest.mark.parametrize("key", [None, "", "  "], ids=["unset", "empty", "blank"])
def test_hash_needs_an_hmac_key(monkeypatch: pytest.MonkeyPatch, key: str | None) -> None:
    monkeypatch.setenv("LOG_REDACT_FIELDS", "email:hash")
    if key is not None:
        monkeypatch.setenv("LOG_REDACT_HMAC_KEY", key)

    assert_rejected("LOG_REDACT_HMAC_KEY")


def test_hash_with_an_hmac_key_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_REDACT_FIELDS", "email:hash")
    monkeypatch.setenv("LOG_REDACT_HMAC_KEY", "secret-7f3a")

    key = Settings().log_redact_hmac_key

    assert key is not None
    assert key.get_secret_value() == "secret-7f3a"


def test_a_blank_hmac_key_counts_as_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_REDACT_HMAC_KEY", "  ")

    assert Settings().log_redact_hmac_key is None


def test_the_hmac_key_is_never_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_REDACT_HMAC_KEY", "secret-7f3a")

    settings = Settings()

    assert settings.log_redact_hmac_key is not None
    assert "secret-7f3a" not in repr(settings)
    assert "secret-7f3a" not in str(settings.model_dump())


def test_api_keys_are_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_KEYS")

    assert_rejected("API_KEYS")


def test_api_keys_are_read_as_trimmed_comma_separated_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("API_KEYS", " key-1 , key-2 ")

    keys = Settings().api_keys

    assert [key.get_secret_value() for key in keys] == ["key-1", "key-2"]


def test_api_keys_can_be_passed_directly() -> None:
    keys = Settings(api_keys=(SecretStr("key-1"),)).api_keys

    assert [key.get_secret_value() for key in keys] == ["key-1"]


@pytest.mark.parametrize("value", ["", " ", "key-1,,key-2", "key-1,", "kéy-1", "two words"])
def test_rejects_invalid_api_keys(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("API_KEYS", value)

    assert_rejected("API_KEYS")


@pytest.mark.parametrize(
    "value",
    [
        (),
        (SecretStr(""),),
        (SecretStr("two words"),),
        (SecretStr("kéy-1"),),
        (SecretStr("key-1"), SecretStr("")),
    ],
    ids=["no-keys", "empty", "space", "non-ascii", "good-and-empty"],
)
def test_api_keys_passed_directly_are_checked_like_the_environment(
    monkeypatch: pytest.MonkeyPatch, value: tuple[SecretStr, ...]
) -> None:
    monkeypatch.setenv("API_KEYS", "")
    with pytest.raises(ValidationError) as from_environment:
        Settings()

    with pytest.raises(ValidationError) as caught:
        Settings(api_keys=value)

    [error] = caught.value.errors()
    assert error["loc"] == ("api_keys",)
    assert error["msg"] == from_environment.value.errors()[0]["msg"]
    assert "api_keys" in str(caught.value)
    assert "two words" not in str(caught.value)


def test_the_api_keys_are_never_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_KEYS", "marker-7f3a,other-7f3a")

    settings = Settings()

    assert len(settings.api_keys) == 2
    for key in ("marker-7f3a", "other-7f3a"):
        assert key not in repr(settings)
        assert key not in str(settings.model_dump())


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("OPENSEARCH_URL", "ftp://marker-7f3a"),
        ("LOG_LEVEL", "marker-7f3a"),
        ("EMBEDDING_MODEL_CONTENT_HASH", "marker-7f3a"),
        ("LOG_REDACT_FIELDS", "email:marker-7f3a"),
        ("API_KEYS", "marker-7f3a,"),
        ("API_KEYS", "marker-7f3a x"),
    ],
)
def test_a_settings_error_names_the_variable_but_not_the_value(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError) as caught:
        Settings()

    assert variable.lower() in str(caught.value)
    assert "marker-7f3a" not in str(caught.value).lower()


def test_env_example_lists_every_setting_with_its_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lines = ENV_EXAMPLE.read_text().splitlines()
    variables = {name: value for name, _, value in (line.partition("=") for line in lines)}

    assert {name.lower() for name in variables} == set(Settings.model_fields)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    placeholder = (SecretStr("replace-with-a-random-key"),)
    assert Settings().model_dump() == DEFAULTS | {"api_keys": placeholder}
