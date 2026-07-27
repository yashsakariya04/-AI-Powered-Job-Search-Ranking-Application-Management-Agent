"""
Retry utilities using tenacity.
All external API calls should use these decorators.
Handles rate limits, timeouts, and transient errors gracefully.
"""

import asyncio
import functools
from typing import Any, Callable, Optional, Type

from tenacity import (
    AsyncRetrying,
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    wait_random_exponential,
    before_sleep_log,
)

from app.utils.logging import get_logger

logger = get_logger(__name__)


# ── Standard Retry Configurations ────────────────────────────────────────────

def api_retry(
    max_attempts: int = 3,
    min_wait_seconds: float = 1.0,
    max_wait_seconds: float = 60.0,
    exception_types: tuple[Type[Exception], ...] = (Exception,),
):
    """
    Decorator for synchronous API calls with exponential backoff.

    Args:
        max_attempts: Total attempts including first try
        min_wait_seconds: Minimum wait between retries
        max_wait_seconds: Maximum wait between retries
        exception_types: Exception types that trigger a retry

    Usage:
        @api_retry(max_attempts=3)
        def call_jooble_api(query: str) -> dict:
            ...
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=min_wait_seconds, max=max_wait_seconds),
        retry=retry_if_exception_type(exception_types),
        before_sleep=before_sleep_log(logger, log_level=20),  # 20 = INFO
        reraise=True,
    )


def async_api_retry(
    max_attempts: int = 3,
    min_wait_seconds: float = 1.0,
    max_wait_seconds: float = 60.0,
    exception_types: tuple[Type[Exception], ...] = (Exception,),
):
    """
    Decorator for async API calls with exponential backoff + jitter.

    Usage:
        @async_api_retry(max_attempts=3)
        async def fetch_job_description(url: str) -> str:
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(max_attempts),
                wait=wait_random_exponential(min=min_wait_seconds, max=max_wait_seconds),
                retry=retry_if_exception_type(exception_types),
                before_sleep=before_sleep_log(logger, log_level=20),
                reraise=True,
            ):
                with attempt:
                    return await func(*args, **kwargs)
        return wrapper
    return decorator


# ── Specific Retry Configs ────────────────────────────────────────────────────

def gemini_retry(max_attempts: int = 3):
    """
    Retry for Gemini API calls.
    On JSON validation failure, will retry with the expectation that
    the caller has modified the prompt to request JSON repair.
    Max 3 attempts to avoid burning free-tier quota.
    """
    return async_api_retry(
        max_attempts=max_attempts,
        min_wait_seconds=2.0,
        max_wait_seconds=30.0,
    )


def sheets_retry(max_attempts: int = 3):
    """Retry for Google Sheets API calls."""
    return async_api_retry(
        max_attempts=max_attempts,
        min_wait_seconds=1.0,
        max_wait_seconds=20.0,
    )


def http_retry(max_attempts: int = 3):
    """Retry for generic HTTP requests (JD enrichment etc.)."""
    return async_api_retry(
        max_attempts=max_attempts,
        min_wait_seconds=1.0,
        max_wait_seconds=15.0,
    )
