from collections.abc import Awaitable, Callable

import pytest

from app.repositories.clients import Clients
from app.repositories.emails import EmailReservations
from app.schemas.clients import Client
from tests.fakes import FakeClients, FakeEmailReservations
from tests.repository_scenarios import SCENARIO_IDS, SCENARIOS, Scenario

KEY = "jane.doe@neviswealth.com"
CLIENT_ID = "6f1c2a9e-0b7d-4c55-9a1e-3d2f8b7c4e10"
CLIENT = Client(id=CLIENT_ID, first_name="Jane", last_name="Doe", email=KEY)
CALLS: dict[str, Callable[[EmailReservations, Clients], Awaitable[object]]] = {
    "reserve": lambda reservations, clients: reservations.reserve("other@x.com", CLIENT_ID),
    "release": lambda reservations, clients: reservations.release(KEY, CLIENT_ID),
    "save": lambda reservations, clients: clients.save(CLIENT),
    "exists": lambda reservations, clients: clients.exists(CLIENT_ID),
}


@pytest.mark.parametrize("scenario", SCENARIOS, ids=SCENARIO_IDS)
async def test_the_fakes_pass_each_scenario(scenario: Scenario) -> None:
    await scenario(FakeEmailReservations(), FakeClients())


@pytest.mark.parametrize("method", CALLS)
async def test_each_fake_call_can_be_made_to_fail(method: str) -> None:
    error = RuntimeError("boom")
    reservations = FakeEmailReservations({method: error})
    clients = FakeClients({method: error})
    reservations.reservations[KEY] = CLIENT_ID

    with pytest.raises(RuntimeError) as caught:
        await CALLS[method](reservations, clients)

    assert caught.value is error
    assert reservations.reservations == {KEY: CLIENT_ID}
    assert clients.clients == {}
