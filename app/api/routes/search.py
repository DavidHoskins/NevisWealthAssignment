from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.api.dependencies import get_clients, get_documents, get_settings
from app.api.errors import Problem
from app.config import Settings
from app.repositories.clients import Clients
from app.repositories.documents import Documents
from app.schemas.search import SearchResult, query_adapter
from app.services import search as service

router = APIRouter(tags=["search"])


def search_query(
    q: Annotated[
        str,
        Query(description="Search text, matched against clients and their documents"),
    ],
    settings: Annotated[Settings, Depends(get_settings)],
) -> str:
    adapter = query_adapter(settings.search_query_max_chars, settings.search_query_max_terms)
    try:
        return adapter.validate_python(q)
    except ValidationError as error:
        raise RequestValidationError(
            [
                {**detail, "loc": ("query", "q", *detail["loc"])}
                for detail in error.errors(include_input=False, include_url=False)
            ]
        ) from None


@router.get(
    "/search",
    summary="Search clients and documents",
    response_model=list[SearchResult],
    responses={503: {"model": Problem, "description": "OpenSearch is unavailable"}},
)
async def search(
    q: Annotated[str, Depends(search_query)],
    settings: Annotated[Settings, Depends(get_settings)],
    clients: Annotated[Clients, Depends(get_clients)],
    documents: Annotated[Documents, Depends(get_documents)],
) -> list[SearchResult]:
    return await service.search(q, clients, documents, settings)
