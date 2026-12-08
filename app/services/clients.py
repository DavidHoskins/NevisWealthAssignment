import asyncio
import logging
from uuid import uuid4

from app.repositories.clients import Clients
from app.repositories.emails import CLIENT_EMAILS, EmailReservations, EmailTaken
from app.schemas.clients import Client, ClientCreate, email_key
from app.services.errors import Conflict, WriteOutcomeUnknown

RELEASE_ATTEMPTS = 3
RELEASE_DELAY_SECONDS = 0.2
EMAIL_TAKEN = "A client with this email already exists"
logger = logging.getLogger(__name__)


async def create_client(
    data: ClientCreate, reservations: EmailReservations, clients: Clients
) -> Client:
    client = Client(id=str(uuid4()), **data.model_dump())
    key = email_key(client.email)
    context = {"client_id": client.id, "email": client.email}
    try:
        await reservations.reserve(key, client.id)
    except EmailTaken as error:
        logger.info("Email taken", extra={"context": {"email": client.email}})
        raise Conflict(EMAIL_TAKEN) from error
    except WriteOutcomeUnknown:
        logger.error(
            f"Email reservation outcome unknown; a {CLIENT_EMAILS} document "
            "may hold this client_id",
            extra={"context": context},
        )
        raise
    try:
        await clients.save(client)
    except WriteOutcomeUnknown:
        logger.error(
            "Client save outcome unknown; the email reservation is kept",
            extra={"context": context},
        )
        raise
    except Exception:
        await release(reservations, key, context)
        raise
    return client


async def release(reservations: EmailReservations, key: str, context: dict[str, str]) -> None:
    for attempt in range(1, RELEASE_ATTEMPTS + 1):
        try:
            await reservations.release(key, context["client_id"])
            return
        except Exception as error:
            logger.warning(
                "Email reservation not released",
                extra={"attempt": attempt, "error": type(error).__name__},
            )
        if attempt < RELEASE_ATTEMPTS:
            await asyncio.sleep(RELEASE_DELAY_SECONDS * 2 ** (attempt - 1))
    logger.error(
        f"Email reservation left behind; delete the {CLIENT_EMAILS} document "
        "whose client_id is this client_id",
        extra={"context": context},
    )
