from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.api.dependencies import get_startup
from app.api.errors import Problem, problem_response
from app.bootstrap.context import StartupContext
from app.services.health import DependencyStatus, check_dependencies


class Dependencies(BaseModel):
    opensearch: DependencyStatus
    ollama: DependencyStatus


class Health(BaseModel):
    status: Literal["up"]
    dependencies: Dependencies


class HealthProblem(Problem):
    dependencies: Dependencies


router = APIRouter(tags=["operations"])


@router.get(
    "/health",
    response_model=Health,
    responses={503: {"model": HealthProblem, "description": "A dependency is down"}},
)
async def health(
    context: Annotated[StartupContext, Depends(get_startup)],
) -> Response | Health:
    dependencies = await check_dependencies(context)
    if all(status == "up" for status in dependencies.values()):
        return Health(status="up", dependencies=Dependencies.model_validate(dependencies))
    return problem_response(503, "A dependency is down", dependencies=dependencies)
