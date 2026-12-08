from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import APIRouter, Depends, FastAPI
from opensearchpy import AsyncOpenSearch
from starlette.types import ASGIApp

from app.api.dependencies import require_api_key
from app.api.errors import ERROR_HANDLERS, document_problems
from app.api.middleware import ContentLengthLimitMiddleware, RequestIdMiddleware
from app.api.routes import clients, documents, health, search
from app.bootstrap.context import StartupContext
from app.bootstrap.opensearch import build_opensearch
from app.bootstrap.runner import Step, run_startup_check
from app.bootstrap.steps import STEPS
from app.config import Settings

RouterSource = APIRouter | Callable[[Settings], APIRouter]
BUSINESS_ROUTERS: tuple[RouterSource, ...] = (
    clients.router,
    documents.build_router,
    search.router,
)
DESCRIPTION = (
    "Create clients, upload documents for them, and search both with one query. "
    "Each uploaded document is summarised by a local LLM and embedded, so search "
    "matches documents by meaning as well as by keywords. Every operation except "
    "`/health` needs the `X-API-Key` header."
)


class Api(FastAPI):
    def __init__(self, *, max_body_bytes: int, **kwargs: Any) -> None:
        super().__init__(max_body_size=max_body_bytes, **kwargs)
        self.max_body_bytes = max_body_bytes

    def build_middleware_stack(self) -> ASGIApp:
        stack = super().build_middleware_stack()
        return RequestIdMiddleware(ContentLengthLimitMiddleware(stack, self.max_body_bytes))

    def openapi(self) -> dict[str, Any]:
        if self.openapi_schema is None:
            self.openapi_schema = document_problems(super().openapi())
        return self.openapi_schema


def create_app(
    settings: Settings,
    steps: Sequence[Step] = STEPS,
    routers: Sequence[RouterSource] = BUSINESS_ROUTERS,
    opensearch_factory: Callable[[Settings], AsyncOpenSearch] = build_opensearch,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with (
            opensearch_factory(settings) as opensearch,
            httpx.AsyncClient(base_url=settings.ollama_url) as ollama,
        ):
            context = StartupContext(settings, opensearch, ollama)
            await run_startup_check(context, steps)
            app.state.startup = context
            yield

    app = Api(
        title="Nevis Search API",
        version="1.0.0",
        description=DESCRIPTION,
        lifespan=lifespan,
        exception_handlers=ERROR_HANDLERS,
        max_body_bytes=settings.request_body_max_bytes,
    )
    app.state.settings = settings
    app.include_router(health.router)
    business = APIRouter(dependencies=[Depends(require_api_key)])
    for router in routers:
        business.include_router(router if isinstance(router, APIRouter) else router(settings))
    app.include_router(business)
    return app
