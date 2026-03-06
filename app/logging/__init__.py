# Logging subpackage. Import configure_logging() in your app entrypoint.
# Import get_logger() anywhere you need a logger.
from app.logging.setup import configure_logging, get_logger

__all__ = ["configure_logging", "get_logger"]
