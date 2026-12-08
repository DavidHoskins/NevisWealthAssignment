import json
import unicodedata
from collections.abc import Mapping

import pytest
from pydantic import ValidationError

from app.schemas import documents
from app.schemas.documents import Document

DocumentCreate = documents.document_create_model(20000)

VALID = {"title": "Bill", "content": "Used 312 kWh."}
DECOMPOSED = "Jose\N{COMBINING ACUTE ACCENT}"
COMPOSED = "Jos\N{LATIN SMALL LETTER E WITH ACUTE}"
OMEGA = "\N{GREEK CAPITAL LETTER OMEGA WITH DASIA AND PERISPOMENI AND PROSGEGRAMMENI}"
EXPANDING = chr(0xFB2C)
EMOJI = "\N{GRINNING FACE}"
INVISIBLE = [
    "\N{ZERO WIDTH SPACE}",
    " \N{ZERO WIDTH SPACE}\N{WORD JOINER} ",
]
SIX_FIELDS = {"id", "client_id", "title", "content", "created_at", "summary"}


def create(**changes: object) -> documents.DocumentCreate:
    return DocumentCreate.model_validate(VALID | changes)


def refused(data: Mapping[str, object]) -> ValidationError:
    with pytest.raises(ValidationError) as caught:
        DocumentCreate.model_validate(data)
    return caught.value


def kinds(error: ValidationError) -> list[tuple[tuple[str | int, ...], str]]:
    return [(item["loc"], item["type"]) for item in error.errors()]


def assert_hidden(error: ValidationError, value: str) -> None:
    assert value not in str(error)
    assert value not in repr(error.errors(include_input=False))


def test_a_document_is_accepted_trimmed() -> None:
    document = create(title="  Bill  ", content="\nUsed 312 kWh.\n")

    assert isinstance(document, documents.DocumentCreate)
    assert document.title == "Bill"
    assert document.content == "Used 312 kWh."


@pytest.mark.parametrize(
    "changes",
    [{"title": "t" * 200}, {"content": "c" * 20000}, {"title": "t" * 200, "content": "c" * 20000}],
    ids=["title", "content", "both"],
)
def test_each_limit_is_accepted_at_its_maximum(changes: dict[str, str]) -> None:
    document = create(**changes)

    for field, value in changes.items():
        assert getattr(document, field) == value


@pytest.mark.parametrize(
    ("field", "value", "limit"),
    [("title", "t" * 190 + "marker-7f3a", 200), ("content", "c" * 19990 + "marker-7f3a", 20000)],
    ids=["title", "content"],
)
def test_each_limit_is_refused_one_over(field: str, value: str, limit: int) -> None:
    assert len(value) == limit + 1

    error = refused(VALID | {field: value})

    [item] = error.errors()
    assert (item["loc"], item["type"]) == ((field,), "string_too_long")
    assert item["msg"] == f"String should have at most {limit} characters"
    assert_hidden(error, "marker-7f3a")


def test_the_cap_comes_from_the_factory() -> None:
    small = documents.document_create_model(10)

    assert small.model_validate({"title": "t", "content": "c" * 10}).content == "c" * 10
    with pytest.raises(ValidationError) as caught:
        small.model_validate({"title": "t", "content": "c" * 11})
    assert kinds(caught.value) == [(("content",), "string_too_long")]
    schema = small.model_json_schema()
    assert schema["properties"]["content"]["maxLength"] == 10
    assert schema["properties"]["title"]["maxLength"] == 200
    assert schema["required"] == ["title", "content"]


@pytest.mark.parametrize(
    "value",
    ["", "   ", "\n\t", *INVISIBLE],
    ids=["empty", "spaces", "whitespace", "zero-width", "mixed-invisible"],
)
@pytest.mark.parametrize("field", ["title", "content"])
def test_blank_text_is_refused(field: str, value: str) -> None:
    assert kinds(refused(VALID | {field: value})) == [((field,), "string_too_short")]


@pytest.mark.parametrize("field", ["title", "content"])
def test_missing_fields_are_refused(field: str) -> None:
    data: dict[str, object] = {name: value for name, value in VALID.items() if name != field}

    assert kinds(refused(data)) == [((field,), "missing")]


def test_an_unknown_field_is_refused() -> None:
    error = refused(VALID | {"titel": "marker-7f3a"})

    assert kinds(error) == [(("titel",), "extra_forbidden")]
    assert_hidden(error, "marker-7f3a")


@pytest.mark.parametrize("value", [None, 42, ["marker-7f3a"]], ids=["null", "number", "list"])
@pytest.mark.parametrize("field", ["title", "content"])
def test_wrong_types_are_refused(field: str, value: object) -> None:
    error = refused(VALID | {field: value})

    assert kinds(error) == [((field,), "string_type")]
    assert_hidden(error, "marker-7f3a")


@pytest.mark.parametrize("field", ["title", "content"])
def test_text_is_nfc_normalised(field: str) -> None:
    stored = getattr(create(**{field: DECOMPOSED}), field)

    assert stored == COMPOSED
    assert unicodedata.is_normalized("NFC", stored)


def test_the_cap_counts_the_text_as_sent() -> None:
    decomposed = unicodedata.normalize("NFD", OMEGA)
    assert len(decomposed) == 4
    assert unicodedata.normalize("NFC", decomposed * 20000) == OMEGA * 20000

    assert create(content=OMEGA * 20000).content == OMEGA * 20000
    error = refused(VALID | {"content": decomposed * 20000})
    [item] = error.errors()
    assert (item["loc"], item["type"]) == (("content",), "string_too_long")
    assert item["msg"] == "String should have at most 20000 characters"


def test_the_cap_counts_the_text_after_nfc() -> None:
    assert len(unicodedata.normalize("NFC", EXPANDING)) == 3

    error = refused(VALID | {"content": EXPANDING * 7000})

    assert kinds(error) == [(("content",), "string_too_long")]


def test_surrounding_whitespace_is_not_counted() -> None:
    document = create(content="  \n" + "c" * 20000 + " \n")

    assert document.content == "c" * 20000


def test_the_largest_compact_body_fits_the_default_limit() -> None:
    body = json.dumps({"title": EMOJI * 200, "content": EMOJI * 20000}, separators=(",", ":"))

    assert len(body.encode()) == 242425 == 12 * (200 + 20000) + 25
    assert len(body.encode()) < 262144
    assert DocumentCreate.model_validate_json(body).content == EMOJI * 20000


def stored(**changes: object) -> Document:
    values: dict[str, object] = {
        "id": "d1",
        "client_id": "c1",
        "title": "Bill",
        "content": "Used 312 kWh.",
        "created_at": "2026-12-08T11:00:00+02:00",
        "summary": "An energy bill.",
    }
    return Document.model_validate(values | changes)


def test_document_dumps_the_six_fields() -> None:
    dumped = stored().model_dump(mode="json")

    assert set(dumped) == SIX_FIELDS
    assert dumped["created_at"] == "2026-12-08T09:00:00Z"
    assert json.loads(stored().model_dump_json()) == dumped


def test_a_naive_created_at_is_refused() -> None:
    with pytest.raises(ValidationError) as caught:
        stored(created_at="2026-12-08T09:00:00")

    assert kinds(caught.value) == [(("created_at",), "timezone_aware")]


def test_document_schema_requires_every_key() -> None:
    schema = Document.model_json_schema(mode="serialization")

    assert set(schema["required"]) == SIX_FIELDS
    assert set(schema["properties"]) == SIX_FIELDS
