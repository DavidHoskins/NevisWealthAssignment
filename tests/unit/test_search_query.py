import pytest
from pydantic import ValidationError

from app.schemas.search import query_adapter

MAX_CHARS = 256
MAX_TERMS = 10


def valid(value: str, max_chars: int = MAX_CHARS, max_terms: int = MAX_TERMS) -> str:
    return query_adapter(max_chars, max_terms).validate_python(value)


def refused(value: str, max_chars: int = MAX_CHARS, max_terms: int = MAX_TERMS) -> str:
    with pytest.raises(ValidationError) as raised:
        valid(value, max_chars, max_terms)
    [error] = raised.value.errors()
    return error["msg"]


def test_q_is_nfkc_normalised_then_trimmed() -> None:
    assert valid("  \uff2e\uff45\uff56\uff49\uff53 \ufb01le\u2003") == "Nevis file"


def test_the_inside_of_q_is_kept() -> None:
    assert valid("John   Doe") == "John   Doe"


@pytest.mark.parametrize("value", ["a\x00b", "a\tb", "a\x7fb", "line\nbreak", "end\x1b", "\n"])
def test_a_control_character_is_refused(value: str) -> None:
    assert refused(value) == "Value error, must not contain control characters"


@pytest.mark.parametrize("value", ["", "   ", "\u3000", "\u200b", " \u200b\ufeff "])
def test_a_blank_q_is_refused(value: str) -> None:
    assert refused(value) == "String should have at least 1 character"


def test_q_at_the_character_limit_is_accepted() -> None:
    value = "a" * MAX_CHARS

    assert valid(f"  {value}  ") == value


def test_q_one_over_the_character_limit_is_refused() -> None:
    assert refused("a" * (MAX_CHARS + 1)) == f"String should have at most {MAX_CHARS} characters"


def test_the_character_limit_is_counted_after_nfkc() -> None:
    assert refused("\ufdfa", max_chars=5) == "String should have at most 5 characters"


def test_q_at_the_word_limit_is_accepted() -> None:
    value = " ".join(["word"] * MAX_TERMS)

    assert valid(value) == value


def test_q_one_over_the_word_limit_is_refused() -> None:
    value = " ".join(["word"] * (MAX_TERMS + 1))

    assert refused(value) == f"Value error, must have at most {MAX_TERMS} words"


def test_the_limits_come_from_the_arguments() -> None:
    assert valid("ab cd", max_chars=5, max_terms=2) == "ab cd"
    assert refused("ab cd e", max_chars=7, max_terms=2) == "Value error, must have at most 2 words"


def test_a_value_that_is_not_a_string_is_refused() -> None:
    with pytest.raises(ValidationError) as raised:
        query_adapter(MAX_CHARS, MAX_TERMS).validate_python(5)

    assert [error["msg"] for error in raised.value.errors()] == ["Input should be a valid string"]


def test_no_message_holds_the_value() -> None:
    for value in ("marker-7f3a\x00", "marker-7f3a " * 11, "marker-7f3a" * 30):
        with pytest.raises(ValidationError) as raised:
            valid(value)
        assert "marker-7f3a" not in str(raised.value)
        assert "marker-7f3a" not in str(raised.value.errors(include_input=False))
