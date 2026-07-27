"""
Unit tests for normalization utilities.
Tests company name normalization, title cleaning, city extraction,
salary parsing, and location matching.
"""

import pytest
from app.utils.normalization import (
    normalize_company,
    normalize_title,
    normalize_city,
    is_target_location,
    parse_salary_inr_monthly,
    clean_html_text,
)


# ── Company Normalization ─────────────────────────────────────────────────────

class TestNormalizeCompany:
    def test_strips_pvt_ltd(self):
        assert normalize_company("Siemens Healthineers India Pvt. Ltd.") == "siemens healthineers"

    def test_strips_limited(self):
        assert normalize_company("Zydus Hospitals Limited") == "zydus hospitals"

    def test_handles_llp(self):
        result = normalize_company("MedTech Solutions LLP")
        assert "llp" not in result
        assert "medtech" in result

    def test_lowercase(self):
        result = normalize_company("GE HEALTHCARE")
        assert result == result.lower()

    def test_empty_string(self):
        assert normalize_company("") == ""

    def test_removes_punctuation(self):
        result = normalize_company("Abbott (India) Ltd.")
        assert "(" not in result
        assert ")" not in result

    def test_same_company_different_formats(self):
        """The same company in different formats should normalize similarly."""
        a = normalize_company("Siemens Healthineers Pvt Ltd")
        b = normalize_company("Siemens Healthineers India Private Limited")
        # Both should contain "siemens healthineers"
        assert "siemens" in a and "healthineers" in a
        assert "siemens" in b and "healthineers" in b


# ── Title Normalization ───────────────────────────────────────────────────────

class TestNormalizeTitle:
    def test_removes_urgent_hiring(self):
        result = normalize_title("URGENT HIRING: Biomedical Engineer")
        assert "urgent" not in result
        assert "hiring" not in result
        assert "biomedical" in result

    def test_removes_fresher_tag(self):
        result = normalize_title("Biomedical Engineer (Fresher)")
        assert "fresher" not in result

    def test_removes_walk_in(self):
        result = normalize_title("Biomedical Engineer - Walk-in Interview")
        assert "walk" not in result

    def test_lowercase(self):
        result = normalize_title("Medical Device Engineer")
        assert result == result.lower()

    def test_empty_string(self):
        assert normalize_title("") == ""

    def test_preserves_role_words(self):
        result = normalize_title("QA Executive Medical Device")
        assert "qa" in result
        assert "executive" in result
        assert "medical" in result


# ── City Normalization ────────────────────────────────────────────────────────

class TestNormalizeCity:
    def test_ahmedabad_exact(self):
        assert normalize_city("Ahmedabad, Gujarat") == "ahmedabad"

    def test_amdavad_alias(self):
        assert normalize_city("Amdavad") == "ahmedabad"

    def test_gandhinagar(self):
        assert normalize_city("Gandhinagar, Gujarat, India") == "gandhinagar"

    def test_unknown_city(self):
        result = normalize_city("Mumbai, Maharashtra")
        assert result not in ("ahmedabad", "gandhinagar")

    def test_empty(self):
        assert normalize_city("") is None

    def test_case_insensitive(self):
        assert normalize_city("AHMEDABAD") == "ahmedabad"


# ── Location Target Matching ──────────────────────────────────────────────────

TARGET_CITIES = ["Ahmedabad", "Gandhinagar"]


class TestIsTargetLocation:
    def test_ahmedabad_match(self):
        assert is_target_location("Ahmedabad, Gujarat", TARGET_CITIES) is True

    def test_gandhinagar_match(self):
        assert is_target_location("Gandhinagar", TARGET_CITIES) is True

    def test_remote_passes(self):
        assert is_target_location("Remote", TARGET_CITIES) is True

    def test_wfh_passes(self):
        assert is_target_location("Work From Home", TARGET_CITIES) is True

    def test_mumbai_fails(self):
        assert is_target_location("Mumbai, Maharashtra", TARGET_CITIES) is False

    def test_empty_fails(self):
        assert is_target_location("", TARGET_CITIES) is False

    def test_amdavad_alias_matches(self):
        # normalize_city handles alias, is_target_location should resolve it
        assert is_target_location("Amdavad", TARGET_CITIES) is True


# ── Salary Parsing ────────────────────────────────────────────────────────────

class TestParseSalaryInrMonthly:
    def test_lpa_range(self):
        min_sal, max_sal, period = parse_salary_inr_monthly("3-5 LPA")
        assert period == "ANNUAL"
        assert min_sal == pytest.approx(25000, rel=0.02)
        assert max_sal == pytest.approx(41667, rel=0.02)

    def test_lpa_single(self):
        min_sal, max_sal, period = parse_salary_inr_monthly("4 LPA")
        assert period == "ANNUAL"
        assert min_sal == pytest.approx(33333, rel=0.02)

    def test_lpa_with_lakh_word(self):
        min_sal, max_sal, period = parse_salary_inr_monthly("2.5 to 4 Lakh PA")
        assert period == "ANNUAL"
        assert min_sal is not None

    def test_monthly_range(self):
        min_sal, max_sal, period = parse_salary_inr_monthly("₹20,000-₹35,000 per month")
        assert period == "MONTHLY"
        assert min_sal == 20000.0
        assert max_sal == 35000.0

    def test_not_disclosed(self):
        min_sal, max_sal, period = parse_salary_inr_monthly("Not Disclosed")
        assert min_sal is None
        assert max_sal is None
        assert period == "UNKNOWN"

    def test_empty_string(self):
        min_sal, max_sal, period = parse_salary_inr_monthly("")
        assert min_sal is None
        assert max_sal is None
        assert period == "UNKNOWN"

    def test_zero_not_returned_for_missing(self):
        """Ensure we return None, not 0, when salary is unknown."""
        min_sal, _, _ = parse_salary_inr_monthly("Competitive salary")
        assert min_sal is None


# ── HTML Cleaning ─────────────────────────────────────────────────────────────

class TestCleanHtmlText:
    def test_strips_tags(self):
        result = clean_html_text("<p>Biomedical Engineer</p>")
        assert "<p>" not in result
        assert "Biomedical Engineer" in result

    def test_preserves_text(self):
        result = clean_html_text("<ul><li>ECG</li><li>Ventilator</li></ul>")
        assert "ECG" in result
        assert "Ventilator" in result

    def test_collapses_whitespace(self):
        result = clean_html_text("word1   \n\n   word2")
        assert "  " not in result
