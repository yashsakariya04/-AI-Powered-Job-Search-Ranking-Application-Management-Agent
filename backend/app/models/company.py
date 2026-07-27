"""
Company preference model.
Loaded from config/companies.json.
Used by PreferenceEngine to compute company_preference_score.
"""

from typing import Optional
from pydantic import BaseModel, Field


class PreferredCompany(BaseModel):
    name: str
    aliases: list[str] = Field(default_factory=list)
    industry: Optional[str] = None
    priority: int = Field(ge=0, le=100, description="Company preference score 0-100")
    career_growth_score: int = Field(ge=0, le=100)
    salary_potential: int = Field(ge=0, le=100)
    preferred_categories: list[str] = Field(default_factory=list)
    notes: str = ""

    def all_names(self) -> list[str]:
        """All name variants used for fuzzy matching."""
        return [self.name.lower()] + [a.lower() for a in self.aliases]


class CompanyScoreRules(BaseModel):
    neutral_company: int = 50
    unknown_company: int = 45
    blacklisted_company: int = 0


class CompanyDatabase(BaseModel):
    """
    Loaded from config/companies.json.
    Provides lookup for company preference scoring.
    """
    preferred_companies: list[PreferredCompany] = Field(default_factory=list)
    neutral_companies: list[str] = Field(default_factory=list)
    company_score_rules: CompanyScoreRules = Field(default_factory=CompanyScoreRules)

    def find(self, company_name: str, threshold: int = 85) -> Optional[PreferredCompany]:
        """
        Fuzzy-match a company name against the preferred list.
        Returns the matching PreferredCompany or None.
        Uses rapidfuzz for matching.
        """
        from rapidfuzz import fuzz

        normalized = company_name.lower().strip()
        best_match: Optional[PreferredCompany] = None
        best_score = 0

        for company in self.preferred_companies:
            for variant in company.all_names():
                score = fuzz.token_set_ratio(normalized, variant)
                if score > best_score and score >= threshold:
                    best_score = score
                    best_match = company

        return best_match

    def get_score(self, company_name: str, is_blacklisted: bool = False) -> int:
        """
        Returns a company_preference_score (0-100) for use in ScoringEngine.
        """
        if is_blacklisted:
            return self.company_score_rules.blacklisted_company
        match = self.find(company_name)
        if match:
            return match.priority
        return self.company_score_rules.unknown_company
