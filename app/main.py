from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from opensearchpy import AsyncOpenSearch

from app.bootstrap.checks import STEPS, StartupContext, Step, run_startup_check
from app.config import Settings


def create_app(settings: Settings, steps: Sequence[Step] = STEPS) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with (
            AsyncOpenSearch(hosts=[settings.opensearch_url]) as opensearch,
            httpx.AsyncClient(base_url=settings.ollama_url) as ollama,
        ):
            await run_startup_check(StartupContext(settings, opensearch, ollama), steps)
            yield

    app = FastAPI(lifespan=lifespan)
    app.state.settings = settings
    return app
