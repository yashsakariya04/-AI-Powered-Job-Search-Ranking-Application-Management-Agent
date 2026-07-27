"""
Text and data normalization utilities.
Used by source adapters, deduplicator, and hard filter.
"""

import re
from typing import Optional


# ── Company Name Normalization ────────────────────────────────────────────────

# Common suffixes to strip for dedup matching
_COMPANY_SUFFIXES = re.compile(
    r"\b(pvt\.?\s*ltd\.?|private\s+limited|limited|ltd\.?|llp|llc|inc\.?|"
    r"corp\.?|corporation|co\.?|group|india|bangalore|mumbai|delhi|ahmedabad|"
    r"gujarat|technologies|solutions|services|systems|consulting|global|"
    r"international|enterprises)\b",
    re.IGNORECASE,
)

_WHITESPACE = re.compile(r"\s+")


def normalize_company(name: str) -> str:
    """
    Produces a normalized company name for fuzzy deduplication.
    Strips legal suffixes, punctuation, and extra whitespace.

    Examples:
        "Siemens Healthineers India Pvt. Ltd." → "siemens healthineers"
        "GE Healthcare (India)" → "ge healthcare"
    """
    if not name:
        return ""
    n = name.lower()
    n = re.sub(r"[^\w\s]", " ", n)      # remove punctuation
    n = _COMPANY_SUFFIXES.sub("", n)
    n = _WHITESPACE.sub(" ", n).strip()
    return n


# ── Job Title Normalization ───────────────────────────────────────────────────

_TITLE_NOISE = re.compile(
    r"\b(hiring|urgent|immediately|walk-in|walk\s+in|freshers?|"
    r"opening|openings|vacancy|vacancies|multiple|immediate|join\s+now)\b",
    re.IGNORECASE,
)


def normalize_title(title: str) -> str:
    """
    Strips noise words from job titles for dedup comparison.

    Examples:
        "URGENT HIRING: Biomedical Engineer (Fresher)" → "biomedical engineer"
        "Biomedical Engineer - Walk-in Interview" → "biomedical engineer"
    """
    if not title:
        return ""
    n = title.lower()
    n = re.sub(r"[^\w\s]", " ", n)
    n = _TITLE_NOISE.sub("", n)
    n = _WHITESPACE.sub(" ", n).strip()
    return n


# ── Location Normalization ────────────────────────────────────────────────────

_CITY_ALIASES = {
    "amdavad": "ahmedabad",
    "ahmadabad": "ahmedabad",
    "ahemadabad": "ahmedabad",
    "gandhinagar": "gandhinagar",
    "gandhiangar": "gandhinagar",
}


def normalize_city(location_raw: str) -> Optional[str]:
    """
    Extracts and normalizes a city name from a raw location string.

    Returns lowercase city name or None if not determinable.
    """
    if not location_raw:
        return None
    lower = location_raw.lower()
    for alias, canonical in _CITY_ALIASES.items():
        if alias in lower:
            return canonical
    # Check for known target cities
    for city in ("ahmedabad", "gandhinagar"):
        if city in lower:
            return city
    return None


def is_target_location(location_raw: str, target_cities: list[str]) -> bool:
    """
    Returns True if the raw location string matches any of the target cities.
    Case-insensitive, handles aliases.
    """
    if not location_raw:
        return False
    lower = location_raw.lower()
    # Check for remote markers
    if any(word in lower for word in ["remote", "work from home", "wfh"]):
        return True  # remote roles pass location filter separately
    city = normalize_city(lower)
    if city and city in [c.lower() for c in target_cities]:
        return True
    # Direct substring check for target cities
    for target in target_cities:
        if target.lower() in lower:
            return True
    return False


# ── Salary Normalization ──────────────────────────────────────────────────────

_LPA_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|-)\s*(\d+(?:\.\d+)?)\s*(?:lpa|lakh|lac|l\.p\.a)",
    re.IGNORECASE,
)
_LPA_SINGLE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:lpa|lakh|lac|l\.p\.a)", re.IGNORECASE)
# Strip all currency symbols before matching to handle ₹, Rs., INR, $, etc.
# The ₹ symbol (U+20B9) may appear before each number, so we strip it first.
_CURRENCY_STRIP = re.compile(r"[\u20B9$€£]|(?:Rs\.?\s*|INR\s*)", re.IGNORECASE)
_MONTHLY_PATTERN = re.compile(
    r"(\d[\d,]*)\s*(?:to|-)\s*(\d[\d,]*)\s*(?:per\s+month|/month|pm|monthly)",
    re.IGNORECASE,
)


def parse_salary_inr_monthly(salary_text: str) -> tuple[Optional[float], Optional[float], str]:
    """
    Parses salary text and returns (min_monthly_inr, max_monthly_inr, period).

    Handles:
    - "3-5 LPA" → (25000, 41667, "ANNUAL")
    - "₹20,000-₹35,000 per month" → (20000, 35000, "MONTHLY")
    - "Not Disclosed" → (None, None, "UNKNOWN")

    Returns (min, max, period) where period is one of MONTHLY/ANNUAL/UNKNOWN.
    """
    if not salary_text:
        return None, None, "UNKNOWN"

    text = salary_text.strip()

    # LPA range
    match = _LPA_PATTERN.search(text)
    if match:
        lpa_min = float(match.group(1))
        lpa_max = float(match.group(2))
        monthly_min = round(lpa_min * 100000 / 12)
        monthly_max = round(lpa_max * 100000 / 12)
        return float(monthly_min), float(monthly_max), "ANNUAL"

    # Single LPA
    match = _LPA_SINGLE.search(text)
    if match:
        lpa = float(match.group(1))
        monthly = round(lpa * 100000 / 12)
        return float(monthly), float(monthly), "ANNUAL"

    # Monthly range — strip currency symbols first so ₹20,000-₹35,000 becomes 20,000-35,000
    text_stripped = _CURRENCY_STRIP.sub("", text)
    match = _MONTHLY_PATTERN.search(text_stripped)
    if match:
        salary_min = float(match.group(1).replace(",", ""))
        salary_max = float(match.group(2).replace(",", ""))
        return salary_min, salary_max, "MONTHLY"

    return None, None, "UNKNOWN"


# ── Text Sanitization ─────────────────────────────────────────────────────────

def truncate_for_sheets(text: str, max_chars: int = 5000) -> str:
    """Truncates long text to fit in a Google Sheets cell."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars - 3] + "..."


def clean_html_text(html_text: str) -> str:
    """
    Strips HTML tags from text. Used when job descriptions contain HTML.
    Preserves meaningful whitespace.
    """
    # Remove HTML tags
    clean = re.sub(r"<[^>]+>", " ", html_text)
    # Collapse whitespace
    clean = _WHITESPACE.sub(" ", clean).strip()
    return clean
