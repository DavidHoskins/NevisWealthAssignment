from fastapi import FastAPI

from app import asgi
from app.config import Settings


def test_module_exposes_an_app_for_uvicorn() -> None:
    assert isinstance(asgi.app, FastAPI)
    assert isinstance(asgi.app.state.settings, Settings)
