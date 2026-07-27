"""
Structured logging setup using structlog.
All services get a logger via get_logger(__name__).

Logs are JSON-formatted in production and human-readable in development.
Candidate PII is never logged — see the privacy_filter processor.
"""

import logging
import os
import sys
from typing import Any

import structlog

# Fields that must never appear in logs — filtered at processor level
_SENSITIVE_FIELDS = frozenset({
    "email", "phone", "recruiter_email", "recruiter_phone",
    "resume_text", "email_body", "password", "token", "api_key",
    "access_token", "refresh_token", "client_secret",
})


def _privacy_filter(logger: Any, method: str, event_dict: dict) -> dict:
    """Structlog processor: redacts sensitive fields from log records."""
    for field in _SENSITIVE_FIELDS:
        if field in event_dict:
            event_dict[field] = "[REDACTED]"
    return event_dict


def configure_logging() -> None:
    """
    Call once at application startup (in main.py).
    Sets up structlog with environment-appropriate formatting.
    """
    env = os.environ.get("APP_ENV", "development").lower()
    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()

    # Standard library log level
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level, logging.INFO),
    )

    # Common processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        _privacy_filter,
        structlog.processors.StackInfoRenderer(),
    ]

    if env == "production":
        # JSON output for log aggregation
        renderer = structlog.processors.JSONRenderer()
    else:
        # Human-readable colored output for development
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(getattr(logging, log_level, logging.INFO))


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Returns a structured logger for the given module.

    Usage:
        logger = get_logger(__name__)
        logger.info("job_discovered", job_id="...", company="...")
        logger.error("api_failed", source="jooble", error=str(e))
    """
    return structlog.get_logger(name)
