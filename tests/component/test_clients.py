import io
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.dependencies import get_clients, get_email_reservations
from app.api.errors import PROBLEM_JSON
from app.schemas.clients import email_key
from app.services import clients as service
from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown
from tests.component.conftest import Lines
from tests.conftest import TEST_API_KEY
from tests.fakes import FakeClients, FakeEmailReservations

pytestmark = pytest.mark.usefixtures("isolated_logging")

KEY = {"X-API-Key": TEST_API_KEY}
EMAIL = "jane.doe@neviswealth.com"
BODY: dict[str, Any] = {
    "first_name": "Jane",
    "last_name": "Doe",
    "email": EMAIL,
    "description": "Retirement planning",
    "social_links": ["https://www.linkedin.com/in/janedoe"],
}


@pytest.fixture
def reservations() -> FakeEmailReservations:
    return FakeEmailReservations()


@pytest.fixture
def clients() -> FakeClients:
    return FakeClients()


@pytest.fixture(autouse=True)
def repositories(
    app: FastAPI,
    reservations: FakeEmailReservations,
    clients: FakeClients,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(service, "RELEASE_DELAY_SECONDS", 0)
    app.dependency_overrides[get_email_reservations] = lambda: reservations
    app.dependency_overrides[get_clients] = lambda: clients


def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_JSON
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    for text in ("jane", "neviswealth", "Jane"):
        assert text not in response.text


async def test_a_new_client_returns_201_with_every_key(
    client: httpx.AsyncClient, clients: FakeClients, reservations: FakeEmailReservations
) -> None:
    response = await client.post("/clients", json=BODY, headers=KEY)

    assert response.status_code == 201
    assert response.headers["content-type"] == "application/json"
    assert "location" not in response.headers
    created = response.json()
    assert created == {"id": created["id"], **BODY}
    assert list(clients.clients) == [created["id"]]
    assert reservations.reservations == {email_key(EMAIL): created["id"]}


async def test_unset_fields_come_back_as_null_and_empty(client: httpx.AsyncClient) -> None:
    body = {"first_name": "Jane", "last_name": "Doe", "email": EMAIL}

    response = await client.post("/clients", json=body, headers=KEY)

    assert response.status_code == 201
    assert response.json()["description"] is None
    assert response.json()["social_links"] == []


async def test_the_same_email_in_another_case_returns_409(
    client: httpx.AsyncClient, clients: FakeClients, logs: Lines, output: io.StringIO
) -> None:
    first = await client.post("/clients", json=BODY, headers=KEY)
    second = await client.post(
        "/clients", json={**BODY, "email": "JANE.DOE@NevisWealth.COM"}, headers=KEY
    )

    assert first.status_code == 201
    assert_problem(second, 409, "A client with this email already exists")
    assert first.json()["id"] not in second.text
    assert len(clients.clients) == 1
    assert "jane.doe" not in output.getvalue().lower()
    [taken] = [line for line in logs() if line["event"] == "Email taken"]
    assert taken["context"] == {"email": "J***@NevisWealth.COM"}


async def test_an_invalid_body_returns_422_without_its_values(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/clients", json={**BODY, "email": "jane.doe@", "emial": EMAIL}, headers=KEY
    )

    assert_problem(response, 422, "The request is not valid")
    locs = [error["loc"] for error in response.json()["errors"]]
    assert ["body", "email"] in locs
    assert ["body", "emial"] in locs


async def test_a_missing_key_returns_401_and_stores_nothing(
    client: httpx.AsyncClient, clients: FakeClients
) -> None:
    response = await client.post("/clients", json=BODY)

    assert_problem(response, 401, "Missing or invalid API key")
    assert clients.clients == {}


@pytest.mark.parametrize(
    ("errors", "released"),
    [
        ({"reserve": DependencyUnavailable("opensearch")}, True),
        ({"reserve": WriteOutcomeUnknown("opensearch")}, True),
        ({"save": DependencyUnavailable("opensearch")}, True),
        (
            {
                "save": DependencyUnavailable("opensearch"),
                "release": DependencyUnavailable("opensearch"),
            },
            False,
        ),
        ({"save": WriteOutcomeUnknown("opensearch")}, False),
    ],
    ids=["reserve", "reserve-unknown", "save", "save-and-release", "save-unknown"],
)
async def test_an_opensearch_failure_returns_503(
    app: FastAPI,
    client: httpx.AsyncClient,
    logs: Lines,
    output: io.StringIO,
    errors: dict[str, BaseException],
    released: bool,
) -> None:
    reservations = FakeEmailReservations(errors)
    clients = FakeClients(errors)
    app.dependency_overrides[get_email_reservations] = lambda: reservations
    app.dependency_overrides[get_clients] = lambda: clients

    response = await client.post("/clients", json=BODY, headers=KEY)

    assert_problem(response, 503, "A dependency is unavailable")
    assert clients.clients == {}
    assert (reservations.reservations == {}) is released
    for client_id in reservations.reservations.values():
        assert client_id not in response.text
    assert "jane.doe" not in output.getvalue()
    service_errors = [
        line for line in logs() if line["level"] == "ERROR" and line["logger"] == service.__name__
    ]
    for line in service_errors:
        assert line["context"]["email"] == "j***@neviswealth.com"


async def test_a_release_that_keeps_failing_logs_the_client_id(
    app: FastAPI, client: httpx.AsyncClient, logs: Lines
) -> None:
    reservations = FakeEmailReservations({"release": DependencyUnavailable("opensearch")})
    app.dependency_overrides[get_email_reservations] = lambda: reservations
    app.dependency_overrides[get_clients] = lambda: FakeClients(
        {"save": DependencyUnavailable("opensearch")}
    )

    await client.post("/clients", json=BODY, headers=KEY)

    [client_id] = reservations.reservations.values()
    [line] = [
        line for line in logs() if line["level"] == "ERROR" and line["logger"] == service.__name__
    ]
    assert line["context"] == {"client_id": client_id, "email": "j***@neviswealth.com"}


async def test_the_openapi_document_shows_post_clients(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    operation = document["paths"]["/clients"]["post"]
    assert operation["security"] == [{"ApiKey": []}]
    responses = operation["responses"]
    assert set(responses) == {"201", "400", "401", "409", "413", "415", "422", "503"}
    assert responses["201"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/Client"
    }
    for code in ("409", "503"):
        assert responses[code]["content"] == {
            PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problem"}}
        }
    assert operation["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ClientCreate"
    }
