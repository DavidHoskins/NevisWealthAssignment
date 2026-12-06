import logging

from app.config import Settings
from app.main import create_app

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s: %(message)s")
app = create_app(Settings())
