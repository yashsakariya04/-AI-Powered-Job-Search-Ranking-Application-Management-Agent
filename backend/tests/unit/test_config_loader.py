"""
Unit tests for the configuration loader.
Uses a temporary test config directory with known-good and known-bad fixtures.
No external API calls — pure file I/O and Pydantic validation.
"""

import json
import pytest
from pathlib import Path

from app.config.loader import load_config, AppConfig


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture()
def valid_config_dir(tmp_path: Path) -> Path:
    """Creates a minimal valid config directory for testing."""

    (tmp_path / "candidate.json").write_text(json.dumps({
        "name": "Test Candidate",
        "contact": {"email": "test@test.com", "phone": "+91-9999999999", "linkedin_url": ""},
        "education": [{"degree": "BE", "field": "Biomedical Engineering",
                       "institution": "Test Uni", "year_of_passing": 2024}],
        "experience_years": 0,
        "experience_description": "Fresh graduate",
        "skills": {
            "biomedical": ["ECG", "Ventilator"],
            "quality_and_regulatory": ["SOP writing"],
            "software": ["Excel"],
            "soft_skills": ["Communication"]
        },
        "certifications": [],
        "languages": [{"language": "English", "proficiency": "Professional"}],
        "preferred_roles": {
            "tier1": ["BIOMEDICAL"],
            "tier2": ["HEALTHCARE_OPERATIONS"],
            "tier3": ["OPERATIONS"]
        },
        "employment_preferences": {
            "preferred_work_modes": ["ONSITE"],
            "acceptable_work_modes": ["ONSITE", "HYBRID"],
            "preferred_employment_types": ["FULL_TIME"],
            "acceptable_employment_types": ["FULL_TIME"],
            "internship_acceptable": False,
            "part_time_acceptable": False,
            "preferred_shifts": ["GENERAL"],
            "acceptable_shifts": ["GENERAL"],
            "night_shift_acceptable": False,
            "max_commute_minutes": 60
        },
        "preferred_industries": ["Medical Devices"],
        "resume_files": {"biomedical": "bio.pdf", "operations": "ops.pdf"}
    }))

    (tmp_path / "roles.json").write_text(json.dumps({
        "roles": [
            {
                "role": "Biomedical Engineer",
                "category": "BIOMEDICAL",
                "tier": 1,
                "priority": 100,
                "max_age_days": 14,
                "search_terms": ["Biomedical Engineer"]
            }
        ]
    }))

    (tmp_path / "locations.json").write_text(json.dumps({
        "primary_locations": [
            {
                "city": "Ahmedabad",
                "state": "Gujarat",
                "country": "India",
                "country_code": "IN",
                "aliases": ["Amdavad"],
                "radius_km": 25,
                "priority": 100,
                "enabled": True
            }
        ],
        "secondary_locations": [],
        "remote_acceptable": True,
        "remote_priority": 60
    }))

    (tmp_path / "salary.json").write_text(json.dumps({
        "currency": "INR",
        "tier1_biomedical": {
            "minimum_monthly": 15000,
            "preferred_monthly": 25000,
            "excellent_monthly": 40000,
            "salary_score_logic": "career_adjusted"
        },
        "tier2_healthcare": {
            "minimum_monthly": 18000,
            "preferred_monthly": 28000,
            "excellent_monthly": 45000,
            "salary_score_logic": "standard"
        },
        "tier3_general": {
            "minimum_monthly": 20000,
            "preferred_monthly": 30000,
            "excellent_monthly": 50000,
            "salary_score_logic": "standard"
        },
        "global_minimum_monthly": 12000,
        "salary_score_rules": {
            "below_minimum": 0,
            "at_minimum": 30,
            "at_preferred": 80,
            "at_excellent": 100,
            "undisclosed_penalty": 40
        },
        "normalization": {
            "annual_to_monthly_divisor": 12,
            "lpa_to_monthly_multiplier": 83333.0
        }
    }))

    (tmp_path / "scoring.json").write_text(json.dumps({
        "weights": {
            "resume_match": 0.25,
            "career_relevance": 0.20,
            "role_preference": 0.15,
            "company_preference": 0.10,
            "salary": 0.10,
            "experience_match": 0.08,
            "location": 0.05,
            "freshness": 0.04,
            "work_conditions": 0.03
        },
        "career_relevance_amplifier": {
            "tier1_categories": ["BIOMEDICAL"],
            "amplifier": 1.3
        },
        "priority_thresholds": {
            "TOP_PRIORITY": 90,
            "HIGH_PRIORITY": 80,
            "RECOMMENDED": 70,
            "OPTIONAL": 60,
            "REJECT": 0
        },
        "experience_score_rules": {
            "candidate_years": 0,
            "within_range": 100,
            "below_min_by_1": 80,
            "below_min_by_2": 50,
            "below_min_by_more": 20,
            "above_max_by_1": 90,
            "above_max_by_more": 70,
            "no_requirement_stated": 85
        },
        "freshness_score_rules": {
            "0_to_1_days": 100,
            "2_to_3_days": 90,
            "4_to_7_days": 75,
            "8_to_14_days": 50,
            "15_to_30_days": 25,
            "older_than_30_days": 5,
            "date_unknown": 40
        }
    }))

    (tmp_path / "blacklist.json").write_text(json.dumps({
        "blacklisted_companies": [],
        "blacklisted_company_keywords": ["MLM"],
        "blacklisted_role_keywords": ["Sales"]
    }))

    (tmp_path / "companies.json").write_text(json.dumps({
        "preferred_companies": [
            {
                "name": "Siemens Healthineers",
                "aliases": ["Siemens Medical"],
                "industry": "Medical Devices",
                "priority": 100,
                "career_growth_score": 100,
                "salary_potential": 95,
                "preferred_categories": ["BIOMEDICAL"],
                "notes": "Top tier"
            }
        ],
        "neutral_companies": [],
        "company_score_rules": {
            "neutral_company": 50,
            "unknown_company": 45,
            "blacklisted_company": 0
        }
    }))

    (tmp_path / "sources.json").write_text(json.dumps({
        "sources": [
            {
                "id": "jobspy_indeed",
                "adapter": "JobSpyAdapter",
                "platform": "indeed",
                "display_name": "Indeed India",
                "enabled": True,
                "priority": 1,
                "country": "India",
                "max_results_per_query": 50,
                "request_delay_seconds": 3.0,
                "max_age_hours": 168,
                "notes": "Primary source"
            }
        ]
    }))

    return tmp_path


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestLoadConfig:
    def test_loads_successfully(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        assert isinstance(config, AppConfig)

    def test_candidate_name_loaded(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        assert config.candidate.name == "Test Candidate"

    def test_roles_loaded(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        assert len(config.roles.roles) == 1
        assert config.roles.roles[0].role == "Biomedical Engineer"
        assert config.roles.roles[0].priority == 100

    def test_locations_loaded(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        locations = config.locations.enabled_primary()
        assert len(locations) == 1
        assert locations[0].city == "Ahmedabad"

    def test_scoring_weights_sum_to_one(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        w = config.scoring.weights
        total = (
            w.resume_match + w.career_relevance + w.role_preference +
            w.company_preference + w.salary + w.experience_match +
            w.location + w.freshness + w.work_conditions
        )
        assert abs(total - 1.0) < 0.001

    def test_company_database_loaded(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        assert len(config.companies.preferred_companies) == 1
        assert config.companies.preferred_companies[0].name == "Siemens Healthineers"

    def test_sources_loaded(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        enabled = config.sources.enabled_sources()
        assert len(enabled) == 1
        assert enabled[0].id == "jobspy_indeed"

    def test_missing_config_dir_raises(self):
        with pytest.raises(FileNotFoundError):
            load_config(Path("/nonexistent/path/config"))

    def test_blacklist_role_detection(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        assert config.blacklist.is_role_blacklisted("Sales Executive") is True
        assert config.blacklist.is_role_blacklisted("Biomedical Engineer") is False

    def test_blacklist_company_keyword(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        assert config.blacklist.is_company_blacklisted("ABC MLM Network") is True
        assert config.blacklist.is_company_blacklisted("Siemens Healthineers") is False

    def test_salary_tier_lookup(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        tier1 = config.salary.get_tier_config(1)
        assert tier1.minimum_monthly == 15000
        tier3 = config.salary.get_tier_config(3)
        assert tier3.minimum_monthly == 20000

    def test_company_score_lookup(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        score = config.companies.get_score("Siemens Healthineers")
        assert score == 100

    def test_unknown_company_gets_default_score(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        score = config.companies.get_score("Random Unknown Company XYZ")
        assert score == 45  # unknown_company default

    def test_roles_all_search_terms_no_duplicates(self, valid_config_dir: Path):
        config = load_config(valid_config_dir)
        terms = config.roles.all_search_terms()
        assert len(terms) == len(set(terms)), "Search terms must be deduplicated"


class TestScoringWeightsValidation:
    def test_weights_not_summing_raises(self, valid_config_dir: Path, tmp_path: Path):
        """Weights that don't sum to 1.0 should cause a validation error."""
        import shutil
        bad_config = tmp_path / "bad_config"
        shutil.copytree(valid_config_dir, bad_config)

        # Overwrite scoring.json with invalid weights
        bad_weights = {
            "weights": {
                "resume_match": 0.50,   # too high
                "career_relevance": 0.20,
                "role_preference": 0.15,
                "company_preference": 0.10,
                "salary": 0.10,
                "experience_match": 0.08,
                "location": 0.05,
                "freshness": 0.04,
                "work_conditions": 0.03
                # total = 1.25 — invalid
            },
            "career_relevance_amplifier": {"tier1_categories": ["BIOMEDICAL"], "amplifier": 1.3},
            "priority_thresholds": {"TOP_PRIORITY": 90, "HIGH_PRIORITY": 80, "RECOMMENDED": 70, "OPTIONAL": 60, "REJECT": 0},
            "experience_score_rules": {"candidate_years": 0, "within_range": 100, "below_min_by_1": 80, "below_min_by_2": 50, "below_min_by_more": 20, "above_max_by_1": 90, "above_max_by_more": 70, "no_requirement_stated": 85},
            "freshness_score_rules": {"0_to_1_days": 100, "2_to_3_days": 90, "4_to_7_days": 75, "8_to_14_days": 50, "15_to_30_days": 25, "older_than_30_days": 5, "date_unknown": 40}
        }
        (bad_config / "scoring.json").write_text(json.dumps(bad_weights))

        with pytest.raises((ValueError, Exception)):
            load_config(bad_config)
