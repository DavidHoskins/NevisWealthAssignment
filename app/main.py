from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from opensearchpy import AsyncOpenSearch
from starlette.types import ASGIApp

from app.api.middleware import RequestIdMiddleware
from app.bootstrap.checks import STEPS, StartupContext, Step, run_startup_check
from app.config import Settings


class Api(FastAPI):
    def build_middleware_stack(self) -> ASGIApp:
        return RequestIdMiddleware(super().build_middleware_stack())


def create_app(settings: Settings, steps: Sequence[Step] = STEPS) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with (
            AsyncOpenSearch(hosts=[settings.opensearch_url]) as opensearch,
            httpx.AsyncClient(base_url=settings.ollama_url) as ollama,
        ):
            await run_startup_check(StartupContext(settings, opensearch, ollama), steps)
            yield

    app = Api(lifespan=lifespan)
    app.state.settings = settings
    return app
