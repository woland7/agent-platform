from app.core.logging import configure_logging
from app.core.config import settings


configure_logging(settings.log_level)
