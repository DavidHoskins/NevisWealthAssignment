from collections.abc import Awaitable, Callable
from uuid import uuid4

import pytest

from app.repositories.clients import Clients
from app.repositories.emails import EmailReservations, EmailTaken
from app.schemas.clients import Client, email_key
from app.services.errors import DependencyUnavailable

Scenario = Callable[[EmailReservations, Clients], Awaitable[None]]
OPAQUE_KEYS = ("a/b@x.com", "a?b@x.com", "a#b@x.com", "a b\\c%2F@x")


def new_key() -> str:
    return email_key(f"{uuid4()}@neviswealth.com")


def new_id() -> str:
    return str(uuid4())


def new_client() -> Client:
    return Client(id=new_id(), first_name="Jane", last_name="Doe", email="jane.doe@neviswealth.com")


async def a_reserved_key_cannot_be_reserved_again(
    reservations: EmailReservations, clients: Clients
) -> None:
    key, owner = new_key(), new_id()
    await reservations.reserve(key, owner)

    for client_id in (owner, new_id()):
        with pytest.raises(EmailTaken):
            await reservations.reserve(key, client_id)


async def a_released_key_can_be_reserved_again(
    reservations: EmailReservations, clients: Clients
) -> None:
    key, owner = new_key(), new_id()
    await reservations.reserve(key, owner)

    await reservations.release(key, owner)

    await reservations.reserve(key, new_id())


async def release_leaves_another_clients_reservation(
    reservations: EmailReservations, clients: Clients
) -> None:
    key = new_key()
    await reservations.reserve(key, new_id())

    await reservations.release(key, new_id())

    with pytest.raises(EmailTaken):
        await reservations.reserve(key, new_id())


async def releasing_a_missing_key_is_not_an_error(
    reservations: EmailReservations, clients: Clients
) -> None:
    key, client_id = new_key(), new_id()

    await reservations.release(key, client_id)
    await reservations.release(key, client_id)


async def an_opaque_key_is_reserved_as_given(
    reservations: EmailReservations, clients: Clients
) -> None:
    prefix = uuid4().hex

    for key in OPAQUE_KEYS:
        await reservations.reserve(f"{prefix}{key}", new_id())
        with pytest.raises(EmailTaken):
            await reservations.reserve(f"{prefix}{key}", new_id())

    await reservations.reserve(f"{prefix}a", new_id())


async def a_saved_client_exists(reservations: EmailReservations, clients: Clients) -> None:
    client = new_client()

    await clients.save(client)

    assert await clients.exists(client.id) is True


async def an_unknown_id_does_not_exist(reservations: EmailReservations, clients: Clients) -> None:
    assert await clients.exists(new_id()) is False


async def a_client_id_cannot_be_saved_twice(
    reservations: EmailReservations, clients: Clients
) -> None:
    client = new_client()
    await clients.save(client)

    with pytest.raises(DependencyUnavailable) as caught:
        await clients.save(client)

    assert type(caught.value) is DependencyUnavailable
    assert caught.value.dependency == "opensearch"


SCENARIOS: tuple[Scenario, ...] = (
    a_reserved_key_cannot_be_reserved_again,
    a_released_key_can_be_reserved_again,
    release_leaves_another_clients_reservation,
    releasing_a_missing_key_is_not_an_error,
    an_opaque_key_is_reserved_as_given,
    a_saved_client_exists,
    an_unknown_id_does_not_exist,
    a_client_id_cannot_be_saved_twice,
)
SCENARIO_IDS = [scenario.__name__ for scenario in SCENARIOS]
