from collections.abc import Awaitable, Callable
from typing import Any
from uuid import uuid4

from opensearchpy import AsyncOpenSearch

from app.bootstrap.context import StartupContext
from app.bootstrap.steps import STEPS
from app.bootstrap.steps.summary_model import ensure_summary_model

OPENSEARCH_STEPS = tuple(step for step in STEPS if step is not ensure_summary_model)

MakeContext = Callable[..., StartupContext]
RunSteps = Callable[[], Awaitable[StartupContext]]


async def alias_targets(opensearch: AsyncOpenSearch, alias: str) -> list[str]:
    return sorted(await opensearch.indices.get_alias(name=alias))


def client() -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@neviswealth.com",
        "description": "Retirement planning",
        "social_links": ["https://www.linkedin.com/in/johndoe"],
    }
