"""
Score data models.
Contains AIAnalysis output, per-dimension scores, and final scored result.
These models travel between the AI engine, scoring engine, and database.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.models.enums import (
    AIAnalysisStatus,
    AIRecommendation,
    JobCategory,
    PriorityLevel,
)


# ── AI Analysis Output ────────────────────────────────────────────────────────

class AIAnalysis(BaseModel):
    """
    Structured output from the AI intelligence engine.
    All semantic scores (0-100) come from here.
    IMPORTANT: This model must pass strict validation before use.
    """

    # Role classification
    normalized_role: str
    category: str  # validated against JobCategory but stored as string for flexibility

    # Semantic scores from AI (0-100)
    resume_match: int = Field(ge=0, le=100, description="How well candidate resume matches this JD")
    career_relevance: int = Field(ge=0, le=100, description="Career growth value of this role")
    experience_match: int = Field(ge=0, le=100, description="Experience level alignment")
    qualification_match: int = Field(ge=0, le=100, description="Education qualification match")

    # Qualitative analysis
    strengths: list[str] = Field(default_factory=list, description="Specific resume strengths for this role")
    missing_skills: list[str] = Field(default_factory=list, description="Skills/certs mentioned in JD but not in resume")

    # Recommendations
    recommended_resume: str = Field(description="'biomedical' or 'operations'")
    recommendation: AIRecommendation
    reason: str = Field(description="Brief human-readable explanation")

    # Metadata (for debugging and audit)
    raw_response: Optional[str] = Field(default=None, exclude=True, description="Raw LLM response — not stored in Sheets")
    model_used: str = ""
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("resume_match", "career_relevance", "experience_match", "qualification_match")
    @classmethod
    def validate_score_range(cls, v: int) -> int:
        if not (0 <= v <= 100):
            raise ValueError(f"Score must be between 0 and 100, got {v}")
        return v

    @field_validator("recommended_resume")
    @classmethod
    def validate_resume_key(cls, v: str) -> str:
        allowed = {"biomedical", "operations"}
        if v.lower() not in allowed:
            raise ValueError(f"recommended_resume must be one of {allowed}, got '{v}'")
        return v.lower()


# ── Per-Dimension Score Breakdown ─────────────────────────────────────────────

class JobScores(BaseModel):
    """
    Complete scoring breakdown for a job.
    Semantic scores come from AIAnalysis.
    Rule-based scores computed by ScoringEngine.
    Final weighted sum computed deterministically in Python — never by LLM.
    """

    # From AI (semantic)
    resume_match: float = Field(ge=0, le=100)
    career_relevance: float = Field(ge=0, le=100)
    experience_match: float = Field(ge=0, le=100)

    # Computed deterministically (no AI)
    role_preference: float = Field(ge=0, le=100, description="From roles.json priority")
    company_preference: float = Field(ge=0, le=100, description="From companies.json priority")
    salary: float = Field(ge=0, le=100, description="Normalized against candidate salary config")
    location: float = Field(ge=0, le=100, description="City match score")
    freshness: float = Field(ge=0, le=100, description="Job posting age score")
    work_conditions: float = Field(ge=0, le=100, description="Shift/employment type alignment")

    # Final output
    final_score: float = Field(ge=0, le=100, description="Weighted sum — the ranking score")
    priority: PriorityLevel

    # Audit
    weights_used: dict[str, float] = Field(
        default_factory=dict,
        description="Snapshot of scoring weights at time of calculation — for reproducibility"
    )
    scored_at: datetime = Field(default_factory=datetime.utcnow)

    def to_display_dict(self) -> dict:
        """Returns a clean dict suitable for Google Sheets columns."""
        return {
            "resume_match": round(self.resume_match, 1),
            "career_relevance": round(self.career_relevance, 1),
            "experience_match": round(self.experience_match, 1),
            "role_preference": round(self.role_preference, 1),
            "company_preference": round(self.company_preference, 1),
            "salary_score": round(self.salary, 1),
            "location_score": round(self.location, 1),
            "freshness_score": round(self.freshness, 1),
            "work_conditions_score": round(self.work_conditions, 1),
            "final_score": round(self.final_score, 1),
            "priority": self.priority.value,
        }
