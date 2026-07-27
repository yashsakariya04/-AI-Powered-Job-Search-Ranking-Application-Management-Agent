"""
Configuration loader.
Reads and validates all JSON config files at startup.
All services receive typed config objects — never raw dicts.

Config directory is determined by the CONFIG_DIR environment variable
(default: ../config relative to the backend/).
"""

import json
from typing import Any, Optional
import os
from pathlib import Path

from pydantic import BaseModel, Field, field_validator

from app.models.candidate import CandidateProfile
from app.models.company import CompanyDatabase
from app.utils.logging import get_logger

logger = get_logger(__name__)


# ── Role Config Models ────────────────────────────────────────────────────────

class RoleConfig(BaseModel):
    role: str
    category: str
    tier: int = Field(ge=1, le=3)
    priority: int = Field(ge=0, le=100)
    max_age_days: int = 7
    search_terms: list[str]

    @field_validator("search_terms")
    @classmethod
    def at_least_one_term(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("Each role must have at least one search term")
        return v


class RolesConfig(BaseModel):
    roles: list[RoleConfig]

    def get_by_category(self, category: str) -> list[RoleConfig]:
        return [r for r in self.roles if r.category == category]

    def get_by_tier(self, tier: int) -> list[RoleConfig]:
        return [r for r in self.roles if r.tier == tier]

    def all_search_terms(self) -> list[str]:
        """Flat deduplicated list of all search terms across all roles."""
        seen = set()
        terms = []
        for role in self.roles:
            for term in role.search_terms:
                if term not in seen:
                    seen.add(term)
                    terms.append(term)
        return terms


# ── Location Config Models ────────────────────────────────────────────────────

class LocationConfig(BaseModel):
    city: str
    state: str
    country: str = "India"
    country_code: str = "IN"
    aliases: list[str] = Field(default_factory=list)
    radius_km: int = 25
    priority: int = Field(ge=0, le=100)
    enabled: bool = True

    def all_names(self) -> list[str]:
        return [self.city] + self.aliases


class LocationsConfig(BaseModel):
    primary_locations: list[LocationConfig]
    secondary_locations: list[LocationConfig] = Field(default_factory=list)
    remote_acceptable: bool = True
    remote_priority: int = 60

    def enabled_primary(self) -> list[LocationConfig]:
        return [loc for loc in self.primary_locations if loc.enabled]

    def all_enabled(self) -> list[LocationConfig]:
        return [
            loc for loc in (self.primary_locations + self.secondary_locations)
            if loc.enabled
        ]


# ── Salary Config Models ──────────────────────────────────────────────────────

class SalaryTierConfig(BaseModel):
    minimum_monthly: int
    preferred_monthly: int
    excellent_monthly: int
    salary_score_logic: str = "standard"


class SalaryScoreRules(BaseModel):
    below_minimum: int = 0
    at_minimum: int = 30
    at_preferred: int = 80
    at_excellent: int = 100
    undisclosed_penalty: int = 40


class SalaryNormalization(BaseModel):
    annual_to_monthly_divisor: int = 12
    lpa_to_monthly_multiplier: float = 83333.0


class SalaryConfig(BaseModel):
    currency: str = "INR"
    tier1_biomedical: SalaryTierConfig
    tier2_healthcare: SalaryTierConfig
    tier3_general: SalaryTierConfig
    global_minimum_monthly: int
    salary_score_rules: SalaryScoreRules = Field(default_factory=SalaryScoreRules)
    normalization: SalaryNormalization = Field(default_factory=SalaryNormalization)

    def get_tier_config(self, tier: int) -> SalaryTierConfig:
        if tier == 1:
            return self.tier1_biomedical
        elif tier == 2:
            return self.tier2_healthcare
        else:
            return self.tier3_general


# ── Scoring Config Models ─────────────────────────────────────────────────────

class ScoringWeights(BaseModel):
    resume_match: float
    career_relevance: float
    role_preference: float
    company_preference: float
    salary: float
    experience_match: float
    location: float
    freshness: float
    work_conditions: float

    @field_validator("resume_match")  # runs once; validates total in root
    @classmethod
    def weights_sum_to_one(cls, v: float, info: Any) -> float:
        # Full validation done post-init via model_post_init
        return v

    def model_post_init(self, __context: Any) -> None:
        total = sum([
            self.resume_match, self.career_relevance, self.role_preference,
            self.company_preference, self.salary, self.experience_match,
            self.location, self.freshness, self.work_conditions,
        ])
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"Scoring weights must sum to 1.0, got {total:.4f}")


class CareerRelevanceAmplifier(BaseModel):
    tier1_categories: list[str]
    amplifier: float = 1.3


class PriorityThresholds(BaseModel):
    TOP_PRIORITY: int = 90
    HIGH_PRIORITY: int = 80
    RECOMMENDED: int = 70
    OPTIONAL: int = 60
    REJECT: int = 0


class ExperienceScoreRules(BaseModel):
    candidate_years: float = 0
    within_range: int = 100
    below_min_by_1: int = 80
    below_min_by_2: int = 50
    below_min_by_more: int = 20
    above_max_by_1: int = 90
    above_max_by_more: int = 70
    no_requirement_stated: int = 85


class FreshnessScoreRules(BaseModel):
    days_0_to_1: int = Field(default=100, alias="0_to_1_days")
    days_2_to_3: int = Field(default=90, alias="2_to_3_days")
    days_4_to_7: int = Field(default=75, alias="4_to_7_days")
    days_8_to_14: int = Field(default=50, alias="8_to_14_days")
    days_15_to_30: int = Field(default=25, alias="15_to_30_days")
    days_older: int = Field(default=5, alias="older_than_30_days")
    date_unknown: int = 40

    model_config = {"populate_by_name": True}


class ScoringConfig(BaseModel):
    weights: ScoringWeights
    career_relevance_amplifier: CareerRelevanceAmplifier
    priority_thresholds: PriorityThresholds = Field(default_factory=PriorityThresholds)
    experience_score_rules: ExperienceScoreRules = Field(default_factory=ExperienceScoreRules)
    freshness_score_rules: FreshnessScoreRules = Field(default_factory=FreshnessScoreRules)


# ── Blacklist Config Models ───────────────────────────────────────────────────

class BlacklistConfig(BaseModel):
    blacklisted_companies: list[dict] = Field(default_factory=list)
    blacklisted_company_keywords: list[str] = Field(default_factory=list)
    blacklisted_role_keywords: list[str] = Field(default_factory=list)

    def company_names(self) -> list[str]:
        return [c.get("name", "").lower() for c in self.blacklisted_companies if c.get("name")]

    def is_role_blacklisted(self, title: str) -> bool:
        title_lower = title.lower()
        for keyword in self.blacklisted_role_keywords:
            if isinstance(keyword, str) and keyword.lower() in title_lower:
                return True
        return False

    def is_company_blacklisted(self, company: str) -> bool:
        company_lower = company.lower()
        if company_lower in self.company_names():
            return True
        for keyword in self.blacklisted_company_keywords:
            if isinstance(keyword, str) and keyword.lower() in company_lower:
                return True
        return False


# ── Source Config Models ──────────────────────────────────────────────────────

class SourceConfig(BaseModel):
    id: str
    adapter: str
    platform: str
    display_name: str
    enabled: bool = True
    priority: int = 5
    country: str = "India"
    max_results_per_query: int = 30
    request_delay_seconds: float = 2.0
    max_age_hours: int = 168
    daily_limit: Optional[int] = None
    notes: str = ""


class SourcesConfig(BaseModel):
    sources: list[SourceConfig]

    def enabled_sources(self) -> list[SourceConfig]:
        return sorted(
            [s for s in self.sources if s.enabled],
            key=lambda s: s.priority
        )



# ── Master Config Container ───────────────────────────────────────────────────

class AppConfig(BaseModel):
    """
    Single object holding all loaded configuration.
    Services receive this object at construction — no direct file reading.
    """
    candidate: CandidateProfile
    roles: RolesConfig
    locations: LocationsConfig
    salary: SalaryConfig
    scoring: ScoringConfig
    blacklist: BlacklistConfig
    companies: CompanyDatabase
    sources: SourcesConfig


# ── Loader ────────────────────────────────────────────────────────────────────

def _read_json(path: Path) -> dict:
    """Read a JSON file, stripping JS-style // comments before parsing."""
    try:
        raw = path.read_text(encoding="utf-8")
        # Strip single-line comments (// ...) — not valid JSON but used in our configs
        import re
        raw = re.sub(r"//[^\n]*", "", raw)
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in {path}: {e}") from e
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {path}")


def load_config(config_dir: Optional[Path] = None) -> AppConfig:
    """
    Loads and validates all configuration files.
    Raises ValueError with clear messages on any invalid config.

    Args:
        config_dir: Path to config directory. Defaults to CONFIG_DIR env var
                    or '../config' relative to this file.
    """
    if config_dir is None:
        env_dir = os.environ.get("CONFIG_DIR")
        if env_dir:
            config_dir = Path(env_dir)
        else:
            # Default: config/ at project root, relative to backend/app/config/loader.py
            config_dir = Path(__file__).parent.parent.parent.parent / "config"

    config_dir = config_dir.resolve()
    logger.info("loading_config", config_dir=str(config_dir))

    if not config_dir.exists():
        raise FileNotFoundError(f"Config directory not found: {config_dir}")

    try:
        candidate_data = _read_json(config_dir / "candidate.json")
        roles_data = _read_json(config_dir / "roles.json")
        locations_data = _read_json(config_dir / "locations.json")
        salary_data = _read_json(config_dir / "salary.json")
        scoring_data = _read_json(config_dir / "scoring.json")
        blacklist_data = _read_json(config_dir / "blacklist.json")
        companies_data = _read_json(config_dir / "companies.json")
        sources_data = _read_json(config_dir / "sources.json")
    except (FileNotFoundError, ValueError) as e:
        logger.error("config_load_failed", error=str(e))
        raise

    # Strip _comment fields from all dicts before validation
    def strip_comments(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: strip_comments(v) for k, v in obj.items() if not k.startswith("_")}
        if isinstance(obj, list):
            return [strip_comments(item) for item in obj if not (isinstance(item, str) and item.startswith("_comment"))]
        return obj

    candidate_data = strip_comments(candidate_data)
    roles_data = strip_comments(roles_data)
    locations_data = strip_comments(locations_data)
    salary_data = strip_comments(salary_data)
    scoring_data = strip_comments(scoring_data)
    blacklist_data = strip_comments(blacklist_data)
    companies_data = strip_comments(companies_data)
    sources_data = strip_comments(sources_data)

    try:
        config = AppConfig(
            candidate=CandidateProfile(**candidate_data),
            roles=RolesConfig(**roles_data),
            locations=LocationsConfig(**locations_data),
            salary=SalaryConfig(**salary_data),
            scoring=ScoringConfig(**scoring_data),
            blacklist=BlacklistConfig(**blacklist_data),
            companies=CompanyDatabase(**companies_data),
            sources=SourcesConfig(**sources_data),
        )
    except Exception as e:
        logger.error("config_validation_failed", error=str(e))
        raise ValueError(f"Config validation error: {e}") from e

    logger.info(
        "config_loaded",
        roles=len(config.roles.roles),
        locations=len(config.locations.enabled_primary()),
        sources=len(config.sources.enabled_sources()),
        preferred_companies=len(config.companies.preferred_companies),
    )
    return config
