"""app/utils/__init__.py"""

from app.utils.hashing import compute_job_hash, compute_short_hash
from app.utils.normalization import (
    normalize_company,
    normalize_title,
    normalize_city,
    is_target_location,
    parse_salary_inr_monthly,
    truncate_for_sheets,
    clean_html_text,
)
from app.utils.logging import configure_logging, get_logger

__all__ = [
    "compute_job_hash", "compute_short_hash",
    "normalize_company", "normalize_title", "normalize_city",
    "is_target_location", "parse_salary_inr_monthly",
    "truncate_for_sheets", "clean_html_text",
    "configure_logging", "get_logger",
]
