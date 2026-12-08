import json
import unicodedata

import pytest
from pydantic import ValidationError

from app.schemas.clients import Client, ClientCreate, email_key

VALID = {"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com"}
MAX_EMAIL = "a" * 64 + "@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 57 + ".com"
OVER_EMAIL = "a" * 64 + "@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 58 + ".com"
MAX_LINK = "https://x.com/" + "a" * 2034
OVER_LINK = MAX_LINK + "a"
TEN_LINKS = [f"https://x.com/{index}" for index in range(10)]
ELEVENTH_LINK = "https://eleventh.example/over-the-limit"
DECOMPOSED = "José"
COMPOSED = "José"
FULLWIDTH_J = "\N{FULLWIDTH LATIN SMALL LETTER J}"
FULLWIDTH_X = "\N{FULLWIDTH LATIN SMALL LETTER X}"
ZERO_WIDTH_SPACE = "\N{ZERO WIDTH SPACE}"
LIGATURE = "\N{ARABIC LIGATURE SALLALLAHOU ALAYHE WASALLAM}"
IOTA_PRECOMPOSED = "\N{GREEK SMALL LETTER IOTA WITH DIALYTIKA AND TONOS}"
IOTA_COMBINING = "\N{GREEK CAPITAL LETTER IOTA WITH DIALYTIKA}\N{COMBINING ACUTE ACCENT}"
EMAIL_KEYS = [
    pytest.param("John.Doe@NevisWealth.COM", "john.doe@neviswealth.com", id="case"),
    pytest.param(
        f"{DECOMPOSED}@NevisWealth.COM", f"{COMPOSED.lower()}@neviswealth.com", id="decomposed"
    ),
    pytest.param(f"{FULLWIDTH_J}ane@x.com", "jane@x.com", id="fullwidth-local"),
    pytest.param(f"jane@{FULLWIDTH_X}.com", "jane@x.com", id="fullwidth-domain"),
    pytest.param("straße@x.com", "strasse@x.com", id="sharp-s"),
    pytest.param("STRASSE@x.com", "strasse@x.com", id="upper-ss"),
    pytest.param("zoe@bücher.de", "zoe@bücher.de", id="idn-unicode"),
    pytest.param("zoe@XN--BCHER-KVA.DE", "zoe@bücher.de", id="idn-punycode"),
    pytest.param(f"{IOTA_PRECOMPOSED}@x.com", f"{IOTA_PRECOMPOSED}@x.com", id="iota-precomposed"),
    pytest.param(f"{IOTA_COMBINING}@x.com", f"{IOTA_PRECOMPOSED}@x.com", id="iota-combining"),
]
INVALID_EMAILS = [
    "not-an-email",
    "jane.doe@",
    "@neviswealth.com",
    "jane doe@neviswealth.com",
    "Jane Doe <jane.doe@neviswealth.com>",
    "jane.doe@localhost",
    '"jane"@neviswealth.com',
]
INVALID_LINKS = [
    "ftp://neviswealth.com",
    "javascript:alert(1)",
    "linkedin.com/in/johndoe",
    "https:///johndoe",
    "http://",
    "http://nevis wealth.com",
    "\x00https://x.com/",
    "ht\ttps://x.com/",
    "https://x.com/a\nb",
    f"https://x.com/{ZERO_WIDTH_SPACE}",
    "https://evil.com\\@good.com/",
    "https://x.com/a\\b",
    "https://x.com/a\N{NO-BREAK SPACE}b",
    "https://[::1]/",
]
INVISIBLE = [
    ZERO_WIDTH_SPACE,
    f" {ZERO_WIDTH_SPACE}\N{WORD JOINER} ",
    "\N{ZERO WIDTH NO-BREAK SPACE}",
]
INVALID = [
    pytest.param({"first_name": "f" * 101}, "f" * 101, id="long-first-name"),
    pytest.param({"last_name": "l" * 101}, "l" * 101, id="long-last-name"),
    pytest.param({"email": OVER_EMAIL}, OVER_EMAIL, id="long-email"),
    pytest.param({"description": "d" * 2001}, "d" * 2001, id="long-description"),
    pytest.param({"social_links": [OVER_LINK]}, OVER_LINK, id="long-link"),
    pytest.param({"social_links": [*TEN_LINKS, ELEVENTH_LINK]}, ELEVENTH_LINK, id="eleven-links"),
    *(pytest.param({"email": email}, email, id=f"email-{email}") for email in INVALID_EMAILS),
    *(pytest.param({"social_links": [link]}, link, id=f"link-{link}") for link in INVALID_LINKS),
    pytest.param(
        {"emial": "jane.doe@neviswealth.com"}, "jane.doe@neviswealth.com", id="unknown-field"
    ),
]


def create(**changes: object) -> ClientCreate:
    return ClientCreate.model_validate(VALID | changes)


def refused(changes: dict[str, object]) -> ValidationError:
    with pytest.raises(ValidationError) as caught:
        ClientCreate.model_validate(VALID | changes)
    return caught.value


def test_a_minimal_client_is_accepted() -> None:
    client = create()

    assert client.first_name == "John"
    assert client.last_name == "Doe"
    assert client.email == "john.doe@neviswealth.com"
    assert client.description is None
    assert client.social_links == []


@pytest.mark.parametrize(
    ("field", "value", "length"),
    [
        ("first_name", "f" * 100, 100),
        ("last_name", "l" * 100, 100),
        ("email", MAX_EMAIL, 254),
        ("description", "d" * 2000, 2000),
        ("social_links", TEN_LINKS, 10),
        ("social_links", [MAX_LINK], 1),
    ],
    ids=["first-name", "last-name", "email", "description", "ten-links", "long-link"],
)
def test_each_limit_is_accepted_at_its_maximum(field: str, value: object, length: int) -> None:
    kept = getattr(create(**{field: value}), field)

    assert kept == value
    assert len(kept) == length


@pytest.mark.parametrize(
    ("changes", "loc", "error_type"),
    [
        ({"first_name": "f" * 101}, ("first_name",), "string_too_long"),
        ({"last_name": "l" * 101}, ("last_name",), "string_too_long"),
        ({"email": OVER_EMAIL}, ("email",), "string_too_long"),
        ({"description": "d" * 2001}, ("description",), "string_too_long"),
        ({"social_links": [*TEN_LINKS, ELEVENTH_LINK]}, ("social_links",), "too_long"),
        ({"social_links": [OVER_LINK]}, ("social_links", 0), "string_too_long"),
    ],
    ids=["first-name", "last-name", "email", "description", "eleven-links", "long-link"],
)
def test_each_limit_is_refused_one_over(
    changes: dict[str, object], loc: tuple[str | int, ...], error_type: str
) -> None:
    errors = refused(changes).errors()

    assert [(error["loc"], error["type"]) for error in errors] == [(loc, error_type)]


@pytest.mark.parametrize(
    "value",
    ["", "   ", " \t\n", *INVISIBLE],
    ids=["empty", "spaces", "whitespace", "zero-width", "mixed-invisible", "bom"],
)
@pytest.mark.parametrize("field", ["first_name", "last_name"])
def test_blank_names_are_refused(field: str, value: str) -> None:
    errors = refused({field: value}).errors()

    assert [(error["loc"], error["type"]) for error in errors] == [((field,), "string_too_short")]


@pytest.mark.parametrize("value", ["\x00", "Jo\x00hn", "Jo\nhn", "Jo\x7fhn"])
@pytest.mark.parametrize("field", ["first_name", "last_name"])
def test_names_with_control_characters_are_refused(field: str, value: str) -> None:
    errors = refused({field: value}).errors()

    assert [(error["loc"], error["msg"]) for error in errors] == [
        ((field,), "Value error, must not contain control characters")
    ]


@pytest.mark.parametrize("field", ["first_name", "last_name", "email"])
def test_required_fields_are_required(field: str) -> None:
    data = {name: value for name, value in VALID.items() if name != field}

    with pytest.raises(ValidationError) as caught:
        ClientCreate.model_validate(data)

    assert [(error["loc"], error["type"]) for error in caught.value.errors()] == [
        ((field,), "missing")
    ]


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_invalid_emails_are_refused(email: str) -> None:
    errors = refused({"email": email}).errors()

    assert [(error["loc"], error["msg"]) for error in errors] == [
        (("email",), "Value error, must be a valid email address")
    ]


@pytest.mark.parametrize("link", [*INVALID_LINKS, ""])
def test_invalid_links_are_refused(link: str) -> None:
    errors = refused({"social_links": [link]}).errors()

    assert [(error["loc"], error["msg"]) for error in errors] == [
        (("social_links", 0), "Value error, must be an http(s) URL with a host")
    ]


@pytest.mark.parametrize("field", ["first_name", "last_name", "description"])
def test_text_must_be_a_string(field: str) -> None:
    errors = refused({field: 5}).errors()

    assert [(error["loc"], error["type"]) for error in errors] == [((field,), "string_type")]


@pytest.mark.parametrize("value", [None, "https://x.com/johndoe"], ids=["null", "string"])
def test_social_links_must_be_a_list(value: object) -> None:
    errors = refused({"social_links": value}).errors()

    assert [(error["loc"], error["type"]) for error in errors] == [(("social_links",), "list_type")]


def test_an_unknown_field_is_refused() -> None:
    errors = refused({"emial": "jane.doe@neviswealth.com"}).errors()

    assert [(error["loc"], error["type"]) for error in errors] == [(("emial",), "extra_forbidden")]


def test_strings_are_trimmed() -> None:
    client = create(
        first_name=" \tJohn ",
        last_name="\t Doe\t",
        email="  john.doe@neviswealth.com\t",
        description=" \tA long-standing client.\t ",
        social_links=["\t https://x.com/johndoe  "],
    )

    assert client.model_dump() == {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@neviswealth.com",
        "description": "A long-standing client.",
        "social_links": ["https://x.com/johndoe"],
    }


@pytest.mark.parametrize(
    "email",
    [
        "John.Doe@NevisWealth.COM",
        f"{DECOMPOSED}@NevisWealth.COM",
        f"{FULLWIDTH_J}ane@{FULLWIDTH_X}.com",
    ],
    ids=["case", "decomposed", "fullwidth"],
)
def test_the_email_is_kept_as_sent(email: str) -> None:
    assert create(email=email).email == email


@pytest.mark.parametrize(("email", "key"), EMAIL_KEYS)
def test_the_email_key_folds_equivalent_addresses(email: str, key: str) -> None:
    assert email_key(email) == key


@pytest.mark.parametrize(("email", "key"), EMAIL_KEYS)
def test_the_email_key_is_idempotent(email: str, key: str) -> None:
    assert email_key(email_key(email)) == email_key(email)


def email_with_key_bytes(size: int) -> str:
    email = LIGATURE * 15 + "a" * (size - 501) + "@x.com"
    assert len(email_key(email).encode()) == size
    return email


def test_an_email_whose_key_is_at_the_id_limit_is_accepted() -> None:
    email = email_with_key_bytes(512)

    assert create(email=email).email == email


def test_an_email_whose_key_is_one_byte_over_the_id_limit_is_refused() -> None:
    errors = refused({"email": email_with_key_bytes(513)}).errors()

    assert [(error["loc"], error["msg"]) for error in errors] == [
        (("email",), "Value error, must be a valid email address")
    ]


def test_an_email_whose_key_exceeds_the_id_limit_is_refused() -> None:
    email = LIGATURE * 64 + "@x.com"

    errors = refused({"email": email}).errors()

    assert len(email.encode()) <= 254
    assert [(error["loc"], error["msg"]) for error in errors] == [
        (("email",), "Value error, must be a valid email address")
    ]


@pytest.mark.parametrize(
    "link",
    [
        "https://LinkedIn.com/in/JohnDoe",
        f"https://x.com/{DECOMPOSED}",
        "https://bücher.de/",
        "https://xn--bcher-kva.de/",
        "http://x.com:8080/a?b=c#d",
    ],
    ids=["case", "decomposed", "idn-unicode", "idn-punycode", "port-query-fragment"],
)
def test_links_are_kept_as_sent(link: str) -> None:
    assert create(social_links=[link]).social_links == [link]


@pytest.mark.parametrize("field", ["first_name", "last_name", "description"])
def test_text_is_stored_composed(field: str) -> None:
    stored = getattr(create(**{field: DECOMPOSED}), field)

    assert stored == COMPOSED
    assert unicodedata.is_normalized("NFC", stored)


def test_length_is_counted_after_composition() -> None:
    client = create(first_name="é" * 100)

    assert client.first_name == "é" * 100


@pytest.mark.parametrize(
    "value",
    [None, "", "   ", *INVISIBLE],
    ids=["null", "empty", "spaces", "zero-width", "mixed-invisible", "bom"],
)
def test_a_blank_description_is_null(value: str | None) -> None:
    assert create(description=value).description is None


@pytest.mark.parametrize(("changes", "value"), INVALID)
def test_no_message_holds_the_input(changes: dict[str, object], value: str) -> None:
    error = refused(changes)

    assert error.errors()
    assert all(value not in item["msg"] for item in error.errors())
    assert value not in str(error)


def test_client_serialises_unset_fields_as_null_and_empty() -> None:
    client = Client(id="c1", first_name="John", last_name="Doe", email="john.doe@neviswealth.com")
    expected: dict[str, object] = {
        "id": "c1",
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@neviswealth.com",
        "description": None,
        "social_links": [],
    }

    assert client.model_dump() == expected
    assert json.loads(client.model_dump_json()) == expected


def test_the_schemas_follow_the_spec() -> None:
    response = Client.model_json_schema(mode="serialization")
    request = ClientCreate.model_json_schema()

    assert set(response["required"]) == {
        "id",
        "first_name",
        "last_name",
        "email",
        "description",
        "social_links",
    }
    assert response["properties"]["email"]["format"] == "email"
    assert request["properties"]["email"]["format"] == "email"
    assert request["required"] == ["first_name", "last_name", "email"]
