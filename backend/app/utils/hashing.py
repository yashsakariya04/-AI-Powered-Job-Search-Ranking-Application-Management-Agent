"""
Deterministic job fingerprinting for deduplication.
The same vacancy appearing on LinkedIn + Indeed + Jooble must produce
the same hash so we store it only once.
"""

import hashlib
import re
from typing import Optional

from app.utils.normalization import normalize_company, normalize_city, normalize_title


def _slugify(text: str) -> str:
    """Converts text to a normalized slug for hashing."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", "_", text)
    return text


def compute_job_hash(
    company_name: str,
    job_title: str,
    location_raw: str,
    posted_date_str: Optional[str] = None,
) -> str:
    """
    Generates a deterministic SHA-256 fingerprint for a job posting.

    The hash is based on normalized company + title + city, making it
    stable across sources (LinkedIn, Indeed, Jooble will produce the same hash
    for the same vacancy).

    posted_date_str is intentionally NOT included in the hash by default
    because aggregators report the same job on different days.

    Args:
        company_name:   Raw company name from source
        job_title:      Raw job title from source
        location_raw:   Raw location string from source
        posted_date_str: Optional ISO date string — include only if duplicate
                         jobs from same company at same location on different
                         dates should be treated as separate.

    Returns:
        64-character hex SHA-256 digest
    """
    norm_company = normalize_company(company_name)
    norm_title = normalize_title(job_title)
    norm_city = normalize_city(location_raw) or _slugify(location_raw)

    components = [
        _slugify(norm_company),
        _slugify(norm_title),
        _slugify(norm_city),
    ]

    if posted_date_str:
        components.append(posted_date_str)

    fingerprint = "|".join(components)
    return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()


def compute_short_hash(full_hash: str, length: int = 12) -> str:
    """
    Returns a short human-readable ID from a full SHA-256 hash.
    Used for display and logging. NOT used for dedup comparison.
    """
    return full_hash[:length]
