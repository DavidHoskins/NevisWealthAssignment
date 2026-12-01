from fastapi import FastAPI

from app import main


def test_create_app_returns_a_new_app_each_call() -> None:
    assert main.create_app() is not main.create_app()


def test_module_exposes_an_app_for_uvicorn() -> None:
    assert isinstance(main.app, FastAPI)
