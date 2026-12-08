from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_clients, get_email_reservations
from app.api.errors import Problem
from app.repositories.clients import Clients
from app.repositories.emails import EmailReservations
from app.schemas.clients import Client, ClientCreate
from app.services.clients import create_client

router = APIRouter(tags=["clients"])


@router.post(
    "/clients",
    summary="Create a client",
    status_code=201,
    response_model=Client,
    responses={
        409: {"model": Problem, "description": "A client with this email already exists"},
        503: {"model": Problem, "description": "A dependency is unavailable"},
    },
)
async def post_client(
    data: ClientCreate,
    reservations: Annotated[EmailReservations, Depends(get_email_reservations)],
    clients: Annotated[Clients, Depends(get_clients)],
) -> Client:
    return await create_client(data, reservations, clients)
