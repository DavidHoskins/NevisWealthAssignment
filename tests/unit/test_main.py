from fastapi import FastAPI

from app import main
from app.config import Settings


def test_create_app_returns_a_new_app_each_call() -> None:
    settings = Settings()

    assert main.create_app(settings) is not main.create_app(settings)


def test_create_app_keeps_the_settings_it_is_given() -> None:
    settings = Settings()

    assert main.create_app(settings).state.settings is settings


def test_module_exposes_an_app_for_uvicorn() -> None:
    assert isinstance(main.app, FastAPI)
    assert isinstance(main.app.state.settings, Settings)
