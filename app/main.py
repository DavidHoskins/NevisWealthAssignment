from fastapi import FastAPI

from app.config import Settings


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI()
    app.state.settings = settings
    return app


app = create_app(Settings())
