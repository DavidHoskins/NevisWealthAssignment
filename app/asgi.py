from app.config import Settings
from app.logging.redaction import RedactionFilter
from app.logging.setup import configure_logging
from app.main import create_app

settings = Settings()
configure_logging(
    settings.log_level,
    RedactionFilter(settings.log_redact_fields, settings.log_redact_hmac_key),
)
app = create_app(settings)
