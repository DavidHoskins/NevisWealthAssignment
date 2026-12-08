import logging
from uuid import UUID

import pytest

from app.config import DEFAULT_REDACT_FIELDS
from app.logging.redaction import RedactionFilter
from app.schemas.clients import ClientCreate, email_key
from app.services import clients as service
from app.services.clients import create_client
from app.services.errors import Conflict, DependencyUnavailable, WriteOutcomeUnknown
from tests.fakes import FakeClients, FakeEmailReservations

EMAIL = "Jane.Doe@NevisWealth.com"
MASKED = "J***@NevisWealth.com"
KEY = email_key(EMAIL)
SERVICE = "app.services.clients"


class FlakyReservations(FakeEmailReservations):
    def __init__(self, failures: int) -> None:
        super().__init__()
        self.failures = failures
        self.release_calls = 0

    async def release(self, key: str, client_id: str) -> None:
        self.release_calls += 1
        if self.release_calls <= self.failures:
            raise DependencyUnavailable("opensearch")
        await super().release(key, client_id)


@pytest.fixture(autouse=True)
def no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "RELEASE_DELAY_SECONDS", 0)


@pytest.fixture(autouse=True)
def service_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=SERVICE)


def new_client() -> ClientCreate:
    return ClientCreate(
        first_name="Jane",
        last_name="Doe",
        email=EMAIL,
        description="Retirement planning",
        social_links=["https://www.linkedin.com/in/janedoe"],
    )


def service_records(caplog: pytest.LogCaptureFixture, level: int) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == SERVICE and r.levelno == level]


def redacted(record: logging.LogRecord) -> logging.LogRecord:
    clean = RedactionFilter(DEFAULT_REDACT_FIELDS, None).filter(record)
    assert isinstance(clean, logging.LogRecord)
    return clean


def assert_no_full_email(caplog: pytest.LogCaptureFixture) -> None:
    for record in caplog.records:
        clean = redacted(record)
        assert "Jane.Doe" not in clean.getMessage()
        assert "Jane.Doe" not in repr(vars(clean))


async def test_a_new_client_is_reserved_saved_and_returned() -> None:
    reservations, clients = FakeEmailReservations(), FakeClients()

    created = await create_client(new_client(), reservations, clients)

    assert UUID(created.id).version == 4
    assert created.model_dump() == {"id": created.id, **new_client().model_dump()}
    assert reservations.reservations == {KEY: created.id}
    assert clients.clients == {created.id: created}


async def test_each_client_gets_its_own_id() -> None:
    reservations, clients = FakeEmailReservations(), FakeClients()

    first = await create_client(new_client(), reservations, clients)
    second = await create_client(
        new_client().model_copy(update={"email": "john@neviswealth.com"}), reservations, clients
    )

    assert first.id != second.id


async def test_a_taken_email_is_a_conflict_and_nothing_is_saved(
    caplog: pytest.LogCaptureFixture,
) -> None:
    reservations, clients = FakeEmailReservations(), FakeClients()
    reservations.reservations[KEY] = "someone-else"

    with pytest.raises(Conflict) as raised:
        await create_client(new_client(), reservations, clients)

    assert raised.value.detail == "A client with this email already exists"
    assert clients.clients == {}
    assert reservations.reservations == {KEY: "someone-else"}
    [record] = service_records(caplog, logging.INFO)
    assert vars(redacted(record))["context"] == {"email": MASKED}
    assert service_records(caplog, logging.ERROR) == []
    assert_no_full_email(caplog)


async def test_a_reservation_with_an_unknown_outcome_saves_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    error = WriteOutcomeUnknown("opensearch")
    reservations, clients = FakeEmailReservations({"reserve": error}), FakeClients()

    with pytest.raises(WriteOutcomeUnknown) as raised:
        await create_client(new_client(), reservations, clients)

    assert raised.value is error
    assert clients.clients == {}
    [record] = service_records(caplog, logging.ERROR)
    context = vars(redacted(record))["context"]
    assert context["email"] == MASKED
    assert UUID(context["client_id"])
    assert_no_full_email(caplog)


async def test_a_failed_reservation_is_raised_and_nothing_is_saved() -> None:
    error = DependencyUnavailable("opensearch")
    reservations, clients = FakeEmailReservations({"reserve": error}), FakeClients()

    with pytest.raises(DependencyUnavailable) as raised:
        await create_client(new_client(), reservations, clients)

    assert raised.value is error
    assert clients.clients == {}


async def test_a_failed_save_releases_the_reservation_and_raises_the_save_s_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    error = DependencyUnavailable("opensearch")
    reservations, clients = FakeEmailReservations(), FakeClients({"save": error})

    with pytest.raises(DependencyUnavailable) as raised:
        await create_client(new_client(), reservations, clients)

    assert raised.value is error
    assert reservations.reservations == {}
    assert service_records(caplog, logging.ERROR) == []


async def test_an_unexpected_save_error_releases_the_reservation_too() -> None:
    error = RuntimeError("boom")
    reservations, clients = FakeEmailReservations(), FakeClients({"save": error})

    with pytest.raises(RuntimeError):
        await create_client(new_client(), reservations, clients)

    assert reservations.reservations == {}


async def test_a_failed_release_is_retried(caplog: pytest.LogCaptureFixture) -> None:
    reservations = FlakyReservations(failures=service.RELEASE_ATTEMPTS - 1)
    clients = FakeClients({"save": DependencyUnavailable("opensearch")})

    with pytest.raises(DependencyUnavailable):
        await create_client(new_client(), reservations, clients)

    assert reservations.release_calls == service.RELEASE_ATTEMPTS
    assert reservations.reservations == {}
    warnings = service_records(caplog, logging.WARNING)
    assert [vars(record)["attempt"] for record in warnings] == list(
        range(1, service.RELEASE_ATTEMPTS)
    )
    assert service_records(caplog, logging.ERROR) == []


async def test_a_release_that_keeps_failing_logs_one_error_with_the_client_id(
    caplog: pytest.LogCaptureFixture,
) -> None:
    error = DependencyUnavailable("opensearch")
    reservations = FlakyReservations(failures=service.RELEASE_ATTEMPTS)
    clients = FakeClients({"save": error})

    with pytest.raises(DependencyUnavailable) as raised:
        await create_client(new_client(), reservations, clients)

    assert raised.value is error
    assert reservations.release_calls == service.RELEASE_ATTEMPTS
    [client_id] = reservations.reservations.values()
    [record] = service_records(caplog, logging.ERROR)
    clean = redacted(record)
    assert vars(clean)["context"] == {"client_id": client_id, "email": MASKED}
    assert "client-emails" in clean.getMessage()
    assert len(service_records(caplog, logging.WARNING)) == service.RELEASE_ATTEMPTS
    assert_no_full_email(caplog)


async def test_a_save_with_an_unknown_outcome_keeps_the_reservation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    error = WriteOutcomeUnknown("opensearch")
    reservations = FlakyReservations(failures=0)
    clients = FakeClients({"save": error})

    with pytest.raises(WriteOutcomeUnknown) as raised:
        await create_client(new_client(), reservations, clients)

    assert raised.value is error
    assert reservations.release_calls == 0
    [client_id] = reservations.reservations.values()
    [record] = service_records(caplog, logging.ERROR)
    assert vars(redacted(record))["context"] == {"client_id": client_id, "email": MASKED}
    assert_no_full_email(caplog)
