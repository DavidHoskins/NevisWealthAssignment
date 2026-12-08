from uuid import uuid4

import pytest
from opensearchpy import AsyncOpenSearch

from app.repositories.clients import OpenSearchClients
from app.repositories.emails import OpenSearchEmailReservations
from app.schemas.clients import Client, email_key
from tests.integration.helpers import RunSteps
from tests.repository_scenarios import SCENARIO_IDS, SCENARIOS, Scenario

Repositories = tuple[OpenSearchEmailReservations, OpenSearchClients]


@pytest.fixture
async def repositories(opensearch: AsyncOpenSearch, run_steps: RunSteps) -> Repositories:
    await run_steps()
    return OpenSearchEmailReservations(opensearch), OpenSearchClients(opensearch)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=SCENARIO_IDS)
async def test_the_repositories_pass_each_scenario(
    repositories: Repositories, scenario: Scenario
) -> None:
    await scenario(*repositories)


@pytest.mark.parametrize("special", ["/", "?", "#"])
async def test_a_key_is_stored_as_exactly_that_id(
    opensearch: AsyncOpenSearch, repositories: Repositories, special: str
) -> None:
    reservations, _ = repositories
    prefix = uuid4().hex
    key = email_key(f"{prefix}a{special}b@x.com")
    client_id = str(uuid4())

    await reservations.reserve(key, client_id)

    found = await opensearch.get(index="client-emails", id=key)
    assert found["_id"] == key
    assert found["_source"] == {"client_id": client_id}
    assert await opensearch.exists(index="client-emails", id=f"{prefix}a") is False


async def test_a_saved_client_is_found_by_a_term_search_at_once(
    opensearch: AsyncOpenSearch, repositories: Repositories
) -> None:
    _, clients = repositories
    client = Client(
        id=str(uuid4()),
        first_name="Jane",
        last_name="Doe",
        email="jane.doe@neviswealth.com",
        description="Plans retirement.",
        social_links=["https://www.linkedin.com/in/janedoe"],
    )

    await clients.save(client)

    found = await opensearch.search(index="clients", body={"query": {"term": {"id": client.id}}})
    assert [hit["_source"] for hit in found["hits"]["hits"]] == [client.model_dump()]
