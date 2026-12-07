from app.config import Settings
from app.logging.setup import configure_logging
from app.main import create_app

settings = Settings()
configure_logging(settings.log_level)
app = create_app(settings)
